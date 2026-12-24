"""Moving around the menus."""

import io

import pytest
from support import App, outfits_for, progress, progress_through


@pytest.fixture
def worn_app(app: App) -> App:
    """Beach and Rock each have one worn outfit, in cycle 5."""
    beach, rock = outfits_for("Beach"), outfits_for("Rock")
    app.save(
        Beach=progress_through(beach, worn=beach[:1], cycle=5, last_worn=beach[0]),
        Rock=progress_through(rock, worn=rock[:1], cycle=5, last_worn=rock[0]),
    )
    return app


@pytest.mark.parametrize("answer", ["q", "Q", "quit", "exit", "b", "back", "  q  "])
def test_leaving_the_menu(app: App, answer: str) -> None:
    result = app.run(typed=[answer])

    assert result.exit_status == 0
    assert result.suggestions == []


def test_choosing_a_venue_by_number(app: App) -> None:
    venues = list(app.run("--status").progress)

    for number, venue in enumerate(venues, start=1):
        app.run(typed=[str(number), "y"])
        assert app.venues[venue]["worn"], f"{number} should choose {venue}"


@pytest.mark.parametrize("answer", ["The Lake", "the lake", " THE LAKE "])
def test_choosing_a_venue_by_name(app: App, answer: str) -> None:
    app.run(typed=[answer, "y"])

    assert len(app.venues["The Lake"]["worn"]) == 1


@pytest.mark.parametrize("answer", ["0", "10", "-1", "1.5", "²", "\uff11", "", "Nowhere", "Bea", "x"])
def test_unrecognised_choice_asks_again(app: App, answer: str) -> None:
    result = app.run(typed=[answer, "q"])

    assert result.suggestions == []
    # It asks again without showing the whole menu again.
    assert result.output.count("Sin Club") == 1


def test_wearing_an_outfit_closes_the_app(app: App) -> None:
    result = app.run(typed=["Beach", "y"])

    assert result.exit_status == 0
    assert len(app.venues["Beach"]["worn"]) == 1


def test_going_back_from_a_suggestion_returns_to_the_menu(app: App) -> None:
    result = app.run(typed=["Beach", "b", "Rock", "b", "q"])

    assert len(result.suggestions) == 2
    assert result.output.count("Sin Club") == 3


def test_skipping_everything_returns_to_the_menu(app: App) -> None:
    outfits = outfits_for("Beach")
    app.save(Beach=progress_through(outfits, worn=outfits[1:]))

    result = app.run(typed=["Beach", "s", "q"])

    assert result.suggestions == outfits[:1]


@pytest.mark.parametrize("answer", ["s", "S", "status"])
def test_showing_status_returns_to_the_menu(worn_app: App, answer: str) -> None:
    result = worn_app.run(typed=[answer, "q"])

    assert result.progress["Beach"].worn == 1
    assert result.progress["Blues"].worn == 0


@pytest.mark.parametrize("look", [["s"], ["Rock", "b", "Blues", "b"]], ids=["status", "suggestion"])
def test_looking_at_venues_does_not_change_what_is_saved_for_them(app: App, look: list[str]) -> None:
    rock = progress(cycle=2, worn=["No Longer Listed"], remaining=[])
    app.save(Rock=rock)

    app.run(typed=[*look, "Beach", "y"])

    assert app.venues.keys() == {"Rock", "Beach"}
    assert app.venues["Rock"] == rock


@pytest.mark.parametrize("confirmation", ["y", "Y", "yes", " Yes "])
def test_resetting_one_venue(worn_app: App, confirmation: str) -> None:
    result = worn_app.run(typed=["r", "beach", confirmation, "s", "q"])

    assert result.progress["Beach"].worn == 0
    assert result.progress["Rock"].worn == 1
    assert worn_app.venues["Beach"]["worn"] == []
    assert len(worn_app.venues["Rock"]["worn"]) == 1


@pytest.mark.parametrize("confirmation", ["", "n", "no", "yep"])
def test_declining_to_reset_one_venue(worn_app: App, confirmation: str) -> None:
    before = worn_app.saved

    worn_app.run(typed=["r", "Beach", confirmation, "q"])

    assert worn_app.saved == before


@pytest.mark.parametrize("answer", ["b", "back", "q", "quit", "exit"])
def test_leaving_the_reset_menu_returns_to_the_main_menu(worn_app: App, answer: str) -> None:
    before = worn_app.saved

    result = worn_app.run(typed=["r", answer, "s", "q"])

    assert worn_app.saved == before
    assert result.progress["Beach"].worn == 1


@pytest.mark.parametrize("answer", ["s", "status", "r", "a"])
def test_main_menu_letters_do_nothing_in_the_reset_menu(worn_app: App, answer: str) -> None:
    before = worn_app.saved

    result = worn_app.run(typed=["r", answer, "b", "q"])

    assert worn_app.saved == before
    assert result.progress == {}


@pytest.mark.parametrize("confirmation", ["y", "Y", "yes", " Yes "])
def test_resetting_every_venue(worn_app: App, confirmation: str) -> None:
    result = worn_app.run(typed=["a", confirmation, "s", "q"])

    assert {(venue.cycle, venue.worn) for venue in result.progress.values()} == {(1, 0)}
    assert worn_app.saved == {"schema_version": 1, "venues": {}}


@pytest.mark.parametrize("confirmation", ["", "n", "no", "yep"])
def test_declining_to_reset_every_venue(worn_app: App, confirmation: str) -> None:
    before = worn_app.saved

    worn_app.run(typed=["a", confirmation, "q"])

    assert worn_app.saved == before


class CtrlC(io.StringIO):
    """A keyboard that types some answers, then Ctrl-C. Running out of answers is Ctrl-D."""

    def readline(self, size: int = -1, /) -> str:
        if line := super().readline(size):
            return line
        raise KeyboardInterrupt


@pytest.mark.parametrize(("keyboard", "exit_status"), [(io.StringIO, 0), (CtrlC, 130)], ids=["Ctrl-D", "Ctrl-C"])
@pytest.mark.parametrize(
    ("options", "answers"),
    [([], ""), (["--venue", "Beach"], ""), ([], "Beach\n"), ([], "r\n"), ([], "r\nBeach\n"), ([], "a\n")],
    ids=["menu", "suggestion", "suggestion from menu", "reset menu", "confirm reset", "confirm reset all"],
)
def test_leaving_from_the_keyboard_changes_nothing(
    worn_app: App, options: list[str], answers: str, keyboard: type[io.StringIO], exit_status: int
) -> None:
    before = worn_app.saved

    result = worn_app.run(*options, keyboard=keyboard(answers))

    assert result.exit_status == exit_status
    assert result.errors == ""
    # The shell's next prompt starts on its own line.
    assert result.output.endswith(": \n")
    assert worn_app.saved == before
