import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from recap.espn import EspnError, EspnLeague, download_season

# What each setting should look like. This catches a bad paste before ESPN sees it.
SETTINGS = {
    "ESPN_LEAGUE_ID": r"[0-9]+",
    "ESPN_SEASON": r"20[0-9]{2}",
    "ESPN_S2": r"(?!espn_s2)[A-Za-z0-9%+/=_.-]{40,}",
    "ESPN_SWID": r"\{?[0-9A-Fa-f]{8}(-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}\}?",
}


class Command(BaseCommand):
    help = "Download your ESPN season into the data folder, which Git ignores."

    def add_arguments(self, parser):
        parser.add_argument(
            "--settings-file",
            type=Path,
            default=settings.BASE_DIR / ".env.espn",
            help="The file with your league ID and cookies.",
        )
        parser.add_argument(
            "--output-folder",
            type=Path,
            default=settings.BASE_DIR.parent / "data",
            help="Where to save the season. Git ignores the default folder.",
        )

    def handle(self, *args, settings_file, output_folder, **options):
        # Windows can't always print emoji, and team names are full of them.
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(errors="replace")

        values = read_settings(settings_file)
        season = values["ESPN_SEASON"]
        swid = "{" + values["ESPN_SWID"].strip("{}") + "}"
        espn = EspnLeague(values["ESPN_LEAGUE_ID"], season, values["ESPN_S2"], swid)
        path = output_folder / f"espn-{season}.json"

        try:
            output_folder.mkdir(parents=True, exist_ok=True)
            answers = download_season(
                espn, lambda week: self.stdout.write(f"Downloading week {week}...")
            )
            summary = summarize(answers["league"])
            save(path, {"downloaded_at": datetime.now(UTC).isoformat(), **answers})
        except EspnError as error:
            raise CommandError(f"{error} Nothing was saved.") from error
        except OSError as error:
            raise CommandError(f"Couldn't save to {path}: {error.strerror}") from error

        self.stdout.write(summary)
        self.stdout.write(self.style.SUCCESS(f"Saved to {path}"))


def summarize(league):
    """List enough to compare with the ESPN app."""
    try:
        lines = ["", str(league["settings"]["name"])]
        for team in league["teams"]:
            record = team["record"]["overall"]
            result = f"{record['wins']}-{record['losses']}-{record['ties']}"
            lines.append(
                f"  {team['name']}: {result}, {record['pointsFor']:.2f} points"
            )
        unfinished = sum(
            matchup["winner"] == "UNDECIDED"
            for matchup in league["schedule"]
            if "home" in matchup and "away" in matchup
        )
    except (KeyError, TypeError, ValueError) as error:
        raise EspnError(f"ESPN's answer has changed shape: {error!r}.") from error

    if unfinished:
        lines.append(
            f"Matchups with no winner yet: {unfinished}. "
            "Run this again when the season is over."
        )
    return "\n".join(lines)


def read_settings(path):
    """Read the file here, because other tools print a line they can't understand.

    Error messages name the setting but never repeat its value.
    """
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except FileNotFoundError:
        raise CommandError(
            f"{path} doesn't exist. Copy .env.espn.example to .env.espn and fill it in."
        ) from None
    except (OSError, UnicodeDecodeError):
        raise CommandError(f"Couldn't read {path}. Save it as UTF-8 text.") from None

    found = {}
    for line in lines:
        name, _, value = line.partition("=")
        found[name.strip()] = value.strip().strip("'\"")

    for name, pattern in SETTINGS.items():
        if not found.get(name):
            raise CommandError(f"{name} is missing from {path}.")
        if not re.fullmatch(pattern, found[name]):
            raise CommandError(
                f"{name} in {path} doesn't look right. Copy only the value."
            )
    return found


def save(path, content):
    """Write to a temporary file first, so a failure can't ruin an earlier download."""
    temporary = path.with_suffix(".tmp")
    try:
        temporary.write_text(json.dumps(content), encoding="utf-8")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
