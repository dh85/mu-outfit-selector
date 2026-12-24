"""Reading, repairing and writing the state file."""

import io
import json
import os
import resource
import subprocess
import sys
from pathlib import Path

import pytest
from support import DECEMBER, App, outfits_for, permissions, progress


def backup_of(app: App) -> Path:
    """Where the app copies an unreadable file: beside it, named with the time in UTC."""
    return app.state_file.with_name(f"state.corrupt-{DECEMBER:%Y%m%d-%H%M%S}.json")


def test_file_format(app: App) -> None:
    """The format is fixed: existing files must stay readable."""
    entry = progress(cycle=2, worn=["Café Noir"], remaining=[], last_worn="Café Noir")
    app.save(Pub=entry)

    app.run("--reset", "Beach")
    outfits = app.venues["Beach"]["remaining"]

    listed = ",\n".join(f"        {json.dumps(outfit, ensure_ascii=False)}" for outfit in outfits)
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


def test_history_survives_a_save_that_fails_part_way(app: App) -> None:
    """As when the disk fills up. The state file must never be left half written."""
    app.save(Pub=progress(worn=[f"Outfit {number}" for number in range(1000)], remaining=[]))
    before = app.state_file.read_bytes()
    # Coverage can't save its own results under the file size limit.
    environment = {name: value for name, value in os.environ.items() if not name.startswith("COV")}

    failed = subprocess.run(
        [sys.executable, "-B", "-m", "outfit_rotation", "--reset", "Beach"],
        env=environment,
        capture_output=True,
        check=False,
        preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_FSIZE, (4096, 4096)),
    )

    assert failed.returncode != 0
    assert app.state_file.read_bytes() == before


@pytest.mark.parametrize("document", ["{}", '{"venues": {}}', '{"venues": {"Beach": {}}}', '{"schema_version": 1}'])
def test_missing_fields_get_defaults(app: App, document: str) -> None:
    app.write(document)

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
        outfits = outfits_for("Christmas Party")
        old = progress(cycle=4, worn=outfits[:2], remaining=outfits[2:], last_worn=outfits[1])
        app.save(Christmas=old)

        assert app.run("--status").progress["Christmas Party"].worn == 2
        app.run("--reset", "Beach")

        assert app.venues["Christmas Party"] == old
        assert "Christmas" not in app.venues

    def test_history_under_the_new_name_wins(self, app: App) -> None:
        outfits = outfits_for("Christmas Party")
        new = progress(cycle=2, worn=outfits[:1], remaining=outfits[1:])
        app.save(Christmas=progress(cycle=4, worn=outfits, remaining=[]), Christmas_Party=new)

        app.run("--reset", "Beach")

        assert app.venues["Christmas Party"] == new
        assert "Christmas" not in app.venues


class TestRepair:
    """The saved lists are brought into line with the venue's outfits."""

    def test_outfits_added_to_a_venue_join_the_current_cycle(self, app: App) -> None:
        first, second, third, *new = outfits_for("Beach")
        app.save(Beach=progress(cycle=3, worn=[first], remaining=[third, second]))

        result = app.run("--venue", "Beach", typed=["y"])

        [suggested] = result.suggestions
        beach = app.venues["Beach"]
        assert beach["cycle"] == 3
        assert beach["worn"] == [first, suggested]
        # New outfits go after the ones already waiting, in alphabetical order.
        assert beach["remaining"] == [outfit for outfit in [third, second, *new] if outfit != suggested]

    def test_outfits_removed_from_a_venue_are_forgotten(self, app: App) -> None:
        outfits = outfits_for("Beach")
        app.save(Beach=progress(worn=["Gone", *outfits[:2]], remaining=["Also Gone", *outfits[2:]]))

        status = app.run("--status").progress["Beach"]
        [suggested] = app.run("--venue", "Beach", typed=["y"]).suggestions

        assert (status.worn, status.remaining) == (2, len(outfits) - 2)
        assert app.venues["Beach"]["worn"] == [*outfits[:2], suggested]
        assert "Also Gone" not in app.venues["Beach"]["remaining"]

    def test_duplicates_are_removed_and_worn_wins_over_remaining(self, app: App) -> None:
        a, b, c, *rest = outfits_for("Beach")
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


NOT_JSON = ["", "{bad", '{"venues": {']
WRONG_SHAPE = [
    "[]",
    '{"venues": []}',
    '{"venues": {"Beach": []}}',
    '{"venues": {"Beach": {"cycle": "1"}}}',
    '{"venues": {"Beach": {"cycle": 1.5}}}',
    '{"venues": {"Beach": {"cycle": true}}}',
    '{"venues": {"Beach": {"worn": "Tweed"}}}',
    '{"venues": {"Beach": {"worn": [1]}}}',
    '{"venues": {"Beach": {"remaining": {}}}}',
    '{"venues": {"Beach": {"remaining": [null]}}}',
    '{"venues": {"Beach": {"last_worn": 3}}}',
    '{"schema_version": "1"}',
    '{"schema_version": true}',
]


