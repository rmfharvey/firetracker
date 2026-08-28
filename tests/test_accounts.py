"""Accounts: the shared mechanics, then what makes each tax bucket different.

The mechanics are tested once on the base class. Everything after that is about
which columns a bucket lights up — which is the whole reason there are four.
"""

import datetime as dt

import pytest

from firetracker.asset_classes import (
    HSA,
    Cash,
    CashOnHand,
    RothAccount,
    TaxableBrokerage,
    TraditionalAccount,
    from_dict,
    from_json,
)

TODAY = dt.date(2026, 8, 8)


def account(cls=RothAccount, **overrides):
    params = dict(name="acct", as_of=TODAY, market_value=100_000.0, growth_rate=0.05)
    params.update(overrides)
    return cls(**params)


# ---- shared mechanics ------------------------------------------------------


def test_period_zero_is_a_snapshot_with_no_flows():
    row = account(annual_contribution=10_000).project(3).row(0, named=True)

    assert row["asset_value"] == pytest.approx(100_000.0)
    assert row["cash_flow"] == 0.0
    assert row["year"] == 2026


def test_growth_applies_before_contributions_land():
    """A contribution does not earn a return in the year it is made — conservative,
    and the easiest convention to explain."""
    df = account(annual_contribution=10_000).project(2)

    assert df["asset_value"][1] == pytest.approx(100_000 * 1.05 + 10_000)
    assert df["asset_value"][2] == pytest.approx((100_000 * 1.05 + 10_000) * 1.05 + 10_000)


def test_a_contribution_is_cash_out_and_a_withdrawal_is_cash_in():
    contributing = account(annual_contribution=10_000).project(1)
    spending = account(annual_withdrawal=4_000).project(1)

    assert contributing["cash_flow"][1] == pytest.approx(-10_000)
    assert spending["cash_flow"][1] == pytest.approx(4_000)


def test_an_employer_match_grows_the_balance_without_touching_household_cash():
    matched = account(annual_contribution=10_000, employer_match=5_000).project(1)

    assert matched["asset_value"][1] == pytest.approx(100_000 * 1.05 + 15_000)
    assert matched["cash_flow"][1] == pytest.approx(-10_000), "the match is not our cash"


def test_contribution_and_withdrawal_windows_are_inclusive():
    acct = account(
        annual_contribution=10_000, contribution_end_year=2028,
        annual_withdrawal=5_000, withdrawal_start_year=2029,
    )
    flows = dict(zip(acct.project(5)["year"], acct.project(5)["cash_flow"]))

    assert flows[2028] == pytest.approx(-10_000), "last contribution year"
    assert flows[2029] == pytest.approx(5_000), "first withdrawal year"
    assert flows[2030] == pytest.approx(5_000)


def test_a_withdrawal_cannot_overdraw_the_account():
    acct = account(market_value=10_000, growth_rate=0.0, annual_withdrawal=6_000)
    df = acct.project(3)

    assert df["cash_flow"].to_list() == pytest.approx([0.0, 6_000, 4_000, 0.0])
    assert df["asset_value"][3] == 0.0
    assert acct.depletion_year() == 2028


def test_the_cash_sleeve_does_not_grow():
    """All but $2,000 invested, which is the HSA Ross actually has."""
    acct = account(HSA, market_value=79_739.55, growth_rate=0.06, cash_sleeve=2_000)
    expected = (79_739.55 - 2_000) * 1.06 + 2_000

    assert acct.project(1)["asset_value"][1] == pytest.approx(expected)
    assert account(HSA, market_value=79_739.55, growth_rate=0.06).project(1)[
        "asset_value"
    ][1] == pytest.approx(79_739.55 * 1.06), "no sleeve, all of it compounds"


def test_balance_at_reads_a_single_year():
    acct = account(growth_rate=0.05)
    assert acct.balance_at(2036) == pytest.approx(100_000 * 1.05**10)


# ---- opening an account mid-projection -------------------------------------


def test_an_account_opened_later_is_not_held_before_acquisition():
    acct = account(TaxableBrokerage, acquired_year=2030)
    df = acct.project(6)

    assert df["held"].to_list() == [False] * 4 + [True] * 3
    assert df.filter(df["year"] < 2030)["asset_value"].sum() == 0.0


def test_opening_an_account_absorbs_the_cash_and_fixes_the_value():
    """`market_value` on a later-acquired account is the amount invested *at
    acquisition* — not a today-value to pre-compound. So the opening year shows
    exactly that value, books it as cash out, and growth starts the next year."""
    acct = account(TaxableBrokerage, market_value=100_000, growth_rate=0.05,
                   acquired_year=2030)
    df = acct.project(6)
    value = dict(zip(df["year"], df["asset_value"]))
    flows = dict(zip(df["year"], df["cash_flow"]))

    assert flows[2030] == pytest.approx(-100_000), "opening the account is cash out"
    assert value[2030] == pytest.approx(100_000), "not pre-compounded from today"
    assert value[2031] == pytest.approx(105_000), "growth runs from acquisition"
    assert value[2032] == pytest.approx(110_250)
    assert flows[2031] == 0.0, "the outlay happens once"


