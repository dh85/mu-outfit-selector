#!/usr/bin/env python3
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
import json
import os
import random
import shutil
import sys
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime
from pathlib import Path
from typing import cast

VENUE_POOLS: dict[str, set[str]] = {
    "Sin Club": {
        "Acid Backbeat",
        "Aftershow Wine",
        "Alley Cat Riot",
        "Aubergine Hour",
        "Backstage Bordeaux",
        "Backstage Denim",
        "Black Widow",
        "Blackout Cut",
        "Blackthorn Serenade",
        "Blue Note",
        "Blush & Vinyl",
        "Bookshop Noir",
        "Bordeaux Interlude",
        "Brass Knuckle Swing",
        "Bronze Bullet Vixen",
        "Burgundy Rebellion",
        "Campus Authority",
        "Cathedral Noir",
        "Cherry Pit Stop",
        "Cinnamon Sunday",
        "Citrus Cabaret",
        "Cobalt Headliner",
        "Cocoa Skyline",
        "Copper After Dark",
        "Cranberry Kiss",
        "Crimson Cabaret",
        "Crimson Corset Riot",
        "Cyan Aftershock",
        "Cyber Lagoon",
        "Cyber Rave",
        "Cyber Siren",
        "Dark Amethyst",
        "Diamond Temptation",
        "Disco Inferno",
        "Dust Bourbon",
        "Electric Boardroom",
        "Emerald Voltage",
        "Espresso & Oat",
        "Feedback Flannel",
        "Garage Darling",
        "Gilded Noir",
        "Gingham Tide",
        "Grungy Pop",
        "Harbour Pinstripe",
        "Heartbreak Hoodie",
        "Hostile Takeover",
        "Hotwire Pink",
        "Houndstooth Poise",
        "Ink Apricot",
        "Ivory Avenue",
        "Ivory Nocturne",
        "Ivory Riot",
        "Leopard After Midnight",
        "Marigold Garage",
        "Merlot Boardroom",
        "Midnight Bloom",
        "Midnight Check",
        "Midnight Gold Riot",
        "Midnight Mischief",
        "Midnight Pepper",
        "Midnight Pinstripe",
        "Monochrome Heartbreaker",
        "Monochrome Martini",
        "Moonflower",
        "Moss Melody",
        "Mulled Wine Vinyl",
        "Nashville After Midnight",
        "Neon Static",
        "Onyx Eclipse",
        "Oxblood Hex",
        "Oxford After Hours",
        "Petrol Motion",
        "Petrol Noir",
        "Pink Noise",
        "Pistachio Rebellion",
        "Redline Enforcer",
        "Rosewood Lounge",
        "Royal Elegance",
        "Sapphire After Dark",
        "Scarlet Authority",
        "Sundown Stereo",
        "Velvet Vendetta",
        "Velvet Verdict",
        "Violet Riot",
    },
    "Rock": {
        "Acid Backbeat",
        "Aftershow Wine",
        "Alley Cat Riot",
        "Backstage Bordeaux",
        "Backstage Denim",
        "Black Widow",
        "Blackout Cut",
        "Blackthorn Serenade",
        "Blush & Vinyl",
        "Bookshop Noir",
        "Bordeaux Interlude",
        "Brass Knuckle Swing",
        "Bronze Bullet Vixen",
        "Burgundy Rebellion",
        "Campus Authority",
        "Cathedral Noir",
        "Cherry Pit Stop",
        "Citrus Cabaret",
        "Cobalt Headliner",
        "Copper After Dark",
        "Cranberry Kiss",
        "Crimson Cabaret",
        "Crimson Corset Riot",
        "Cyan Aftershock",
        "Dark Amethyst",
        "Dust Bourbon",
        "Emerald Voltage",
        "Espresso & Oat",
        "Feedback Flannel",
        "Garage Darling",
        "Gilded Noir",
        "Grungy Pop",
        "Heartbreak Hoodie",
        "Hostile Takeover",
        "Hotwire Pink",
        "Houndstooth Poise",
        "Ivory Avenue",
        "Ivory Nocturne",
        "Ivory Riot",
        "Leopard After Midnight",
        "Marigold Garage",
        "Merlot Boardroom",
        "Midnight Bloom",
        "Midnight Check",
        "Midnight Gold Riot",
        "Midnight Mischief",
        "Midnight Pepper",
        "Midnight Pinstripe",
        "Monochrome Heartbreaker",
        "Monochrome Martini",
        "Moonflower",
        "Moss Melody",
        "Nashville After Midnight",
        "Neon Static",
        "Onyx Eclipse",
        "Oxblood Hex",
        "Oxford After Hours",
        "Petrol Motion",
        "Petrol Noir",
        "Pink Noise",
        "Pistachio Rebellion",
        "Redline Enforcer",
        "Riviera Ink",
        "Rosewood Lounge",
        "Sapphire After Dark",
        "Scarlet Authority",
        "Sundown Stereo",
        "Velvet Vendetta",
        "Velvet Verdict",
        "Violet Riot",
    },
    "Blues": {
        "Aftershow Wine",
        "Aubergine Hour",
        "Backstage Bordeaux",
        "Backstage Denim",
        "Blackthorn Serenade",
        "Blue Note",
        "Blush & Vinyl",
        "Bookshop Noir",
        "Bordeaux Interlude",
        "Brass Knuckle Swing",
        "Campus Authority",
        "Cinnamon Sunday",
        "Citrus Cabaret",
        "Cocoa Skyline",
        "Copper After Dark",
        "Cranberry Kiss",
        "Crimson Corset Riot",
        "Crimson Weekend",
        "Dark Amethyst",
        "Diamond Temptation",
        "Disco Inferno",
        "Dust Bourbon",
        "Electric Boardroom",
        "Emerald Voltage",
        "Espresso & Oat",
        "Feedback Flannel",
        "Gilded Noir",
        "Heartbreak Hoodie",
        "Hostile Takeover",
        "Hotwire Pink",
        "Houndstooth Poise",
        "Ink Apricot",
        "Ivory Avenue",
        "Ivory Nocturne",
        "Ivory Riot",
        "Leopard After Midnight",
        "Merlot Boardroom",
        "Midnight Bloom",
        "Midnight Gold Riot",
        "Midnight Pepper",
        "Midnight Pinstripe",
        "Monochrome Heartbreaker",
        "Monochrome Martini",
        "Moonflower",
        "Moss Melody",
        "Mulled Wine Vinyl",
        "Nashville After Midnight",
        "Onyx Eclipse",
        "Oxblood Hex",
        "Oxford After Hours",
        "Petrol Motion",
        "Petrol Noir",
        "Pistachio Rebellion",
        "Riviera Ink",
        "Rosewood Lounge",
        "Royal Elegance",
        "Scarlet Authority",
        "Sunday Vinyl",
        "Sundown Stereo",
        "Velvet Verdict",
    },
    "Peaches & Cream": {
        "Acid Backbeat",
        "Aftershow Wine",
        "Alley Cat Riot",
        "Aubergine Hour",
        "Azure Aperitivo",
        "Backstage Bordeaux",
        "Backstage Denim",
        "Black Widow",
        "Blackout Cut",
        "Blackthorn Serenade",
        "Blue Note",
        "Blush & Vinyl",
        "Bookshop Noir",
        "Bordeaux Interlude",
        "Brass Knuckle Swing",
        "Bronze Bullet Vixen",
        "Burgundy Rebellion",
        "Campus Authority",
        "Cherry Pit Stop",
        "Cinnamon Sunday",
        "Citrus Cabaret",
        "Cobalt Headliner",
        "Cocoa Skyline",
        "Copper After Dark",
        "Cranberry Kiss",
        "Crimson Corset Riot",
        "Crimson Weekend",
        "Cyan Aftershock",
        "Disco Inferno",
        "Dust Bourbon",
        "Electric Boardroom",
        "Emerald Escape",
        "Emerald Voltage",
        "Espresso & Oat",
        "Garage Darling",
        "Gilded Noir",
        "Gingham Tide",
        "Grungy Pop",
        "Harbour Pinstripe",
        "Heartbreak Hoodie",
        "Hostile Takeover",
        "Hotwire Pink",
        "Houndstooth Poise",
        "Ink Apricot",
        "Ivory Avenue",
        "Ivory Riot",
        "Leopard After Midnight",
        "Marigold Garage",
        "Merlot Boardroom",
        "Midnight Bloom",
        "Midnight Check",
        "Midnight Gold Riot",
        "Midnight Pepper",
        "Midnight Pinstripe",
        "Monochrome Heartbreaker",
        "Monochrome Martini",
        "Moonflower",
        "Moss Melody",
        "Mulled Wine Vinyl",
        "Nashville After Midnight",
        "Neon Static",
        "Oxford After Hours",
        "Palm Springs Ivory",
        "Petrol Motion",
        "Petrol Noir",
        "Pink Noise",
        "Pistachio Rebellion",
        "Riviera Ink",
        "Rosewood Lounge",
        "Sapphire After Dark",
        "Scarlet Authority",
        "Sundown Stereo",
        "Velvet Verdict",
        "Violet Riot",
    },
    "The Lake": {
        "Aftershow Wine",
        "Aubergine Hour",
        "Azure Aperitivo",
        "Blue Note",
        "Blush & Vinyl",
        "Bookshop Noir",
        "Bordeaux Interlude",
        "Campus Authority",
        "Cherry Pit Stop",
        "Cinnamon Sunday",
        "Citrus Cabaret",
        "Cocoa Skyline",
        "Copper After Dark",
        "Cranberry Kiss",
        "Crimson Weekend",
        "Diamond Temptation",
        "Dust Bourbon",
        "Emerald Voltage",
        "Espresso & Oat",
        "Harbour Pinstripe",
        "Heartbreak Hoodie",
        "Houndstooth Poise",
        "Ivory Avenue",
        "Leopard After Midnight",
        "Merlot Boardroom",
        "Midnight Bloom",
        "Midnight Gold Riot",
        "Midnight Pepper",
        "Midnight Pinstripe",
        "Monochrome Heartbreaker",
        "Monochrome Martini",
        "Moonflower",
        "Moss Melody",
        "Mulled Wine Vinyl",
        "Nashville After Midnight",
        "Onyx Eclipse",
        "Oxblood Hex",
        "Oxford After Hours",
        "Petrol Motion",
        "Petrol Noir",
        "Pistachio Rebellion",
        "Riviera Ink",
        "Rosewood Lounge",
        "Royal Elegance",
        "Scarlet Authority",
        "Sunday Vinyl",
        "Sundown Stereo",
        "Velvet Verdict",
    },
    "Beach": {
        "Azure Aperitivo",
        "Cherry Pit Stop",
        "Cocoa Skyline",
        "Emerald Escape",
        "Garage Darling",
        "Gingham Tide",
        "Harbour Pinstripe",
        "Midnight Pepper",
        "Neon Static",
        "Palm Springs Ivory",
        "Riviera Ink",
        "Sundown Stereo",
    },
    "Sex Club": {
        "Acid Backbeat",
        "Backstage Bordeaux",
        "Blackout Cut",
        "Bordeaux Interlude",
        "Brass Knuckle Swing",
        "Bronze Bullet Vixen",
        "Cranberry Kiss",
        "Crimson Cabaret",
        "Cyber Lagoon",
        "Cyber Rave",
        "Cyber Siren",
        "Dark Amethyst",
        "Diamond Temptation",
        "Grungy Pop",
        "Midnight Mischief",
        "Midnight Pepper",
        "Petrol Noir",
    },
    "Christmas Party": {
        "Aftershow Wine",
        "Aubergine Hour",
        "Bordeaux Interlude",
        "Cranberry Kiss",
        "Crimson Weekend",
        "Diamond Temptation",
        "Gilded Noir",
        "Ivory Nocturne",
        "Midnight Pepper",
        "Mulled Wine Vinyl",
        "Naughty Nordic",
        "Royal Elegance",
        "Santa Babe",
        "Velvet Verdict",
    },
}

