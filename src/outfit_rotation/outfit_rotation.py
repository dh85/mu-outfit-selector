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
from outfit_rotation.rotation import Rotation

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


def eligible_pool(venue: str) -> set[str]:
    """Apply seasonal availability without removing saved outfit history."""
    pool = VENUE_POOLS[venue]
    if venue != "Christmas Party" and date.today().month != 12:
        return pool - SEASONAL_OUTFITS
    return pool.copy()


def open_history(path: Path) -> WornHistory:
    """Read the state file, telling the user if it had to be replaced."""
    history = WornHistory(path)
    if problem := history.unreadable:
        print(f"Warning: unreadable state was backed up to {problem.backup}", file=sys.stderr)
        print(f"Starting with fresh state: {problem.reason}", file=sys.stderr)
    return history


def rotation_for(history: WornHistory, venue: str) -> Rotation:
    return Rotation(history.progress(venue), outfits=VENUE_POOLS[venue], in_season=eligible_pool(venue))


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


def show_status(history: WornHistory) -> None:
    print("\nRotation status")
    print("=" * 15)
    for venue in VENUE_POOLS:
        status = rotation_for(history, venue).status
        print(
            f"{venue:<18} cycle {status.cycle:<3} "
            + f"worn {status.worn:>2}/{status.total:<2}  "
            + f"remaining {status.remaining:>2}"
        )


def suggest_outfit(history: WornHistory, venue: str) -> bool:
    """Suggest outfits until one is worn. Return whether one was."""
    draw = rotation_for(history, venue).draw()
    print(f"\n{venue}")
    print("-" * len(venue))
    if draw.starts_new_cycle:
        print(f"Previous cycle complete. Drawing from cycle {draw.status.cycle}.")
    print(f"Cycle {draw.status.cycle}: {draw.status.worn}/{draw.status.total} worn, {draw.status.remaining} available.")

    for outfit in draw.outfits:
        print(f"\nWear: {outfit}")
        while True:
            answer = input("[Y] Mark worn / [S] Skip / [B] Back: ").strip().lower()
            if answer in {"", "y", "yes"}:
                rotation = draw.wear(outfit, latest=rotation_for(history, venue))
                history.record(venue, rotation.saved)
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


def reset_venue(history: WornHistory, venue: str) -> None:
    history.record(venue, rotation_for(history, venue).reset().saved)
    print(f"Reset {venue}. All outfits for this location are available.")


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
        if venue == "__status__":
            show_status(history)
            continue
        if venue == "__reset__":
            target = choose_venue(for_reset=True)
            if target is not None and input(f"Clear worn history for {target}? [y/N]: ").strip().lower() in {
                "y",
                "yes",
            }:
                reset_venue(history, target)
            continue
        if venue == "__reset_all__":
            if input("Clear worn history for every location? [y/N]: ").strip().lower() in {"y", "yes"}:
                reset_all_locations(history)
            continue
        if suggest_outfit(history, venue):
            return 0
