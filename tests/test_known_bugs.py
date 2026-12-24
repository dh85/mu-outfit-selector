"""Expected behaviour that the app doesn't have yet.

Each test fails today, and starts to fail the suite once its bug is fixed. Remove the mark as part of the fix.
"""

import io

import pytest
from support import App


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
    app.run("--reset", "Beach")
    before = app.saved

    try:
        app.run(*options, keyboard=keyboard())
    except KeyboardInterrupt:
        pytest.fail("Ctrl-C reached the user as a Python error")

    assert app.saved == before


@pytest.mark.xfail(raises=AssertionError, strict=True, reason="#8")
def test_file_from_a_newer_version_is_not_overwritten(app: App) -> None:
    newer = '{"schema_version": 99, "venues": {}, "wishlist": []}'
    app.write(newer)

    app.run("--reset", "Beach")

    assert app.state_file.read_text(encoding="utf-8") == newer
