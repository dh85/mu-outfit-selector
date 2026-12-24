"""Reading, repairing and writing the state file."""

import json
from pathlib import Path

import pytest
from support import App, progress


def test_file_format(app: App) -> None:
    """The format is fixed: existing files must stay readable."""
    entry = progress(cycle=2, worn=["Café Noir"], remaining=[], last_worn="Café Noir")
    app.save(Pub=entry)

    app.run("--reset", "Beach")
    outfits = app.venues["Beach"]["remaining"]

    assert app.state_file is not None
    listed = ",\n".join(f"        {json.dumps(outfit)}" for outfit in outfits)
    assert app.state_file.read_text(encoding="utf-8") == (
        '{\n  "schema_version": 1,\n  "venues": {\n'
        '    "Pub": {\n      "cycle": 2,\n      "remaining": [],\n      "worn": [\n        "Café Noir"\n      ],\n'
        '      "last_worn": "Café Noir"\n    },\n'
        f'    "Beach": {{\n      "cycle": 1,\n      "remaining": [\n{listed}\n      ],\n'
        '      "worn": [],\n      "last_worn": null\n    }\n  }\n}\n'
    )


def test_wearing_and_resetting_all_record_the_format_version(app: App) -> None:
    app.run("--venue", "Beach", typed=["y"])
    assert app.saved["schema_version"] == 1

    app.run("--reset-all")
    assert app.saved["schema_version"] == 1


def test_missing_folders_are_created(tmp_path: Path) -> None:
    app = App(tmp_path / "new" / "folders" / "state.json")

    app.run("--reset-all")
    app.run("--reset-all")

    assert app.saved["venues"] == {}


def test_saving_leaves_only_the_state_file(tmp_path: Path) -> None:
    app = App(tmp_path / "folder" / "state.json")

    app.run("--venue", "Beach", typed=["y"])

    assert [file.name for file in (tmp_path / "folder").iterdir()] == ["state.json"]


@pytest.mark.parametrize("document", ["{}", '{"venues": {}}', '{"venues": {"Beach": {}}}', '{"schema_version": 1}'])
def test_missing_fields_get_defaults(app: App, document: str) -> None:
    assert app.state_file is not None
    app.state_file.write_text(document, encoding="utf-8")

    result = app.run("--status")
    app.run("--venue", "Beach", typed=["y"])

    assert result.errors == ""
    assert (result.progress["Beach"].cycle, result.progress["Beach"].worn) == (1, 0)
    assert app.saved["schema_version"] == 1
    assert len(app.venues["Beach"]["worn"]) == 1


def test_unknown_venues_are_kept(app: App) -> None:
    pub = progress(cycle=2, worn=["Tweed"], remaining=["Corduroy"], last_worn="Tweed")
    app.save(Pub=pub)

    result = app.run("--status")
    app.run("--venue", "Beach", typed=["y"])

    assert "Pub" not in result.progress
    assert app.venues["Pub"] == pub


class TestOldChristmasVenue:
    """ "Christmas" was renamed to "Christmas Party"."""

    def test_history_moves_to_the_new_name(self, app: App) -> None:
        outfits = app.outfits("Christmas Party")
        old = progress(cycle=4, worn=outfits[:2], remaining=outfits[2:], last_worn=outfits[1])
        app.save(Christmas=old)

        assert app.run("--status").progress["Christmas Party"].worn == 2
        app.run("--reset", "Beach")

        assert app.venues["Christmas Party"] == old
        assert "Christmas" not in app.venues

    def test_history_under_the_new_name_wins(self, app: App) -> None:
        outfits = app.outfits("Christmas Party")
        new = progress(cycle=2, worn=outfits[:1], remaining=outfits[1:])
        app.save(Christmas=progress(cycle=4, worn=outfits, remaining=[]), Christmas_Party=new)

        app.run("--reset", "Beach")

        assert app.venues["Christmas Party"] == new
        assert "Christmas" not in app.venues