def test_contributions_still_apply_in_the_opening_year():
    acct = account(RothAccount, market_value=100_000, growth_rate=0.05,
                   acquired_year=2030, annual_contribution=10_000)
    row = dict(zip(acct.project(5)["year"], acct.project(5).iter_rows(named=True)))

    assert row[2030]["cash_flow"] == pytest.approx(-110_000)
    assert row[2030]["asset_value"] == pytest.approx(110_000)
    assert row[2031]["asset_value"] == pytest.approx(110_000 * 1.05 + 10_000)


# ---- cash on hand ----------------------------------------------------------


def test_cash_on_hand_is_flat_with_no_flows():
    pool = account(CashOnHand, market_value=53_955.63, growth_rate=0.0)
    df = pool.project(10)

    assert df["asset_value"].to_list() == pytest.approx([53_955.63] * 11)
    assert df["cash_flow"].sum() == 0.0
    assert df["taxable_income"].sum() == 0.0, "a 0% yield leaves nothing to tax"
    assert df["kind"][0] == "cash"
    assert df["liquidity"][0] == "liquid"


def test_a_scheduled_deposit_raises_the_balance_and_absorbs_household_cash():
    pool = account(CashOnHand, market_value=50_000, growth_rate=0.0,
                   scheduled_flows={2028: 20_000})
    df = pool.project(4)

    assert df["asset_value"].to_list() == pytest.approx(
        [50_000, 50_000, 70_000, 70_000, 70_000]
    )
    assert df["cash_flow"].to_list() == pytest.approx([0.0, 0.0, -20_000, 0.0, 0.0])


def test_a_scheduled_withdrawal_releases_cash_to_the_household():
    pool = account(CashOnHand, market_value=50_000, growth_rate=0.0,
                   scheduled_flows={2027: -15_000})
    df = pool.project(3)

    assert df["asset_value"].to_list() == pytest.approx(
        [50_000, 35_000, 35_000, 35_000]
    )
    assert df["cash_flow"].to_list() == pytest.approx([0.0, 15_000, 0.0, 0.0])


def test_overdrawing_the_pool_raises_and_names_the_year():
    """An overdrawn plan is a wrong answer, not a warning."""
    pool = account(CashOnHand, market_value=10_000, growth_rate=0.0,
                   scheduled_flows={2027: -4_000, 2029: -8_000})

    with pytest.raises(ValueError, match="2029"):
        pool.project(5)


def test_cash_on_hand_refuses_to_grow():
    with pytest.raises(ValueError, match="growth_rate"):
        account(CashOnHand, growth_rate=0.05)


def test_cash_on_hand_round_trips_with_int_flow_years(tmp_path):
    """json.dumps stringifies int keys; loading must turn them back into years."""
    pool = account(CashOnHand, market_value=50_000, growth_rate=0.0,
                   scheduled_flows={2030: -5_000, 2028: 1_000})
    reloaded = from_json(pool.to_json(tmp_path / "pool.json"))

    assert isinstance(reloaded, CashOnHand)
    assert reloaded.scheduled_flows == {2030: -5_000, 2028: 1_000}
    assert reloaded.project(10).equals(pool.project(10))


# ---- Cash ------------------------------------------------------------------


def test_cash_interest_is_ordinary_income_every_year():
    acct = account(Cash, market_value=27_619.32, growth_rate=0.01, distribution_yield=0.04)
    row = acct.project(2).row(1, named=True)

    assert row["taxable_income"] == pytest.approx(27_619.32 * 0.04)
    assert row["above_the_line_deduction"] == 0.0
    assert row["realized_gain"] == 0.0


def test_spending_cash_principal_produces_no_income_at_all():
    """The cleanest MAGI-free funding source in the plan."""
    acct = account(Cash, market_value=50_000, growth_rate=0.0,
                   distribution_yield=0.0, annual_withdrawal=20_000)
    row = acct.project(1).row(1, named=True)

    assert row["cash_flow"] == pytest.approx(20_000)
    assert row["taxable_income"] == 0.0


def test_checking_earning_nothing_reports_nothing():
    acct = account(Cash, market_value=26_336.31, growth_rate=0.0, distribution_yield=0.0)
    df = acct.project(5)

    assert df["taxable_income"].sum() == 0.0
    assert df["asset_value"][5] == pytest.approx(26_336.31), "flat in real terms is a loss"


# ---- taxable brokerage -----------------------------------------------------


def test_dividends_are_taxable_and_raise_the_basis():
    acct = account(TaxableBrokerage, market_value=100_000, cost_basis=60_000,
                   growth_rate=0.07, distribution_yield=0.02)
    row = acct.project(1).row(1, named=True)

    assert row["taxable_income"] == pytest.approx(2_000), "dividends, reinvested or not"
    assert row["realized_gain"] == 0.0, "no sale, no gain"


