"""Read a season saved by download_season."""

import json
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import cached_property, lru_cache
from zoneinfo import ZoneInfo

from recap.lineups import (
    BENCH,
    INJURED_RESERVE,
    Player,
    best_possible_total,
    read_lineup,
    starters,
    total,
)

LEAGUE_TIME = ZoneInfo("America/New_York")


class SeasonNotReady(Exception):
    """Tells the person what to do before there can be a recap."""


@dataclass(frozen=True)
class Game:
    """One finished week for my team."""

    week: int
    is_playoff: bool
    lineup: list[Player]
    points: float
    best_possible: float
    # None when this week alone didn't decide a win or a loss.
    opponent_points: float | None
    rival_points: list[float]  # Every other team's points that week.

    @property
    def is_win(self):
        return self.opponent_points is not None and self.points > self.opponent_points

    @property
    def is_loss(self):
        return self.opponent_points is not None and self.points < self.opponent_points

    @property
    def rank(self):
        """1 means nobody scored more that week."""
        return 1 + sum(points > self.points for points in self.rival_points)


@dataclass(frozen=True)
class Move:
    """One player my team added or dropped."""

    kind: str  # "ADD" or "DROP"
    player_id: int
    week: int
    time: datetime
    # ESPN runs waiver claims overnight. Only an instant move has a time that
    # shows when the person was at it.
    is_instant: bool


class Season:
    """Shared by every card, so cards must not change anything in here."""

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

    @cached_property
    def lineups(self):
        """Every team's players for each finished week: lineups[week][team_id]."""
        lineups = defaultdict(dict)
        for week in self.weeks:
            if any(game["winner"] == "UNDECIDED" for game in contests(week)):
                continue
            for matchup in week["matchups"]:
                for side in ("home", "away"):
                    if side in matchup:
                        team_id = matchup[side]["teamId"]
                        lineups[week["week"]][team_id] = read_lineup(matchup[side])
        return dict(lineups)

    @cached_property
    def my_games(self):
        """My finished weeks, oldest first."""
        return [
            self.read_game(week, matchup)
            for week in self.weeks
            if week["week"] in self.lineups
            for matchup in week["matchups"]
            if self.my_team["id"] in team_ids(matchup)
        ]

    def read_game(self, week, matchup):
        lineups = self.lineups[week["week"]]
        points = {
            team_id: total(starters(lineup)) for team_id, lineup in lineups.items()
        }
        my_id = self.my_team["id"]
        opponent = next((id_ for id_ in team_ids(matchup) if id_ != my_id), None)
        schedule = self.league["settings"]["scheduleSettings"]
        period = matchup["matchupPeriodId"]
        # Some leagues play one matchup over two weeks, give the home team a bonus
        # or adjust a score. Then these points alone don't say who won.
        is_shared = len(schedule.get("matchupPeriods", {}).get(str(period), [])) > 1
        is_adjusted = any(
            matchup.get(side, {}).get("adjustment") for side in ("home", "away")
        )
        opponent_points = points.get(opponent)
        if is_shared or is_adjusted or not agrees_with_espn(matchup, points):
            opponent_points = None
        return Game(
            week=week["week"],
            is_playoff=period > schedule["matchupPeriodCount"],
            lineup=lineups[my_id],
            points=points[my_id],
            best_possible=best_possible_total(lineups[my_id], self.starting_slots),
            opponent_points=opponent_points,
            rival_points=[value for id_, value in points.items() if id_ != my_id],
        )

    @cached_property
    def starting_slots(self):
        """One entry per starting spot, so two running backs are two entries."""
        counts = self.league["settings"]["rosterSettings"]["lineupSlotCounts"]
        return [
            int(slot)
            for slot, amount in counts.items()
            for _ in range(amount)
            if int(slot) not in (BENCH, INJURED_RESERVE)
        ]

    @cached_property
    def my_moves(self):
        """Every player I added or dropped, oldest first."""
        transactions = {
            transaction["id"]: transaction
            for week in self.weeks
            for transaction in week["transactions"]
            if transaction["type"] in ("FREEAGENT", "WAIVER")
            and transaction.get("status") == "EXECUTED"
            and transaction["teamId"] == self.my_team["id"]
        }
        moves = [
            Move(
                kind=item["type"],
                player_id=item["playerId"],
                week=transaction["scoringPeriodId"],
                time=datetime.fromtimestamp(
                    transaction["proposedDate"] / 1000, UTC
                ).astimezone(LEAGUE_TIME),
                is_instant=transaction["type"] == "FREEAGENT",
            )
            for transaction in transactions.values()
            for item in transaction.get("items", [])
            if item["type"] in ("ADD", "DROP")
        ]
        return sorted(moves, key=lambda move: move.time)

    @cached_property
    def player_names(self):
        """Players who were never on a saved roster have no name here."""
        return {
            player.id: player.name
            for lineups in self.lineups.values()
            for lineup in lineups.values()
            for player in lineup
        }

    @cached_property
    def my_starter_ids(self):
        """Everyone I ever started, even in a week that isn't finished."""
        return {
            player.id
            for week in self.weeks
            for matchup in week["matchups"]
            for side in ("home", "away")
            if side in matchup and matchup[side]["teamId"] == self.my_team["id"]
            for player in starters(read_lineup(matchup[side]))
        }

    @cached_property
    def my_points_by_player(self):
        """Points each player scored in my starting lineup."""
        points = defaultdict(float)
        for game in self.my_games:
            for player in starters(game.lineup):
                points[player.id] += player.points
        return {player_id: round(value, 2) for player_id, value in points.items()}


def contests(week):
    """Matchups with two teams. A playoff bye has only one."""
    return [game for game in week["matchups"] if "home" in game and "away" in game]


def agrees_with_espn(matchup, points):
    """Whether the team ESPN says won is the one with more points here."""
    if "home" not in matchup or "away" not in matchup:
        return True
    home, away = (points[id_] for id_ in team_ids(matchup))
    if matchup["winner"] == "HOME":
        return home > away
    if matchup["winner"] == "AWAY":
        return away > home
    return home == away


def team_ids(matchup):
    return [matchup[side]["teamId"] for side in ("home", "away") if side in matchup]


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