@pytest.mark.parametrize("document", NOT_JSON + WRONG_SHAPE)
def test_unreadable_file_is_backed_up_and_replaced(app: App, document: str) -> None:
    app.write(document)

    result = app.run("--venue", "Beach", typed=["y"])

    assert result.exit_status == 0
    assert str(backup_of(app)) in result.errors
    assert backup_of(app).read_text(encoding="utf-8") == document
    assert app.venues.keys() == {"Beach"}


@pytest.mark.parametrize(
    "content",
    [b"\xff\xfe{", '{"venues": {}}'.encode("utf-16"), b'{"venues": {"Pub": {"last_worn": "Caf\xe9 Noir"}}}'],
    ids=["not text", "UTF-16", "Latin-1"],
)
def test_file_with_invalid_text_encoding_is_backed_up_and_replaced(app: App, content: bytes) -> None:
    app.state_file.write_bytes(content)

    result = app.run("--venue", "Beach", typed=["y"])

    assert result.exit_status == 0
    assert str(backup_of(app)) in result.errors
    assert backup_of(app).read_bytes() == content
    assert app.venues.keys() == {"Beach"}


@pytest.mark.usefixtures("tokyo")
def test_backups_are_named_in_utc(app: App) -> None:
    app.write("{bad")

    app.run("--status")

    assert backup_of(app).exists()


def test_file_with_a_number_too_long_to_read_is_backed_up_and_replaced(app: App) -> None:
    document = f'{{"schema_version": {"1" * 5000}}}'
    app.write(document)

    result = app.run("--reset-all")

    assert result.exit_status == 0
    assert backup_of(app).read_text(encoding="utf-8") == document
    assert app.venues == {}


EVERY_ACTION = pytest.mark.parametrize(
    "options",
    [[], ["--status"], ["--venue", "Beach"], ["--reset", "Beach"], ["--reset-all"]],
    ids=" ".join,
)


def test_failing_to_save_is_explained(app: App) -> None:
    app.save(Rock=progress(worn=[], remaining=[]))
    before = app.state_file.read_bytes()
    with permissions(app.state_file.parent, 0o500):
        result = app.run("--venue", "Beach", typed=["y"])

    assert result.exit_status == 1
    assert "Marked" not in result.output
    assert app.state_file.read_bytes() == before


@EVERY_ACTION
def test_file_that_cannot_be_opened_is_refused_and_left_alone(app: App, options: list[str]) -> None:
    app.save(Rock=progress(cycle=9, worn=[], remaining=[]))
    before = app.state_file.read_bytes()
    with permissions(app.state_file, 0o000):
        result = app.run(*options, typed=[])

    assert result.exit_status == 1
    assert result.output == ""
    assert app.state_file.read_bytes() == before


@EVERY_ACTION
def test_unreadable_file_that_cannot_be_backed_up_is_refused_and_left_alone(app: App, options: list[str]) -> None:
    app.write("{bad")
    with permissions(app.state_file.parent, 0o500):
        result = app.run(*options, typed=[])

    assert result.exit_status == 1
    assert result.output == ""
    assert app.state_file.read_text(encoding="utf-8") == "{bad"


@EVERY_ACTION
def test_file_from_a_newer_version_is_refused_and_left_alone(app: App, options: list[str]) -> None:
    newer = '{"schema_version": 2, "venues": {}, "wishlist": []}'
    app.write(newer)

    result = app.run(*options, typed=[])

    assert result.exit_status == 1
    assert result.output == ""
    assert app.state_file.read_text(encoding="utf-8") == newer


def test_file_from_a_newer_version_is_not_mistaken_for_an_unreadable_one(app: App) -> None:
    """A new format may store venues in a way this version can't read."""
    newer = '{"schema_version": 2, "venues": ["Beach"]}'
    app.write(newer)

    result = app.run("--reset", "Beach")

    assert result.exit_status == 1
    assert app.state_file.read_text(encoding="utf-8") == newer
    assert not backup_of(app).exists()


class OtherWindow(io.StringIO):
    """A keyboard whose user wears two outfits in another window just before typing the last answer.

    Two, so that at least one differs from the outfit suggested in this window.
    """

    def __init__(self, app: App, venue: str, answers: list[str]) -> None:
        super().__init__("".join(f"{answer}\n" for answer in answers))
        self.app, self.venue, self.unanswered = app, venue, len(answers)
        self.worn: list[str] = []

    def readline(self, size: int = -1, /) -> str:
        self.unanswered -= 1
        if self.unanswered == 0:
            self.worn = [self.app.run("--venue", self.venue, typed=["y"]).suggestions[0] for _ in range(2)]
        return super().readline(size)


@pytest.mark.parametrize("venue", ["Rock", "Beach"], ids=["another venue", "the same venue"])
def test_outfits_worn_in_another_window_are_kept(app: App, venue: str) -> None:
    other_window = OtherWindow(app, venue, ["Beach", "y"])

    [suggested] = app.run(keyboard=other_window).suggestions

    assert set(other_window.worn) <= set(app.venues[venue]["worn"])
    assert suggested in app.venues["Beach"]["worn"]
