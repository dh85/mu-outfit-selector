"""Expected behaviour that the app doesn't have yet.

Each test fails today, and starts to fail the suite once its bug is fixed. Remove the mark as part of the fix.
"""

import io
from pathlib import Path

import pytest
from support import App


@pytest.mark.xfail(raises=AssertionError, strict=True, reason="#19")
def test_outfits_worn_in_another_window_are_kept(app: App) -> None:
    class OtherWindow(io.StringIO):
        """A keyboard whose user wears a Rock outfit in another window before answering."""

        def readline(self, size: int = -1, /) -> str:
            if self.tell() == 0:
                app.run("--venue", "Rock", typed=["y"])
            return super().readline(size)

    app.run(keyboard=OtherWindow("Beach\ny\n"))

    assert app.venues.keys() == {"Rock", "Beach"}


@pytest.mark.xfail(raises=AssertionError, strict=True, reason="#20")
def test_file_that_cannot_be_opened_is_not_overwritten(app: App) -> None:
    original = '{"venues": {"Rock": {"cycle": 9}}}'
    app.write(original)
    app.state_file.chmod(0o000)

    app.run("--reset", "Beach")

    app.state_file.chmod(0o600)
    assert app.state_file.read_text(encoding="utf-8") == original


@pytest.mark.xfail(raises=OSError, strict=True, reason="#21")
def test_failing_to_save_is_explained(tmp_path: Path) -> None:
    (tmp_path / "file").touch()
    app = App(tmp_path / "file" / "state.json")

    result = app.run("--reset", "Beach")

    assert result.exit_status == 1
    assert str(app.state_file) in result.errors
