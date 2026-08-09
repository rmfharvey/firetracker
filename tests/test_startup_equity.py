"""StartupEquity — the Specter position, its waterfall, and QSBS at exit.

Numbers marked "spec" are pinned to `docs/initial_info.md` (Startup Equity
section). The LEAN/HEAVY exit tables there were computed independently of this
code, so they are a real check on the waterfall, not a restatement of it.
"""

import datetime as dt

import polars as pl
import pytest

from firetracker.asset_classes import StartupEquity, from_dict

SHARES = 87_000
STRIKE = 0.35
FMV = 3.52
EXERCISE = dt.date(2025, 9, 3)


def specter(**overrides) -> StartupEquity:
    """Ross's Specter position, LEAN cap-table case."""
    params = dict(
        name="Specter equity",
        as_of=dt.date(2026, 8, 8),
        shares=SHARES,
        strike_price=STRIKE,
        fmv_per_share=FMV,
        exercise_date=EXERCISE,
        ownership_pct=0.00435,
        common_pool_pct=0.45,
        preference_stack=150_000_000.0,
        qsbs_eligible=True,
    )
    params.update(overrides)
    return StartupEquity(**params)


def heavy(**overrides) -> StartupEquity:
    """HEAVY case: more dilution, more preferred, a bigger stack."""
    return specter(
        ownership_pct=0.0029,
        common_pool_pct=0.35,
        preference_stack=250_000_000.0,
        **overrides,
    )


# ---- today's position -----------------------------------------------------


def test_todays_value_and_basis_match_the_spec():
    """Spec: 87,000 x $3.52 = $306,240 value, 87,000 x $0.35 = $30,450 basis."""
    pos = specter()

    assert pos.market_value == pytest.approx(306_240.0)
    assert pos.basis == pytest.approx(30_450.0)
    assert pos.market_value - pos.basis == pytest.approx(275_790.0)


def test_period_zero_is_a_snapshot_with_no_cash_flow():
    row = specter().project(5).row(0, named=True)

    assert row["year"] == 2026, "as_of drives period 0"
    assert row["asset_value"] == pytest.approx(306_240.0)
    assert row["liability"] == 0.0
    assert row["cash_flow"] == 0.0
    assert row["kind"] == "startup_equity", "so household totals can exclude it"


def test_the_mark_grows_but_throws_off_nothing():
    df = specter(growth_rate=0.10).project(3)

    assert df["asset_value"][3] == pytest.approx(306_240.0 * 1.10**3)
    assert df["cash_flow"].sum() == 0.0
    assert df["taxable_income"].sum() == 0.0, "private shares are not income"


def test_shares_and_totals_that_disagree_are_rejected():
    with pytest.raises(ValueError, match="market_value is 999,999.00"):
        specter(market_value=999_999.0)


def test_qsbs_without_an_exercise_date_is_rejected():
    with pytest.raises(ValueError, match="qsbs_eligible needs an exercise_date"):
        StartupEquity(name="x", shares=100, qsbs_eligible=True)


# ---- the waterfall --------------------------------------------------------


@pytest.mark.parametrize(
    "valuation, expected",
    [
        (100_000_000, 0.0),          # spec: below the stack, common is wiped out
        (250_000_000, 966_667.0),    # spec: ~$970,000
        (500_000_000, 2_175_000.0),  # spec: ~$2,180,000
        (1_000_000_000, 4_350_000.0),  # spec: ~$4,350,000
        (2_000_000_000, 8_700_000.0),  # spec: ~$8,700,000
    ],
)
def test_lean_waterfall_matches_the_spec_table(valuation, expected):
    assert specter().proceeds_for_valuation(valuation) == pytest.approx(
        expected, rel=0.005
    )


@pytest.mark.parametrize(
    "valuation, expected",
    [
        (100_000_000, 0.0),          # spec: $0
        (250_000_000, 0.0),          # spec: ~$0, under the stack
        (500_000_000, 1_450_000.0),  # spec: ~$1,450,000
        (1_000_000_000, 2_900_000.0),  # spec: ~$2,900,000
    ],
)
def test_heavy_waterfall_matches_the_spec_table(valuation, expected):
    assert heavy().proceeds_for_valuation(valuation) == pytest.approx(
        expected, rel=0.005
    )


