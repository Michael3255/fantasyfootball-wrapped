import pytest

from recap.lineups import BENCH, INJURED_RESERVE
from recap.season import Season
from recap.tests.invented_season import (
    QUARTERBACK_SLOT,
    RUNNER_SLOT,
    invented_move,
    invented_player,
    invented_season,
    invented_week,
)


def season_with(*weeks):
    saved = invented_season()
    saved["weeks"] = list(weeks)
    return Season(saved)


def test_a_game_compares_my_points_with_everyone():
    season = season_with(
        invented_week(
            1,
            {
                1: [invented_player(10, 20.1), invented_player(11, 0.2)],
                2: [invented_player(20, 30)],
                3: [invented_player(30, 5)],
            },
        )
    )

    game = season.my_games[0]

    assert game.points == 20.3
    assert game.opponent_points == 30
    assert game.is_loss
    assert game.rank == 2
    assert not game.is_playoff


def test_best_possible_uses_the_bench_but_only_in_allowed_slots():
    only_quarterback = [QUARTERBACK_SLOT, BENCH]
    lineup = [
        invented_player(1, 5, QUARTERBACK_SLOT, allowed=only_quarterback),
        invented_player(2, 8, BENCH, allowed=only_quarterback),
        invented_player(3, 3),
        invented_player(4, 4),
        invented_player(5, 9, BENCH),
        invented_player(6, 99, INJURED_RESERVE),
    ]
    season = season_with(invented_week(1, {1: lineup, 2: []}))

    # 8 at quarterback, then 9 and 4 as the two runners.
    assert season.my_games[0].best_possible == 21


def test_a_slot_stays_empty_when_that_is_better():
    season = season_with(
        invented_week(1, {1: [invented_player(1, -8), invented_player(2, 5)], 2: []})
    )

    assert season.my_games[0].best_possible == 5


def test_a_week_without_a_result_is_left_out():
    lineups = {1: [invented_player(1, 5)], 2: [invented_player(2, 4)]}
    season = season_with(
        invented_week(15, lineups), invented_week(16, lineups, winner="UNDECIDED")
    )

    assert [game.week for game in season.my_games] == [15]
    assert season.my_games[0].is_playoff


def test_a_playoff_bye_has_no_opponent():
    season = season_with(invented_week(15, {1: [invented_player(1, 5)]}))

    game = season.my_games[0]

    assert game.opponent_points is None
    assert not game.is_win
    assert not game.is_loss


def test_moves_are_mine_in_order_and_in_eastern_time():
    late = invented_move("DROP", 7, 2, "2026-10-06 03:17")
    season = season_with(
        invented_week(
            1,
            {1: [], 2: []},
            [late, invented_move("ADD", 8, 1, "2026-09-16 03:14", type="WAIVER")],
        ),
        # ESPN can repeat a move in the next week's answer.
        invented_week(
            2,
            {1: [], 2: []},
            [late, invented_move("ADD", 9, 1, "2026-09-17 12:00", team_id=2)],
        ),
    )

    moves = season.my_moves

    assert [(move.kind, move.player_id) for move in moves] == [("ADD", 8), ("DROP", 7)]
    assert [move.is_instant for move in moves] == [False, True]
    assert (moves[1].time.hour, moves[1].time.minute) == (3, 17)


def test_points_by_player_only_count_starts():
    season = season_with(
        invented_week(1, {1: [invented_player(1, 5.1)], 2: []}),
        invented_week(2, {1: [invented_player(1, 9, BENCH)], 2: []}),
        invented_week(3, {1: [invented_player(1, 4.2, RUNNER_SLOT)], 2: []}),
    )

    assert season.my_points_by_player == {1: 9.3}


@pytest.mark.parametrize("cause", ["two-week matchup", "adjusted score", "home bonus"])
def test_a_week_that_did_not_decide_the_matchup_has_no_result(cause):
    saved = invented_season()
    week = invented_week(16, {1: [invented_player(1, 10)], 2: [invented_player(2, 20)]})
    if cause == "two-week matchup":
        periods = {"16": [16, 17]}
        saved["league"]["settings"]["scheduleSettings"]["matchupPeriods"] = periods
    elif cause == "adjusted score":
        week["matchups"][0]["home"]["adjustment"] = 15
    else:
        week["matchups"][0]["winner"] = "HOME"
    saved["weeks"] = [week]

    [game] = Season(saved).my_games

    assert game.points == 10
    assert not game.is_win
    assert not game.is_loss
