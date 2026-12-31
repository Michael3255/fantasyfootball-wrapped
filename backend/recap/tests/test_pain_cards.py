import pytest

from recap.cards import pain
from recap.lineups import BENCH, DEFENSE
from recap.season import Season
from recap.tests.invented_season import (
    QUARTERBACK_SLOT,
    invented_player,
    invented_season,
    invented_team,
    invented_week,
)


def season_of(*weeks, **record):
    """Each week is (my players, opponent's points, every other team's points)."""
    saved = invented_season()
    saved["weeks"] = [
        invented_week(number, lineups(*week)) for number, week in enumerate(weeks, 1)
    ]
    saved["league"]["teams"] = [
        invented_team(team_id, 1000, seed=team_id)
        for team_id in lineups(*weeks[0] if weeks else ([], 0, []))
    ]
    saved["league"]["teams"][0]["record"]["overall"].update(record)
    return Season(saved)


def lineups(mine, opponent, others):
    rivals = {
        team_id: [invented_player(team_id * 100, points)]
        for team_id, points in enumerate([opponent, *others], 2)
    }
    return {1: mine} | rivals


def scored(points, **changes):
    return [invented_player(1, points, **changes)]


def texts(card):
    return [beat["text"] for beat in card["beats"]]


def facts(card):
    return [(fact["label"], fact["value"]) for fact in card["facts"]]


# Ten teams, and mine has the seventh-best score but still wins.
LUCKY_WEEK = (scored(80.5), 70, [60, 65, 91, 92, 93, 94, 95, 96])


def test_perfect_lineup():
    card = pain.perfect_lineup(season_of(LUCKY_WEEK))

    assert card["id"] == "perfect-lineup"
    assert texts(card) == [
        "Week 1. You set the perfect lineup.",
        "Every single choice was right.",
        "It was the seventh-best score in a ten-team league.",
        "You won.",
    ]
    assert facts(card) == [("Score", "80.50–70.00"), ("League rank", "7th of 10")]


def test_perfect_lineup_shows_the_worst_rank():
    ninth = (scored(80), 70, [90, 91, 92, 93, 94, 95, 96, 97])

    card = pain.perfect_lineup(season_of(LUCKY_WEEK, ninth, LUCKY_WEEK))

    assert texts(card)[0] == "Week 2. You set the perfect lineup."


@pytest.mark.parametrize(
    "week",
    [
        ([*scored(80), invented_player(2, 81, BENCH)], 70, LUCKY_WEEK[2]),
        (scored(80), 85, LUCKY_WEEK[2]),
        (scored(80), 70, [60, 60, 60, 60, 90, 90, 90, 90]),
        (scored(80), 70, [90]),
    ],
    ids=["better bench", "lost", "fifth of ten", "middle of three"],
)
def test_perfect_lineup_is_left_out(week):
    assert pain.perfect_lineup(season_of(week)) is None


def test_perfect_lineup_says_an_eight_team_league():
    week = (scored(80), 70, [90, 90, 90, 90, 90, 90])

    text = texts(pain.perfect_lineup(season_of(week)))[2]

    assert text == "It was the seventh-best score in an eight-team league."


def test_a_week_without_every_team_has_no_rank():
    season = season_of((scored(100), 90, [80]))
    season.league["teams"].append(invented_team(9, 1000, seed=9))

    assert pain.best_week(season) is None


def close_loss(bench_points, allowed=None):
    """I lose 20 to 20.12 with a bench player who scored `bench_points`."""
    changes = {"allowed": allowed} if allowed else {}
    bench = invented_player(3, bench_points, BENCH, name="Bench Hero", **changes)
    starters = [invented_player(1, 15.5), invented_player(2, 4.5, name="Dud Starter")]
    return ([*starters, bench], 20.12, [])


def test_closest_loss_with_the_winner_on_the_bench():
    card = pain.closest_loss(season_of((scored(10), 14, []), close_loss(13)))

    assert card["id"] == "closest-loss"
    assert card["beats"][0] == {"style": "figure", "text": "0.12"}
    assert texts(card)[1:] == [
        "That’s how much you lost week 2 by.",
        "Bench Hero had 13 points.",
        "On your bench.",
    ]
    assert facts(card) == [
        ("Score", "20.00–20.12"),
        ("Instead of Dud Starter", "4.5 points"),
    ]


@pytest.mark.parametrize(
    "week",
    [close_loss(4.62), close_loss(30, allowed=[QUARTERBACK_SLOT, BENCH])],
    ids=["only a tie", "wrong position"],
)
def test_closest_loss_without_a_winning_swap(week):
    card = pain.closest_loss(season_of(week))

    assert texts(card) == ["0.12", "That’s how much you lost week 1 by."]
    assert facts(card) == [("Score", "20.00–20.12")]


