"""Scenario events: pure transformations of the position list, applied at load.

The bookkeeping under test for a sale in year Y: the sold position books +P,
the destination books -(P - T), a OneTimeFlow books -T. Household nets to
zero; the cash pool is up P - T.
"""

import datetime as dt
import json

import polars as pl
import pytest

from firetracker.asset_classes import (
    Cash,
    CashOnHand,
    Home,
    Mortgage,
    StartupEquity,
    TaxableBrokerage,
    combine,
)
from firetracker.events import (
    EVENT_REGISTRY,
    AcquirePosition,
    ChangeLiquidity,
    Event,
    SellAndReinvest,
    SellPosition,
    apply_events,
)
from firetracker.tax.capital_gains import sale_tax

START = 2026
SALE_YEAR = 2030
N = SALE_YEAR - START


def house(**overrides) -> Home:
    """A levered primary residence with a taxable gain beyond the §121 exclusion."""
    params = dict(
        name="San Mateo house",
        market_value=1_500_000.0,
        cost_basis=700_000.0,
        growth_rate=0.01,
        start_year=START,
        disposal_cost_pct=0.045,
        mortgage=Mortgage(
            name="San Mateo mortgage",
            balance=1_005_377.09,
            annual_rate=0.03,
            term_months_remaining=300,
        ),
    )
    params.update(overrides)
    return Home(**params)


def reference_sale(**overrides) -> dict:
    """The sale-year ledger row of the same house sold by hand — P and the gains."""
    sold = house(disposed_year=SALE_YEAR, **overrides)
    return sold.project(N).row(N, named=True)


# ---- sale_tax: the flat-rate first cut -------------------------------------


def test_sale_tax_charges_flat_federal_niit_and_ca_rates():
    # 100k x (15% LTCG + 3.8% NIIT + 9.3% CA) = 28,100.
    assert sale_tax(100_000.0) == pytest.approx(28_100.0)


def test_sale_tax_on_qsbs_taxes_the_excluded_part_at_the_ca_rate_only():
    """CA does not conform to §1202: federal and NIIT see nothing, CA taxes it all."""
    assert sale_tax(0.0, 1_000_000.0, ca_taxes_excluded_gain=True) == pytest.approx(
        93_000.0
    )
    # Both jurisdictions' pieces, together:
    # 200k x 18.8% federal+NIIT + (200k + 300k) x 9.3% CA = 84,100.
    assert sale_tax(200_000.0, 300_000.0, ca_taxes_excluded_gain=True) == pytest.approx(
        84_100.0
    )


def test_sale_tax_leaves_a_121_exclusion_alone():
    """CA conforms to §121, so an excluded home-sale gain is taxed nowhere."""
    assert sale_tax(0.0, 450_000.0) == 0.0


def test_sale_tax_is_never_negative():
    assert sale_tax(-50_000.0) == 0.0
    assert sale_tax(-50_000.0, 10_000.0, ca_taxes_excluded_gain=True) == 0.0


# ---- SellPosition ----------------------------------------------------------


def test_a_sale_nets_to_zero_and_the_cash_pool_keeps_p_minus_t():
    event = SellPosition(name="sell the house", year=SALE_YEAR, position="San Mateo house")
    result = apply_events([house()], [event])

    ref = reference_sale()
    tax = sale_tax(ref["realized_gain"], ref["excluded_gain"])
    net = ref["cash_flow"] - tax
    assert tax > 0.0, "the synthetic gain must exceed the §121 exclusion"

    df = combine(*result, n_years=8)
    sale_year = df.filter(pl.col("year") == SALE_YEAR)
    assert sale_year["cash_flow"].sum() == pytest.approx(0.0, abs=1e-6), (
        "money moved, none appeared"
    )
    assert sale_year.filter(pl.col("kind") == "flow")["cash_flow"].item() == pytest.approx(-tax)

    cash = df.filter((pl.col("name") == "Cash on hand") & (pl.col("year") >= SALE_YEAR))
    assert cash["asset_value"].to_list() == pytest.approx([net] * cash.height)

    house_rows = df.filter((pl.col("name") == "San Mateo house") & (pl.col("year") >= SALE_YEAR))
    assert not house_rows["held"].any()