# Derive the master wardrobe so an outfit cannot appear twice.
VENUE_POOLS["All"] = set().union(*VENUE_POOLS.values())

SEASONAL_OUTFITS: set[str] = {"Naughty Nordic", "Santa Babe"}
SCHEMA_VERSION = 1


@dataclass
class VenueProgress:
    cycle: int = 1
    remaining: list[str] = field(default_factory=list)
    worn: list[str] = field(default_factory=list)
    last_worn: str | None = None


@dataclass
class RotationState:
    schema_version: int = SCHEMA_VERSION
    venues: dict[str, VenueProgress] = field(default_factory=dict)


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


def _object_dict(value: object, label: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise TypeError(f"{label} must be an object")
    untyped = cast(dict[object, object], value)
    if not all(isinstance(key, str) for key in untyped):  # pragma: no cover - JSON keys are always strings (#9)
        raise TypeError(f"{label} must contain only string keys")
    return cast(dict[str, object], untyped)


def _string_list(value: object, label: str) -> list[str]:
    if not isinstance(value, list):
        raise TypeError(f"{label} must be a list")
    values = cast(list[object], value)
    if not all(isinstance(item, str) for item in values):
        raise TypeError(f"{label} must contain only strings")
    return cast(list[str], values)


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
        remaining=_string_list(data.get("remaining", []), f"remaining for {venue}"),
        worn=_string_list(data.get("worn", []), f"worn for {venue}"),
        last_worn=last_worn_value,
    )