def test_only_the_gain_fraction_of_a_withdrawal_is_taxed():
    """$100k balance on a $60k basis: spending $10k realizes $4k of gain, not $10k.
    Basis is invisible to the tax return and to ACA MAGI."""
    acct = account(TaxableBrokerage, market_value=100_000, cost_basis=60_000,
                   growth_rate=0.0, distribution_yield=0.0, annual_withdrawal=10_000)
    row = acct.project(1).row(1, named=True)

    assert row["cash_flow"] == pytest.approx(10_000)
    assert row["realized_gain"] == pytest.approx(4_000)


def test_a_high_basis_account_is_cheap_to_spend_from():
    cheap = account(TaxableBrokerage, market_value=100_000, cost_basis=95_000,
                    growth_rate=0.0, annual_withdrawal=10_000)
    dear = account(TaxableBrokerage, market_value=100_000, cost_basis=10_000,
                   growth_rate=0.0, annual_withdrawal=10_000)

    assert cheap.project(1)["realized_gain"][1] == pytest.approx(500)
    assert dear.project(1)["realized_gain"][1] == pytest.approx(9_000)
    assert cheap.gain_fraction(100_000) == pytest.approx(0.05)


# ---- traditional -----------------------------------------------------------


def test_a_traditional_withdrawal_is_all_ordinary_income():
    acct = account(TraditionalAccount, market_value=219_312.56, growth_rate=0.0,
                   annual_withdrawal=40_000)
    row = acct.project(1).row(1, named=True)

    assert row["taxable_income"] == pytest.approx(40_000), "principal included"
    assert row["cash_flow"] == pytest.approx(40_000)
    assert row["realized_gain"] == 0.0, "never capital gain, however it was earned"


def test_a_pre_tax_contribution_reduces_agi_and_therefore_magi():
    acct = account(TraditionalAccount, annual_contribution=24_500)
    row = acct.project(1).row(1, named=True)

    assert row["above_the_line_deduction"] == pytest.approx(24_500)
    assert account(
        TraditionalAccount, annual_contribution=24_500, contributions_pre_tax=False
    ).project(1).row(1, named=True)["above_the_line_deduction"] == 0.0


def test_a_roth_conversion_is_income_with_no_cash():
    """Modeled as a withdrawal from the traditional account paired with an equal
    contribution to the Roth: the taxable income appears, the cash nets to zero."""
    traditional = account(TraditionalAccount, market_value=219_312.56,
                          growth_rate=0.0, annual_withdrawal=100_000)
    roth = account(RothAccount, market_value=146_208.37, growth_rate=0.0,
                   annual_contribution=100_000)

    t = traditional.project(1).row(1, named=True)
    r = roth.project(1).row(1, named=True)

    assert t["taxable_income"] == pytest.approx(100_000)
    assert t["cash_flow"] + r["cash_flow"] == pytest.approx(0.0)
    assert r["taxable_income"] == 0.0
    assert roth.balance_at(2027) == pytest.approx(246_208.37)


# ---- Roth ------------------------------------------------------------------


def test_roth_withdrawals_are_invisible_to_the_tax_return():
    acct = account(RothAccount, market_value=52_237.63, growth_rate=0.05,
                   annual_withdrawal=20_000)
    df = acct.project(3)

    assert df["cash_flow"][1] == pytest.approx(20_000)
    assert df["taxable_income"].sum() == 0.0
    assert df["realized_gain"].sum() == 0.0
    assert df["above_the_line_deduction"].sum() == 0.0


# ---- HSA -------------------------------------------------------------------


def test_hsa_contributions_lower_magi_and_qualified_withdrawals_are_free():
    acct = account(HSA, market_value=79_739.55, growth_rate=0.06, cash_sleeve=2_000,
                   annual_contribution=8_750, annual_withdrawal=5_000)
    row = acct.project(1).row(1, named=True)

    assert row["above_the_line_deduction"] == pytest.approx(8_750)
    assert row["taxable_income"] == 0.0, "qualified medical, so free"
    assert row["cash_flow"] == pytest.approx(5_000 - 8_750)


def test_a_non_medical_hsa_withdrawal_is_ordinary_income():
    acct = account(HSA, market_value=79_739.55, growth_rate=0.0,
                   annual_withdrawal=5_000, qualified_medical_withdrawals=False)
    assert acct.project(1).row(1, named=True)["taxable_income"] == pytest.approx(5_000)


def test_california_taxes_the_hsa_internally():
    """CA does not recognize HSAs, so the account's own dividends are state income
    every year — a column the federal ledger correctly shows as zero."""
    acct = account(HSA, market_value=79_739.55, distribution_yield=0.015)

    assert acct.project(1)["taxable_income"].sum() == 0.0
    assert acct.state_taxable_income(79_739.55) == pytest.approx(1_196.09, abs=0.01)


# ---- serialization ---------------------------------------------------------


@pytest.mark.parametrize(
    "cls", [Cash, TaxableBrokerage, TraditionalAccount, RothAccount, HSA]
)
def test_every_account_round_trips_through_json(cls):
    acct = account(cls, annual_contribution=1_000, annual_withdrawal=500,
                   distribution_yield=0.02, cash_sleeve=100)
    reloaded = from_dict(acct.to_dict())

    assert isinstance(reloaded, cls)
    assert reloaded.project(10).equals(acct.project(10))