def test_a_fully_excluded_home_sale_pays_no_tax_and_books_no_flow():
    """Gain under the §121 exclusion: T = 0, no OneTimeFlow, the pool gets all of P."""
    event = SellPosition(name="sell", year=SALE_YEAR, position="San Mateo house")
    result = apply_events([house(cost_basis=1_200_000.0)], [event])

    ref = reference_sale(cost_basis=1_200_000.0)
    assert ref["realized_gain"] == 0.0
    assert ref["excluded_gain"] > 0.0

    assert "San Mateo house sale tax" not in [p.name for p in result]
    pool = next(p for p in result if isinstance(p, CashOnHand))
    assert pool.scheduled_flows[SALE_YEAR] == pytest.approx(ref["cash_flow"])


def test_a_qsbs_sale_is_taxed_by_california_only():
    """100% federal exclusion after 5+ years; ca_taxes_excluded_gain routes the
    excluded gain to the CA rate alone."""
    specter = StartupEquity(
        name="Specter",
        shares=10_000.0,
        strike_price=1.0,
        fmv_per_share=11.0,
        exercise_date=dt.date(2025, 9, 3),
        start_year=START,
        qsbs_eligible=True,
    )
    event = SellPosition(
        name="secondary sale", year=2031, position="Specter", ca_taxes_excluded_gain=True
    )
    result = apply_events([specter], [event])

    # 110,000 proceeds - 10,000 basis = 100,000 gain, all excluded federally.
    tax_flow = next(p for p in result if p.name == "Specter sale tax")
    assert tax_flow.amount == pytest.approx(-9_300.0)  # 100,000 x 9.3%
    pool = next(p for p in result if isinstance(p, CashOnHand))
    assert pool.scheduled_flows[2031] == pytest.approx(100_700.0)


def test_a_missing_cash_pool_is_created_at_zero_with_a_matching_start_year():
    result = apply_events(
        [house()], [SellPosition(name="sell", year=SALE_YEAR, position="San Mateo house")]
    )
    pool = next(p for p in result if isinstance(p, CashOnHand))
    assert pool.market_value == 0.0
    assert pool.start_year == START


def test_an_existing_cash_pool_gets_the_flow_on_a_copy():
    h = house()
    pool = CashOnHand(name="Cash on hand", market_value=10_000.0, start_year=START)
    event = SellPosition(name="sell", year=SALE_YEAR, position="San Mateo house")
    result = apply_events([h, pool], [event])

    assert pool.scheduled_flows == {}, "the input pool is untouched"
    assert h.disposed_year is None, "the input house is untouched"

    ref = reference_sale()
    net = ref["cash_flow"] - sale_tax(ref["realized_gain"], ref["excluded_gain"])
    new_pool = next(p for p in result if isinstance(p, CashOnHand))
    assert new_pool is not pool
    assert new_pool.scheduled_flows[SALE_YEAR] == pytest.approx(net)

    balance = combine(*result, n_years=8).filter(
        (pl.col("name") == "Cash on hand") & (pl.col("year") == SALE_YEAR)
    )["asset_value"].item()
    assert balance == pytest.approx(10_000.0 + net)


def test_depositing_into_a_non_cash_pool_is_rejected():
    savings = Cash(name="savings", market_value=5_000.0, start_year=START)
    event = SellPosition(
        name="sell", year=SALE_YEAR, position="San Mateo house", deposit_to="savings"
    )
    with pytest.raises(ValueError, match="not a CashOnHand"):
        event.apply([house(), savings])