def _decode_state(value: object) -> RotationState:
    data = _object_dict(value, "state")
    venues_value = data.get("venues", {})
    venues_data = _object_dict(venues_value, "venues")
    venues = {venue: _decode_progress(progress, venue) for venue, progress in venues_data.items()}
    # Carry the old Christmas rotation into the renamed category.
    legacy_christmas = venues.pop("Christmas", None)
    if legacy_christmas is not None:
        _ = venues.setdefault("Christmas Party", legacy_christmas)
    schema_value = data.get("schema_version", SCHEMA_VERSION)
    if isinstance(schema_value, bool) or not isinstance(schema_value, int):
        raise TypeError("schema_version must be an integer")
    return RotationState(schema_version=schema_value, venues=venues)


def load_state(path: Path) -> RotationState:
    if not path.exists():
        return RotationState()
    try:
        parsed = cast(object, json.loads(path.read_text(encoding="utf-8")))
        return _decode_state(parsed)
    # ValueError covers text that isn't valid UTF-8, isn't JSON, or holds a number too long to read.
    except (OSError, ValueError, TypeError) as error:
        timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
        backup = path.with_name(f"{path.stem}.corrupt-{timestamp}{path.suffix}")
        try:
            _ = shutil.copy2(path, backup)
            print(f"Warning: unreadable state was backed up to {backup}", file=sys.stderr)
        except OSError:
            print("Warning: state is unreadable and could not be backed up.", file=sys.stderr)
        print(f"Starting with fresh state: {error}", file=sys.stderr)
        return RotationState()


