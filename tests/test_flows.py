"""OneTimeFlow: a single-year cash event on the ledger, never an asset."""

import datetime as dt

import pytest

from firetracker.asset_classes import OneTimeFlow, from_dict

TODAY = dt.date(2026, 8, 9)


def flow(**overrides):
    params = dict(name="tax bill", as_of=TODAY, amount=-40_000, flow_year=2030)
    params.update(overrides)
    return OneTimeFlow(**params)


def test_the_cash_lands_only_in_the_flow_year():
    df = flow().project(6)
    flows = dict(zip(df["year"], df["cash_flow"]))

    assert flows[2030] == pytest.approx(-40_000)
    assert df["cash_flow"].sum() == pytest.approx(-40_000), "every other year is zero"


def test_a_positive_amount_is_cash_into_the_household():
    windfall = flow(name="signing bonus", amount=25_000, flow_year=2027).project(3)
    assert windfall["cash_flow"].to_list() == pytest.approx([0.0, 25_000, 0.0, 0.0])


def test_a_flow_is_never_an_asset():
    df = flow(amount=250_000).project(10)

    assert df["asset_value"].sum() == 0.0
    assert df["equity"].sum() == 0.0
    assert df["kind"][0] == "flow"


def test_a_flow_carries_no_tax_facts_of_its_own():
    """The event that creates the flow decides the tax; this line only moves cash."""
    df = flow().project(6)

    assert df["taxable_income"].sum() == 0.0
    assert df["realized_gain"].sum() == 0.0
    assert df["above_the_line_deduction"].sum() == 0.0


def test_a_flow_has_no_balance():
    with pytest.raises(ValueError, match="market_value"):
        flow(market_value=1_000)


def test_a_flow_round_trips_through_json():
    reloaded = from_dict(flow().to_dict())

    assert isinstance(reloaded, OneTimeFlow)
    assert reloaded.flow_year == 2030
    assert reloaded.project(8).equals(flow().project(8))
