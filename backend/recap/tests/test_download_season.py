import io
import json
from email.message import Message
from http.client import IncompleteRead
from ssl import SSLError
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit

import pytest
from django.core.management import CommandError, call_command

from recap import espn

S2 = "secret%2B" * 6
SWID = "{ABCDEF12-0000-0000-0000-ABCDEF123456}"

LEAGUE = {
    "seasonId": 2026,
    "settings": {
        "name": "Test league",
        # Matchup 2 is a playoff matchup that lasts two weeks.
        "scheduleSettings": {"matchupPeriods": {"1": [1], "2": [2, 3]}},
    },
    "members": [{"id": SWID.lower()}, {"id": SWID.replace("A", "B")}],
    "status": {"latestScoringPeriod": 3, "finalScoringPeriod": 3},
    "teams": [
        {
            "id": 1,
            "name": "Team A",
            "owners": [SWID],
            "record": {
                "overall": {"wins": 2, "losses": 0, "ties": 0, "pointsFor": 201.5}
            },
        }
    ],
    "schedule": [
        {"home": {}, "away": {}, "winner": "HOME"},
        {"home": {}, "away": {}, "winner": "HOME"},
        {"home": {}, "winner": "UNDECIDED"},  # A playoff bye.
    ],
}
MATCHUPS = {
    "seasonId": 2026,
    "schedule": [{"home": {"rosterForCurrentScoringPeriod": {"entries": [{}]}}}],
}


class FakeEspn:
    """Stands in for ESPN, so the tests never use the network."""

    def __init__(self):
        self.requests = []
        self.league = json.loads(json.dumps(LEAGUE))
        self.matchups = MATCHUPS
        self.errors = []

    def open(self, request, timeout):
        self.requests.append(request)
        if self.errors:
            raise self.errors.pop(0)
        views = parse_qs(urlsplit(request.full_url).query)["view"]
        if "mSettings" in views:
            answer = self.league
        elif "mTransactions2" in views:
            answer = {"seasonId": 2026}
        else:
            answer = self.matchups
        return io.BytesIO(json.dumps(answer).encode())


@pytest.fixture
def fake_espn(monkeypatch, tmp_path):
    fake = FakeEspn()
    monkeypatch.setattr(espn, "opener", fake)
    monkeypatch.setattr(espn.time, "sleep", lambda seconds: None)
    write_settings(tmp_path)
    return fake


def write_settings(folder, **changes):
    values = {
        "ESPN_LEAGUE_ID": "123",
        "ESPN_SEASON": "2026",
        "ESPN_S2": S2,
        "ESPN_SWID": SWID,
    } | changes
    text = "".join(f"{name}={value}\n" for name, value in values.items())
    # Windows editors can add an invisible mark at the start of a file.
    (folder / ".env.espn").write_text(text, encoding="utf-8-sig")


def run(folder):
    output = io.StringIO()
    call_command(
        "download_season",
        settings_file=folder / ".env.espn",
        output_folder=folder / "data",
        stdout=output,
    )
    return output.getvalue()


def test_saves_every_week_and_prints_records(fake_espn, tmp_path):
    output = run(tmp_path)

    saved = json.loads(
        (tmp_path / "data" / "espn-2026.json").read_text(encoding="utf-8")
    )
    assert [week["week"] for week in saved["weeks"]] == [1, 2, 3]
    assert saved["my_team_id"] == 1
    assert saved["league"]["schedule"] == LEAGUE["schedule"]
    assert "Team A: 2-0-0, 201.50 points" in output
    assert "no winner yet" not in output


def test_asks_for_the_matchup_that_each_week_belongs_to(fake_espn, tmp_path):
    run(tmp_path)

    filters = [
        json.loads(request.get_header("X-fantasy-filter"))
        for request in fake_espn.requests
        if request.has_header("X-fantasy-filter")
    ]
    periods = [f["schedule"]["filterMatchupPeriodIds"]["value"] for f in filters]
    assert periods == [[1], [2], [2]]


def test_sends_the_cookies_but_never_prints_or_saves_them(fake_espn, tmp_path):
    output = run(tmp_path)

    cookies = fake_espn.requests[0].get_header("Cookie")
    assert cookies == f"espn_s2={S2}; SWID={SWID}"
    saved = (tmp_path / "data" / "espn-2026.json").read_text(encoding="utf-8")
    assert "secret" not in output + saved
    assert "ABCDEF12" not in (output + saved).upper()


