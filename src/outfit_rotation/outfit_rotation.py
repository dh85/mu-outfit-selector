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
from pathlib import Path

from outfit_rotation.history import CannotReadError, CannotSaveError, NewerVersionError, WornHistory, default_state_path
from outfit_rotation.menu import Item, Menu, confirm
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
                rotation = draw.wear(outfit, latest=history.progress(venue.name))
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


def open_menu(history: WornHistory) -> None:
    """Let the user choose what to do. To add a menu item, add it to the list here."""

    def choose_reset() -> None:
        Menu("Reset a location", prompt="Location to reset", venues=VENUES, on_venue=offer_reset, leave="b. Back").run()

    def offer_reset(venue: Venue) -> bool:
        if confirm(f"Clear worn history for {venue.name}?"):
            reset_venue(history, venue)
        return True  # Go back to the main menu either way.

    def offer_reset_all() -> None:
        if confirm("Clear worn history for every location?"):
            reset_all_locations(history)

    Menu(
        "Outfit Rotation",
        prompt="Select a venue",
        venues=VENUES,
        on_venue=lambda venue: suggest_outfit(history, venue),
        items=[
            Item("s", "Show status", lambda: show_status(history), word="status"),
            Item("r", "Reset one location", choose_reset),
            Item("a", "Reset all locations", offer_reset_all),
        ],
        leave="q. Quit",
    ).run()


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
    open_menu(history)
    return 0
