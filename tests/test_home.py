"""Home — levered real estate, Prop 13 property tax, sale proceeds, rentals.

Where a number is pinned to `docs/initial_info.md`, the docstring says so.
"""

import polars as pl
import pytest

from firetracker.asset_classes import Home, Mortgage

SAN_MATEO_VALUE = 1_500_000.0
SAN_MATEO_BALANCE = 1_005_377.09


def san_mateo(**overrides) -> Home:
    """The primary residence as it stands in the spec."""
    params = dict(
        name="San Mateo house",
        market_value=SAN_MATEO_VALUE,
        growth_rate=0.01,
        start_year=2026,
        disposal_cost_pct=0.045,
        mortgage=Mortgage(
            name="San Mateo mortgage",
            balance=SAN_MATEO_BALANCE,
            annual_rate=0.03,
            term_months_remaining=300,
        ),
    )
    params.update(overrides)
    return Home(**params)


def test_todays_equity_matches_the_spec():
    """Spec: $1,500,000 value - $1,005,377.09 balance = $494,622.91 equity."""
    row = san_mateo().project(5).row(0, named=True)

    assert row["asset_value"] == pytest.approx(SAN_MATEO_VALUE)
    assert row["liability"] == pytest.approx(SAN_MATEO_BALANCE)
    assert row["equity"] == pytest.approx(494_622.91)
    assert row["cash_flow"] == 0.0, "period 0 is a snapshot, not a year of carry"


def test_sale_proceeds_match_the_spec():
    """Spec: $1,500,000 x 0.955 - $1,005,377.09 = ~$427,123 net."""
    df = san_mateo(disposed_year=2026).project(3)
    sale = df.filter(pl.col("year") == 2026).row(0, named=True)

    assert sale["cash_flow"] == pytest.approx(427_122.91, abs=1.0)
    assert sale["asset_value"] == 0.0
    assert not df["held"].any()


def test_primary_residence_exclusion_shelters_the_gain():
    home = san_mateo(
        disposed_year=2026, cost_basis=800_000, is_primary_residence=True,
        capital_gains_exclusion=500_000,
    )
    # Net of 4.5% fees: 1,432,500 - 800,000 basis = 632,500 gain, less 500k exclusion.
    assert home.project(1).row(0, named=True)["realized_gain"] == pytest.approx(132_500)


def test_investment_property_gets_no_exclusion():
    home = san_mateo(disposed_year=2026, cost_basis=800_000, is_primary_residence=False)
    assert home.project(1).row(0, named=True)["realized_gain"] == pytest.approx(632_500)


def test_carrying_costs_are_negative_cash_flow():
    home = Home(
        name="condo",
        market_value=605_000,
        growth_rate=0.01,
        start_year=2026,
        property_tax_rate=0.0125,
        insurance_annual=1_800,
        hoa_monthly=650,
        utilities_monthly=300,
        maintenance_rate=0.01,
    )
    year_one = home.project(3).row(1, named=True)

    assert year_one["cash_flow"] < 0
    assert year_one["liability"] == 0.0, "unlevered"
    # tax + insurance + HOA + utilities + maintenance, all on ~unchanged values
    assert -year_one["cash_flow"] == pytest.approx(
        0.0125 * 605_000 * (1.02 / 1.025)
        + 1_800
        + 650 * 12
        + 300 * 12
        + 0.01 * 605_000 * 1.01,
        rel=1e-6,
    )


def test_prop13_taxes_the_assessed_value_not_the_market_value():
    """Assessed value is capped at 2% nominal, so it falls behind a market value
    appreciating in real terms — the gap is the whole point of Prop 13."""
    home = Home(
        name="house", market_value=1_000_000, growth_rate=0.02, start_year=2026,
        property_tax_rate=0.0125, inflation_rate=0.025, maintenance_rate=0.0,
    )
    df = home.project(30)
    tax_year_30 = -df.filter(pl.col("period") == 30)["cash_flow"].item()
    market_year_30 = df.filter(pl.col("period") == 30)["asset_value"].item()

    assert tax_year_30 < 0.0125 * market_year_30
    # 2% cap vs 2.5% inflation: assessed real value drifts down ~0.5%/yr.
    assert tax_year_30 == pytest.approx(
        0.0125 * 1_000_000 * (1.02 / 1.025) ** 30, rel=1e-9
    )