def test_gives_each_member_the_same_neutral_id_everywhere(fake_espn, tmp_path):
    run(tmp_path)

    path = tmp_path / "data" / "espn-2026.json"
    league = json.loads(path.read_text(encoding="utf-8"))["league"]
    assert [member["id"] for member in league["members"]] == ["member-1", "member-2"]
    assert league["teams"][0]["owners"] == ["member-1"]


def test_says_when_matchups_are_unfinished(fake_espn, tmp_path):
    fake_espn.league["schedule"][1]["winner"] = "UNDECIDED"

    assert "no winner yet: 1." in run(tmp_path)


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (HTTPError("", 401, "", Message(), None), "refused the login"),
        (HTTPError("", 404, "", Message(), None), "no such league"),
        (HTTPError("", 302, "", Message(), None), "HTTP 302"),
        (SSLError("cut off"), "Couldn't reach ESPN"),
        (URLError("offline"), "Couldn't reach ESPN"),
    ],
)
def test_failure_keeps_the_earlier_download(fake_espn, tmp_path, error, message):
    earlier = save_earlier_download(tmp_path)
    fake_espn.errors = [error] * espn.ATTEMPTS

    with pytest.raises(CommandError, match=message):
        run(tmp_path)
    assert earlier.read_text() == "earlier download"


def save_earlier_download(folder):
    path = folder / "data" / "espn-2026.json"
    path.parent.mkdir()
    path.write_text("earlier download")
    return path


def test_tries_again_after_a_dropped_connection(fake_espn, tmp_path):
    fake_espn.errors = [IncompleteRead(b"")]

    assert "Saved to" in run(tmp_path)


def test_stops_when_any_lineup_is_missing(fake_espn, tmp_path):
    empty = {"home": {"rosterForCurrentScoringPeriod": {"entries": []}}}
    fake_espn.matchups = {
        "seasonId": 2026,
        "schedule": [*MATCHUPS["schedule"], empty],
    }

    with pytest.raises(CommandError, match="some lineups for week 1"):
        run(tmp_path)


@pytest.mark.parametrize(
    "change",
    [
        {"status": None},
        {"teams": [{"id": 1, "name": "Team A", "owners": [SWID], "record": None}]},
        {"schedule": [None]},
    ],
)
def test_changed_answer_keeps_the_earlier_download(fake_espn, tmp_path, change):
    earlier = save_earlier_download(tmp_path)
    fake_espn.league.update(change)

    with pytest.raises(CommandError, match="changed shape"):
        run(tmp_path)
    assert earlier.read_text() == "earlier download"


@pytest.mark.parametrize(
    ("name", "value", "message"),
    [
        ("ESPN_S2", "", "ESPN_S2 is missing"),
        ("ESPN_S2", "secret value", "ESPN_S2 in .* doesn't look right"),
        ("ESPN_S2", f"espn_s2={S2}", "ESPN_S2 in .* doesn't look right"),
        ("ESPN_SWID", f"SWID={SWID}", "ESPN_SWID in .* doesn't look right"),
        ("ESPN_LEAGUE_ID", "my league", "ESPN_LEAGUE_ID in .* doesn't look right"),
    ],
)
def test_bad_setting_is_named_but_not_repeated(
    fake_espn, tmp_path, name, value, message
):
    write_settings(tmp_path, **{name: value})

    with pytest.raises(CommandError, match=message) as error:
        run(tmp_path)
    assert "secret" not in str(error.value)
    assert fake_espn.requests == []


def test_stops_when_the_account_owns_no_team(fake_espn, tmp_path):
    fake_espn.league["teams"][0]["owners"] = None

    with pytest.raises(CommandError, match="doesn't own a team"):
        run(tmp_path)


def test_accepts_quotes_around_a_cookie(fake_espn, tmp_path):
    write_settings(tmp_path, ESPN_S2=f"'{S2}'")

    assert "Saved to" in run(tmp_path)


def test_explains_a_missing_settings_file(tmp_path):
    with pytest.raises(CommandError, match="Copy .env.espn.example"):
        run(tmp_path)


def test_explains_a_file_that_cannot_be_saved(fake_espn, tmp_path):
    (tmp_path / "data").write_text("not a folder")

    with pytest.raises(CommandError, match="Couldn't save"):
        run(tmp_path)


def test_does_not_follow_redirects():
    assert espn.NoRedirects().redirect_request(None, None, 302, "", {}, "") is None