def test_payout_is_a_cliff_not_a_ramp():
    """The whole point of modeling the stack: doubling a small exit can still pay
    nothing, while the same doubling higher up is linear."""
    pos = specter()

    assert pos.proceeds_for_valuation(75_000_000) == 0.0
    assert pos.proceeds_for_valuation(150_000_000) == 0.0
    assert pos.proceeds_for_valuation(1_000_000_000) == pytest.approx(
        2 * pos.proceeds_for_valuation(500_000_000), rel=0.005
    )


def test_conversion_threshold_is_where_the_preferred_stops_taking_preference():
    pos = specter()  # 55% preferred, $150M stack
    assert pos.conversion_threshold == pytest.approx(150e6 / 0.55)

    just_below = pos.proceeds_for_valuation(pos.conversion_threshold - 1_000)
    just_above = pos.proceeds_for_valuation(pos.conversion_threshold + 1_000)
    assert just_below == pytest.approx(just_above, rel=1e-3), "continuous at the kink"


def test_participating_preferred_costs_common_real_money():
    valuation = 1_000_000_000
    plain = specter().proceeds_for_valuation(valuation)
    participating = specter(participating=True).proceeds_for_valuation(valuation)

    assert participating < plain
    # Preference off the top, then pro rata: 0.435% of ($1B - $150M).
    assert participating == pytest.approx(0.00435 * 850e6, rel=0.005)


def test_dilution_only_applies_when_asked_for():
    pos = specter(annual_dilution_rate=0.05, disposed_year=2036, exit_valuation=1e9)
    # 10 years of 5% decay off a pro-forma percentage.
    assert pos.ownership_at(10) == pytest.approx(0.00435 * 0.95**10)
    assert specter().ownership_at(10) == pytest.approx(0.00435)


# ---- QSBS at exit ---------------------------------------------------------


def exit_row(pos: StartupEquity) -> dict:
    df = pos.project(pos.disposed_year - pos.start_year + 1)
    return df.filter(pl.col("year") == pos.disposed_year).row(0, named=True)


def test_full_exclusion_after_five_years_leaves_no_federal_gain():
    pos = specter(disposed_year=2036, exit_valuation=1_000_000_000)
    row = exit_row(pos)

    assert row["cash_flow"] == pytest.approx(4_350_000.0, rel=0.005)
    assert row["realized_gain"] == 0.0, "100% federal exclusion"
    assert row["excluded_gain"] == pytest.approx(4_350_000.0 - 30_450.0, rel=0.005)
    assert row["asset_value"] == 0.0
    assert not row["held"]


@pytest.mark.parametrize(
    "year, tier",
    [(2027, 0.0), (2028, 0.50), (2029, 0.75), (2030, 1.00), (2036, 1.00)],
)
def test_exclusion_tiers_follow_the_holding_period(year, tier):
    """OBBBA tiers for stock acquired after 7/4/2025: 50% at 3yr, 75% at 4, 100% at 5.
    Exercise was 9/3/2025, so a 2030 sale is the first fully-excluded one."""
    pos = specter(disposed_year=year, exit_valuation=1_000_000_000)
    row = exit_row(pos)
    gain = row["realized_gain"] + row["excluded_gain"]

    assert pos.qsbs_exclusion_pct() == tier
    assert row["excluded_gain"] == pytest.approx(gain * tier)
    assert row["realized_gain"] == pytest.approx(gain * (1 - tier))


def test_a_january_sale_in_the_fifth_year_is_only_four_years():
    """The trap the year-granular default hides: 9/3/2025 + Jan 2030 is 4.4 years,
    so the exclusion is 75%, not 100%."""
    coarse = specter(disposed_year=2030, exit_valuation=1e9)
    precise = specter(disposal_date=dt.date(2030, 1, 15), exit_valuation=1e9)

    assert coarse.qsbs_exclusion_pct() == 1.00
    assert precise.qsbs_exclusion_pct() == 0.75
    assert precise.holding_years() == pytest.approx(4.37, abs=0.01)


