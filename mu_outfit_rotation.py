#!/usr/bin/env python3
"""Choose a random outfit from each venue's independent no-repeat cycle.
Every venue, including All, picks randomly from its remaining outfits.
Skip to draw another unworn outfit from the same venue. Only confirmed outfits
are marked worn. A venue starts a fresh cycle once its outfits have been worn.
Use the menu to reset one venue or the entire rotation.
"""
from __future__ import annotations
import argparse
import json
import os
import random
import shutil
import sys
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import cast
VENUE_POOLS: dict[str, list[str]] = {
    "Sin Club": [
        "Acid Backbeat",
        "After Hours Riot",
        "Aftershow Wine",
        "Alley Cat Riot",
        "Ash & Ember",
        "Aubergine Hour",
        "Backstage Bordeaux",
        "Backstage Denim",
        "Blackthorn Serenade",
        "Black Widow",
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
        "Cobalt Headlights",
        "Cobalt Headline",
        "Cocoa Skyline",
        "Copper After Dark",
        "Crimson Cabaret",
        "Crimson Corset Riot",
        "Crimson Current",
        "Crimson Siren",
        "Cyan Aftershock",
        "Disco Inferno",
        "Dust Bourbon",
        "Dust Decibels",
        "Electric Boardroom",
        "Emerald Voltage",
        "Espresso & Oat",
        "Feedback Flannel",
        "Garage Darling",
        "Gilded Noir",
        "Gilded Vice",
        "Gingham Tide",
        "Graveyard Frequency",
        "Harbour Pinstripe",
        "Heartbreak Hoodie",
        "Hostile Takeover",
        "Hotwire Pink",
        "Houndstooth Poise",
        "Ink Apricot",
        "Ink & Pewter",
        "Ivory Avenue",
        "Ivory Riot",
        "Jade After Hours",
        "Juniper Mod",
        "Leopard After Midnight",
        "Lilac Transmission",
        "Marigold Garage",
        "Marigold Misfit",
        "Merlot Boardroom",
        "Midnight Bloom",
        "Midnight Check",
        "Midnight Gold Riot",
        "Midnight Pinstripe",
        "Molten Noir",
        "Monochrome Heartbreaker",
        "Monochrome Martini",
        "Moonflower",
        "Moss Melody",
        "Neon Static",
        "Onyx Eclipse",
        "Orchid Voltage",
        "Oxblood Hex",
        "Oxford After Hours",
        "Pearl Soundcheck",
        "Petrol Motion",
        "Pink Noise",
        "Pistachio Rebellion",
        "Redline Enforcer",
        "Rosewood Lounge",
        "Rosewood Rhythm",
        "Sapphire After Dark",
        "Sapphire Feedback",
        "Scarlet Authority",
        "Silver Lining",
        "Silver Screen Siren",
        "Smoke Structure",
        "Steel Blue Backbeat",
        "Sundown Stereo",
        "Ultramarine Hour",
        "Ultraviolet Hour",
        "Velvet Frequency",
        "Velvet Verdict",
        "Venom Lace",
        "Violet Riot",
    ],
    "Beach": [
        "Azure Aperitivo",
        "Cherry Pit Stop",
        "Cobalt Headlights",
        "Cocoa Skyline",
        "Emerald Escape",
        "Garage Darling",
        "Gingham Tide",
        "Harbour Pinstripe",
        "Lagoon Afterflow",
        "Neon Static",
        "Palm Springs Ivory",
        "Riviera Ink",
        "Sage Saturday",
        "Sundown Stereo",
        "Violet Pit Lane",
    ],
    "Rock": [
        "Acid Backbeat",
        "After Hours Riot",
        "Aftershow Wine",
        "Alley Cat Riot",
        "Backstage Bordeaux",
        "Backstage Denim",
        "Blackthorn Serenade",
        "Black Widow",
        "Blush & Vinyl",
        "Bookshop Noir",
        "Bordeaux Interlude",
        "Brass Knuckle Swing",
        "Bronze Bullet Vixen",
        "Burgundy Rebellion",
        "Campus Authority",
        "Cherry Pit Stop",
        "Citrus Cabaret",
        "Cobalt Headlights",
        "Cobalt Headline",
        "Copper After Dark",
        "Crimson Corset Riot",
        "Crimson Current",
        "Cyan Aftershock",
        "Dust Bourbon",
        "Dust Decibels",
        "Emerald Voltage",
        "Espresso & Oat",
        "Feedback Flannel",
        "Garage Darling",
        "Gilded Noir",
        "Gilded Vice",
        "Graveyard Frequency",
        "Heartbreak Hoodie",
        "Hostile Takeover",
        "Hotwire Pink",
        "Houndstooth Poise",
        "Ink & Pewter",
        "Ivory Avenue",
        "Ivory Riot",
        "Juniper Mod",
        "Lakeside Plum",
        "Leopard After Midnight",
        "Lilac Transmission",
        "Marigold Garage",
        "Marigold Misfit",
        "Merlot Boardroom",
        "Midnight Bloom",
        "Midnight Check",
        "Midnight Gold Riot",
        "Midnight Pinstripe",
        "Molten Noir",
        "Monochrome Heartbreaker",
        "Monochrome Martini",
        "Moonflower",
        "Moss Melody",
        "Neon Static",
        "Onyx Eclipse",
        "Orchid Voltage",
        "Oxblood Hex",
        "Oxford After Hours",
        "Pearl Soundcheck",
        "Petrol Motion",
        "Pink Noise",
        "Pistachio Rebellion",
        "Redline Enforcer",
        "Riviera Ink",
        "Rosewood Lounge",
        "Rosewood Rhythm",
        "Sapphire After Dark",
        "Sapphire Feedback",
        "Scarlet Authority",
        "Silver Lining",
        "Silver Screen Siren",
        "Smoke Structure",
        "Steel Blue Backbeat",
        "Sundown Stereo",
        "Ultramarine Hour",
        "Ultraviolet Hour",
        "Velvet Frequency",
        "Velvet Verdict",
        "Venom Lace",
        "Violet Riot",
    ],
    "Blues": [
        "Aftershow Wine",
        "Ash & Ember",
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
        "Crimson Cabaret",
        "Crimson Corset Riot",
        "Crimson Weekend",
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
        "Ink & Pewter",
        "Ivory Avenue",
        "Ivory Riot",
        "Jade After Hours",
        "Juniper Mod",
        "Lakeside Plum",
        "Leopard After Midnight",
        "Lilac Transmission",
        "Merlot Boardroom",
        "Midnight Bloom",
        "Midnight Gold Riot",
        "Midnight Pinstripe",
        "Monochrome Heartbreaker",
        "Monochrome Martini",
        "Moonflower",
        "Moss Melody",
        "Onyx Eclipse",
        "Oxblood Hex",
        "Oxford After Hours",
        "Pearl Soundcheck",
        "Petrol Motion",
        "Pistachio Rebellion",
        "Riviera Ink",
        "Rosewood Lounge",
        "Rosewood Rhythm",
        "Sage Saturday",
        "Sapphire Feedback",
        "Scarlet Authority",
        "Silver Lining",
        "Silver Screen Siren",
        "Smoke Structure",
        "Steel Blue Backbeat",
        "Sundown Stereo",
        "Ultramarine Hour",
        "Ultraviolet Hour",
        "Velvet Frequency",
        "Velvet Verdict",
        "Venom Lace",
    ],
    "Peaches & Cream": [
        "Acid Backbeat",
        "After Hours Riot",
        "Aftershow Wine",
        "Alley Cat Riot",
        "Ash & Ember",
        "Aubergine Hour",
        "Azure Aperitivo",
        "Backstage Bordeaux",
        "Backstage Denim",
        "Blackthorn Serenade",
        "Black Widow",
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
        "Cobalt Headlights",
        "Cobalt Headline",
        "Cocoa Skyline",
        "Copper After Dark",
        "Crimson Cabaret",
        "Crimson Corset Riot",
        "Crimson Current",
        "Crimson Siren",
        "Crimson Weekend",
        "Cyan Aftershock",
        "Disco Inferno",
        "Dust Bourbon",
        "Dust Decibels",
        "Electric Boardroom",
        "Emerald Escape",
        "Emerald Voltage",
        "Espresso & Oat",
        "Garage Darling",
        "Gilded Noir",
        "Gilded Vice",
        "Gingham Tide",
        "Harbour Pinstripe",
        "Heartbreak Hoodie",
        "Hostile Takeover",
        "Hotwire Pink",
        "Houndstooth Poise",
        "Ink Apricot",
        "Ink & Pewter",
        "Ivory Avenue",
        "Ivory Riot",
        "Lagoon Afterflow",
        "Leopard After Midnight",
        "Lilac Transmission",
        "Marigold Garage",
        "Marigold Misfit",
        "Merlot Boardroom",
        "Midnight Bloom",
        "Midnight Check",
        "Midnight Gold Riot",
        "Midnight Pinstripe",
        "Molten Noir",
        "Monochrome Heartbreaker",
        "Monochrome Martini",
        "Moonflower",
        "Moss Melody",
        "Neon Static",
        "Orchid Voltage",
        "Oxford After Hours",
        "Palm Springs Ivory",
        "Pearl Soundcheck",
        "Petrol Motion",
        "Pink Noise",
        "Pistachio Rebellion",
        "Riviera Ink",
        "Rosewood Lounge",
        "Rosewood Rhythm",
        "Sage Saturday",
        "Sapphire After Dark",
        "Sapphire Feedback",
        "Scarlet Authority",
        "Silver Lining",
        "Smoke Structure",
        "Steel Blue Backbeat",
        "Sundown Stereo",
        "Ultramarine Hour",
        "Ultraviolet Hour",
        "Velvet Frequency",
        "Velvet Verdict",
        "Violet Pit Lane",
        "Violet Riot",
    ],
    "The Lake": [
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
        "Crimson Cabaret",
        "Crimson Weekend",
        "Dust Bourbon",
        "Emerald Voltage",
        "Espresso & Oat",
        "Harbour Pinstripe",
        "Heartbreak Hoodie",
        "Houndstooth Poise",
        "Ink & Pewter",
        "Ivory Avenue",
        "Jade After Hours",
        "Juniper Mod",
        "Lakeside Plum",
        "Leopard After Midnight",
        "Lilac Transmission",
        "Marigold Misfit",
        "Merlot Boardroom",
        "Midnight Bloom",
        "Midnight Gold Riot",
        "Midnight Pinstripe",
        "Monochrome Heartbreaker",
        "Monochrome Martini",
        "Moonflower",
        "Moss Melody",
        "Onyx Eclipse",
        "Oxblood Hex",
        "Oxford After Hours",
        "Pearl Soundcheck",
        "Petrol Motion",
        "Pistachio Rebellion",
        "Riviera Ink",
        "Rosewood Lounge",
        "Rosewood Rhythm",
        "Sage Saturday",
        "Sapphire Feedback",
        "Scarlet Authority",
        "Silver Lining",
        "Silver Screen Siren",
        "Smoke Structure",
        "Sundown Stereo",
        "Ultramarine Hour",
        "Ultraviolet Hour",
        "Velvet Frequency",
        "Velvet Verdict",
        "Venom Lace",
    ],
    "Sex Club": [
        "Acid Backbeat",
        "After Hours Riot",
        "Aftershow Wine",
        "Alley Cat Riot",
        "Ash & Ember",
        "Aubergine Hour",
        "Backstage Bordeaux",
        "Backstage Denim",
        "Blackthorn Serenade",
        "Black Widow",
        "Blue Note",
        "Blush & Vinyl",
        "Bordeaux Interlude",
        "Brass Knuckle Swing",
        "Bronze Bullet Vixen",
        "Burgundy Rebellion",
        "Citrus Cabaret",
        "Cobalt Headline",
        "Cocoa Skyline",
        "Copper After Dark",
        "Crimson Cabaret",
        "Crimson Corset Riot",
        "Crimson Current",
        "Crimson Siren",
        "Cyan Aftershock",
        "Disco Inferno",
        "Dust Decibels",
        "Electric Boardroom",
        "Emerald Escape",
        "Emerald Voltage",
        "Espresso & Oat",
        "Feedback Flannel",
        "Gilded Noir",
        "Gilded Vice",
        "Gingham Tide",
        "Graveyard Frequency",
        "Harbour Pinstripe",
        "Hostile Takeover",
        "Hotwire Pink",
        "Ink Apricot",
        "Ink & Pewter",
        "Ivory Riot",
        "Jade After Hours",
        "Juniper Mod",
        "Leopard After Midnight",
        "Lilac Transmission",
        "Midnight Bloom",
        "Midnight Check",
        "Midnight Pinstripe",
        "Molten Noir",
        "Monochrome Martini",
        "Onyx Eclipse",
        "Orchid Voltage",
        "Oxblood Hex",
        "Pearl Soundcheck",
        "Petrol Motion",
        "Pink Noise",
        "Pistachio Rebellion",
        "Redline Enforcer",
        "Sapphire After Dark",
        "Sapphire Feedback",
        "Scarlet Authority",
        "Silver Screen Siren",
        "Smoke Structure",
        "Ultramarine Hour",
        "Ultraviolet Hour",
        "Velvet Frequency",
        "Venom Lace",
        "Violet Riot",
    ],
    "All": [
        "Acid Backbeat",
        "After Hours Riot",
        "Aftershow Wine",
        "Alley Cat Riot",
        "Ash & Ember",
        "Aubergine Hour",
        "Azure Aperitivo",
        "Backstage Bordeaux",
        "Backstage Denim",
        "Blackthorn Serenade",
        "Black Widow",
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
        "Cobalt Headlights",
        "Cobalt Headline",
        "Cocoa Skyline",
        "Copper After Dark",
        "Crimson Cabaret",
        "Crimson Corset Riot",
        "Crimson Current",
        "Crimson Siren",
        "Crimson Weekend",
        "Cyan Aftershock",
        "Disco Inferno",
        "Dust Bourbon",
        "Dust Decibels",
        "Electric Boardroom",
        "Emerald Escape",
        "Emerald Voltage",
        "Espresso & Oat",
        "Feedback Flannel",
        "Garage Darling",
        "Gilded Noir",
        "Gilded Vice",
        "Gingham Tide",
        "Graveyard Frequency",
        "Harbour Pinstripe",
        "Heartbreak Hoodie",
        "Hostile Takeover",
        "Hotwire Pink",
        "Houndstooth Poise",
        "Ink Apricot",
        "Ink & Pewter",
        "Ivory Avenue",
        "Ivory Riot",
        "Jade After Hours",
        "Juniper Mod",
        "Lagoon Afterflow",
        "Lakeside Plum",
        "Leopard After Midnight",
        "Lilac Transmission",
        "Marigold Garage",
        "Marigold Misfit",
        "Merlot Boardroom",
        "Midnight Bloom",
        "Midnight Check",
        "Midnight Gold Riot",
        "Midnight Pinstripe",
        "Molten Noir",
        "Monochrome Heartbreaker",
        "Monochrome Martini",
        "Moonflower",
        "Moss Melody",
        "Neon Static",
        "Onyx Eclipse",
        "Orchid Voltage",
        "Oxblood Hex",
        "Oxford After Hours",
        "Palm Springs Ivory",
        "Pearl Soundcheck",
        "Petrol Motion",
        "Pink Noise",
        "Pistachio Rebellion",
        "Redline Enforcer",
        "Riviera Ink",
        "Rosewood Lounge",
        "Rosewood Rhythm",
        "Sage Saturday",
        "Sapphire After Dark",
        "Sapphire Feedback",
        "Scarlet Authority",
        "Silver Lining",
        "Silver Screen Siren",
        "Smoke Structure",
        "Steel Blue Backbeat",
        "Sundown Stereo",
        "Ultramarine Hour",
        "Ultraviolet Hour",
        "Velvet Frequency",
        "Velvet Verdict",
        "Venom Lace",
        "Violet Riot",
    ]
}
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
    """Typed argparse namespace for strict basedpyright configurations."""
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
    override = os.environ.get("MU_OUTFIT_STATE_FILE")
    if override:
        return Path(override).expanduser()
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local"))
    else:
        base = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state"))
    return base / "mu-outfit-rotation" / "state.json"


