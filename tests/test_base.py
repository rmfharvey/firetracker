"""EquityType — the projection contract every position has to honour."""

import polars as pl
import pytest

from firetracker.asset_classes import LEDGER_SCHEMA, EquityType, combine


def test_projection_shape_and_schema():
    pos = EquityType(name="brokerage", market_value=100_000, growth_rate=0.05, start_year=2026)
    df = pos.project(10)

    assert df.height == 11, "period 0 is today, so n_years=10 gives 11 rows"
    assert df.columns == list(LEDGER_SCHEMA)
    assert df["year"].to_list() == list(range(2026, 2037))
    assert df["period"].to_list() == list(range(11))


def test_period_zero_is_today_untouched():
    pos = EquityType(name="brokerage", market_value=100_000, growth_rate=0.05)
    row = pos.project(5).row(0, named=True)

    assert row["asset_value"] == pytest.approx(100_000)
    assert row["cash_flow"] == 0.0


def test_growth_compounds_at_the_real_rate():
    pos = EquityType(name="brokerage", market_value=100_000, growth_rate=0.07)
    df = pos.project(10)

    assert df.filter(pl.col("period") == 10)["asset_value"].item() == pytest.approx(
        100_000 * 1.07**10
    )


def test_equity_is_asset_minus_liability():
    df = EquityType(name="x", market_value=50_000).project(3)
    assert (df["equity"] == df["asset_value"] - df["liability"]).all()


def test_projection_is_pure():
    pos = EquityType(name="x", market_value=50_000, growth_rate=0.03)
    assert pos.project(20).equals(pos.project(20))


def test_disposal_books_proceeds_net_of_costs_and_stops_holding():
    pos = EquityType(
        name="lot",
        market_value=100_000,
        growth_rate=0.0,
        cost_basis=40_000,
        start_year=2026,
        disposed_year=2030,
        disposal_cost_pct=0.06,
    )
    df = pos.project(6)
    sale = df.filter(pl.col("year") == 2030).row(0, named=True)

    assert sale["cash_flow"] == pytest.approx(94_000)
    assert sale["realized_gain"] == pytest.approx(54_000)
    assert sale["asset_value"] == 0.0
    assert not df.filter(pl.col("year") >= 2030)["held"].any()


def test_not_held_before_acquisition():
    pos = EquityType(name="future", market_value=10_000, start_year=2026, acquired_year=2030)
    df = pos.project(6)

    assert not df.filter(pl.col("year") < 2030)["held"].any()
    assert df.filter(pl.col("year") < 2030)["asset_value"].sum() == 0.0


def test_combine_stacks_positions_for_group_by():
    a = EquityType(name="a", market_value=100_000, start_year=2026)
    b = EquityType(name="b", market_value=25_000, start_year=2026)

    totals = (
        combine(a, b, n_years=3)
        .group_by("year")
        .agg(pl.sum("equity"))
        .sort("year")
    )
    assert totals.height == 4
    assert totals["equity"].to_list() == pytest.approx([125_000] * 4)


def test_negative_horizon_rejected():
    with pytest.raises(ValueError):
        EquityType(name="x").project(-1)
