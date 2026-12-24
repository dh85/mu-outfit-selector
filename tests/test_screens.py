"""The exact text of every screen. Change wording here, and only here."""

from pathlib import Path

import pytest
from support import App, outfits_for, permissions, progress_through

MENU = """
Outfit Rotation
===============
 1. Sin Club
 2. Rock
 3. Blues
 4. Peaches & Cream
 5. The Lake
 6. Beach
 7. Sex Club
 8. Christmas Party
 9. All
 s. Show status
 r. Reset one venue
 a. Reset all venues
 q. Quit
"""

RESET_MENU = """
Reset a venue
=============
 1. Sin Club
 2. Rock
 3. Blues
 4. Peaches & Cream
 5. The Lake
 6. Beach
 7. Sex Club
 8. Christmas Party
 9. All
 b. Back
"""

CHOOSE = "\nSelect a venue: "
CHOOSE_RESET = "\nVenue to reset: "
CONFIRM = "[Y] Mark worn / [S] Skip / [B] Back: "


@pytest.fixture
def last_two(app: App) -> list[str]:
    """Leave two Beach outfits unworn."""
    outfits = outfits_for("Beach")
    app.save(Beach=progress_through(outfits, worn=outfits[2:]))
    return outfits


def test_menu(app: App) -> None:
    result = app.run(typed=["what", "q"])

    assert result.output == f"{MENU}{CHOOSE}Enter a listed number, venue name or menu letter.\n{CHOOSE}"
    assert result.errors == ""


def test_status(app: App, last_two: list[str]) -> None:
    result = app.run("--status")

    lines = result.output.splitlines()
    assert lines[:3] == ["", "Rotation status", "==============="]
    venues = [line.split(". ")[1] for line in MENU.splitlines() if line[1:2].isdigit()]
    assert [line[:18].rstrip() for line in lines[3:]] == venues
    total, worn = len(last_two), len(last_two) - 2
    assert f"Beach              cycle 1   worn {worn:>2}/{total:<2}  remaining  2" in lines


def test_wearing_the_last_outfits(app: App, last_two: list[str]) -> None:
    total = len(last_two)

    first = app.run("--venue", "beach", typed=["eh", "y"])
    second = app.run("--venue", "beach", typed=["y"])

    assert first.output == (
        f"\nBeach\n-----\nCycle 1: {total - 2}/{total} worn, 2 available.\n"
        f"\nWear: {first.suggestions[0]}\n{CONFIRM}Enter y, s or b.\n{CONFIRM}"
        f"Marked {first.suggestions[0]} as worn.\n1 outfit remains in this cycle.\n"
    )
    assert second.output == (
        f"\nBeach\n-----\nCycle 1: {total - 1}/{total} worn, 1 available.\n"
        f"\nWear: {second.suggestions[0]}\n{CONFIRM}"
        f"Marked {second.suggestions[0]} as worn.\nCycle complete. The next selection starts a fresh cycle.\n"
    )


def test_wearing_an_outfit_with_several_left(app: App) -> None:
    result = app.run("--venue", "Beach", typed=["y"])

    assert result.output.endswith(f"\n{len(outfits_for('Beach')) - 1} outfits remain in this cycle.\n")


def test_skipping_everything(app: App, last_two: list[str]) -> None:
    result = app.run("--venue", "Beach", typed=["s", "s"])

    first, second = result.suggestions
    assert result.output == (
        f"\nBeach\n-----\nCycle 1: {len(last_two) - 2}/{len(last_two)} worn, 2 available.\n"
        f"\nWear: {first}\n{CONFIRM}\nWear: {second}\n{CONFIRM}"
        "You've seen every unworn outfit for this draw. Select this venue again to include skipped outfits.\n"
    )


def test_starting_the_next_cycle(app: App) -> None:
    outfits = outfits_for("Beach")
    app.save(Beach=progress_through(outfits, worn=outfits))

    result = app.run("--venue", "Beach", typed=["b"])

    assert result.output == (
        "\nBeach\n-----\nPrevious cycle complete. Drawing from cycle 2.\n"
        f"Cycle 2: 0/{len(outfits)} worn, {len(outfits)} available.\n"
        f"\nWear: {result.suggestions[0]}\n{CONFIRM}"
    )


def test_resetting_one_venue(app: App) -> None:
    from_option = app.run("--reset", "Beach")
    from_menu = app.run(typed=["r", "Beach", "y", "q"])

    done = "Reset Beach. All outfits for this venue are available.\n"
    assert from_option.output == done
    confirm = "Clear worn history for Beach? [y/N]: "
    assert from_menu.output == f"{MENU}{CHOOSE}{RESET_MENU}{CHOOSE_RESET}{confirm}{done}{MENU}{CHOOSE}"


