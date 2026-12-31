import copy
from dataclasses import replace
from types import SimpleNamespace

import pytest

from recap.cards import build_cards, decisions
from recap.lineups import BENCH, DEFENSE, KICKER
from recap.season import Season
from recap.tests.invented_season import (
    QUARTERBACK_SLOT,
    invented_move,
    invented_pick,
    invented_player,
    invented_season,
    invented_week,
)


def season_with(*weeks, picks=()):
    saved = invented_season()
    saved["weeks"] = list(weeks)
    saved["league"]["draftDetail"]["picks"] = list(picks)
    return Season(saved)


def week_of(week, mine, moves=(), theirs=(), **changes):
    return invented_week(week, {1: mine, 2: list(theirs)}, moves, **changes)


def texts(card):
    return [beat["text"] for beat in card["beats"]]


def facts(card):
    return [(fact["label"], fact["value"]) for fact in card["facts"]]


# Draft steal


def drafted_in(round_id, **changes):
    lineup = [invented_player(10, 23.6), invented_player(11, 10)]
    return season_with(
        week_of(1, lineup), picks=[invented_pick(10, round_id, **changes)]
    )


def test_draft_steal():
    card = decisions.draft_steal(drafted_in(10))

    assert card["id"] == "draft-steal"
    assert texts(card) == [
        "In round 10, with everyone half asleep, you took Test player 10.",
        "They became your best player.",
        "We will never hear the end of this.",
    ]
    assert facts(card) == [
        ("Points for you", "23.60"),
        ("Next best: Test player 11", "10.00"),
    ]


def test_draft_steal_needs_a_late_pick_of_my_own():
    assert decisions.draft_steal(drafted_in(8))
    assert decisions.draft_steal(drafted_in(7)) is None
    assert decisions.draft_steal(drafted_in(10, team_id=2)) is None
    assert decisions.draft_steal(drafted_in(10, keeper=True)) is None


# Pickup addict


def addict(unused, acquisitions=21):
    moves = [
        invented_move("ADD", 50 + number, 1, f"2026-09-10 12:{number:02}")
        for number in range(unused)
    ]
    moves.append(invented_move("ADD", 10, 1, "2026-09-10 13:00"))
    unfinished = [invented_move("ADD", 90, 2, "2026-09-17 12:00")]
    season = season_with(
        week_of(1, [invented_player(10, 0)], moves),
        week_of(2, [], unfinished, winner="UNDECIDED"),
    )
    season.my_team["transactionCounter"]["acquisitions"] = acquisitions
    return season


def test_pickup_addict():
    card = decisions.pickup_addict(addict(unused=4))

    assert card["id"] == "pickup-addict"
    assert texts(card) == [
        "You made the most pickups in the league.",
        "Four of them never played a single game for you.",
        "They just wanted to feel included.",
    ]
    assert facts(card) == [("Your pickups", "21"), ("Next most", "20")]


def test_pickup_addict_uses_digits_above_twelve():
    assert texts(decisions.pickup_addict(addict(unused=13)))[1].startswith("13 of them")


def test_pickup_addict_is_left_out_when_it_is_not_true():
    assert decisions.pickup_addict(addict(unused=4, acquisitions=20)) is None
    assert decisions.pickup_addict(addict(unused=1)) is None


def test_pickup_addict_counts_a_start_in_an_unfinished_week():
    pickups = [invented_move("ADD", id_, 1, "2026-09-10 12:00") for id_ in (50, 51)]
    season = season_with(
        week_of(1, [], pickups),
        week_of(2, [invented_player(50, 0)], winner="UNDECIDED"),
    )
    season.my_team["transactionCounter"]["acquisitions"] = 21

    assert decisions.pickup_addict(season) is None


# Late-night pickup


def night_owl(when="2026-10-06 03:17", points=61, other_points=5, **changes):
    lineup = [
        invented_player(10, points, name="Test Kicker", position=KICKER),
        invented_player(11, other_points),
    ]
    moves = [
        invented_move("ADD", 10, 1, when, **changes),
        invented_move("ADD", 11, 1, "2026-10-05 12:00", type="WAIVER"),
    ]
    return season_with(week_of(1, lineup, moves))


def test_late_night_pickup():
    card = decisions.late_night_pickup(night_owl())

    assert card["id"] == "late-night"
    assert texts(card) == [
        "Tuesday, October 6. 3:17 AM.",
        "Normal people were asleep.",
        "You were signing a kicker.",
        "They were your best pickup of the year.",
    ]
    assert facts(card) == [("Test Kicker", "61 points")]


def test_late_night_pickup_when_another_pickup_was_better():
    card = decisions.late_night_pickup(night_owl("2026-10-10 00:05", other_points=90))

    assert texts(card)[0] == "Saturday, October 10. 12:05 AM."
    assert texts(card)[-1] == "They scored 61 points for you. Worth it."


def test_late_night_pickup_ignores_points_from_before_the_signing():
    season = season_with(
        week_of(1, [invented_player(10, 30)]),
        week_of(
            2,
            [invented_player(10, 4)],
            [invented_move("ADD", 10, 2, "2026-09-17 02:00")],
        ),
    )

    assert facts(decisions.late_night_pickup(season)) == [
        ("Test player 10", "4 points")
    ]


