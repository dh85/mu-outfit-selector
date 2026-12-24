"""Seasonal outfits: offered only in December, except at Christmas Party."""

from datetime import UTC, datetime

import pytest
from support import DECEMBER, NOVEMBER, App, outfits_for, progress


def offered(app: App, venue: str, on: datetime) -> set[str]:
    """Every outfit suggested when the user skips them all."""
    app.run("--reset", venue)
    total = app.run("--status", on=on).progress[venue].total
    return set(app.run("--venue", venue, typed=["s"] * total, on=on).suggestions)


def seasonal_outfits(app: App) -> list[str]:
    return sorted(set(outfits_for("All")) - offered(app, "All", NOVEMBER))


def test_seasonal_outfits_exist_and_belong_to_christmas_party(app: App) -> None:
    seasonal = seasonal_outfits(app)

    assert seasonal
    assert set(seasonal) <= set(outfits_for("Christmas Party"))


def test_december_offers_everything(app: App) -> None:
    assert offered(app, "All", DECEMBER) == set(outfits_for("All"))


@pytest.mark.parametrize("on", [NOVEMBER, DECEMBER])
def test_christmas_party_offers_everything_all_year(app: App, on: datetime) -> None:
    assert offered(app, "Christmas Party", on) == set(outfits_for("Christmas Party"))


@pytest.mark.parametrize("month", range(1, 13))
def test_season_is_december_only(app: App, month: int) -> None:
    in_season = app.run("--status", on=datetime(2026, month, 15, 12, tzinfo=UTC)).progress["All"]

    expected = len(outfits_for("All")) - (0 if month == 12 else len(seasonal_outfits(app)))
    assert in_season.total == expected
    assert in_season.remaining == expected


@pytest.mark.usefixtures("tokyo")
def test_season_follows_the_users_own_clock(app: App) -> None:
    before_midnight = datetime(2026, 11, 30, 14, 59, tzinfo=UTC)
    after_midnight = datetime(2026, 11, 30, 15, 0, tzinfo=UTC)

    assert app.run("--status", on=before_midnight).progress["All"].total < len(outfits_for("All"))
    assert app.run("--status", on=after_midnight).progress["All"].total == len(outfits_for("All"))


def test_cycle_finishes_out_of_season_with_only_seasonal_outfits_unworn(app: App) -> None:
    seasonal = seasonal_outfits(app)
    worn = [outfit for outfit in outfits_for("All") if outfit not in seasonal]
    app.save(All=progress(worn=worn, remaining=seasonal))

    result = app.run("--venue", "All", typed=["y"], on=NOVEMBER)

    [suggested] = result.suggestions
    after = app.venues["All"]
    assert suggested not in seasonal
    assert after["cycle"] == 2
    assert after["worn"] == [suggested]
    # They stay in the new cycle, ready for December.
    assert set(seasonal) <= set(after["remaining"])


def test_out_of_season_wear_history_is_kept_but_not_counted(app: App) -> None:
    seasonal = seasonal_outfits(app)
    unworn = [outfit for outfit in outfits_for("All") if outfit not in seasonal]
    app.save(All=progress(worn=seasonal, remaining=unworn))

    november = app.run("--status", on=NOVEMBER).progress["All"]
    app.run("--venue", "All", typed=["y"], on=NOVEMBER)
    december = app.run("--status", on=DECEMBER).progress["All"]

    assert november.worn == 0
    assert app.venues["All"]["worn"][: len(seasonal)] == seasonal
    assert december.worn == len(seasonal) + 1


class TestAnsweringAfterMidnight:
    """The season an outfit was suggested in still applies when it is marked worn.

    Times have no time zone, so midnight is the user's own wherever the tests run.
    """

    @pytest.fixture
    def only_seasonal_left(self, app: App) -> list[str]:
        """Leave only the seasonal outfits unworn, in cycle 3. Returns the worn ones."""
        seasonal = seasonal_outfits(app)
        worn = [outfit for outfit in outfits_for("All") if outfit not in seasonal]
        app.save(All=progress(cycle=3, worn=worn, remaining=seasonal))
        return worn

    @pytest.mark.usefixtures("only_seasonal_left")
    def test_new_cycle_suggested_in_november_starts_in_december(self, app: App) -> None:
        before, after = datetime(2026, 11, 30, 23, 59), datetime(2026, 12, 1, 0, 1)

        [suggested] = app.run("--venue", "All", typed=["y"], on=before, answered_on=after).suggestions

        assert (app.venues["All"]["cycle"], app.venues["All"]["worn"]) == (4, [suggested])

    def test_cycle_continued_in_december_goes_on_in_january(self, app: App, only_seasonal_left: list[str]) -> None:
        before, after = datetime(2026, 12, 31, 23, 59), datetime(2027, 1, 1, 0, 1)

        [suggested] = app.run("--venue", "All", typed=["y"], on=before, answered_on=after).suggestions

        assert (app.venues["All"]["cycle"], app.venues["All"]["worn"]) == (3, [*only_seasonal_left, suggested])
