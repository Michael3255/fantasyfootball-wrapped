import pytest

from recap.cards import ending
from recap.season import Season
from recap.tests.invented_season import invented_season


def playoff_game(period, home, away, winner, tier="WINNERS_BRACKET"):
    game = {
        "matchupPeriodId": period,
        "playoffTierType": tier,
        "winner": winner,
        "home": {"teamId": home},
    }
    # A team with a bye has nobody on the other side.
    return game if away is None else game | {"away": {"teamId": away}}


def season_with(*games):
    saved = invented_season()
    saved["league"]["schedule"] = list(games)
    return Season(saved)


def season_with_final(winner):
    """My team is away in the final, after a bye and a win."""
    return season_with(
        playoff_game(15, 1, None, "UNDECIDED"),
        playoff_game(16, 1, 4, "HOME"),
        playoff_game(16, 3, 2, "AWAY"),
        playoff_game(17, 2, 1, winner),
        playoff_game(17, 3, 4, winner),
    )


THIRD_PLACE = [
    playoff_game(16, 1, 2, "AWAY"),
    playoff_game(16, 3, 4, "AWAY"),
    playoff_game(17, 1, 3, "HOME"),
    playoff_game(17, 2, 4, "HOME"),
]
CONSOLATION = [
    playoff_game(16, 1, 2, "AWAY"),
    playoff_game(17, 1, 3, "HOME", tier="WINNERS_CONSOLATION_LADDER"),
]
MISSED_PLAYOFFS = [
    playoff_game(17, 1, 4, "HOME", tier="LOSERS_CONSOLATION_LADDER"),
    playoff_game(17, 2, 3, "HOME"),
]
SEMIFINAL_ONLY = [playoff_game(16, 1, 2, "UNDECIDED")]


@pytest.mark.parametrize(
    "winner, beats, result",
    [
        (
            "UNDECIDED",
            [
                ("line", "One game left."),
                ("line", "Everything you did this season led to this."),
                ("line", "No pressure."),
            ],
            "One game left",
        ),
        (
            "AWAY",
            [
                ("line", "20 pickups."),
                ("figure", "Champion."),
                ("line", "There is no lesson here."),
            ],
            "Champion",
        ),
        (
            "HOME",
            [
                ("line", "All that."),
                ("line", "The pickups."),
                ("line", "For second place."),
            ],
            "Runner-up",
        ),
    ],
)
def test_final_follows_espns_verdict(winner, beats, result):
    season = season_with_final(winner)

    card = ending.final(season)

    assert (card["id"], card["kind"]) == ("final", "story")
    assert [(beat["style"], beat["text"]) for beat in card["beats"]] == beats
    assert ending.player_card(season)["result"] == result


def test_second_place_skips_pickups_nobody_made():
    season = season_with_final("HOME")
    season.my_team["transactionCounter"]["acquisitions"] = 0

    beats = ending.final(season)["beats"]

    assert [beat["text"] for beat in beats] == ["All that.", "For second place."]


def test_final_works_from_the_home_side():
    season = season_with(playoff_game(17, 1, 2, "HOME"))

    assert ending.championship_result(season) == "won"


@pytest.mark.parametrize(
    "games", [THIRD_PLACE, CONSOLATION, MISSED_PLAYOFFS, SEMIFINAL_ONLY, []]
)
def test_final_is_left_out_without_a_championship_game(games):
    season = season_with(*games)

    assert ending.final(season) is None
    assert ending.player_card(season)["result"] == "3rd seed"


def test_only_playoff_teams_have_a_seed():
    season = season_with()
    season.league["settings"]["scheduleSettings"]["playoffTeamCount"] = 2

    assert ending.player_card(season)["result"] == "3rd place"


def test_player_card_sums_up_the_season():
    assert ending.player_card(season_with()) == {
        "id": "player-card",
        "kind": "player",
        "season": 2026,
        "name": "Test team 1",
        "position": "Waiver Wire Wizard",
        "result": "3rd seed",
        "stats": [
            {"label": "Offense", "value": "1st of 3"},
            {"label": "Defense", "value": "Please don’t ask"},
            {"label": "Pickups", "value": "20"},
            {"label": "Trades", "value": "0"},
            {"label": "Sleep", "value": "Questionable"},
        ],
        "signature": "Benching the right player",
    }


@pytest.mark.parametrize(
    "points, rank", [([90, 90, 80], "1st of 3"), ([80, 90, 90], "3rd of 3")]
)
def test_tied_offenses_share_the_better_rank(points, rank):
    saved = invented_season()
    for team, value in zip(saved["league"]["teams"], points, strict=True):
        team["record"]["overall"]["pointsFor"] = value

    assert ending.player_card(Season(saved))["stats"][0]["value"] == rank
