"""The menu's rules, with made-up venues and items."""

import sys

import pytest
from support import TypedAnswers

from outfit_rotation.menu import Item, Menu, confirm
from outfit_rotation.venues import Venue, Venues

VENUES = Venues({"Gym": {"Shorts"}, "Opera": {"Cape"}}, seasonal=set())


class Visitor:
    """Someone using a menu, and what their choices did."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self._monkeypatch = monkeypatch
        self.done: list[str] = []

    def types(self, *answers: str) -> TypedAnswers:
        keyboard = TypedAnswers("".join(f"{answer}\n" for answer in answers))
        self._monkeypatch.setattr(sys, "stdin", keyboard)
        return keyboard

    def uses(self, menu: Menu, *answers: str) -> list[str]:
        """Open the menu and return what was done. Fails unless the menu closes after the last answer."""
        keyboard = self.types(*answers)
        menu.run()
        assert keyboard.read() == "", "the menu closed without reading every answer"
        return self.done

    def dance(self) -> None:
        self.done.append("dance")

    def visit(self, venue: Venue) -> bool:
        """Visiting the opera closes the menu."""
        self.done.append(venue.name)
        return venue.name == "Opera"


@pytest.fixture
def visitor(monkeypatch: pytest.MonkeyPatch) -> Visitor:
    return Visitor(monkeypatch)


@pytest.fixture
def menu(visitor: Visitor) -> Menu:
    return Menu(
        "Going out",
        prompt="Where",
        venues=VENUES,
        on_venue=visitor.visit,
        items=[Item("d", "Dance", visitor.dance, word="dance")],
        leave="q. Quit",
    )


def test_menu_stays_open_until_a_choice_closes_it(visitor: Visitor, menu: Menu) -> None:
    assert visitor.uses(menu, "Gym", "d", "2") == ["Gym", "dance", "Opera"]


@pytest.mark.parametrize("answer", ["q", "quit", "exit", "b", "back"])
def test_leaving_does_nothing(visitor: Visitor, menu: Menu, answer: str) -> None:
    assert visitor.uses(menu, answer) == []


@pytest.mark.parametrize("answer", ["d", "D", "dance", " Dance "])
def test_choosing_an_item(visitor: Visitor, menu: Menu, answer: str) -> None:
    assert visitor.uses(menu, answer, "q") == ["dance"]


@pytest.mark.parametrize("answer", ["1", "gym", " GYM "])
def test_choosing_a_venue(visitor: Visitor, menu: Menu, answer: str) -> None:
    assert visitor.uses(menu, answer, "q") == ["Gym"]


@pytest.mark.parametrize("answer", ["", "0", "4", "x", "none"])
def test_unlisted_answer_asks_again(visitor: Visitor, menu: Menu, answer: str) -> None:
    assert visitor.uses(menu, answer, "2") == ["Opera"]


@pytest.mark.parametrize(
    ("answer", "agreed"), [("y", True), (" YES ", True), ("", False), ("n", False), ("yep", False)]
)
def test_confirming(visitor: Visitor, answer: str, agreed: bool) -> None:
    visitor.types(answer)

    assert confirm("Go out?") is agreed
