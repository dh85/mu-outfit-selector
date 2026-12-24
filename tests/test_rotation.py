"""Suggesting outfits, marking them worn, and moving from one cycle to the next."""

import pytest
from support import DECEMBER, App, outfits_for, progress


@pytest.mark.parametrize("answer", ["y", "Y", "yes", " YES ", ""])
def test_confirming_marks_the_suggested_outfit_worn(app: App, answer: str) -> None:
    outfits = outfits_for("Beach")

    result = app.run("--venue", "Beach", typed=[answer])

    [suggested] = result.suggestions
    beach = app.venues["Beach"]
    assert result.exit_status == 0
    assert beach["worn"] == [suggested]
    assert beach["last_worn"] == suggested
    assert beach["remaining"] == [outfit for outfit in outfits if outfit != suggested]
    assert beach["cycle"] == 1


@pytest.mark.parametrize("answer", ["b", "B", "back", "n", "no", " No "])
def test_going_back_saves_nothing(app: App, answer: str) -> None:
    result = app.run("--venue", "Beach", typed=[answer])

    assert result.exit_status == 0
    assert len(result.suggestions) == 1
    assert not app.state_file.exists()


@pytest.mark.parametrize("answer", ["s", "S", "skip", " Skip "])
def test_skipping_suggests_a_different_outfit_and_leaves_the_first_unworn(app: App, answer: str) -> None:
    result = app.run("--venue", "Beach", typed=[answer, "y"])

    skipped, accepted = result.suggestions
    assert skipped != accepted
    assert app.venues["Beach"]["worn"] == [accepted]
    assert skipped in app.venues["Beach"]["remaining"]


def test_unrecognised_answer_asks_again_about_the_same_outfit(app: App) -> None:
    result = app.run("--venue", "Beach", typed=["maybe", "q", "y"])

    [suggested] = result.suggestions
    assert app.venues["Beach"]["worn"] == [suggested]


def test_skipping_everything_offers_each_unworn_outfit_once_and_saves_nothing(app: App) -> None:
    outfits = outfits_for("Beach")
    worn, unworn = outfits[:4], outfits[4:]
    app.save(Beach=progress(worn=worn, remaining=unworn))
    before = app.saved

    result = app.run("--venue", "Beach", typed=["s"] * len(unworn))

    assert sorted(result.suggestions) == sorted(unworn)
    assert app.saved == before
    assert result.exit_status == 0


def test_skipped_outfits_are_offered_again_next_time(app: App) -> None:
    outfits = outfits_for("Beach")
    app.save(Beach=progress(worn=outfits[1:], remaining=outfits[:1]))

    assert app.run("--venue", "Beach", typed=["s"]).suggestions == outfits[:1]
    assert app.run("--venue", "Beach", typed=["y"]).suggestions == outfits[:1]


def test_draw_order_is_random(app: App) -> None:
    # With 12 outfits, 40 identical first suggestions by chance is a 1 in 10^42 event.
    first_suggestions = {app.run("--venue", "Beach", typed=["b"]).suggestions[0] for _ in range(40)}

    assert len(first_suggestions) > 1


def test_wearing_a_whole_cycle_never_repeats_an_outfit(app: App) -> None:
    outfits = outfits_for("Beach")

    worn = [app.run("--venue", "Beach", typed=["y"]).suggestions[0] for _ in outfits]

    assert sorted(worn) == sorted(outfits)
    assert app.venues["Beach"]["worn"] == worn
    assert app.venues["Beach"]["remaining"] == []
    assert app.venues["Beach"]["cycle"] == 1


def test_wearing_after_a_finished_cycle_starts_the_next_one(app: App) -> None:
    outfits = outfits_for("Beach")
    app.save(Beach=progress(cycle=3, worn=outfits, remaining=[], last_worn=outfits[0]))

    [suggested] = app.run("--venue", "Beach", typed=["y"]).suggestions

    assert app.venues["Beach"] == progress(
        cycle=4,
        worn=[suggested],
        remaining=[outfit for outfit in outfits if outfit != suggested],
        last_worn=suggested,
    )


def test_new_cycle_offers_the_last_worn_outfit_after_all_the_others(app: App) -> None:
    outfits = outfits_for("Beach")
    app.save(Beach=progress(worn=outfits, remaining=[], last_worn=outfits[3]))

    # By chance alone, all 20 draws would end this way about once in 10^21 tries.
    for _ in range(20):
        suggestions = app.run("--venue", "Beach", typed=["s"] * len(outfits)).suggestions
        assert suggestions[-1] == outfits[3]
        assert sorted(suggestions) == sorted(outfits)


def test_going_back_does_not_start_the_next_cycle(app: App) -> None:
    outfits = outfits_for("Beach")
    app.save(Beach=progress(cycle=3, worn=outfits, remaining=[]))

    # Within one session, looking at the next cycle and backing out must not count as starting it.
    result = app.run(typed=["Beach", "b", "Beach", "b", "s", "q"])

    assert app.venues["Beach"]["cycle"] == 3
    assert len(result.suggestions) == 2
    assert result.progress["Beach"].cycle == 3
    assert result.progress["Beach"].remaining == 0


def test_wearing_an_outfit_for_one_venue_leaves_it_unworn_everywhere_else(app: App) -> None:
    outfit = next(outfit for outfit in outfits_for("Beach") if outfit in outfits_for("The Lake"))
    everything = {venue: outfits_for(venue) for venue in ("All", "Beach", "The Lake")}
    beach = [other for other in everything["Beach"] if other != outfit]
    app.save(Beach=progress(worn=beach, remaining=[outfit]))

    app.run("--venue", "Beach", typed=["y"])
    after = app.run("--status", on=DECEMBER).progress

    assert after["Beach"].remaining == 0
    assert after["The Lake"].remaining == len(everything["The Lake"])
    assert after["All"].remaining == len(everything["All"])


def test_wearing_an_outfit_for_all_leaves_it_unworn_at_its_venues(app: App) -> None:
    app.run("--venue", "All", typed=["y"])

    after = app.run("--status").progress

    assert after.pop("All").worn == 1
    assert {venue.worn for venue in after.values()} == {0}


def test_all_contains_every_other_venues_outfits(app: App) -> None:
    venues = list(app.run("--status").progress)
    pools = {venue: set(outfits_for(venue)) for venue in venues}

    everything = pools.pop("All")

    assert everything == set().union(*pools.values())
    assert all(pools.values())