def test_mortgage_is_folded_into_the_homes_cash_flow():
    home = san_mateo()
    df = home.project(5)
    year_one = df.row(1, named=True)
    payment = home.mortgage.scheduled_payment * 12

    assert year_one["liability"] < SAN_MATEO_BALANCE, "principal paid down"
    assert year_one["cash_flow"] < -payment, "debt service plus carrying costs"
    assert year_one["deductible_expense"] > 0, "mortgage interest"


def test_buying_later_books_a_down_payment_and_starts_the_loan():
    home = Home(
        name="Truckee house",
        market_value=1_500_000,
        growth_rate=0.01,
        start_year=2026,
        acquired_year=2033,
        purchase_cost_pct=0.01,
        price_grows_until_purchase=True,
        mortgage=Mortgage(
            name="Truckee mortgage", balance=1_000_000, annual_rate=0.065,
            term_months_remaining=360,
        ),
    )
    df = home.project(10)
    before = df.filter(pl.col("year") < 2033)
    buy = df.filter(pl.col("year") == 2033).row(0, named=True)
    after = df.filter(pl.col("year") == 2034).row(0, named=True)

    assert not before["held"].any()
    assert before["cash_flow"].sum() == 0.0

    price = 1_500_000 * 1.01**7
    assert buy["asset_value"] == pytest.approx(price)
    assert buy["liability"] == pytest.approx(1_000_000)
    assert buy["cash_flow"] == pytest.approx(-((price - 1_000_000) + price * 0.01))

    assert after["liability"] < 1_000_000, "the loan starts amortizing the next year"
    assert after["cash_flow"] < 0


def test_a_later_loan_is_not_silently_deflated_away():
    """A loan written in 2033 is written in 2033 dollars; deflating its face value
    by seven years of inflation would understate the real debt."""
    home = Home(
        name="house", market_value=1_500_000, start_year=2026, acquired_year=2033,
        inflation_rate=0.025,
        mortgage=Mortgage(
            name="loan", balance=1_000_000, annual_rate=0.065, term_months_remaining=360
        ),
    )
    buy_year_liability = home.project(8).filter(pl.col("year") == 2033)["liability"].item()
    assert buy_year_liability == pytest.approx(1_000_000)


def test_rental_income_offsets_carry_and_shows_up_as_taxable():
    condo = Home(
        name="Truckee condo (rented)",
        market_value=605_000,
        growth_rate=0.01,
        start_year=2026,
        rental_income_monthly=3_200,
        vacancy_rate=0.08,
        management_fee_rate=0.08,
        property_tax_rate=0.0125,
        hoa_monthly=650,
        insurance_annual=1_800,
        maintenance_rate=0.01,
        is_primary_residence=False,
    )
    unrented = Home(
        name="Truckee condo (empty)",
        market_value=605_000, growth_rate=0.01, start_year=2026,
        property_tax_rate=0.0125, hoa_monthly=650, insurance_annual=1_800,
        maintenance_rate=0.01,
    )
    rented_flow = condo.project(3).row(1, named=True)["cash_flow"]
    empty_flow = unrented.project(3).row(1, named=True)["cash_flow"]

    collected = 3_200 * 12 * 1.01 * (1 - 0.08) * (1 - 0.08)
    assert rented_flow == pytest.approx(empty_flow + collected)
    assert condo.project(3).row(1, named=True)["taxable_income"] >= 0


def test_rent_grows_at_its_own_rate_when_given():
    condo = Home(
        name="condo", market_value=605_000, growth_rate=0.01, start_year=2026,
        rental_income_monthly=1_000, vacancy_rate=0.0, rent_growth_rate=0.03,
    )
    assert condo.annual_rent(10) == pytest.approx(12_000 * 1.03**10)
