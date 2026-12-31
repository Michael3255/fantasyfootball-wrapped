"""Read a season saved by download_season."""

import json
from functools import lru_cache


class SeasonNotReady(Exception):
    """Tells the person what to do before there can be a recap."""


class Season:
    def __init__(self, saved):
        self.league = saved["league"]
        self.weeks = saved["weeks"]
        self.year = self.league["seasonId"]
        self.teams = self.league["teams"]
        self.my_team = next(
            team for team in self.teams if team["id"] == saved["my_team_id"]
        )

    @property
    def my_record(self):
        """Wins, losses and points for the regular season."""
        return self.my_team["record"]["overall"]

    @property
    def rival_points(self):
        """Every other team's regular-season points."""
        return [
            team["record"]["overall"]["pointsFor"]
            for team in self.teams
            if team is not self.my_team
        ]


def load_latest_season(folder):
    paths = sorted(folder.glob("espn-*.json"))
    if not paths:
        raise SeasonNotReady(
            "There is no saved season yet. Run download_season in the backend folder."
        )
    return read_season(paths[-1], paths[-1].stat().st_mtime_ns)


@lru_cache(maxsize=1)
def read_season(path, modified):
    """Keep the season in memory until its file changes, because it is large."""
    try:
        return Season(json.loads(path.read_text(encoding="utf-8")))
    except (ValueError, KeyError, TypeError, StopIteration) as error:
        raise SeasonNotReady(
            "The saved season is damaged or from an older version. "
            "Run download_season again."
        ) from error
