"""Drive the app the way a user does: options and typed answers in, screens and state file out."""

import contextlib
import io
import json
import re
import sys
import tempfile
from collections.abc import Callable, Generator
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


class TypedAnswers(io.StringIO):
    """A keyboard that fails the test if the app asks for more answers than were typed."""

    before_answering: Callable[[], None] | None = None

    def readline(self, size: int = -1, /) -> str:
        if self.before_answering:
            self.before_answering()
        line = super().readline(size)
        assert line, "the app asked for another answer"
        return line


@contextlib.contextmanager
def permissions(path: Path, mode: int) -> Generator[None]:
    """Change a file or folder's permissions, then put them back so it can be checked and deleted."""
    before = path.stat().st_mode
    path.chmod(mode)
    try:
        yield
    finally:
        path.chmod(before)


def outfits_for(venue: str) -> list[str]:
    """Every outfit for a venue, in or out of season, as the app lists them in a new state file."""
    with tempfile.TemporaryDirectory() as folder:
        app = App(Path(folder) / "state.json")
        app.run("--reset", venue)
        return app.venues[venue]["remaining"]


class App:
    """The app and its state file."""

    def __init__(self, state_file: Path | None = None) -> None:
        """Without a state file, the app chooses where to keep it."""
        self._state_file = state_file

    @property
    def state_file(self) -> Path:
        assert self._state_file, "the app chose its own state file"
        return self._state_file

    @property
    def backup(self) -> Path:
        """Where the app copies an unreadable file in December: beside it, named with the time in UTC."""
        return self.state_file.with_name(f"state.corrupt-{DECEMBER:%Y%m%d-%H%M%S}.json")

    def run(
        self,
        *options: str,
        typed: list[str] | None = None,
        on: datetime = DECEMBER,
        answered_on: datetime | None = None,
        keyboard: io.StringIO | None = None,
    ) -> Result:
        """Run once. Fails if the app asks for more answers than were typed, or leaves some unread.

        The default date is in December, when every outfit is in season.
        Pass answered_on if time passes before the user types an answer.
        Pass a keyboard in place of typed answers to control how input behaves.
        """
        assert not (keyboard and (typed or answered_on)), "a keyboard replaces typed and answered_on"
        state_file = ["--state-file", str(self._state_file)] if self._state_file else []
        typed_answers = TypedAnswers("".join(f"{answer}\n" for answer in typed or []))
        answers = keyboard or typed_answers
        output, errors = io.StringIO(), io.StringIO()
        with (
            # A timestamp, because a date with a time zone would also change the user's time zone.
            time_machine.travel(on.timestamp(), tick=False) as clock,
            patch.object(sys, "argv", ["outfit-rotation", *state_file, *options]),
            patch.object(sys, "stdin", answers),
            contextlib.redirect_stdout(output),
            contextlib.redirect_stderr(errors),
        ):
            if answered_on:
                typed_answers.before_answering = lambda: clock.move_to(answered_on.timestamp())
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
        return json.loads(self.state_file.read_text(encoding="utf-8"))

    @property
    def venues(self) -> dict[str, Any]:
        return self.saved["venues"]

    def save(self, **venues: object) -> None:
        """Write a state file, using underscores for spaces in venue names."""
        named = {venue.replace("_", " "): progress for venue, progress in venues.items()}
        self.write(json.dumps({"schema_version": 1, "venues": named}))

    def write(self, text: str) -> None:
        """Replace the state file with any text, valid or not."""
        self.state_file.write_text(text, encoding="utf-8")


def progress(
    *, worn: list[str], remaining: list[str], cycle: int = 1, last_worn: str | None = None
) -> dict[str, object]:
    """One venue's entry in the state file."""
    return {"cycle": cycle, "remaining": remaining, "worn": worn, "last_worn": last_worn}


def progress_through(
    outfits: list[str], *, worn: list[str], cycle: int = 1, last_worn: str | None = None
) -> dict[str, object]:
    """A venue's entry when these outfits are worn and the rest are not."""
    unworn = [outfit for outfit in outfits if outfit not in worn]
    return progress(worn=worn, remaining=unworn, cycle=cycle, last_worn=last_worn)
