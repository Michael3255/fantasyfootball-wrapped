"""Download one fantasy football season from ESPN.

ESPN's data feed is unofficial, so every answer is checked before it is used.
"""

import json
import re
import time
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

LEAGUE_URL = (
    "https://lm-api-reads.fantasy.espn.com/apis/v3/games/ffl"
    "/seasons/{season}/segments/0/leagues/{league_id}"
)
LEAGUE_VIEWS = ["mSettings", "mStatus", "mTeam", "mMatchupScore", "mDraftDetail"]
ATTEMPTS = 3
MEMBER_ID = re.compile(r"\{[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}\}")


class EspnError(Exception):
    """A problem to show to the person running the download."""


class NoRedirects(HTTPRedirectHandler):
    """Python would send the login cookies along to the new address."""

    def redirect_request(self, *args, **kwargs):
        return None


opener = build_opener(NoRedirects)


class EspnLeague:
    def __init__(self, league_id, season, espn_s2, swid):
        self.url = LEAGUE_URL.format(season=season, league_id=league_id)
        self.swid = swid
        self.cookies = f"espn_s2={espn_s2}; SWID={swid}"

    def get(self, views, week=None, filters=None):
        params = [("view", view) for view in views]
        if week is not None:
            params.append(("scoringPeriodId", week))
        headers = {"Cookie": self.cookies, "Accept": "application/json"}
        if filters:
            headers["X-Fantasy-Filter"] = json.dumps(filters)
        request = Request(f"{self.url}?{urlencode(params)}", headers=headers)

        try:
            answer = json.loads(read(request))
        except ValueError:
            raise EspnError("ESPN sent something that isn't league data.") from None
        if not isinstance(answer, dict) or "seasonId" not in answer:
            raise EspnError("ESPN sent something that isn't league data.")
        return answer


def read(request):
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with opener.open(request, timeout=30) as response:
                return response.read()
        except HTTPError as error:
            raise EspnError(explain_status(error.code)) from None
        except (OSError, HTTPException):
            # A season takes dozens of requests, so one dropped connection is likely.
            if attempt < ATTEMPTS:
                time.sleep(attempt)
    raise EspnError("Couldn't reach ESPN. Check your internet connection.")


def explain_status(status):
    if status in (401, 403):
        return (
            "ESPN refused the login. Copy fresh espn_s2 and SWID values, "
            "and check that this ESPN account belongs to the league."
        )
    if status == 404:
        return "ESPN has no such league for that season. Check the ID and season."
    return f"ESPN answered with an error (HTTP {status}). Try again later."


def download_season(espn, on_week=lambda week: None):
    """Return ESPN's answers for the whole season, with only member IDs replaced."""
    league = espn.get(LEAGUE_VIEWS)
    try:
        status = league["status"]
        last_week = min(status["latestScoringPeriod"], status["finalScoringPeriod"])
        periods = league["settings"]["scheduleSettings"]["matchupPeriods"]
        # A playoff matchup can last two weeks, so look up which one a week is in.
        period_of_week = {
            week: int(period) for period, weeks in periods.items() for week in weeks
        }
        if not league["teams"] or not league["schedule"]:
            raise EspnError("ESPN returned no teams or matchups for that season.")
        if last_week < 1:
            raise EspnError("That season hasn't started yet.")
        my_team_id = find_my_team(league["teams"], espn.swid)

        weeks = []
        for week in range(1, last_week + 1):
            on_week(week)
            weeks.append(download_week(espn, week, period_of_week[week]))
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        raise EspnError(f"ESPN's answer has changed shape: {error!r}") from error
    return hide_member_ids({"my_team_id": my_team_id, "league": league, "weeks": weeks})


def find_my_team(teams, swid):
    """The SWID cookie is also the owner's ID, so it says whose recap this is."""
    for team in teams:
        owners = team.get("owners") or []
        if swid.upper() in (owner.upper() for owner in owners):
            return team["id"]
    raise EspnError("The ESPN account in your settings doesn't own a team here.")


def hide_member_ids(answers):
    """Give each person a neutral ID, because ESPN's ID is also their SWID cookie."""
    neutral = {}

    def replace(match):
        return neutral.setdefault(match[0].upper(), f"member-{len(neutral) + 1}")

    return json.loads(MEMBER_ID.sub(replace, json.dumps(answers)))


def download_week(espn, week, period):
    only_this_period = {"schedule": {"filterMatchupPeriodIds": {"value": [period]}}}
    matchups = espn.get(["mMatchupScore", "mScoreboard"], week, only_this_period)
    lineups = [
        bool(matchup[side]["rosterForCurrentScoringPeriod"]["entries"])
        for matchup in matchups["schedule"]
        for side in ("home", "away")
        if side in matchup  # A team with a playoff bye has no opponent.
    ]
    if not lineups or not all(lineups):
        raise EspnError(f"ESPN left out some lineups for week {week}.")

    # ESPN leaves this out when nobody made a move that week.
    transactions = espn.get(["mTransactions2"], week).get("transactions", [])
    if not isinstance(transactions, list):
        raise EspnError(f"ESPN sent unreadable transactions for week {week}.")
    return {
        "week": week,
        "matchups": matchups["schedule"],
        "transactions": transactions,
    }