def test_late_night_pickup_is_left_out_when_it_is_not_true():
    assert decisions.late_night_pickup(night_owl("2026-10-06 06:00")) is None
    assert decisions.late_night_pickup(night_owl(type="WAIVER")) is None
    assert decisions.late_night_pickup(night_owl(points=0)) is None


# The one that got away


def let_go(added=None, dropped="2026-09-20 12:00", points=80.3, picks=()):
    moves = [invented_move("DROP", 10, 2, dropped)]
    if added:
        moves.append(invented_move("ADD", 10, 1, added))
    return season_with(
        # Another team's points from before the drop don't count.
        week_of(1, [], moves, [invented_player(10, 40)]),
        week_of(2, [], (), [invented_player(10, points)]),
        week_of(3, [], (), [invented_player(10, points)]),
        week_of(4, [], (), [invented_player(10, 70, BENCH)]),
        picks=picks,
    )


def test_one_that_got_away():
    card = decisions.one_that_got_away(let_go("2026-09-13 12:00"))

    assert card["id"] == "got-away"
    assert texts(card) == [
        "You had Test player 10 for about a week.",
        "Then you let them go.",
        "They scored 160.6 points for other people.",
        "They look happy.",
    ]
    assert facts(card) == [("Starts for other teams", "2")]


@pytest.mark.parametrize(
    ("added", "expected"),
    [
        ("2026-09-20 11:50", "less than a day"),
        ("2026-09-19 11:00", "a day"),
        ("2026-09-17 11:00", "three days"),
        ("2026-09-10 12:00", "about a week"),
        ("2026-09-03 12:00", "about two weeks"),
        ("2026-09-02 12:00", "three weeks"),
        ("2026-08-16 12:00", "five weeks"),
    ],
)
def test_one_that_got_away_says_how_long(added, expected):
    card = decisions.one_that_got_away(let_go(added))

    assert texts(card)[0] == f"You had Test player 10 for {expected}."


def test_one_that_got_away_without_a_pickup():
    drafted = let_go(picks=[invented_pick(10, 3)])

    assert (
        texts(decisions.one_that_got_away(drafted))[0] == "You drafted Test player 10."
    )
    # Traded for, so neither drafted nor picked up.
    assert texts(decisions.one_that_got_away(let_go()))[0] == "You had Test player 10."


def test_one_that_got_away_needs_fifty_points():
    assert decisions.one_that_got_away(let_go(points=25))
    assert decisions.one_that_got_away(let_go(points=24.9)) is None


# Worst starter


def bad_defense(points=-6, week=16, when="2026-11-26 20:22", tier=None, **changes):
    defense = invented_player(10, points, name="Testers D/ST", position=DEFENSE)
    moves = [invented_move("ADD", 10, week, when, **changes)] if when else []
    saved_week = week_of(
        week, [defense, invented_player(11, 30.5)], moves, [invented_player(20, 40)]
    )
    if tier:
        saved_week["matchups"][0]["playoffTierType"] = tier
    return season_with(saved_week)


def test_worst_starter_on_thanksgiving():
    card = decisions.worst_starter(bad_defense())

    assert card["id"] == "worst-starter"
    assert texts(card) == [
        "On Thanksgiving night, at 8:22 PM, "
        "you left your family to sign the Testers defense.",
        "In the playoffs, they scored negative six.",
    ]
    assert facts(card) == [("Week", "16"), ("Lost", "24.50–40.00")]


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        (
            {"when": "2026-11-26 16:59"},
            "On Thursday, November 26, at 4:59 PM, you signed the Testers defense.",
        ),
        (
            {"when": "2026-11-19 20:22"},
            "On Thursday, November 19, at 8:22 PM, you signed the Testers defense.",
        ),
        ({"type": "WAIVER"}, "You started the Testers defense."),
        ({"when": None}, "You started the Testers defense."),
    ],
)
def test_worst_starter_says_how_they_got_there(changes, expected):
    assert texts(decisions.worst_starter(bad_defense(**changes)))[0] == expected


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"week": 5}, "In week 5, they scored negative six."),
        ({"points": -1.6}, "In the playoffs, they scored negative 1.6."),
        ({"points": -13}, "In the playoffs, they scored negative 13."),
        # Missing the playoffs still means playing in those weeks.
        (
            {"tier": "LOSERS_CONSOLATION_LADDER"},
            "In week 16, they scored negative six.",
        ),
    ],
)
def test_worst_starter_says_when_and_how_bad(changes, expected):
    assert texts(decisions.worst_starter(bad_defense(**changes)))[1] == expected


def test_worst_starter_needs_a_negative_score():
    assert decisions.worst_starter(bad_defense(points=0)) is None


# Toxic relationship


def sat(week, points, starter=10, theirs=0, **changes):
    """A week when player 10 is on the bench behind someone new."""
    return week_of(
        week,
        [
            invented_player(10, points, BENCH, name="Test Runner Jr.", **changes),
            invented_player(100 + week, starter),
        ],
        theirs=[invented_player(20, theirs)],
    )


