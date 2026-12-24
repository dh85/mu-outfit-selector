"""Tests must never touch the user's real state file."""

import subprocess
import sys
from pathlib import Path

import pytest
from support import App


def test_default_state_file_is_temporary(isolated_state: Path) -> None:
    App().run("--reset-all")

    assert isolated_state.exists()


def test_fallback_state_file_is_temporary(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("OUTFIT_STATE_FILE")

    App().run("--reset-all")

    assert len(list(tmp_path.rglob("state.json"))) == 1


def test_child_process_writes_to_temporary_state_file(isolated_state: Path) -> None:
    command = [sys.executable, "-m", "outfit_rotation", "--reset", "Beach"]
    subprocess.run(command, check=True, capture_output=True)
    assert isolated_state.exists()
