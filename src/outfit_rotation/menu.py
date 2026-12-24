"""Menus of venues and other items: showing them, choosing, confirming and asking again."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import partial

from outfit_rotation.venues import Venue, Venues

# What a choice does. It returns True to close the menu, or anything else to show it again.
type Action = Callable[[], bool | None]

# Every menu accepts all of these, whichever one it shows.
LEAVING = {"q", "quit", "exit", "b", "back"}


@dataclass(frozen=True)
class Item:
    """Something a menu offers besides its venues, chosen by its letter or, if it has one, its word."""

    letter: str
    label: str
    action: Action
    word: str | None = None


class Menu:
    """A numbered list of venues, followed by any other items and a way to leave."""

    def __init__(
        self,
        title: str,
        *,
        prompt: str,
        venues: Venues,
        on_venue: Callable[[Venue], bool | None],
        leave: str,
        items: Sequence[Item] = (),
    ) -> None:
        self._title = title
        self._prompt = prompt
        self._venues = venues
        self._on_venue = on_venue
        self._leave = leave
        self._items = items

    def run(self) -> None:
        """Show the menu and do what the user chooses, until they leave or a choice closes it."""
        while True:
            self._show()
            action = self._choose()
            if action is None or action():
                return

    def _show(self) -> None:
        print(f"\n{self._title}")
        print("=" * len(self._title))
        for number, venue in enumerate(self._venues, start=1):
            print(f"{number:>2}. {venue.name}")
        for item in self._items:
            print(f" {item.letter}. {item.label}")
        print(f" {self._leave}")

    def _choose(self) -> Action | None:
        """Ask until the answer is on the menu. Return what it does, or None to leave."""
        while True:
            answer = input(f"\n{self._prompt}: ").strip().lower()
            if answer in LEAVING:
                return None
            for item in self._items:
                if answer in {item.letter, item.word}:
                    return item.action
            if venue := self._venue(answer):
                return partial(self._on_venue, venue)
            print("Enter a listed number, venue name or menu letter.")

    def _venue(self, answer: str) -> Venue | None:
        venues = list(self._venues)
        if answer.isascii() and answer.isdigit() and 1 <= int(answer) <= len(venues):
            return venues[int(answer) - 1]
        return self._venues.find(answer)


def confirm(question: str) -> bool:
    """Ask a yes or no question. Anything but yes means no."""
    return input(f"{question} [y/N]: ").strip().lower() in {"y", "yes"}