def _object_dict(value: object, label: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise TypeError(f"{label} must be an object")
    untyped = cast(dict[object, object], value)
    if not all(isinstance(key, str) for key in untyped):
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
    except (OSError, json.JSONDecodeError, TypeError) as error:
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


def new_cycle(outfits: list[str]) -> list[str]:
    return outfits.copy()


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
    additions = [name for name in pool if name not in known]
    remaining.extend(additions)
    current.worn = worn
    current.remaining = remaining
    return current


def start_next_cycle(current: VenueProgress, pool: list[str]) -> None:
    current.cycle += 1
    current.worn = []
    current.remaining = new_cycle(outfits=pool)


def choose_venue(*, for_reset: bool = False) -> str | None:
    names = list(VENUE_POOLS)
    title = "Reset a location" if for_reset else "Mu Outfit Rotation"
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
    for venue, pool in VENUE_POOLS.items():
        current = venue_state(state, venue)
        print(
            f"{venue:<18} cycle {current.cycle:<3} "
            + f"worn {len(current.worn):>2}/{len(pool):<2}  "
            + f"remaining {len(current.remaining):>2}"
        )


def recommend_tracked(
    state: RotationState, path: Path, venue: str
) -> bool:
    pool = VENUE_POOLS[venue]
    if not pool:
        print(f"No outfits configured for {venue}.")
        return False
    current = venue_state(state, venue)
    print(f"\n{venue}")
    print("-" * len(venue))
    if not current.remaining:
        current = replace(current)
        start_next_cycle(current, pool)
        print(f"Previous cycle complete. Drawing from cycle {current.cycle}.")

    suggestions = current.remaining.copy()
    random.SystemRandom().shuffle(suggestions)
    print(f"Cycle {current.cycle}: {len(current.worn)}/{len(pool)} worn, "
          f"{len(current.remaining)} available.")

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
                if current.remaining:
                    print(f"{len(current.remaining)} outfits remain in this cycle.")
                else:
                    print("Cycle complete. The next selection starts a fresh cycle.")
                return True
            if answer in {"s", "skip"}:
                break
            if answer in {"b", "back", "n", "no"}:
                return False
            print("Enter y, s or b.")

    print("You've seen every unworn outfit for this draw. "
          "Select this location again to include skipped outfits.")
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
    _ = parser.add_argument("--venue", help="Select a venue without showing the menu")
    _ = parser.add_argument("--status", action="store_true", help="Show all cycle progress")
    resets = parser.add_mutually_exclusive_group()
    _ = resets.add_argument("--reset", metavar="VENUE", help="Clear worn history for one venue")
    _ = resets.add_argument("--reset-all", action="store_true", help="Start all locations fresh")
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
            if target is not None and input(f"Clear worn history for {target}? [y/N]: ").strip().lower() in {"y", "yes"}:
                reset_venue(state, state_path, target)
            continue
        if venue == "__reset_all__":
            if input("Clear worn history for every location? [y/N]: ").strip().lower() in {"y", "yes"}:
                reset_all_locations(state, state_path)
            continue
        if recommend_tracked(state, state_path, venue):
            return 0


if __name__ == "__main__":
    raise SystemExit(main())
