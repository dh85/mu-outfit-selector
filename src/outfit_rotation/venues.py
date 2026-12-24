"""The venues, and when their outfits are in season."""

from collections.abc import Iterator, Mapping, Set
from datetime import date

from outfit_rotation.outfits import SEASONAL_OUTFITS, VENUE_POOLS
from outfit_rotation.rotation import Rotation, VenueProgress

# The venue that offers seasonal outfits all year.
ALWAYS_IN_SEASON = "Christmas Party"


class Venue:
    """A place or occasion with its own set of outfits."""

    def __init__(self, name: str, outfits: Set[str], *, seasonal: Set[str]) -> None:
        self.name = name
        self._outfits = outfits
        self._seasonal = seasonal

    def rotation(self, saved: VenueProgress, *, on: date) -> Rotation:
        """Return this venue's rotation, continuing from its saved progress."""
        everything_in_season = on.month == 12 or self.name == ALWAYS_IN_SEASON
        in_season = self._outfits if everything_in_season else self._outfits - self._seasonal
        return Rotation(saved, outfits=self._outfits, in_season=in_season)


class Venues:
    """Every venue in menu order, with All last."""

    def __init__(self, pools: Mapping[str, Set[str]], *, seasonal: Set[str]) -> None:
        everything = frozenset[str]().union(*pools.values())
        self._venues = [
            Venue(name, outfits, seasonal=seasonal) for name, outfits in {**pools, "All": everything}.items()
        ]

    def __iter__(self) -> Iterator[Venue]:
        return iter(self._venues)

    def find(self, name: str) -> Venue | None:
        """Return the venue with this name, ignoring capitals."""
        return next((venue for venue in self if venue.name.lower() == name.lower()), None)


VENUES = Venues(VENUE_POOLS, seasonal=SEASONAL_OUTFITS)
