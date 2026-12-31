"""An invented season for tests. No real league, team or score is in here."""

from datetime import datetime

from recap.lineups import BENCH
from recap.season import LEAGUE_TIME

QUARTERBACK_SLOT = 0
RUNNER_SLOT = 2


def invented_team(team_id, points, seed, **changes):
    return {
        "id": team_id,
        "name": f"Test team {team_id}",
        "playoffSeed": seed,
        "record": {
            "overall": {"wins": 10, "losses": 4, "ties": 0, "pointsFor": points}
        },
        "transactionCounter": {"acquisitions": 20, "trades": 0},
    } | changes


def invented_season():
    """My team is team 1. It scored the most points and got the third seed."""
    return {
        "my_team_id": 1,
        "league": {
            "seasonId": 2026,
            "settings": {
                "scheduleSettings": {
                    "matchupPeriodCount": 14,
                    "playoffTeamCount": 3,
                    "matchupPeriods": {str(week): [week] for week in range(1, 18)},
                },
                # One quarterback, two runners and a bench.
                "rosterSettings": {"lineupSlotCounts": {"0": 1, "2": 2, "20": 5}},
            },
            "draftDetail": {"picks": []},
            "schedule": [],
            "teams": [
                invented_team(1, 1500.5, seed=3),
                invented_team(2, 1400, seed=1),
                invented_team(3, 1300, seed=2),
            ],
        },
        "weeks": [],
    }


def invented_player(player_id, points, slot=RUNNER_SLOT, **changes):
    """A runner unless told otherwise. Changes: name, position, allowed, projected."""
    return {
        "lineupSlotId": slot,
        "playerPoolEntry": {
            "appliedStatTotal": points,
            "player": {
                "id": player_id,
                "fullName": changes.get("name", f"Test player {player_id}"),
                "defaultPositionId": changes.get("position", 2),
                "eligibleSlots": changes.get("allowed", [RUNNER_SLOT, BENCH]),
                "stats": [
                    {"statSourceId": 0, "appliedTotal": points},
                    {"statSourceId": 1, "appliedTotal": changes.get("projected", 10)},
                ],
            },
        },
    }


def invented_week(week, lineups, transactions=(), winner=None):
    """`lineups` maps team IDs to players. Teams play in pairs, in that order.

    The higher score wins unless `winner` says otherwise.
    """
    sides = [
        {"teamId": team_id, "rosterForCurrentScoringPeriod": {"entries": players}}
        for team_id, players in lineups.items()
    ]
    matchups = []
    for position in range(0, len(sides), 2):
        pair = dict(zip(("home", "away"), sides[position : position + 2], strict=False))
        matchups.append(
            {"matchupPeriodId": week, "winner": winner or higher_score(pair), **pair}
        )
    return {"week": week, "matchups": matchups, "transactions": list(transactions)}


def higher_score(pair):
    if len(pair) < 2:
        return "HOME"
    home, away = (
        round(
            sum(
                player["playerPoolEntry"]["appliedStatTotal"]
                for player in side["rosterForCurrentScoringPeriod"]["entries"]
                if player["lineupSlotId"] != BENCH
            ),
            2,
        )
        for side in (pair["home"], pair["away"])
    )
    return "TIE" if home == away else "HOME" if home > away else "AWAY"


def invented_move(kind, player_id, week, when, team_id=1, type="FREEAGENT"):
    """`when` is Eastern Time, such as "2026-10-06 03:17"."""
    time = datetime.fromisoformat(when).replace(tzinfo=LEAGUE_TIME)
    return {
        "id": f"{type}-{kind}-{player_id}-{when}",
        "type": type,
        "status": "EXECUTED",
        "teamId": team_id,
        "scoringPeriodId": week,
        "proposedDate": int(time.timestamp() * 1000),
        "items": [{"type": kind, "playerId": player_id}],
    }


def invented_pick(player_id, round_id, team_id=1, **changes):
    return {"teamId": team_id, "playerId": player_id, "roundId": round_id} | changes
