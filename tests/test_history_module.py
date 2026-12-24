"""Reading and saving worn history, tested on the module itself with real files."""

import tempfile
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from support import permissions

from outfit_rotation.history import CannotReadError, CannotSaveError, HistoryError, NewerVersionError, WornHistory
from outfit_rotation.rotation import VenueProgress

PUB = VenueProgress(cycle=3, worn=("Café Noir",), remaining=("Tweed", "Corduroy"), last_worn="Café Noir")
CLUB = VenueProgress(cycle=2, remaining=("Velvet",))


@pytest.fixture
def path(tmp_path: Path) -> Path:
    return tmp_path / "new folder" / "state.json"


@pytest.fixture
def unreadable_path(path: Path) -> Path:
    path.parent.mkdir()
    path.write_text("[]", encoding="utf-8")
    return path


def test_venue_with_no_history_is_blank_and_reading_it_saves_nothing(path: Path) -> None:
    assert WornHistory(path).progress("Pub") == VenueProgress()
    assert not path.parent.exists()


def test_recorded_progress_is_saved_straight_away(path: Path) -> None:
    history = WornHistory(path)
    history.record("Pub", PUB)
    history.record("Club", VenueProgress())
    history.record("Club", CLUB)

    for reader in (history, WornHistory(path)):
        assert reader.progress("Pub") == PUB
        assert reader.progress("Club") == CLUB


def test_progress_recorded_elsewhere_is_seen_and_kept(path: Path) -> None:
    history, elsewhere = WornHistory(path), WornHistory(path)

    elsewhere.record("Pub", PUB)
    assert history.progress("Pub") == PUB

    history.record("Club", CLUB)
    assert elsewhere.progress("Pub") == PUB
    assert elsewhere.progress("Club") == CLUB


def test_clearing_forgets_every_venue(path: Path) -> None:
    history = WornHistory(path)
    history.record("Pub", PUB)

    history.clear()

    for reader in (history, WornHistory(path)):
        assert reader.progress("Pub") == VenueProgress()


def test_failed_save_changes_nothing(path: Path) -> None:
    history = WornHistory(path)
    history.record("Pub", PUB)
    before = path.read_bytes()
    with permissions(path.parent, 0o500), pytest.raises(CannotSaveError):
        history.record("Pub", CLUB)

    assert history.progress("Pub") == PUB
    assert path.read_bytes() == before


def test_christmas_history_moves_to_christmas_party(path: Path) -> None:
    """The venue was renamed."""
    history = WornHistory(path)
    history.record("Christmas", PUB)
    moved = WornHistory(path)

    assert moved.progress("Christmas Party") == PUB
    assert moved.progress("Christmas") == VenueProgress()

    history.record("Christmas Party", CLUB)

    # Progress already saved under the new name wins.
    assert WornHistory(path).progress("Christmas Party") == CLUB


def test_unreadable_file_is_backed_up_and_reported(path: Path) -> None:
    path.parent.mkdir()
    path.write_text('{"venues": {"Pub": {"cycle": "1"}}}', encoding="utf-8")

    history = WornHistory(path)

    assert history.unreadable is not None
    assert history.unreadable.reason == "cycle for Pub must be an integer"
    assert history.unreadable.backup is not None
    assert history.unreadable.backup.read_bytes() == path.read_bytes()
    assert history.progress("Pub") == VenueProgress()


def test_readable_or_missing_file_reports_no_problem(path: Path) -> None:
    history = WornHistory(path)
    assert history.unreadable is None
    history.record("Pub", PUB)

    assert WornHistory(path).unreadable is None


def test_unreadable_file_that_cannot_be_backed_up_is_refused(unreadable_path: Path) -> None:
    with permissions(unreadable_path.parent, 0o500), pytest.raises(CannotReadError):
        WornHistory(unreadable_path)


@pytest.mark.parametrize(
    ("document", "error", "reason"),
    [
        ("[]", CannotReadError, "state must be an object"),
        ('{"schema_version": 2}', NewerVersionError, "schema_version is 2"),
    ],
)
def test_file_that_becomes_unusable_later_is_left_alone(
    path: Path, document: str, error: type[HistoryError], reason: str
) -> None:
    history = WornHistory(path)
    history.record("Pub", PUB)
    path.write_text(document, encoding="utf-8")

    for change in (lambda: history.record("Pub", CLUB), history.clear):
        with pytest.raises(error) as raised:
            change()
        assert (raised.value.path, raised.value.reason) == (path, reason)

    assert path.read_text(encoding="utf-8") == document


def test_first_save_replaces_an_unreadable_file(unreadable_path: Path) -> None:
    history = WornHistory(unreadable_path)

    history.record("Pub", PUB)

    assert history.unreadable is None
    assert history.progress("Pub") == PUB


def test_unreadable_file_replaced_elsewhere_is_read_again(unreadable_path: Path) -> None:
    history, elsewhere = WornHistory(unreadable_path), WornHistory(unreadable_path)

    elsewhere.record("Pub", PUB)
    assert history.progress("Pub") == PUB
    assert history.unreadable is None

    history.record("Club", CLUB)
    assert elsewhere.progress("Pub") == PUB
    assert elsewhere.progress("Club") == CLUB


def test_newer_file_that_replaces_an_unreadable_one_is_left_alone(unreadable_path: Path) -> None:
    history = WornHistory(unreadable_path)
    newer = '{"schema_version": 2}'
    unreadable_path.write_text(newer, encoding="utf-8")

    for change in (lambda: history.record("Pub", PUB), history.clear):
        with pytest.raises(NewerVersionError):
            change()

    assert unreadable_path.read_text(encoding="utf-8") == newer


def test_file_that_becomes_unreadable_again_is_left_alone(unreadable_path: Path) -> None:
    """Only the first unreadable file was backed up."""
    history = WornHistory(unreadable_path)
    WornHistory(unreadable_path).record("Pub", PUB)
    assert history.progress("Pub") == PUB
    unreadable_path.write_text("{bad", encoding="utf-8")

    with pytest.raises(CannotReadError):
        history.record("Pub", CLUB)

    assert unreadable_path.read_text(encoding="utf-8") == "{bad"


def test_file_from_a_newer_version_is_refused_and_left_alone(path: Path) -> None:
    path.parent.mkdir()
    # Newer formats may store venues in a way this version can't read.
    newer = '{"schema_version": 2, "venues": ["Pub"]}'
    path.write_text(newer, encoding="utf-8")

    with pytest.raises(NewerVersionError):
        WornHistory(path)

    assert [file.name for file in path.parent.iterdir()] == ["state.json"]
    assert path.read_text(encoding="utf-8") == newer


NAMES = st.text(max_size=5)
PROGRESS = st.builds(
    VenueProgress,
    cycle=st.integers(min_value=1),
    remaining=st.lists(NAMES).map(tuple),
    worn=st.lists(NAMES).map(tuple),
    last_worn=st.none() | NAMES,
)


@given(st.dictionaries(NAMES, PROGRESS))
@settings(deadline=None)
def test_any_progress_recorded_is_read_back_the_same(venues: dict[str, VenueProgress]) -> None:
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "state.json"
        history = WornHistory(path)
        for venue, progress in venues.items():
            history.record(venue, progress)

        reader = WornHistory(path)

        assert reader.unreadable is None
        assert {venue: reader.progress(venue) for venue in venues} == venues
