import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from support import App


@pytest.fixture(autouse=True)
def isolated_state(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """Keep every test, and any process it starts, away from the real state file."""
    state_file = tmp_path / "state.json"
    monkeypatch.setenv("OUTFIT_STATE_FILE", str(state_file))
    # Tests that unset OUTFIT_STATE_FILE fall back to these.
    for variable in ("XDG_STATE_HOME", "LOCALAPPDATA", "HOME", "USERPROFILE"):
        monkeypatch.setenv(variable, str(tmp_path))
    return state_file


@pytest.fixture
def app(isolated_state: Path) -> App:
    return App(isolated_state)


@pytest.fixture
def tokyo() -> Iterator[None]:
    """Put the user nine hours ahead of UTC."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("TZ", "Asia/Tokyo")
        time.tzset()
        yield
    time.tzset()
