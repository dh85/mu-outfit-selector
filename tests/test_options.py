"""Command-line options, and where the state file is kept."""

import itertools
import subprocess
import sys
from pathlib import Path

import pytest
from support import App, outfits_for, progress, run_app


@pytest.mark.parametrize("name", ["The Lake", "the lake", "THE LAKE"])
def test_venue_ignores_capitals(app: App, name: str) -> None:
    app.run("--venue", name, typed=["y"])

    assert len(app.venues["The Lake"]["worn"]) == 1


@pytest.mark.parametrize("option", ["--venue", "--reset"])
@pytest.mark.parametrize("name", ["Nowhere", ""], ids=["unlisted", "empty"])
def test_unknown_venue_is_an_error_that_lists_the_valid_ones(app: App, option: str, name: str) -> None:
    result = app.run(option, name)

    assert result.exit_status == 1
    assert f"'{name}'" in result.errors
    assert all(venue in result.errors for venue in app.run("--status").progress)
    assert not app.state_file.exists()


def test_status_of_a_new_user_counts_every_outfit_as_unworn(app: App) -> None:
    result = app.run("--status")

    assert result.exit_status == 0
    assert result.progress
    for venue in result.progress.values():
        assert (venue.cycle, venue.worn) == (1, 0)
        assert venue.remaining == venue.total > 0
    assert not app.state_file.exists()


def test_status_reports_saved_progress(app: App) -> None:
    outfits = outfits_for("Beach")
    app.save(Beach=progress(cycle=7, worn=outfits[:5], remaining=outfits[5:]))

    beach = app.run("--status").progress["Beach"]

    assert (beach.cycle, beach.worn, beach.total, beach.remaining) == (7, 5, len(outfits), len(outfits) - 5)


def test_reset_clears_one_venue_and_keeps_its_cycle_number(app: App) -> None:
    beach, rock = outfits_for("Beach"), outfits_for("Rock")
    untouched = progress(cycle=2, worn=rock[:3], remaining=rock[3:], last_worn=rock[2])
    app.save(Beach=progress(cycle=7, worn=beach, remaining=[], last_worn=beach[0]), Rock=untouched)

    result = app.run("--reset", "beach")

    assert result.exit_status == 0
    assert app.venues == {"Beach": progress(cycle=7, worn=[], remaining=beach), "Rock": untouched}


def test_reset_of_an_unused_venue_starts_at_cycle_one(app: App) -> None:
    app.run("--reset", "Beach")

    assert app.venues["Beach"]["cycle"] == 1
    assert app.venues["Beach"]["worn"] == []


def test_reset_lists_outfits_alphabetically_ignoring_capitals(app: App) -> None:
    for venue in app.run("--status").progress:
        outfits = outfits_for(venue)
        assert outfits == sorted(outfits, key=str.casefold)


def test_reset_all_clears_every_venue(app: App) -> None:
    beach, rock = outfits_for("Beach"), outfits_for("Rock")
    app.save(Beach=progress(cycle=7, worn=beach, remaining=[]), Rock=progress(cycle=2, worn=rock, remaining=[]))

    result = app.run("--reset-all")

    assert result.exit_status == 0
    assert app.saved == {"schema_version": 1, "venues": {}}


@pytest.mark.parametrize("options", [["--unknown"], ["--venue"]])
def test_invalid_options_are_rejected(app: App, options: list[str]) -> None:
    result = app.run(*options)

    assert result.exit_status == 2
    assert result.errors.startswith("usage: outfit-rotation")
    assert not app.state_file.exists()


ACTIONS = [["--status"], ["--venue", "Rock"], ["--reset", "Beach"], ["--reset-all"]]


@pytest.mark.parametrize(("first", "second"), list(itertools.permutations(ACTIONS, 2)))
def test_only_one_action_is_allowed_at_a_time(app: App, first: list[str], second: list[str]) -> None:
    outfits = outfits_for("Beach")
    app.save(Beach=progress(worn=outfits[:1], remaining=outfits[1:]))
    before = app.saved

    result = app.run(*first, *second)

    assert result.exit_status == 2
    assert first[0] in result.errors
    assert second[0] in result.errors
    assert result.output == ""
    assert app.saved == before


class TestStateFileLocation:
    @pytest.fixture(autouse=True)
    def no_override(self, isolated_state: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("OUTFIT_STATE_FILE")

    def test_linux_and_macos_use_the_state_folder(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.setattr(sys, "platform", "linux")
        monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "xdg"))
        run_app("--reset-all")

        assert (tmp_path / "xdg/outfit-rotation/state.json").is_file()

    def test_linux_and_macos_default(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.setattr(sys, "platform", "linux")
        monkeypatch.delenv("XDG_STATE_HOME")
        run_app("--reset-all")

        assert (tmp_path / ".local/state/outfit-rotation/state.json").is_file()

    def test_windows_uses_local_app_data(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.setattr(sys, "platform", "win32")
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
        run_app("--reset-all")

        assert (tmp_path / "local/outfit-rotation/state.json").is_file()

    def test_windows_default(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.setattr(sys, "platform", "win32")
        monkeypatch.delenv("LOCALAPPDATA")
        run_app("--reset-all")

        assert (tmp_path / "AppData/Local/outfit-rotation/state.json").is_file()

    def test_environment_variable_overrides_the_default(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.setenv("OUTFIT_STATE_FILE", "~/mine.json")
        run_app("--reset-all")

        assert (tmp_path / "mine.json").is_file()

    def test_option_overrides_the_environment_variable(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.setenv("OUTFIT_STATE_FILE", str(tmp_path / "variable.json"))
        run_app("--state-file", "~/option.json", "--reset-all")

        assert (tmp_path / "option.json").is_file()
        assert not (tmp_path / "variable.json").exists()


@pytest.mark.parametrize(
    "command",
    [[sys.executable, "-m", "outfit_rotation"], [str(Path(sys.executable).with_name("outfit-rotation"))]],
    ids=["python -m", "installed command"],
)
def test_starting_the_app_as_a_process(app: App, command: list[str]) -> None:
    accepted = subprocess.run([*command, "--venue", "Beach"], input="y\n", capture_output=True, text=True, check=False)
    rejected = subprocess.run([*command, "--venue", "Nowhere"], capture_output=True, text=True, check=False)

    assert (accepted.returncode, accepted.stderr) == (0, "")
    assert len(app.venues["Beach"]["worn"]) == 1
    assert rejected.returncode == 1
