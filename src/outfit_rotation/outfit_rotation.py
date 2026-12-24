"""Choose a random outfit from each venue's independent no-repeat cycle.
Every venue, including All, picks randomly from its remaining outfits.
Skip to draw another unworn outfit from the same venue. Only confirmed outfits
are marked worn. A venue starts a fresh cycle once its outfits have been worn.
Use the menu to reset one venue or the entire rotation.
Explicitly Christmas-themed outfits are excluded from All outside December,
but remain available through Christmas Party.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from enum import Enum, auto
from pathlib import Path

from outfit_rotation.history import CannotReadError, CannotSaveError, NewerVersionError, WornHistory, default_state_path
from outfit_rotation.rotation import Rotation
from outfit_rotation.venues import VENUES, Venue


class CliArgs(argparse.Namespace):
    """Typed argparse namespace for strict type checking."""

    venue: str | None
    status: bool
    reset: str | None
    reset_all: bool
    state_file: Path

    def __init__(self) -> None:
        super().__init__()
        self.venue = None
        self.status = False
        self.reset = None
        self.reset_all = False
        self.state_file = default_state_path()


def open_history(path: Path) -> WornHistory:
    """Read the state file, telling the user if it had to be replaced."""
    history = WornHistory(path)
    if problem := history.unreadable:
        print(f"Warning: unreadable state was backed up to {problem.backup}", file=sys.stderr)
        print(f"Starting with fresh state: {problem.reason}", file=sys.stderr)
    return history


def rotation_for(history: WornHistory, venue: Venue) -> Rotation:
    return venue.rotation(history.progress(venue.name), on=date.today())


class MenuAction(Enum):
    """Something the menu offers besides choosing a venue."""

    STATUS = auto()
    RESET_ONE = auto()
    RESET_ALL = auto()


def choose_venue(*, for_reset: bool = False) -> Venue | MenuAction | None:
    venues = list(VENUES)
    title = "Reset a location" if for_reset else "Outfit Rotation"
    print(f"\n{title}")
    print("=" * len(title))
    for number, venue in enumerate(venues, start=1):
        print(f"{number:>2}. {venue.name}")
    if for_reset:
        print(" b. Back")
    else:
        print(" s. Show status")
        print(" r. Reset one location")
        print(" a. Reset all locations")
        print(" q. Quit")

    prompt = "Location to reset: " if for_reset else "Select a venue: "
    while True:
        answer = input(f"\n{prompt}").strip().lower()
        if answer in {"q", "quit", "exit", "b", "back"}:
            return None
        if not for_reset:
            if answer in {"s", "status"}:
                return MenuAction.STATUS
            if answer == "r":
                return MenuAction.RESET_ONE
            if answer == "a":
                return MenuAction.RESET_ALL
        if answer.isascii() and answer.isdigit() and 1 <= int(answer) <= len(venues):
            return venues[int(answer) - 1]
        if named := VENUES.find(answer):
            return named
        print("Enter a listed number, venue name or menu letter.")


def resolve_venue(value: str) -> Venue:
    if venue := VENUES.find(value):
        return venue
    valid = ", ".join(venue.name for venue in VENUES)
    raise SystemExit(f"Unknown venue: {value!r}\nValid venues: {valid}")


def show_status(history: WornHistory) -> None:
    print("\nRotation status")
    print("=" * 15)
    for venue in VENUES:
        status = rotation_for(history, venue).status
        print(
            f"{venue.name:<18} cycle {status.cycle:<3} "
            + f"worn {status.worn:>2}/{status.total:<2}  "
            + f"remaining {status.remaining:>2}"
        )


def suggest_outfit(history: WornHistory, venue: Venue) -> bool:
    """Suggest outfits until one is worn. Return whether one was."""
    draw = rotation_for(history, venue).draw()
    print(f"\n{venue.name}")
    print("-" * len(venue.name))
    if draw.starts_new_cycle:
        print(f"Previous cycle complete. Drawing from cycle {draw.status.cycle}.")
    print(f"Cycle {draw.status.cycle}: {draw.status.worn}/{draw.status.total} worn, {draw.status.remaining} available.")

    for outfit in draw.outfits:
        print(f"\nWear: {outfit}")
        while True:
            answer = input("[Y] Mark worn / [S] Skip / [B] Back: ").strip().lower()
            if answer in {"", "y", "yes"}:
                rotation = draw.wear(outfit, latest=rotation_for(history, venue))
                history.record(venue.name, rotation.saved)
                print(f"Marked {outfit} as worn.")
                if rotation.status.remaining:
                    print(f"{rotation.status.remaining} outfits remain in this cycle.")
                else:
                    print("Cycle complete. The next selection starts a fresh cycle.")
                return True
            if answer in {"s", "skip"}:
                break
            if answer in {"b", "back", "n", "no"}:
                return False
            print("Enter y, s or b.")

    print("You've seen every unworn outfit for this draw. Select this location again to include skipped outfits.")
    return False


def reset_venue(history: WornHistory, venue: Venue) -> None:
    history.record(venue.name, rotation_for(history, venue).reset().saved)
    print(f"Reset {venue.name}. All outfits for this location are available.")


def reset_all_locations(history: WornHistory) -> None:
    history.clear()
    print("Reset every location, including the All pool. All cycles start at 1.")


def parse_args() -> CliArgs:
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group()
    _ = actions.add_argument("--venue", help="Select a venue without showing the menu")
    _ = actions.add_argument("--status", action="store_true", help="Show all cycle progress")
    _ = actions.add_argument("--reset", metavar="VENUE", help="Clear worn history for one venue")
    _ = actions.add_argument("--reset-all", action="store_true", help="Start all locations fresh")
    _ = parser.add_argument(
        "--state-file",
        type=Path,
        default=default_state_path(),
        help="Override the state JSON location",
    )
    args = CliArgs()
    _ = parser.parse_args(namespace=args)
    return args


def main() -> int:
    """Run the app and return its exit status."""
    try:
        return run()
    except EOFError:  # Ctrl-D, the same as quitting
        print()
        return 0
    except KeyboardInterrupt:  # Ctrl-C
        print()
        return 130
    except NewerVersionError as error:
        raise SystemExit(
            f"This history file was saved by a newer version of the app: {error.path}\n"
            + "It hasn't been changed. Update the app to use it."
        ) from None
    except CannotReadError as error:
        raise SystemExit(
            f"This history file can't be read: {error.path}\n{error.reason}\nIt hasn't been changed."
        ) from None
    except CannotSaveError as error:
        raise SystemExit(
            f"Couldn't save to this history file: {error.path}\n{error.reason}\nNothing was changed."
        ) from None


def run() -> int:
    args = parse_args()
    history = open_history(args.state_file.expanduser().resolve())
    if args.status:
        show_status(history)
        return 0
    if args.reset_all:
        reset_all_locations(history)
        return 0
    if args.reset:
        reset_venue(history, resolve_venue(args.reset))
        return 0
    if args.venue:
        venue = resolve_venue(args.venue)
        _ = suggest_outfit(history, venue)
        return 0
    while True:
        venue = choose_venue()
        if venue is None:
            return 0
        if venue is MenuAction.STATUS:
            show_status(history)
            continue
        if venue is MenuAction.RESET_ONE:
            target = choose_venue(for_reset=True)
            if isinstance(target, Venue):
                answer = input(f"Clear worn history for {target.name}? [y/N]: ")
                if answer.strip().lower() in {"y", "yes"}:
                    reset_venue(history, target)
            continue
        if venue is MenuAction.RESET_ALL:
            if input("Clear worn history for every location? [y/N]: ").strip().lower() in {"y", "yes"}:
                reset_all_locations(history)
            continue
        if suggest_outfit(history, venue):
            return 0
