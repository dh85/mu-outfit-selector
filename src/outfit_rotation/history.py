"""Worn history, and the state file that keeps it between uses."""

import json
import os
import shutil
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from outfit_rotation.rotation import VenueProgress

SCHEMA_VERSION = 1
# ValueError covers text that isn't valid UTF-8, isn't JSON, or holds a number too long to read.
DECODING_ERRORS = (ValueError, TypeError)


def default_state_path() -> Path:
    """Return an OS-appropriate persistent state path."""
    override = os.environ.get("OUTFIT_STATE_FILE")
    if override:
        return Path(override).expanduser()
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local"))
    else:
        base = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state"))
    return base / "outfit-rotation" / "state.json"


class HistoryError(Exception):
    """The app can't go on using this state file. It is left as it was."""

    def __init__(self, path: Path, reason: str) -> None:
        self.path = path
        self.reason = reason


class CannotReadError(HistoryError):
    """The state file can't be opened, or it is unreadable and couldn't be backed up."""


class CannotSaveError(HistoryError):
    """The change couldn't be saved."""


class NewerVersionError(HistoryError):
    """The state file was saved by a newer version of the app."""


@dataclass(frozen=True)
class Unreadable:
    """Why the state file couldn't be read, and where it was copied before starting afresh."""

    reason: str
    backup: Path


class WornHistory:
    """Every venue's saved progress. Each change is saved to the state file straight away.

    The file is read each time, because the app may be open in another window.
    Any use can raise a HistoryError, which leaves the file as it was.
    """

    def __init__(self, path: Path) -> None:
        self._path = path
        self.unreadable: Unreadable | None = None
        try:
            _ = _read(path)
        except DECODING_ERRORS as error:
            self.unreadable = Unreadable(str(error), _back_up(path, error))

    def progress(self, venue: str) -> VenueProgress:
        return self._venues().get(venue, VenueProgress())

    def record(self, venue: str, progress: VenueProgress) -> None:
        self._save({**self._venues(), venue: progress})

    def clear(self) -> None:
        """Forget every venue's progress."""
        # Read first, so that a file this version can't use is never replaced.
        _ = self._venues()
        self._save({})

    def _venues(self) -> dict[str, VenueProgress]:
        try:
            venues = _read(self._path)
        except DECODING_ERRORS as error:
            # Already backed up, so it counts as empty until this window or another replaces it.
            if self.unreadable:
                return {}
            raise CannotReadError(self._path, str(error)) from error
        self.unreadable = None
        return venues

    def _save(self, venues: dict[str, VenueProgress]) -> None:
        try:
            _write(self._path, venues)
        except OSError as error:
            raise CannotSaveError(self._path, f"{error.strerror}") from error
        self.unreadable = None


def _read(path: Path) -> dict[str, VenueProgress]:
    try:
        content = path.read_bytes()
    except FileNotFoundError, NotADirectoryError:
        return {}
    except OSError as error:
        raise CannotReadError(path, f"{error.strerror}") from error
    parsed = cast(object, json.loads(content.decode()))
    data = _object_dict(parsed, "state")
    # Checked first, because a newer format may not decode and would be mistaken for a corrupt file.
    if (version := _decode_schema_version(data)) > SCHEMA_VERSION:
        raise NewerVersionError(path, f"schema_version is {version}")
    venues = _object_dict(data.get("venues", {}), "venues")
    decoded = {venue: _decode_progress(progress, venue) for venue, progress in venues.items()}
    # Carry the old Christmas rotation into the renamed venue.
    legacy_christmas = decoded.pop("Christmas", None)
    if legacy_christmas is not None:
        _ = decoded.setdefault("Christmas Party", legacy_christmas)
    return decoded


def _back_up(path: Path, problem: Exception) -> Path:
    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    backup = path.with_name(f"{path.stem}.corrupt-{timestamp}{path.suffix}")
    try:
        _ = shutil.copy2(path, backup)
    except OSError as error:
        raise CannotReadError(path, f"{problem}, and a backup couldn't be saved: {error.strerror}") from error
    return backup


def _write(path: Path, venues: dict[str, VenueProgress]) -> None:
    saved: dict[str, object] = {}
    for venue, progress in venues.items():
        saved[venue] = {
            "cycle": progress.cycle,
            "remaining": progress.remaining,
            "worn": progress.worn,
            "last_worn": progress.last_worn,
        }
    payload: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "venues": saved,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    _ = temporary.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    _ = temporary.replace(path)


def _decode_schema_version(data: dict[str, object]) -> int:
    version = data.get("schema_version", SCHEMA_VERSION)
    if isinstance(version, bool) or not isinstance(version, int):
        raise TypeError("schema_version must be an integer")
    return version


def _decode_progress(value: object, venue: str) -> VenueProgress:
    data = _object_dict(value, f"state for {venue}")
    cycle_value = data.get("cycle", 1)
    if isinstance(cycle_value, bool) or not isinstance(cycle_value, int):
        raise TypeError(f"cycle for {venue} must be an integer")
    last_worn_value = data.get("last_worn")
    if last_worn_value is not None and not isinstance(last_worn_value, str):
        raise TypeError(f"last_worn for {venue} must be a string or null")
    return VenueProgress(
        cycle=max(1, cycle_value),
        remaining=_strings(data.get("remaining", []), f"remaining for {venue}"),
        worn=_strings(data.get("worn", []), f"worn for {venue}"),
        last_worn=last_worn_value,
    )


def _object_dict(value: object, label: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise TypeError(f"{label} must be an object")
    # JSON object keys are always strings.
    return cast(dict[str, object], value)


def _strings(value: object, label: str) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise TypeError(f"{label} must be a list")
    values = cast(list[object], value)
    if not all(isinstance(item, str) for item in values):
        raise TypeError(f"{label} must contain only strings")
    return tuple(cast(list[str], values))
