"""Expected behaviour that the app doesn't have yet.

Each test fails today, and starts to fail the suite once its bug is fixed. Remove the mark as part of the fix.
"""

import pytest
from support import App


@pytest.mark.xfail(raises=AssertionError, strict=True, reason="#8")
def test_file_from_a_newer_version_is_not_overwritten(app: App) -> None:
    newer = '{"schema_version": 99, "venues": {}, "wishlist": []}'
    app.write(newer)

    app.run("--reset", "Beach")

    assert app.state_file.read_text(encoding="utf-8") == newer