def save_state(path: Path, state: RotationState) -> None:
    venues: dict[str, object] = {}
    for venue, progress in state.venues.items():
        venues[venue] = {
            "cycle": progress.cycle,
            "remaining": progress.remaining,
            "worn": progress.worn,
            "last_worn": progress.last_worn,
        }
    payload: dict[str, object] = {
        "schema_version": state.schema_version,
        "venues": venues,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    _ = temporary.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    _ = temporary.replace(path)


def new_cycle(outfits: set[str]) -> list[str]:
    return sorted(outfits, key=str.casefold)


def eligible_pool(venue: str) -> set[str]:
    """Apply seasonal availability without removing saved outfit history."""
    pool = VENUE_POOLS[venue]
    if venue != "Christmas Party" and date.today().month != 12:
        return pool - SEASONAL_OUTFITS
    return pool.copy()


def venue_state(state: RotationState, venue: str) -> VenueProgress:
    """Create or repair one venue's state after outfit-list changes."""
    pool = VENUE_POOLS[venue]
    current = state.venues.setdefault(venue, VenueProgress(remaining=new_cycle(outfits=pool)))
    current.cycle = max(1, current.cycle)
    worn = [name for name in current.worn if name in pool]
    worn = list(dict.fromkeys(worn))
    remaining = [name for name in current.remaining if name in pool and name not in worn]
    remaining = list(dict.fromkeys(remaining))
    # Newly added outfits join the current cycle rather than waiting for reset.
    known = set(worn) | set(remaining)
    additions = sorted(pool - known, key=str.casefold)
    remaining.extend(additions)
    current.worn = worn
    current.remaining = remaining
    return current


def start_next_cycle(current: VenueProgress, pool: set[str]) -> None:
    current.cycle += 1
    current.worn = []
    current.remaining = new_cycle(outfits=pool)


def choose_venue(*, for_reset: bool = False) -> str | None:
    names = list(VENUE_POOLS)
    title = "Reset a location" if for_reset else "Outfit Rotation"
    print(f"\n{title}")
    print("=" * len(title))
    for number, name in enumerate(names, start=1):
        print(f"{number:>2}. {name}")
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
                return "__status__"
            if answer == "r":
                return "__reset__"
            if answer == "a":
                return "__reset_all__"
        if answer.isascii() and answer.isdigit() and 1 <= int(answer) <= len(names):
            return names[int(answer) - 1]
        exact = next((name for name in names if name.lower() == answer), None)
        if exact:
            return exact
        print("Enter a listed number, venue name or menu letter.")


def resolve_venue(value: str) -> str:
    exact = next((name for name in VENUE_POOLS if name.lower() == value.lower()), None)
    if exact:
        return exact
    valid = ", ".join(VENUE_POOLS)
    raise SystemExit(f"Unknown venue: {value!r}\nValid venues: {valid}")


def show_status(state: RotationState) -> None:
    print("\nRotation status")
    print("=" * 15)
    for venue in VENUE_POOLS:
        pool = eligible_pool(venue)
        current = venue_state(state, venue)
        worn = len(pool.intersection(current.worn))
        remaining = len(pool.intersection(current.remaining))
        print(
            f"{venue:<18} cycle {current.cycle:<3} " + f"worn {worn:>2}/{len(pool):<2}  " + f"remaining {remaining:>2}"
        )


def recommend_tracked(state: RotationState, path: Path, venue: str) -> bool:
    pool = eligible_pool(venue)
    if not pool:  # pragma: no cover - every venue has outfits all year (#9)
        print(f"No outfits configured for {venue}.")
        return False
    current = venue_state(state, venue)
    print(f"\n{venue}")
    print("-" * len(venue))
    if not pool.intersection(current.remaining):
        current = replace(current)
        start_next_cycle(current, VENUE_POOLS[venue])
        print(f"Previous cycle complete. Drawing from cycle {current.cycle}.")

    suggestions = [name for name in current.remaining if name in pool]
    random.SystemRandom().shuffle(suggestions)
    # Suggestions are taken from the end, so this offers the outfit worn last after all the others.
    suggestions.sort(key=lambda name: name != current.last_worn)
    print(
        f"Cycle {current.cycle}: {len(pool.intersection(current.worn))}/{len(pool)} worn, {len(suggestions)} available."
    )

    while suggestions:
        candidate = suggestions.pop()
        print(f"\nWear: {candidate}")
        while True:
            answer = input("[Y] Mark worn / [S] Skip / [B] Back: ").strip().lower()
            if answer in {"", "y", "yes"}:
                current.remaining.remove(candidate)
                current.worn.append(candidate)
                current.last_worn = candidate
                state.venues[venue] = current
                state.schema_version = SCHEMA_VERSION
                save_state(path, state)
                print(f"Marked {candidate} as worn.")
                remaining = len(pool.intersection(current.remaining))
                if remaining:
                    print(f"{remaining} outfits remain in this cycle.")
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


def reset_venue(state: RotationState, path: Path, venue: str) -> None:
    previous = state.venues.get(venue)
    state.venues[venue] = VenueProgress(
        cycle=max(1, previous.cycle) if previous else 1,
        remaining=new_cycle(VENUE_POOLS[venue]),
    )
    save_state(path, state)
    print(f"Reset {venue}. All outfits for this location are available.")


def reset_all_locations(state: RotationState, path: Path) -> None:
    state.venues.clear()
    state.schema_version = SCHEMA_VERSION
    save_state(path, state)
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


def run() -> int:
    args = parse_args()
    state_path = args.state_file.expanduser().resolve()
    state = load_state(state_path)
    if args.status:
        show_status(state)
        return 0
    if args.reset_all:
        reset_all_locations(state, state_path)
        return 0
    if args.reset:
        reset_venue(state, state_path, resolve_venue(args.reset))
        return 0
    if args.venue:
        venue = resolve_venue(args.venue)
        _ = recommend_tracked(state, state_path, venue)
        return 0
    while True:
        venue = choose_venue()
        if venue is None:
            return 0
        if venue == "__status__":
            show_status(state)
            continue
        if venue == "__reset__":
            target = choose_venue(for_reset=True)
            if target is not None and input(f"Clear worn history for {target}? [y/N]: ").strip().lower() in {
                "y",
                "yes",
            }:
                reset_venue(state, state_path, target)
            continue
        if venue == "__reset_all__":
            if input("Clear worn history for every location? [y/N]: ").strip().lower() in {"y", "yes"}:
                reset_all_locations(state, state_path)
            continue
        if recommend_tracked(state, state_path, venue):
            return 0


if __name__ == "__main__":  # pragma: no cover - duplicates __main__.py (#9)
    raise SystemExit(main())
