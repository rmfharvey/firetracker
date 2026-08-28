"""Liquidity: the class default, the instance override, and the schedule.

Every position carries a liquidity status ("liquid", "semiliquid", "illiquid")
into its ledger, and ``liquidity_changes`` reschedules it — a startup exit turns
illiquid stock into cash-like stock from the exit year onward.
"""

import polars as pl
import pytest

from firetracker.asset_classes import (
    Cash,
    EquityType,
    RothAccount,
    StartupEquity,
    from_json,
)
from firetracker.asset_classes.base import LIQUIDITY_LEVELS
from firetracker.portfolio import Portfolio


# ---- liquidity_at ----------------------------------------------------------


def test_class_defaults_flow_through():
    assert EquityType(name="x").liquidity_at(2030) == "liquid"
    assert Cash(name="x").liquidity_at(2030) == "liquid"
    assert RothAccount(name="x").liquidity_at(2030) == "semiliquid"
    assert StartupEquity(name="x", shares=1.0, fmv_per_share=1.0).liquidity_at(
        2030
    ) == "illiquid"


def test_instance_override_beats_the_class_default():
    frozen = Cash(name="cd ladder", liquidity="semiliquid")
    assert frozen.liquidity_at(2030) == "semiliquid"


def test_a_change_applies_from_its_year_onward():
    pos = EquityType(
        name="x", liquidity="illiquid", liquidity_changes={2030: "liquid"}
    )
    assert pos.liquidity_at(2029) == "illiquid"
    assert pos.liquidity_at(2030) == "liquid"
    assert pos.liquidity_at(2050) == "liquid"


def test_later_changes_override_earlier_ones():
    pos = EquityType(
        name="x",
        liquidity_changes={2035: "semiliquid", 2030: "illiquid"},
    )
    assert pos.liquidity_at(2029) == "liquid"
    assert pos.liquidity_at(2032) == "illiquid"
    assert pos.liquidity_at(2035) == "semiliquid"


# ---- the ledger column -----------------------------------------------------


def test_projection_carries_liquidity_and_flips_at_the_change_year():
    pos = EquityType(
        name="x",
        market_value=1.0,
        start_year=2026,
        liquidity="illiquid",
        liquidity_changes={2028: "liquid"},
    )
    df = pos.project(4)

    assert df["liquidity"].dtype == pl.String
    assert df["liquidity"].to_list() == [
        "illiquid", "illiquid", "liquid", "liquid", "liquid",
    ]


# ---- validation ------------------------------------------------------------


def test_a_made_up_liquidity_level_is_refused():
    with pytest.raises(ValueError, match="'frozen'"):
        EquityType(name="x", liquidity="frozen")
    with pytest.raises(ValueError, match="'gaseous'"):
        EquityType(name="x", liquidity_changes={2030: "gaseous"})


def test_the_levels_are_what_the_docs_say():
    assert LIQUIDITY_LEVELS == ("liquid", "semiliquid", "illiquid")


# ---- JSON round-trip -------------------------------------------------------


def test_liquidity_changes_round_trip_with_int_keys(tmp_path):
    """json.dumps stringifies int keys; loading must turn them back into years."""
    pos = EquityType(
        name="x",
        market_value=1.0,
        start_year=2026,
        liquidity="illiquid",
        liquidity_changes={2030: "liquid"},
    )
    reloaded = from_json(pos.to_json(tmp_path / "x.json"))

    assert reloaded.liquidity_changes == {2030: "liquid"}
    assert reloaded.to_dict() == pos.to_dict()
    assert reloaded.project(10).equals(pos.project(10))


# ---- the portfolio breakdown -----------------------------------------------


def test_by_liquidity_sums_positions_sharing_a_status():
    book = Portfolio(
        positions=[
            Cash(name="checking", market_value=10_000, start_year=2026),
            Cash(name="savings", market_value=30_000, start_year=2026),
            EquityType(
                name="land", market_value=100_000, start_year=2026,
                liquidity="illiquid",
            ),
        ]
    )
    wide = book.by_liquidity(3)

    assert set(wide.columns) == {"year", "liquid", "illiquid"}
    assert wide["liquid"].to_list() == pytest.approx([40_000.0] * 4)
    assert wide["illiquid"].to_list() == pytest.approx([100_000.0] * 4)
