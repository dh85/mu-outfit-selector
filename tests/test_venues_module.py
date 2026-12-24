"""The rules for venues and their outfits, tested on the module itself with made-up outfits."""

from datetime import date

import pytest

from outfit_rotation.rotation import Rotation, VenueProgress
from outfit_rotation.venues import Venues

POOLS = {"Pub": {"apron", "Boots"}, "Christmas Party": {"Boots", "tinsel"}, "Gig": {"cape", "tinsel"}}
DECEMBER = date(2026, 12, 5)


def made_up_venues() -> Venues:
    # Built during each test, because mutation testing can't link code that runs on import to a test.
    return Venues(POOLS, seasonal={"tinsel"})


def rotation_for(name: str, saved: VenueProgress | None = None, *, on: date = DECEMBER) -> Rotation:
    venue = made_up_venues().find(name)
    assert venue
    return venue.rotation(saved or VenueProgress(), on=on)


def test_venues_keep_their_order_and_all_comes_last() -> None:
    assert [venue.name for venue in made_up_venues()] == ["Pub", "Christmas Party", "Gig", "All"]


@pytest.mark.parametrize("typed", ["Christmas Party", "christmas party", "CHRISTMAS PARTY"])
def test_find_ignores_capitals(typed: str) -> None:
    venue = made_up_venues().find(typed)

    assert venue
    assert venue.name == "Christmas Party"


@pytest.mark.parametrize("typed", ["Library", "Christmas", " Pub ", ""])
def test_find_gives_nothing_unless_the_whole_name_matches(typed: str) -> None:
    assert made_up_venues().find(typed) is None


def test_rotation_has_the_venues_own_outfits() -> None:
    assert rotation_for("Pub").saved.remaining == ("apron", "Boots")


def test_all_has_every_outfit_once() -> None:
    assert rotation_for("All").saved.remaining == ("apron", "Boots", "cape", "tinsel")


@pytest.mark.parametrize("name", ["Gig", "All"])
@pytest.mark.parametrize("month", range(1, 13))
def test_seasonal_outfits_are_offered_only_in_december(name: str, month: int) -> None:
    draw = rotation_for(name, on=date(2026, month, 15)).draw()

    assert "cape" in draw.outfits
    assert ("tinsel" in draw.outfits) == (month == 12)


@pytest.mark.parametrize("month", range(1, 13))
def test_christmas_party_offers_seasonal_outfits_all_year(month: int) -> None:
    assert sorted(rotation_for("Christmas Party", on=date(2026, month, 15)).draw().outfits) == ["Boots", "tinsel"]


def test_outfit_out_of_season_keeps_its_worn_history() -> None:
    saved = VenueProgress(cycle=2, worn=("tinsel",), remaining=("cape",), last_worn="tinsel")

    rotation = rotation_for("Gig", saved, on=date(2026, 11, 30))

    assert rotation.saved == saved
    assert rotation.status.worn == 0