def test_selling_in_the_snapshot_year_is_rejected():
    """Period 0 is a snapshot, not a year of activity, so a sale needs year > start."""
    event = SellPosition(name="sell", year=START, position="San Mateo house")
    with pytest.raises(ValueError, match="snapshot"):
        event.apply([house()])


def test_selling_a_missing_position_lists_the_available_names():
    positions = [house(), Home(name="Truckee condo", market_value=600_000.0, start_year=START)]
    event = SellPosition(name="sell", year=SALE_YEAR, position="Beach house")
    with pytest.raises(KeyError, match="San Mateo house.*Truckee condo"):
        event.apply(positions)


# ---- SellAndReinvest -------------------------------------------------------


def test_sell_and_reinvest_opens_the_account_at_p_minus_t_not_pre_compounded():
    event = SellAndReinvest(
        name="house to index fund",
        year=SALE_YEAR,
        source="San Mateo house",
        target={"type": "TaxableBrokerage", "name": "S&P 500 index fund", "growth_rate": 0.05},
    )
    result = apply_events([house()], [event])

    fund = next(p for p in result if p.name == "S&P 500 index fund")
    assert isinstance(fund, TaxableBrokerage)
    assert fund.acquired_year == SALE_YEAR
    assert fund.start_year == START

    ref = reference_sale()
    net = ref["cash_flow"] - sale_tax(ref["realized_gain"], ref["excluded_gain"])

    df = combine(*result, n_years=8)
    at_buy = df.filter(
        (pl.col("name") == "S&P 500 index fund") & (pl.col("year") == SALE_YEAR)
    ).row(0, named=True)
    assert at_buy["asset_value"] == pytest.approx(net), "opens at P - T, no growth yet"
    assert at_buy["cash_flow"] == pytest.approx(-net), "the purchase absorbs the proceeds"

    assert df.filter(pl.col("year") == SALE_YEAR)["cash_flow"].sum() == pytest.approx(
        0.0, abs=1e-6
    )

    year_after = df.filter(
        (pl.col("name") == "S&P 500 index fund") & (pl.col("year") == SALE_YEAR + 1)
    ).row(0, named=True)
    assert year_after["asset_value"] == pytest.approx(net * 1.05), "growth starts next year"


def test_reinvesting_into_a_non_account_is_rejected():
    """Only InvestmentAccounts book the purchase outflow correctly (first cut)."""
    event = SellAndReinvest(
        name="house to house",
        year=SALE_YEAR,
        source="San Mateo house",
        target={"type": "Home", "name": "another house"},
    )
    with pytest.raises(ValueError, match="InvestmentAccount"):
        event.apply([house()])


# ---- AcquirePosition and ChangeLiquidity -----------------------------------


def test_an_acquired_home_books_its_own_purchase():
    event = AcquirePosition(
        name="buy Truckee",
        year=2028,
        position={"type": "Home", "name": "Truckee house", "market_value": 900_000.0},
    )
    result = apply_events([house()], [event])
    truckee = next(p for p in result if p.name == "Truckee house")
    assert truckee.acquired_year == 2028
    assert truckee.start_year == START

    df = combine(*result, n_years=6).filter(pl.col("name") == "Truckee house")
    assert df.filter(pl.col("year") == 2027)["held"].item() is False
    assert df.filter(pl.col("year") == 2028)["cash_flow"].item() < 0, "down payment out"


def test_change_liquidity_flips_the_ledger_column_at_the_event_year():
    h = house()
    event = ChangeLiquidity(name="cash out", year=2029, position="San Mateo house", to="liquid")
    result = apply_events([h], [event])

    assert h.liquidity_changes == {}, "the input house is untouched"
    liquidity = dict(zip(*result[0].project(6).select("year", "liquidity")))
    assert liquidity[2028] == "illiquid"
    assert liquidity[2029] == "liquid"
    assert liquidity[2032] == "liquid"


def test_change_liquidity_validates_the_level_at_construction():
    with pytest.raises(ValueError, match="'frozen' is not one of"):
        ChangeLiquidity(name="bad", year=2029, position="x", to="frozen")


