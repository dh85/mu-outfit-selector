"""Drive the app the way a user does: options and typed answers in, screens and state file out."""

import contextlib
import io
import json
import re
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from unittest.mock import patch

import time_machine

from outfit_rotation import main

NOVEMBER = datetime(2026, 11, 5, 12, 30, 15, tzinfo=UTC)
DECEMBER = datetime(2026, 12, 5, 12, 30, 15, tzinfo=UTC)

STATUS_LINE = re.compile(r"^(.+?) +cycle (\d+) +worn +(\d+)/(\d+) +remaining +(\d+)$", re.MULTILINE)


@dataclass(frozen=True)
class Progress:
    cycle: int
    worn: int
    total: int
    remaining: int


@dataclass(frozen=True)
class Result:
    exit_status: int
    output: str
    errors: str

    @property
    def suggestions(self) -> list[str]:
        return re.findall(r"^Wear: (.+)$", self.output, re.MULTILINE)

    @property
    def progress(self) -> dict[str, Progress]:
        """The status screen, by venue."""
        return {
            venue: Progress(int(cycle), int(worn), int(total), int(remaining))
            for venue, cycle, worn, total, remaining in STATUS_LINE.findall(self.output)
        }


class App:
    """The app with its own state file, or with the default one if none is given."""

    def __init__(self, state_file: Path | None = None) -> None:
        self.state_file = state_file

    def run(
        self,
        *options: str,
        typed: list[str] | None = None,
        on: datetime = NOVEMBER,
        keyboard: io.StringIO | None = None,
    ) -> Result:
        """Run once. Fails if the app asks for more answers than were typed, or leaves some unread.

        Pass a keyboard in place of typed answers to control how input behaves.
        """
        location = [] if self.state_file is None else ["--state-file", str(self.state_file)]
        answers = keyboard or io.StringIO("".join(f"{answer}\n" for answer in typed or []))
        output, errors = io.StringIO(), io.StringIO()
        with (
            # A timestamp, because a date with a time zone would also change the user's time zone.
            time_machine.travel(on.timestamp(), tick=False),
            patch.object(sys, "argv", ["outfit-rotation", *location, *options]),
            patch.object(sys, "stdin", answers),
            contextlib.redirect_stdout(output),
            contextlib.redirect_stderr(errors),
        ):
            try:
                # As when installed: no status means success.
                exit_status = main() or 0
            except SystemExit as stop:
                # Python prints a text status to stderr and exits with 1.
                if isinstance(stop.code, str):
                    print(stop.code, file=sys.stderr)
                    exit_status = 1
                else:
                    exit_status = stop.code or 0
        if exit_status == 0:
            assert answers.read() == "", "the app finished without reading every answer"
        return Result(exit_status, output.getvalue(), errors.getvalue())

    @property
    def saved(self) -> Any:
        assert self.state_file is not None
        return json.loads(self.state_file.read_text(encoding="utf-8"))

    @property
    def venues(self) -> dict[str, Any]:
        return self.saved["venues"]

    def save(self, **venues: object) -> None:
        """Write a state file, using underscores for spaces in venue names."""
        assert self.state_file is not None
        named = {venue.replace("_", " "): progress for venue, progress in venues.items()}
        self.state_file.write_text(json.dumps({"schema_version": 1, "venues": named}), encoding="utf-8")

    def outfits(self, venue: str) -> list[str]:
        """Every outfit for a venue, in or out of season. Resets that venue."""
        self.run("--reset", venue)
        return self.venues[venue]["remaining"]


def progress(
    *, worn: list[str], remaining: list[str], cycle: int = 1, last_worn: str | None = None
) -> dict[str, object]:
    """One venue's entry in the state file."""
    return {"cycle": cycle, "remaining": remaining, "worn": worn, "last_worn": last_worn}
