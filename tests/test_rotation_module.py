"""The rules for one venue's rotation, tested on the module itself with made-up outfits."""

from collections.abc import Set

import pytest
from hypothesis import given
from hypothesis import strategies as st

from outfit_rotation.rotation import Rotation, Status, VenueProgress

OUTFITS = {"apron", "Boots", "cape", "Dress"}


def rotation_from(saved: VenueProgress, *, out_of_season: Set[str] = frozenset()) -> Rotation:
    return Rotation(saved, outfits=OUTFITS, in_season=OUTFITS - out_of_season)


def test_new_rotation_has_every_outfit_unworn_in_alphabetical_order_ignoring_capitals() -> None:
    rotation = rotation_from(VenueProgress())

    assert rotation.saved == VenueProgress(cycle=1, remaining=("apron", "Boots", "cape", "Dress"))


def test_history_is_repaired_to_match_the_venues_outfits() -> None:
    saved = VenueProgress(
        cycle=3,
        worn=("cape", "gone", "cape"),
        remaining=("Dress", "cape", "also gone", "Dress"),
        last_worn="cape",
    )

    rotation = rotation_from(saved)

    # Outfits new to the venue follow the ones already waiting.
    assert rotation.saved == VenueProgress(
        cycle=3, worn=("cape",), remaining=("Dress", "apron", "Boots"), last_worn="cape"
    )


def test_status_counts_only_outfits_in_season() -> None:
    saved = VenueProgress(cycle=2, worn=("apron", "cape"), remaining=("Boots", "Dress"))

    rotation = rotation_from(saved, out_of_season={"cape"})

    assert rotation.status == Status(cycle=2, worn=1, remaining=2, total=3)
    # The outfit out of season keeps its history.
    assert rotation.saved == saved


def test_draw_offers_each_unworn_outfit_in_season_once() -> None:
    saved = VenueProgress(worn=("apron",), remaining=("Boots", "cape", "Dress"))

    draw = rotation_from(saved, out_of_season={"cape"}).draw()

    assert sorted(draw.outfits) == ["Boots", "Dress"]


def test_draw_order_is_random() -> None:
    rotation = rotation_from(VenueProgress())

    # By chance alone, all 60 draws of 4 outfits would match about once in 10^81 tries.
    assert len({rotation.draw().outfits for _ in range(60)}) > 1


def test_wearing_an_outfit_gives_a_new_rotation_and_leaves_the_old_one_unchanged() -> None:
    saved = VenueProgress(cycle=2, worn=("cape",), remaining=("Dress", "apron", "Boots"), last_worn="cape")
    rotation = rotation_from(saved)

    after = rotation.draw().wear("apron")

    assert after.saved == VenueProgress(
        cycle=2, worn=("cape", "apron"), remaining=("Dress", "Boots"), last_worn="apron"
    )
    assert after.status == Status(cycle=2, worn=2, remaining=2, total=4)
    assert rotation.saved == saved


def test_draw_after_a_finished_cycle_comes_from_the_next_one() -> None:
    # Dress is unworn but out of season, so the cycle is finished without it.
    saved = VenueProgress(cycle=3, worn=("cape", "apron", "Boots"), remaining=("Dress",), last_worn="Boots")
    rotation = rotation_from(saved, out_of_season={"Dress"})

    draw = rotation.draw()

    assert draw.starts_new_cycle
    assert draw.status == Status(cycle=4, worn=0, remaining=3, total=3)
    assert sorted(draw.outfits) == ["Boots", "apron", "cape"]
    # Only wearing an outfit starts the next cycle.
    assert rotation.status == Status(cycle=3, worn=3, remaining=0, total=3)
    assert draw.wear("cape").saved == VenueProgress(
        cycle=4, worn=("cape",), remaining=("apron", "Boots", "Dress"), last_worn="cape"
    )


def test_draw_within_a_cycle_does_not_start_a_new_one() -> None:
    draw = rotation_from(VenueProgress(cycle=3, worn=("cape",))).draw()

    assert not draw.starts_new_cycle
    assert draw.status == Status(cycle=3, worn=1, remaining=3, total=4)


def test_new_cycle_offers_the_outfit_worn_last_after_all_the_others() -> None:
    rotation = rotation_from(VenueProgress(worn=("apron", "Boots", "Dress", "cape"), last_worn="cape"))

    # By chance alone, all 60 draws would end this way about once in 10^36 tries.
    assert {rotation.draw().outfits[-1] for _ in range(60)} == {"cape"}