def test_resetting_every_venue(app: App) -> None:
    from_option = app.run("--reset-all")
    from_menu = app.run(typed=["a", "y", "q"])

    done = "Reset every venue, including All. All cycles start at 1.\n"
    assert from_option.output == done
    confirm = "Clear worn history for every venue? [y/N]: "
    assert from_menu.output == f"{MENU}{CHOOSE}{confirm}{done}{MENU}{CHOOSE}"


def test_unknown_venue(app: App) -> None:
    result = app.run("--venue", "Nowhere")

    assert result.output == ""
    assert result.errors == (
        "Unknown venue: 'Nowhere'\n"
        "Valid venues: Sin Club, Rock, Blues, Peaches & Cream, The Lake, Beach, Sex Club, Christmas Party, All\n"
    )


@pytest.mark.parametrize(
    ("document", "reason"),
    [
        ("[]", "state must be an object"),
        ('{"venues": []}', "venues must be an object"),
        ('{"venues": {"Beach": []}}', "state for Beach must be an object"),
        ('{"venues": {"Beach": {"cycle": "1"}}}', "cycle for Beach must be an integer"),
        ('{"venues": {"Beach": {"cycle": 1.5}}}', "cycle for Beach must be an integer"),
        ('{"venues": {"Beach": {"cycle": true}}}', "cycle for Beach must be an integer"),
        ('{"venues": {"Beach": {"worn": "Tweed"}}}', "worn for Beach must be a list"),
        ('{"venues": {"Beach": {"worn": [1]}}}', "worn for Beach must contain only strings"),
        ('{"venues": {"Beach": {"remaining": {}}}}', "remaining for Beach must be a list"),
        ('{"venues": {"Beach": {"remaining": [null]}}}', "remaining for Beach must contain only strings"),
        ('{"venues": {"Beach": {"last_worn": 3}}}', "last_worn for Beach must be a string or null"),
        ('{"schema_version": "1"}', "schema_version must be an integer"),
        ('{"schema_version": true}', "schema_version must be an integer"),
    ],
)
def test_unreadable_state_file(app: App, document: str, reason: str) -> None:
    app.write(document)

    result = app.run("--reset-all")

    assert result.errors == (
        f"Warning: unreadable state was backed up to {app.backup}\nStarting with fresh state: {reason}\n"
    )
    assert app.backup.read_text(encoding="utf-8") == document
    assert app.venues == {}


def test_state_file_that_cannot_be_saved(tmp_path: Path) -> None:
    (tmp_path / "file").touch()
    app = App(tmp_path / "file" / "state.json")

    result = app.run("--reset", "Beach")

    assert result.output == ""
    assert result.errors == f"Couldn't save to this history file: {app.state_file}\nFile exists\nNothing was changed.\n"


def test_state_file_that_cannot_be_opened(app: App) -> None:
    app.state_file.mkdir()

    result = app.run("--status")

    assert result.output == ""
    assert result.errors == (
        f"This history file can't be read: {app.state_file}\nIs a directory\nIt hasn't been changed.\n"
    )


def test_unreadable_state_file_that_cannot_be_backed_up(app: App) -> None:
    app.write("[]")
    with permissions(app.state_file.parent, 0o500):
        result = app.run("--status")

    assert result.output == ""
    assert result.errors == (
        f"This history file can't be read: {app.state_file}\n"
        "state must be an object, and a backup couldn't be saved: Permission denied\n"
        "It hasn't been changed.\n"
    )


def test_state_file_from_a_newer_version(app: App) -> None:
    app.write('{"schema_version": 2}')

    result = app.run("--status")

    assert result.output == ""
    assert result.errors == (
        f"This history file was saved by a newer version of the app: {app.state_file}\n"
        "It hasn't been changed. Update the app to use it.\n"
    )


def test_help(app: App, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("COLUMNS", "200")

    result = app.run("--help")

    # Python lays out the help, so check the app's own words and ignore spacing.
    words = " ".join(result.output.split())
    assert result.exit_status == 0
    assert (
        "Choose a random outfit from each venue's independent no-repeat cycle. "
        "Every venue, including All, picks randomly from its remaining outfits. "
        "Skip to draw another unworn outfit from the same venue. Only confirmed outfits are marked worn. "
        "A venue starts a fresh cycle once its outfits have been worn. "
        "Use the menu to reset one venue or the entire rotation. "
        "Explicitly Christmas-themed outfits are excluded from All outside December, "
        "but remain available through Christmas Party."
    ) in words
    for option in (
        "--venue VENUE Select a venue without showing the menu",
        "--status Show all cycle progress",
        "--reset VENUE Clear worn history for one venue",
        "--reset-all Start all venues fresh",
        "--state-file STATE_FILE Override the state JSON location",
    ):
        assert option in words
