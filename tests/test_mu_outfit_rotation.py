import sys
from pathlib import Path

import pytest

import mu_outfit_rotation as rotation


def test_new_cycle_preserves_outfit_order() -> None:
    outfits = ["First", "Second", "Third"]

    cycle = rotation.new_cycle(outfits)

    assert cycle == outfits
    assert cycle is not outfits


def test_yes_marks_first_outfit_as_worn(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    state = rotation.RotationState()
    state_path = tmp_path / "state.json"

    def answer_yes(_prompt: str) -> str:
        return "y"

    monkeypatch.setattr("builtins.input", answer_yes)

    accepted = rotation.recommend_tracked(
        state,
        state_path,
        "Charrbucks",
    )

    assert accepted is True
    assert state_path.exists()

    progress = state.venues["Charrbucks"]

    assert progress.worn == ["Gingham Tide"]
    assert progress.remaining[0] == "Azure Aperitivo"

    saved_state = rotation.load_state(state_path)

    assert saved_state.venues["Charrbucks"].worn == ["Gingham Tide"]


def test_no_does_not_mark_outfit_as_worn(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    state = rotation.RotationState()
    state_path = tmp_path / "state.json"

    def answer_no(_prompt: str) -> str:
        return "n"

    monkeypatch.setattr("builtins.input", answer_no)

    accepted = rotation.recommend_tracked(
        state,
        state_path,
        "Charrbucks",
    )

    assert accepted is False

    progress = state.venues["Charrbucks"]

    assert progress.worn == []
    assert progress.remaining[0] == "Gingham Tide"
    assert not state_path.exists()


def test_no_returns_to_venue_menu(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    answers = iter(
        [
            "2",  # Charrbucks
            "n",  # Do not mark Gingham Tide worn
            "q",  # Quit after returning to the menu
        ]
    )

    def next_answer(_prompt: str) -> str:
        return next(answers)

    monkeypatch.setattr("builtins.input", next_answer)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "mu_outfit_rotation.py",
            "--state-file",
            str(tmp_path / "state.json"),
        ],
    )

    result = rotation.main()
    output = capsys.readouterr().out

    assert result == 0
    assert output.count("Mu Outfit Rotation") == 2
    assert "returning to the venue menu" in output


def test_reset_restores_original_order(tmp_path: Path) -> None:
    state = rotation.RotationState()
    state_path = tmp_path / "state.json"

    progress = rotation.venue_state(state, "Charrbucks")
    first = progress.remaining.pop(0)
    progress.worn.append(first)

    rotation.reset_venue(state, state_path, "Charrbucks")

    reset_progress = state.venues["Charrbucks"]

    assert reset_progress.worn == []
    assert reset_progress.remaining == rotation.VENUE_POOLS["Charrbucks"]
    assert reset_progress.remaining[0] == "Gingham Tide"


def test_completed_cycle_restarts_in_original_order() -> None:
    pool = rotation.VENUE_POOLS["Charrbucks"]
    progress = rotation.VenueProgress(
        cycle=1,
        remaining=[],
        worn=pool.copy(),
        last_worn=pool[-1],
    )

    rotation.start_next_cycle(progress, pool)

    assert progress.cycle == 2
    assert progress.worn == []
    assert progress.remaining == pool
    assert progress.remaining[0] == "Gingham Tide"