@pytest.mark.parametrize("outfit", ["cape", "Dress", "unknown"], ids=["worn", "out of season", "unknown"])
def test_only_outfits_in_the_draw_can_be_worn(outfit: str) -> None:
    draw = rotation_from(VenueProgress(worn=("cape",)), out_of_season={"Dress"}).draw()

    with pytest.raises(ValueError, match=outfit):
        draw.wear(outfit)


def test_reset_makes_every_outfit_unworn_and_keeps_the_cycle_number() -> None:
    saved = VenueProgress(cycle=7, worn=("cape", "Dress"), remaining=("Boots", "apron"), last_worn="Dress")

    assert rotation_from(saved).reset().saved == VenueProgress(cycle=7, remaining=("apron", "Boots", "cape", "Dress"))


@given(st.lists(st.sets(st.sampled_from(sorted(OUTFITS)), max_size=3)))
def test_no_outfit_repeats_within_a_cycle_whatever_is_in_season(out_of_season_each_time: list[set[str]]) -> None:
    saved = VenueProgress()
    worn_by_cycle: dict[int, list[str]] = {}

    for out_of_season in out_of_season_each_time:
        draw = rotation_from(saved, out_of_season=out_of_season).draw()
        outfit = draw.outfits[0]
        assert outfit not in out_of_season
        assert outfit not in worn_by_cycle.setdefault(draw.status.cycle, [])
        worn_by_cycle[draw.status.cycle].append(outfit)
        saved = draw.wear(outfit).saved
        assert sorted(saved.worn + saved.remaining) == sorted(OUTFITS)


class TestWearingAfterTheRotationHasMovedOn:
    """The outfit was suggested before another window changed the venue's history."""

    def test_outfits_worn_since_the_draw_are_kept(self) -> None:
        draw = rotation_from(VenueProgress()).draw()
        latest = rotation_from(VenueProgress(worn=("cape",), last_worn="cape"))

        assert draw.wear("apron", latest=latest).saved == VenueProgress(
            worn=("cape", "apron"), remaining=("Boots", "Dress"), last_worn="apron"
        )

    def test_outfit_already_worn_in_the_same_cycle_is_not_worn_twice(self) -> None:
        draw = rotation_from(VenueProgress(worn=("Boots", "cape", "Dress"))).draw()
        latest = rotation_from(VenueProgress(worn=("Boots", "cape", "Dress", "apron"), last_worn="apron"))

        assert draw.wear("apron", latest=latest).saved == latest.saved

    def test_next_cycle_starts_only_once(self) -> None:
        draw = rotation_from(VenueProgress(cycle=3, worn=("apron", "Boots", "cape", "Dress"))).draw()
        latest = rotation_from(VenueProgress(cycle=4, worn=("cape",), last_worn="cape"))

        assert draw.wear("apron", latest=latest).saved == VenueProgress(
            cycle=4, worn=("cape", "apron"), remaining=("Boots", "Dress"), last_worn="apron"
        )

    def test_cycle_finished_since_the_draw_is_followed_by_the_next(self) -> None:
        # Another window reset the venue, then wore everything in what is now an earlier cycle.
        draw = rotation_from(VenueProgress(cycle=3)).draw()
        latest = rotation_from(VenueProgress(cycle=1, worn=("apron", "Boots", "cape", "Dress"), last_worn="Dress"))

        assert draw.wear("apron", latest=latest).saved == VenueProgress(
            cycle=2, worn=("apron",), remaining=("Boots", "cape", "Dress"), last_worn="apron"
        )


class TestWearingAfterTheSeasonHasChanged:
    """The outfit was suggested just before midnight and worn just after. The season it was suggested in applies."""

    def test_promised_cycle_starts_when_more_outfits_come_into_season(self) -> None:
        saved = VenueProgress(cycle=3, worn=("apron", "Boots", "cape"), remaining=("Dress",), last_worn="cape")
        draw = rotation_from(saved, out_of_season={"Dress"}).draw()

        after = draw.wear("apron", latest=rotation_from(saved))

        assert after.saved == VenueProgress(
            cycle=4, worn=("apron",), remaining=("Boots", "cape", "Dress"), last_worn="apron"
        )
        assert after.status == Status(cycle=4, worn=1, remaining=2, total=3)

    def test_current_cycle_goes_on_when_its_last_outfits_go_out_of_season(self) -> None:
        saved = VenueProgress(cycle=3, worn=("apron", "Boots"), remaining=("cape", "Dress"), last_worn="Boots")
        draw = rotation_from(saved).draw()

        after = draw.wear("Dress", latest=rotation_from(saved, out_of_season={"cape", "Dress"}))

        assert after.saved == VenueProgress(
            cycle=3, worn=("apron", "Boots", "Dress"), remaining=("cape",), last_worn="Dress"
        )