def test_the_cap_is_the_greater_of_fifteen_million_or_ten_times_basis():
    pos = specter(disposed_year=2036, exit_valuation=5_000_000_000)
    # 10x basis is only $304,500, so the $15M floor governs (spec says the same).
    assert pos.qsbs_cap_applied == pytest.approx(15_000_000.0)

    row = exit_row(pos)
    gain = row["realized_gain"] + row["excluded_gain"]
    assert gain == pytest.approx(0.00435 * 5e9 - 30_450.0, rel=0.005)
    assert row["excluded_gain"] == pytest.approx(15_000_000.0)
    assert row["realized_gain"] == pytest.approx(gain - 15_000_000.0)


def test_california_still_taxes_the_excluded_gain():
    pos = specter(disposed_year=2036, exit_valuation=1_000_000_000)
    row = exit_row(pos)
    gain = row["realized_gain"] + row["excluded_gain"]

    assert pos.state_taxable_gain(gain) == pytest.approx(gain), "CA does not conform"
    assert pos.split_gain(gain)[0] == 0.0, "but the federal return sees nothing"
    # ~13.3% of the whole gain is the real cost of a "tax-free" exit.
    assert gain * 0.133 == pytest.approx(574_000, rel=0.01)


def test_conforming_state_would_exclude_it_too():
    pos = specter(
        disposed_year=2036, exit_valuation=1e9, state_conforms_to_qsbs=True
    )
    gain = 4_350_000.0 - 30_450.0
    assert pos.state_taxable_gain(gain) == 0.0


def test_without_qsbs_the_whole_gain_is_taxable():
    pos = specter(disposed_year=2036, exit_valuation=1e9, qsbs_eligible=False)
    row = exit_row(pos)

    assert row["excluded_gain"] == 0.0
    assert row["realized_gain"] == pytest.approx(4_350_000.0 - 30_450.0, rel=0.005)


def test_a_worthless_exit_realizes_no_gain_and_no_loss_credit():
    pos = specter(disposed_year=2036, exit_valuation=100_000_000)
    row = exit_row(pos)

    assert row["cash_flow"] == 0.0
    assert row["realized_gain"] == 0.0
    assert row["excluded_gain"] == 0.0


def test_a_secondary_sale_with_no_exit_valuation_uses_the_mark():
    pos = specter(disposed_year=2030, growth_rate=0.0, disposal_cost_pct=0.02)
    row = exit_row(pos)

    assert row["cash_flow"] == pytest.approx(306_240.0 * 0.98)


# ---- the two grants -------------------------------------------------------
#
# The 87,000 shares are two grants sharing one exercise: 30,000 on a 4-year vest
# and 57,000 on a 6-year vest, both from 2025-05-26 with a 1-year cliff. Value
# today is identical either way; the leave-early case is not, so they are modeled
# as separate positions.

VESTING_START = dt.date(2025, 5, 26)


def option_grant(**overrides) -> StartupEquity:
    return specter(
        name="Specter option grant", issuer="Specter",
        shares=30_000, ownership_pct=0.0015, qsbs_cap=15_000_000 * 30 / 87,
        vesting_start=VESTING_START, vesting_years=4.0, **overrides,
    )


def founder_grant(**overrides) -> StartupEquity:
    return specter(
        name="Specter founder grant", issuer="Specter",
        shares=57_000, ownership_pct=0.00285, qsbs_cap=15_000_000 * 57 / 87,
        vesting_start=VESTING_START, vesting_years=6.0, **overrides,
    )


def test_the_two_grants_reconcile_to_the_spec_totals():
    a, b = option_grant(), founder_grant()

    assert a.shares + b.shares == SHARES
    assert a.market_value + b.market_value == pytest.approx(306_240.0)
    assert a.basis + b.basis == pytest.approx(30_450.0)
    assert a.ownership_pct + b.ownership_pct == pytest.approx(0.00435)


def test_splitting_the_position_does_not_change_the_payout():
    """The waterfall is linear in ownership, so two grants pay exactly what one
    combined position would. That is what makes the split safe."""
    for valuation in (250e6, 500e6, 1e9):
        split = option_grant().proceeds_for_valuation(
            valuation
        ) + founder_grant().proceeds_for_valuation(valuation)
        assert split == pytest.approx(specter().proceeds_for_valuation(valuation))


