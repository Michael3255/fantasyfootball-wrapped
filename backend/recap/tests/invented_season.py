"""An invented season for tests. No real league, team or score is in here."""


def invented_team(team_id, points, seed, **changes):
    return {
        "id": team_id,
        "name": f"Test team {team_id}",
        "playoffSeed": seed,
        "record": {"overall": {"wins": 9, "losses": 5, "ties": 0, "pointsFor": points}},
        "transactionCounter": {"acquisitions": 20, "trades": 0},
    } | changes


def invented_season():
    """My team is team 1. It scored the most points and got the third seed."""
    return {
        "my_team_id": 1,
        "league": {
            "seasonId": 2026,
            "teams": [
                invented_team(1, 1500.5, seed=3),
                invented_team(2, 1400, seed=1),
                invented_team(3, 1300, seed=2),
            ],
        },
        "weeks": [],
    }
