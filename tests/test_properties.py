"""Rules that hold whatever the user does and whatever the state file says."""

import json
import tempfile
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

from hypothesis import example, given, settings
from hypothesis import strategies as st
from support import App, outfits_for, progress

VENUES = ("Beach", "Christmas Party")


@contextmanager
def new_app() -> Generator[App]:
    """A fresh state file for each example."""
    with tempfile.TemporaryDirectory() as folder:
        yield App(Path(folder) / "state.json")


@given(
    st.lists(
        st.tuples(st.sampled_from(["wear", "skip then wear", "back", "reset", "reset all"]), st.sampled_from(VENUES)),
        max_size=40,
    )
)
@settings(deadline=None)
def test_no_outfit_repeats_within_a_cycle(steps: list[tuple[str, str]]) -> None:
    with new_app() as app:
        pools = {venue: set(outfits_for(venue)) for venue in VENUES}
        app.run("--reset-all")
        worn: dict[str, list[str]] = {venue: [] for venue in VENUES}
        cycles = dict.fromkeys(VENUES, 1)

        for action, venue in steps:
            if action == "reset":
                app.run("--reset", venue)
                worn[venue] = []
            elif action == "reset all":
                app.run("--reset-all")
                worn = {name: [] for name in VENUES}
                cycles = dict.fromkeys(VENUES, 1)
            elif action == "back":
                app.run("--venue", venue, typed=["b"])
            else:
                finished = len(worn[venue]) == len(pools[venue])
                only_one_left = len(worn[venue]) == len(pools[venue]) - 1
                skip = action == "skip then wear" and not only_one_left
                chosen = app.run("--venue", venue, typed=["s", "y"] if skip else ["y"]).suggestions[-1]
                if finished:
                    cycles[venue] += 1
                    worn[venue] = []
                assert chosen in pools[venue]
                assert chosen not in worn[venue]
                worn[venue].append(chosen)

            status = app.run("--status").progress
            for name in VENUES:
                assert status[name].cycle == cycles[name]
                assert status[name].worn == len(worn[name])
                assert status[name].remaining == len(pools[name]) - len(worn[name])


@given(st.data())
@settings(deadline=None)
def test_any_saved_lists_are_repaired_without_losing_worn_outfits(data: st.DataObject) -> None:
    with new_app() as app:
        pool = outfits_for("Beach")
        names = st.lists(st.one_of(st.sampled_from(pool), st.text(max_size=5)), max_size=30)
        saved_worn, saved_remaining = data.draw(names), data.draw(names)
        already_worn = {name for name in saved_worn if name in pool}
        app.save(Beach=progress(worn=saved_worn, remaining=saved_remaining))

        [suggested] = app.run("--venue", "Beach", typed=["y"]).suggestions

        beach = app.venues["Beach"]
        expected = {suggested} if already_worn == set(pool) else already_worn | {suggested}
        assert suggested not in already_worn or already_worn == set(pool)
        assert set(beach["worn"]) == expected
        assert sorted(beach["worn"] + beach["remaining"]) == sorted(pool)


JSON = st.recursive(
    st.none() | st.booleans() | st.integers() | st.floats() | st.text(max_size=5),
    lambda inner: (
        st.lists(inner, max_size=4)
        | st.dictionaries(
            st.sampled_from(
                ["schema_version", "venues", "Beach", "Christmas", "cycle", "worn", "remaining", "last_worn"]
            ),
            inner,
            max_size=4,
        )
    ),
    max_leaves=15,
)


def is_from_a_newer_version(document: object) -> bool:
    # type() rather than isinstance(), because true and false aren't version numbers.
    return isinstance(document, dict) and type(version := document.get("schema_version")) is int and version > 1


@given(JSON)
@example({"schema_version": 2})
@settings(deadline=None)
def test_any_json_file_loads_or_is_backed_up_or_is_refused(document: object) -> None:
    with new_app() as app:
        original = json.dumps(document)
        app.write(original)

        result = app.run("--venue", "Rock", typed=["y"])

        backups = list(app.state_file.parent.glob("*.corrupt-*"))
        if is_from_a_newer_version(document):
            assert result.exit_status == 1
            assert app.state_file.read_text(encoding="utf-8") == original
            assert not backups
            return
        assert result.exit_status == 0
        assert len(app.venues["Rock"]["worn"]) == 1
        assert bool(backups) == bool(result.errors)
        assert all(backup.read_text(encoding="utf-8") == original for backup in backups)
