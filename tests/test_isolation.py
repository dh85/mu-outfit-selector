import subprocess
import sys
from pathlib import Path

import pytest

from outfit_rotation.outfit_rotation import default_state_path


def test_default_state_file_is_temporary(isolated_state: Path) -> None:
    assert default_state_path() == isolated_state


def test_fallback_state_file_is_temporary(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("OUTFIT_STATE_FILE")
    assert default_state_path().is_relative_to(tmp_path)

    monkeypatch.delenv("XDG_STATE_HOME")
    monkeypatch.delenv("LOCALAPPDATA")
    assert default_state_path().is_relative_to(tmp_path)


def test_child_process_writes_to_temporary_state_file(isolated_state: Path) -> None:
    command = [sys.executable, "-m", "outfit_rotation", "--reset", "Beach"]
    subprocess.run(command, check=True, capture_output=True)
    assert isolated_state.exists()