def test_the_qsbs_cap_is_per_issuer_not_per_grant():
    """Two grants in one company share ONE §1202 cap. Splitting it by share count
    is exact here because the lots share a strike and sell together — leaving each
    at the full $15M would shelter twice what the law allows."""
    a, b = option_grant(), founder_grant()
    assert a.qsbs_cap_applied + b.qsbs_cap_applied == pytest.approx(15_000_000.0)
    assert a.issuer == b.issuer == "Specter"

    # A $5B exit: $21.75M of gain, of which exactly $15M may be excluded.
    rows = [
        exit_row(g(disposed_year=2036, exit_valuation=5e9))
        for g in (option_grant, founder_grant)
    ]
    assert sum(r["excluded_gain"] for r in rows) == pytest.approx(15_000_000.0)
    assert sum(r["realized_gain"] for r in rows) == pytest.approx(
        0.00435 * 5e9 - 30_450.0 - 15_000_000.0, rel=0.005
    )


# ---- vesting --------------------------------------------------------------


def test_early_exercise_with_an_83b_values_every_share():
    """The shares are owned outright — the exercise even happened three months
    before the cliff. Unvested shares are only repurchasable if he leaves, which
    is a scenario, not the default."""
    grant = founder_grant()
    assert grant.exercise_date > VESTING_START
    assert grant.vested_fraction(2026) < 1.0
    assert grant.shares_counted(2026) == 57_000
    assert grant.project(1).row(0, named=True)["asset_value"] == pytest.approx(200_640.0)


def test_the_cliff_is_measured_in_days_not_calendar_years():
    """Vesting started 2025-05-26, so the cliff is 2026-05-26 — not "sometime in
    2026". A year-granular model would vest the whole first tranche months early."""
    grant = option_grant(value_vested_only=True)

    assert grant.vested_fraction(2026, on=dt.date(2026, 5, 25)) == 0.0
    assert grant.vested_fraction(2026, on=dt.date(2026, 5, 27)) == pytest.approx(
        0.25, abs=0.001
    )


@pytest.mark.parametrize(
    "year, option_pct, founder_pct",
    [
        (2025, 0.0, 0.0),      # pre-cliff
        (2026, 0.300, 0.200),  # as_of 2026-08-08: 14.4 months in
        (2027, 0.550, 0.367),
        (2029, 1.000, 0.700),  # the 4-year grant is done
        (2031, 1.000, 1.000),  # the 6-year grant catches up
    ],
)
def test_the_two_schedules_diverge(year, option_pct, founder_pct):
    assert option_grant().vested_fraction(year) == pytest.approx(option_pct, abs=0.002)
    assert founder_grant().vested_fraction(year) == pytest.approx(founder_pct, abs=0.002)


def test_leaving_today_forfeits_most_of_the_position():
    """The number that matters for a leave-now decision: 20,433 of 87,000 shares."""
    vested = sum(
        g(value_vested_only=True).shares_counted(2026)
        for g in (option_grant, founder_grant)
    )
    assert vested == pytest.approx(20_433, abs=1)


def test_vested_only_scales_the_exit_too():
    grants = [
        g(value_vested_only=True, disposed_year=2027, exit_valuation=1_000_000_000)
        for g in (option_grant, founder_grant)
    ]
    proceeds = sum(exit_row(g)["cash_flow"] for g in grants)
    # 55% of the 4-year grant and 36.7% of the 6-year one, not 50% of the whole.
    assert proceeds == pytest.approx(
        4_350_000.0 * (0.0015 * 0.550 + 0.00285 * 0.367) / 0.00435, rel=0.01
    )


# ---- reading it by hand ---------------------------------------------------


def test_exit_table_gives_the_scenario_grid():
    pos = specter(disposed_year=2036, exit_valuation=1e9)
    rows = pos.exit_table([100e6, 250e6, 1e9])

    assert [r["proceeds"] for r in rows] == pytest.approx(
        [0.0, 966_667.0, 4_350_000.0], rel=0.005
    )
    assert rows[2]["federal_taxable_gain"] == 0.0
    assert rows[2]["state_taxable_gain"] == pytest.approx(4_350_000.0 - 30_450.0, rel=0.005)


def test_round_trips_through_json(tmp_path):
    pos = specter(
        disposed_year=2036, exit_valuation=1e9, vesting_start=EXERCISE, growth_rate=0.12
    )
    reloaded = from_dict(pos.to_dict())

    assert isinstance(reloaded, StartupEquity)
    assert reloaded.exercise_date == EXERCISE
    assert reloaded.project(12).equals(pos.project(12))
