"""Amortization math, and the real-vs-nominal handling that makes fixed debt cheap."""

import polars as pl
import pytest

from firetracker.asset_classes import AmortizingLoan, Mortgage


def test_level_payment_matches_the_standard_formula():
    # $1,000,000 at 6.5% over 30 years is a widely published $6,320.68/mo.
    assert AmortizingLoan.level_payment(1_000_000, 0.065, 360) == pytest.approx(6320.68, abs=0.01)


def test_zero_rate_loan_is_straight_line():
    assert AmortizingLoan.level_payment(120_000, 0.0, 120) == pytest.approx(1_000.0)


def test_loan_amortizes_to_zero_at_term():
    loan = Mortgage(
        name="30yr", balance=500_000, annual_rate=0.06, term_months_remaining=360,
        inflation_rate=0.0,
    )
    df = loan.project(30)
    assert df.filter(pl.col("period") == 30)["liability"].item() == pytest.approx(0.0, abs=1.0)


def test_nominal_payments_are_constant_when_inflation_is_off():
    loan = Mortgage(
        name="30yr", balance=500_000, annual_rate=0.06, term_months_remaining=360,
        inflation_rate=0.0,
    )
    flows = loan.project(30).filter(pl.col("period").is_between(1, 30))["cash_flow"]
    expected = -loan.scheduled_payment * 12
    assert flows.to_list() == pytest.approx([expected] * 30, abs=0.01)


def test_inflation_erodes_the_real_payment():
    loan = Mortgage(
        name="30yr", balance=500_000, annual_rate=0.06, term_months_remaining=360,
        inflation_rate=0.03,
    )
    df = loan.project(30)
    first = -df.filter(pl.col("period") == 1)["cash_flow"].item()
    last = -df.filter(pl.col("period") == 30)["cash_flow"].item()

    assert last < first
    # Year 30's payment is worth 1.03^-29 of year 1's.
    assert last == pytest.approx(first / 1.03**29, rel=1e-9)


def test_interest_plus_principal_equals_the_payment():
    loan = Mortgage(
        name="l", balance=300_000, annual_rate=0.05, term_months_remaining=360,
        inflation_rate=0.0,
    )
    df = loan.project(5)
    principal_paid = 300_000 - df.filter(pl.col("period") == 5)["liability"].item()
    total_paid = -df["cash_flow"].sum()
    interest_paid = df["deductible_expense"].sum()

    assert total_paid == pytest.approx(principal_paid + interest_paid, abs=0.01)


def test_extra_payments_shorten_the_loan():
    kwargs = dict(
        name="l", balance=300_000, annual_rate=0.06, term_months_remaining=360,
        inflation_rate=0.0,
    )
    plain = Mortgage(**kwargs).project(20)
    accelerated = Mortgage(**kwargs, extra_annual_payment=12_000).project(20)

    assert (
        accelerated.filter(pl.col("period") == 20)["liability"].item()
        < plain.filter(pl.col("period") == 20)["liability"].item()
    )


def test_payoff_year_retires_the_balance_in_one_hit():
    loan = Mortgage(
        name="l", balance=250_000, annual_rate=0.04, term_months_remaining=240,
        inflation_rate=0.0, start_year=2026, payoff_year=2031,
    )
    df = loan.project(10)
    payoff = df.filter(pl.col("year") == 2031).row(0, named=True)
    prior_balance = df.filter(pl.col("year") == 2030)["liability"].item()

    assert payoff["cash_flow"] == pytest.approx(-prior_balance)
    assert df.filter(pl.col("year") > 2031)["liability"].sum() == 0.0


def test_payment_that_cannot_cover_interest_is_rejected():
    loan = Mortgage(name="bad", balance=500_000, annual_rate=0.06, monthly_payment=100)
    with pytest.raises(ValueError, match="never amortize"):
        loan.project(1)
