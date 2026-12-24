"""The no-repeat rules for one venue's outfits."""

import random
from collections.abc import Set
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class VenueProgress:
    """One venue's worn history, as it is saved."""

    cycle: int = 1
    remaining: tuple[str, ...] = ()
    worn: tuple[str, ...] = ()
    last_worn: str | None = None


@dataclass(frozen=True)
class Status:
    """How far through its current cycle a venue is, counting only outfits in season."""

    cycle: int
    worn: int
    remaining: int
    total: int


@dataclass(frozen=True)
class Draw:
    """A venue's unworn outfits in season, in the order to suggest them."""

    outfits: tuple[str, ...]
    starts_new_cycle: bool
    _rotation: Rotation

    @property
    def status(self) -> Status:
        return self._rotation.status

    def wear(self, outfit: str, *, latest: Rotation | None = None) -> Rotation:
        """Return the rotation with this outfit worn, starting the new cycle if this draw comes from one.

        Pass the latest rotation if it may have changed since this draw, to keep what has been worn since.
        The season stays as it was for this draw, even if the latest rotation is from after midnight.
        """
        if outfit not in self.outfits:
            raise ValueError(f"{outfit!r} is not in this draw")
        current = self._rotation._with_saved(latest.saved) if latest else self._rotation
        return current._with_worn(outfit, self.status.cycle)


class Rotation:
    """One venue's ongoing series of cycles. It never changes: wearing or resetting gives a new one."""

    def __init__(self, saved: VenueProgress, *, outfits: Set[str], in_season: Set[str]) -> None:
        worn = tuple(name for name in dict.fromkeys(saved.worn) if name in outfits)
        waiting = tuple(name for name in dict.fromkeys(saved.remaining) if name in outfits and name not in worn)
        # Outfits new to the venue join the current cycle rather than waiting for the next one.
        added = sorted(outfits - {*worn, *waiting}, key=str.casefold)
        self.saved = replace(saved, worn=worn, remaining=(*waiting, *added))
        self._outfits = frozenset(outfits)
        self._in_season = frozenset(in_season)

    @property
    def status(self) -> Status:
        return Status(
            cycle=self.saved.cycle,
            worn=len(self._in_season.intersection(self.saved.worn)),
            remaining=len(self._in_season.intersection(self.saved.remaining)),
            total=len(self._in_season),
        )

    def draw(self) -> Draw:
        """Suggest from this cycle or, once it is finished, from the next."""
        source = self._ready_to_wear()
        outfits = [name for name in source.saved.remaining if name in self._in_season]
        random.SystemRandom().shuffle(outfits)
        # Avoid wearing the same outfit twice in a row when a new cycle starts.
        outfits.sort(key=lambda name: name == self.saved.last_worn)
        return Draw(tuple(outfits), source is not self, source)

    def reset(self) -> Rotation:
        """Return the rotation with nothing worn, still in the same cycle."""
        return self._with_saved(VenueProgress(cycle=self.saved.cycle))

    def _ready_to_wear(self) -> Rotation:
        """Return this rotation or, if its cycle is finished, one at the start of the next cycle."""
        if self.status.remaining:
            return self
        return self._with_saved(VenueProgress(cycle=self.saved.cycle + 1))

    def _with_worn(self, outfit: str, cycle: int) -> Rotation:
        if cycle == self.saved.cycle and outfit in self.saved.worn:
            return self
        current = self._ready_to_wear().saved
        # Creating a rotation removes worn outfits from the remaining ones.
        return self._with_saved(replace(current, worn=(*current.worn, outfit), last_worn=outfit))

    def _with_saved(self, saved: VenueProgress) -> Rotation:
        return Rotation(saved, outfits=self._outfits, in_season=self._in_season)