class TestRepair:
    """The saved lists are brought into line with the venue's outfits."""

    def test_outfits_added_to_a_venue_join_the_current_cycle(self, app: App) -> None:
        first, second, third, *new = app.outfits("Beach")
        app.save(Beach=progress(cycle=3, worn=[first], remaining=[third, second]))

        result = app.run("--venue", "Beach", typed=["y"])

        [suggested] = result.suggestions
        beach = app.venues["Beach"]
        assert beach["cycle"] == 3
        assert beach["worn"] == [first, suggested]
        # New outfits go after the ones already waiting, in alphabetical order.
        assert beach["remaining"] == [outfit for outfit in [third, second, *new] if outfit != suggested]

    def test_outfits_removed_from_a_venue_are_forgotten(self, app: App) -> None:
        outfits = app.outfits("Beach")
        app.save(Beach=progress(worn=["Gone", *outfits[:2]], remaining=["Also Gone", *outfits[2:]]))

        status = app.run("--status").progress["Beach"]
        [suggested] = app.run("--venue", "Beach", typed=["y"]).suggestions

        assert (status.worn, status.remaining) == (2, len(outfits) - 2)
        assert app.venues["Beach"]["worn"] == [*outfits[:2], suggested]
        assert "Also Gone" not in app.venues["Beach"]["remaining"]

    def test_duplicates_are_removed_and_worn_wins_over_remaining(self, app: App) -> None:
        a, b, c, *rest = app.outfits("Beach")
        app.save(Beach=progress(worn=[b, a, b], remaining=[a, c, c, *rest, c]))

        [suggested] = app.run("--venue", "Beach", typed=["y"]).suggestions

        assert app.venues["Beach"]["worn"] == [b, a, suggested]
        assert app.venues["Beach"]["remaining"] == [outfit for outfit in [c, *rest] if outfit != suggested]

    @pytest.mark.parametrize("cycle", [0, -5])
    def test_cycle_number_is_at_least_one(self, app: App, cycle: int) -> None:
        app.save(Beach=progress(cycle=cycle, worn=[], remaining=[]))

        assert app.run("--status").progress["Beach"].cycle == 1
        app.run("--reset", "Beach")
        assert app.venues["Beach"]["cycle"] == 1


UNREADABLE = {
    "[]": "state must be an object",
    '{"venues": []}': "venues must be an object",
    '{"venues": {"Beach": []}}': "state for Beach must be an object",
    '{"venues": {"Beach": {"cycle": "1"}}}': "cycle for Beach must be an integer",
    '{"venues": {"Beach": {"cycle": 1.5}}}': "cycle for Beach must be an integer",
    '{"venues": {"Beach": {"cycle": true}}}': "cycle for Beach must be an integer",
    '{"venues": {"Beach": {"worn": "Tweed"}}}': "worn for Beach must be a list",
    '{"venues": {"Beach": {"worn": [1]}}}': "worn for Beach must contain only strings",
    '{"venues": {"Beach": {"remaining": {}}}}': "remaining for Beach must be a list",
    '{"venues": {"Beach": {"remaining": [null]}}}': "remaining for Beach must contain only strings",
    '{"venues": {"Beach": {"last_worn": 3}}}': "last_worn for Beach must be a string or null",
    '{"schema_version": "1"}': "schema_version must be an integer",
    '{"schema_version": true}': "schema_version must be an integer",
}


@pytest.mark.parametrize(("document", "reason"), UNREADABLE.items())
def test_unreadable_file_is_backed_up_and_replaced(app: App, document: str, reason: str) -> None:
    assert app.state_file is not None
    app.state_file.write_text(document, encoding="utf-8")

    result = app.run("--venue", "Beach", typed=["y"])

    backup = app.state_file.with_name("state.corrupt-20261105-123015.json")
    assert result.exit_status == 0
    assert str(backup) in result.errors
    assert result.errors.endswith(f"Starting with fresh state: {reason}\n")
    assert backup.read_text(encoding="utf-8") == document
    assert app.venues.keys() == {"Beach"}


@pytest.mark.parametrize("document", ["", "{bad", '{"venues": {'])
def test_file_that_is_not_json_is_backed_up(app: App, document: str) -> None:
    assert app.state_file is not None
    app.state_file.write_text(document, encoding="utf-8")

    result = app.run("--status")

    backup = app.state_file.with_name("state.corrupt-20261105-123015.json")
    assert result.exit_status == 0
    assert backup.read_text(encoding="utf-8") == document


@pytest.mark.usefixtures("tokyo")
def test_backups_are_named_in_utc(app: App) -> None:
    assert app.state_file is not None
    app.state_file.write_text("{bad", encoding="utf-8")

    app.run("--status")

    assert app.state_file.with_name("state.corrupt-20261105-123015.json").exists()


def test_file_that_cannot_be_read_or_backed_up_still_starts_the_app(app: App) -> None:
    assert app.state_file is not None
    app.state_file.mkdir()

    result = app.run("--status")

    assert result.exit_status == 0
    assert "could not be backed up" in result.errors
    assert {venue.worn for venue in result.progress.values()} == {0}