def test_closest_loss_names_a_defense_like_a_person_would():
    defense = invented_player(3, 10, BENCH, name="Testers D/ST", position=DEFENSE)
    starter = invented_player(1, 4)

    card = pain.closest_loss(season_of(([starter, defense], 5, [])))

    assert "The Testers defense had 10 points." in texts(card)


@pytest.mark.parametrize("opponent", [15, 10, 5], ids=["by five", "tie", "win"])
def test_closest_loss_is_left_out(opponent):
    assert pain.closest_loss(season_of((scored(10), opponent, []))) is None


LOST_BY_A_BIT = (scored(100), 100.12, [50, 60])
LOST_BY_MORE = (scored(100), 101.4, [50, 60])


def test_excuse():
    season = season_of(
        LOST_BY_A_BIT, LOST_BY_MORE, LOST_BY_MORE, wins=8, losses=6, ties=0
    )

    card = pain.excuse(season)

    assert card["id"] == "excuse"
    assert texts(card) == [
        "Three of your losses came by a combined 2.92 points.",
        "You were that close to 11-3.",
    ]
    assert facts(card) == [
        ("Week 1", "0.12 points"),
        ("Week 2", "1.4 points"),
        ("Week 3", "1.4 points"),
    ]


def test_excuse_lists_the_three_closest_and_shows_ties():
    lost_by_most = (scored(100), 102.9, [50, 60])
    weeks = [lost_by_most, LOST_BY_MORE, LOST_BY_A_BIT, LOST_BY_MORE]

    card = pain.excuse(season_of(*weeks, wins=7, losses=6, ties=1))

    assert texts(card)[1] == "You were that close to 11-2-1."
    assert [label for label, _ in facts(card)] == ["Week 2", "Week 3", "Week 4"]


def test_excuse_needs_two_losses_by_less_than_three():
    lost_by_three = (scored(100), 103, [50, 60])

    assert pain.excuse(season_of(LOST_BY_A_BIT, lost_by_three)) is None


def test_excuse_ignores_the_playoffs():
    season = season_of(LOST_BY_A_BIT, LOST_BY_A_BIT)
    season.league["settings"]["scheduleSettings"]["matchupPeriodCount"] = 1

    assert pain.excuse(season) is None


def test_truth():
    # Each loss still beats two teams of three. The last week ties one of them.
    tied_with_one = (scored(100), 101, [50, 100])
    season = season_of(LOST_BY_A_BIT, LOST_BY_MORE, tied_with_one, wins=2)

    card = pain.truth(season)

    assert card["id"] == "truth"
    assert texts(card) == [
        "But we checked.",
        "If you played every team every week, you’d deserve 1.8 wins.",
        "You got 2.",
        "You weren’t unlucky. You were just loud about it.",
    ]
    assert facts(card) == [("Record against every team", "5-3-1")]


def test_truth_allows_half_a_win_of_bad_luck():
    # Beating three of four rivals twice is worth exactly 1.5 wins.
    week = (scored(100), 101, [50, 60, 70])

    assert pain.truth(season_of(week, week, wins=1)) is not None
    assert pain.truth(season_of(week, week, wins=0)) is None


def test_truth_needs_an_excuse():
    assert pain.truth(season_of(LOST_BY_A_BIT, wins=9)) is None


def test_best_week():
    great = (scored(188.25, projected=121.6), 150, [160])

    card = pain.best_week(season_of((scored(90), 80, [70]), great))

    assert card["id"] == "best-week"
    assert texts(card) == [
        "Week 2.",
        "188.25",
        "ESPN predicted 121.6.",
        "For one week, you were the problem.",
    ]
    assert card["beats"][1]["style"] == "figure"
    assert facts(card) == [
        ("League rank", "1st of 3"),
        ("Winning margin", "38.25 points"),
    ]


@pytest.mark.parametrize(
    "week",
    [
        (scored(100), 90, [110]),
        (scored(100), 110, [90]),
        (scored(100, projected=100), 90, [80]),
        (scored(100, projected=0), 90, [80]),
        (scored(60, projected=50) + scored(40, projected=0), 90, [80]),
    ],
    ids=["second", "lost", "as predicted", "no projection", "one missing"],
)
def test_best_week_is_left_out(week):
    assert pain.best_week(season_of(week)) is None


@pytest.mark.parametrize(
    "build",
    [
        pain.perfect_lineup,
        pain.closest_loss,
        pain.excuse,
        pain.truth,
        pain.best_week,
    ],
)
def test_every_card_is_left_out_before_the_first_finished_week(build):
    assert build(season_of()) is None