# ---- apply_events: ordering and enabling -----------------------------------


def test_a_disabled_event_is_a_no_op():
    h = house()
    event = SellPosition(
        name="sell", year=SALE_YEAR, position="San Mateo house", enabled=False
    )
    result = apply_events([h], [event])
    assert result == [h]
    assert result[0] is h, "nothing applied, so nothing rebuilt"


def test_events_run_in_year_order_so_later_ones_see_earlier_output():
    """The liquidity change targets a position that only exists once the earlier
    acquisition has run — listing the events out of order must not matter."""
    acquire = AcquirePosition(
        name="buy Truckee",
        year=2028,
        position={"type": "Home", "name": "Truckee house", "market_value": 900_000.0},
    )
    liquefy = ChangeLiquidity(
        name="ready to sell", year=2031, position="Truckee house", to="semiliquid"
    )
    result = apply_events([house()], [liquefy, acquire])

    truckee = next(p for p in result if p.name == "Truckee house")
    assert truckee.liquidity_changes == {2031: "semiliquid"}


# ---- JSON ------------------------------------------------------------------


def sample_events() -> list[Event]:
    return [
        SellPosition(name="sell house", year=SALE_YEAR, position="San Mateo house"),
        SellAndReinvest(
            name="into the market",
            year=SALE_YEAR,
            source="San Mateo house",
            target={"type": "TaxableBrokerage", "name": "index fund", "growth_rate": 0.05},
        ),
        AcquirePosition(
            name="buy Truckee",
            year=2028,
            position={"type": "Home", "name": "Truckee house", "market_value": 900_000.0},
        ),
        ChangeLiquidity(name="exit", year=2031, position="Specter", to="liquid"),
    ]


def test_every_event_type_is_registered():
    assert {
        "SellPosition",
        "SellAndReinvest",
        "AcquirePosition",
        "ChangeLiquidity",
    } <= set(EVENT_REGISTRY)


def test_every_event_type_round_trips_through_json():
    for event in sample_events():
        reloaded = Event.from_dict(json.loads(json.dumps(event.to_dict())))
        assert reloaded == event, type(event).__name__


def test_saved_events_list_every_field():
    data = sample_events()[0].to_dict()
    assert data["type"] == "SellPosition"
    for expected in ("name", "year", "description", "enabled", "notes", "fed_ltcg_rate"):
        assert expected in data, "defaults are written out too"


def test_unknown_event_keys_are_rejected_not_ignored():
    with pytest.raises(ValueError, match=r"unknown parameter\(s\) \['positon'\]"):
        Event.from_dict(
            {"type": "SellPosition", "name": "sell", "year": SALE_YEAR, "positon": "x"}
        )


def test_unknown_event_type_lists_what_is_known():
    with pytest.raises(ValueError, match="unknown event type 'Windfall'"):
        Event.from_dict({"type": "Windfall", "name": "x", "year": SALE_YEAR})


def test_missing_event_type_is_an_error():
    with pytest.raises(ValueError, match='missing a "type" key'):
        Event.from_dict({"name": "x", "year": SALE_YEAR})


def test_underscore_keys_are_comments_on_events_too():
    event = Event.from_dict(
        {
            "type": "ChangeLiquidity",
            "_why": "assumed IPO",
            "name": "exit",
            "year": 2031,
            "position": "Specter",
            "to": "liquid",
        }
    )
    assert isinstance(event, ChangeLiquidity)
    assert event.to == "liquid"


def test_display_description_prefers_the_hand_written_one():
    event = SellPosition(name="sell", year=SALE_YEAR, position="San Mateo house")
    assert "San Mateo house" in event.display_description
    assert str(SALE_YEAR) in event.display_description

    described = SellPosition(
        name="sell", year=SALE_YEAR, position="San Mateo house", description="downsize"
    )
    assert described.display_description == "downsize"
