"""Expected behaviour that the app doesn't have yet.

Each test fails today, and starts to fail the suite once its bug is fixed. Remove the mark as part of the fix.
"""

import io

import pytest
from support import App, progress


@pytest.mark.xfail(raises=UnicodeDecodeError, strict=True, reason="#4")
def test_file_with_invalid_text_encoding_is_backed_up(app: App) -> None:
    assert app.state_file is not None
    app.state_file.write_bytes(b"\xff\xfe{")

    result = app.run("--status")

    assert result.exit_status == 0
    assert len(list(app.state_file.parent.glob("state.corrupt-*.json"))) == 1


@pytest.mark.xfail(raises=AssertionError, strict=True, reason="#5")
def test_new_cycle_does_not_start_with_the_last_worn_outfit(app: App) -> None:
    outfits = app.outfits("Beach")
    app.save(Beach=progress(worn=outfits, remaining=[], last_worn=outfits[0]))

    # The chance of 300 draws from 12 outfits missing the bug is about 1 in 10^11.
    first_suggestions = {app.run("--venue", "Beach", typed=["b"]).suggestions[0] for _ in range(300)}

    assert outfits[0] not in first_suggestions


@pytest.mark.xfail(raises=AssertionError, strict=True, reason="#6")
@pytest.mark.parametrize("reset", [["--reset", "Beach"], ["--reset-all"]])
def test_reset_is_not_ignored_when_combined_with_status(app: App, reset: list[str]) -> None:
    outfits = app.outfits("Beach")
    app.save(Beach=progress(worn=outfits[:1], remaining=outfits[1:]))

    result = app.run("--status", *reset)

    was_reset = app.run("--status").progress["Beach"].worn == 0
    assert was_reset or result.exit_status != 0


@pytest.mark.xfail(raises=AssertionError, strict=True, reason="#6")
def test_venue_is_not_ignored_when_combined_with_reset(app: App) -> None:
    result = app.run("--venue", "Rock", "--reset", "Beach", typed=["b"])

    assert result.suggestions or result.exit_status != 0


class Interrupted(io.StringIO):
    """Typing Ctrl-C."""

    def readline(self, size: int | None = -1, /) -> str:
        raise KeyboardInterrupt


class Ended(io.StringIO):
    """Typing Ctrl-D."""


@pytest.mark.xfail(raises=(EOFError, pytest.fail.Exception), strict=True, reason="#7")
@pytest.mark.parametrize("options", [[], ["--venue", "Beach"]], ids=["menu", "suggestion"])
@pytest.mark.parametrize("keyboard", [Ended, Interrupted], ids=["Ctrl-D", "Ctrl-C"])
def test_leaving_from_the_keyboard_is_not_an_error(app: App, options: list[str], keyboard: type[io.StringIO]) -> None:
    app.outfits("Beach")
    before = app.saved

    try:
        app.run(*options, keyboard=keyboard())
    except KeyboardInterrupt:
        pytest.fail("Ctrl-C reached the user as a Python error")

    assert app.saved == before


@pytest.mark.xfail(raises=AssertionError, strict=True, reason="#8")
def test_file_from_a_newer_version_is_not_overwritten(app: App) -> None:
    assert app.state_file is not None
    newer = '{"schema_version": 99, "venues": {}, "wishlist": []}'
    app.state_file.write_text(newer, encoding="utf-8")

    app.run("--reset", "Beach")

    assert app.state_file.read_text(encoding="utf-8") == newer