def played(week, points, bench=20):
    """A week when player 10 starts ahead of someone new."""
    return week_of(
        week,
        [
            invented_player(10, points, name="Test Runner Jr."),
            invented_player(200 + week, bench, BENCH),
        ],
    )


def test_toxic_relationship():
    season = season_with(
        sat(2, 23.6, starter=1),
        played(3, 7.1),
        sat(8, 13.2, starter=10, theirs=12.4),
    )

    card = decisions.toxic_relationship(season)

    assert card["id"] == "toxic"
    assert texts(card) == [
        "Week 2: you benched Runner. They scored 23.6.",
        "Week 3: you started Runner. They scored 7.1.",
        "Week 8: you benched them again and lost by 2.4. They had 13.2 on your bench.",
        "Have you two tried talking?",
    ]
    # 22.6, 12.9 and 3.2 points.
    assert facts(card) == [
        ("Times you got it wrong", "3"),
        ("Points it cost you", "38.7"),
    ]


@pytest.mark.parametrize(
    ("weeks", "expected"),
    [
        (
            [sat(1, 30, theirs=12), played(2, 5)],
            [
                "Week 1: you benched Runner and lost by 2. They had 30 on your bench.",
                "Week 2: you started Runner. They scored 5.",
            ],
        ),
        (
            [played(1, 5), sat(2, 30, theirs=12)],
            [
                "Week 1: you started Runner. They scored 5.",
                "Week 2: you benched them and lost by 2. They had 30 on your bench.",
            ],
        ),
        (
            [sat(1, 15, theirs=12), played(2, 5), sat(3, 40)],
            [
                "Week 1: you benched Runner and lost by 2. They had 15 on your bench.",
                "Week 2: you started Runner. They scored 5.",
                "Week 3: you benched Runner again. They scored 40.",
            ],
        ),
        # Starting them would only have tied, so the loss isn't mentioned.
        (
            [sat(1, 15, theirs=15), played(2, 5)],
            [
                "Week 1: you benched Runner. They scored 15.",
                "Week 2: you started Runner. They scored 5.",
            ],
        ),
    ],
)
def test_toxic_relationship_reads_well_in_any_order(weeks, expected):
    card = decisions.toxic_relationship(season_with(*weeks))

    assert texts(card)[:-1] == expected


def test_toxic_relationship_prefers_a_player_who_cost_a_game():
    def week(number, slot_10, slot_12, points, theirs=0):
        ten, eleven, twelve, thirteen = points
        other = {"position": 1, "allowed": [QUARTERBACK_SLOT, BENCH]}
        backup = QUARTERBACK_SLOT if slot_12 == BENCH else BENCH
        return week_of(
            number,
            [
                invented_player(10, ten, slot_10, name="Test Runner"),
                invented_player(100 + number, eleven, BENCH if slot_10 != BENCH else 2),
                invented_player(12, twelve, slot_12, name="Test Passer", **other),
                invented_player(200 + number, thirteen, backup, **other),
            ],
            theirs=[invented_player(20, theirs)],
        )

    season = season_with(
        # The runner cost far more points, but only the passer cost a game.
        week(1, BENCH, QUARTERBACK_SLOT, (50, 0, 5, 9)),
        week(2, 2, BENCH, (0, 50, 12, 9), theirs=11),
    )

    assert "Passer" in texts(decisions.toxic_relationship(season))[0]


def test_toxic_relationship_spells_out_a_negative_score():
    sat = decisions.Mistake(None, -2, 5)
    sat = replace(sat, game=SimpleNamespace(week=2, is_loss=False))
    started = replace(sat, game=SimpleNamespace(week=3, is_loss=False), points=-1.5)

    assert decisions.toxic_history("Player", [sat], [started]) == [
        "Week 2: you benched Player. They scored negative two.",
        "Week 3: you started Player. They scored negative 1.5.",
    ]


def test_toxic_relationship_needs_both_kinds_of_mistake():
    assert decisions.toxic_relationship(season_with(sat(1, 30), sat(2, 30))) is None
    assert decisions.toxic_relationship(season_with(played(1, 5))) is None
    # A quarterback couldn't have replaced the runner.
    quarterback = sat(1, 30, allowed=[QUARTERBACK_SLOT, BENCH])
    assert decisions.toxic_relationship(season_with(quarterback, played(2, 5))) is None


@pytest.mark.parametrize(
    ("name", "position", "expected"),
    [
        ("Test Runner III", 2, "Runner"),
        ("Test St. Runner", 2, "St. Runner"),
        ("Testers D/ST", DEFENSE, "the Testers defense"),
    ],
)
def test_last_name(name, position, expected):
    season = season_with(
        week_of(1, [invented_player(10, 5, name=name, position=position)])
    )

    assert decisions.last_name(season.my_games[0].lineup[0]) == expected


def test_cards_leave_the_season_alone():
    season = season_with(sat(1, 30, theirs=12), played(2, 5))
    before = copy.deepcopy((season.league, season.weeks, season.my_games))

    assert "toxic" in [card["id"] for card in build_cards(season)]

    assert (season.league, season.weeks, season.my_games) == before
