"""The §1202 per-issuer cap across positions.

The cap is per taxpayer, per issuer, cumulative — §1202(b)(1). No single position
can enforce it, which is the entire reason `firetracker.tax` exists.
"""

import datetime as dt

import polars as pl
import pytest

from firetracker.asset_classes import Home, StartupEquity
from firetracker.tax import (
    STATUTORY_CAP_2026,
    apply_issuer_caps,
    cap_projection,
    issuer_summary,
)

EXERCISE = dt.date(2025, 9, 3)
VESTING_START = dt.date(2025, 5, 26)


def grant(name, shares, ownership_pct, vesting_years, **overrides) -> StartupEquity:
    params = dict(
        name=name,
        issuer="Specter",
        as_of=dt.date(2026, 8, 8),
        shares=shares,
        strike_price=0.35,
        fmv_per_share=3.52,
        exercise_date=EXERCISE,
        vesting_start=VESTING_START,
        vesting_years=vesting_years,
        ownership_pct=ownership_pct,
        common_pool_pct=0.45,
        preference_stack=150_000_000.0,
        qsbs_eligible=True,
    )
    params.update(overrides)
    return StartupEquity(**params)


def option_grant(**overrides) -> StartupEquity:
    return grant("Specter option grant", 30_000, 0.0015, 4.0, **overrides)


def founder_grant(**overrides) -> StartupEquity:
    return grant("Specter founder grant", 57_000, 0.00285, 6.0, **overrides)


def both(**overrides) -> list[StartupEquity]:
    return [option_grant(**overrides), founder_grant(**overrides)]


# ---- one cap, however many grants -----------------------------------------


def test_two_grants_sold_together_share_one_cap():
    """$5B exit: $21.75M of gain between them, of which exactly $15M is eligible."""
    positions = both(disposed_year=2036, exit_valuation=5e9)
    disposals = apply_issuer_caps(positions)

    assert sum(d.gain for d in disposals) == pytest.approx(
        0.00435 * 5e9 - 30_450.0, rel=0.001
    )
    assert sum(d.eligible_gain for d in disposals) == pytest.approx(15_000_000.0)
    assert sum(d.excluded_gain for d in disposals) == pytest.approx(15_000_000.0)


def test_each_grant_carries_the_full_cap_and_the_layer_stops_the_double_count():
    """The snapshots both say $15M, because that is the truth about the issuer.
    Summing the positions' own answers would shelter $30M — hence the layer."""
    positions = both(disposed_year=2036, exit_valuation=5e9)

    assert all(p.qsbs_cap == STATUTORY_CAP_2026 for p in positions)
    naive = sum(p.split_gain(p.proceeds_for_valuation(5e9, period=10) - p.basis)[1]
                for p in positions)
    assert naive == pytest.approx(21_719_550.0, rel=0.001), "double-counted"

    capped = sum(d.excluded_gain for d in apply_issuer_caps(positions))
    assert capped == pytest.approx(15_000_000.0)


def test_selling_one_grant_alone_gets_the_whole_cap():
    """The bug the proportional split had: a $7.49M gain is fully under the $15M
    issuer cap, so all of it is excluded — no 30/87 haircut."""
    disposals = apply_issuer_caps([option_grant(disposed_year=2031, exit_valuation=5e9)])

    (d,) = disposals
    assert d.gain == pytest.approx(7_489_500.0, rel=0.001)
    assert d.excluded_gain == pytest.approx(d.gain), "entirely excluded"
    assert d.taxable_gain == pytest.approx(0.0, abs=1.0)


def test_separate_issuers_get_separate_caps():
    specter = option_grant(disposed_year=2036, exit_valuation=5e9)
    summitry = grant(
        "Summitry", 65_000, 0.01, 4.0,
        issuer="Summitry", strike_price=1.0, fmv_per_share=1.0,
        disposed_year=2036, exit_valuation=5e9,
    )
    summary = {r["issuer"]: r for r in issuer_summary([specter, summitry])}

    assert summary["Specter"]["eligible_gain"] == pytest.approx(7_489_500.0, rel=0.001)
    assert summary["Summitry"]["eligible_gain"] == pytest.approx(15_000_000.0)
    assert summary["Specter"]["cap_remaining"] > 0.0
    assert summary["Summitry"]["cap_remaining"] == 0.0


# ---- cumulative across years ----------------------------------------------


def test_the_cap_does_not_reset_each_year():
    """Founder grant in 2031, option grant in 2033. The second sale's capacity is
    $15M minus what 2031 already used — tranching does not multiply the cap."""
    positions = [
        founder_grant(disposed_year=2031, exit_valuation=5e9),
        option_grant(disposed_year=2033, exit_valuation=5e9),
    ]
    disposals = {d.position: d for d in apply_issuer_caps(positions)}

    first = disposals["Specter founder grant"]
    second = disposals["Specter option grant"]

    assert first.eligible_gain == pytest.approx(14_230_050.0, rel=0.001), "gain < cap"
    assert second.eligible_gain == pytest.approx(
        15_000_000.0 - first.eligible_gain, rel=0.01
    )
    assert second.capped_out > 0.0, "most of the second sale is unsheltered"
    assert sum(d.eligible_gain for d in disposals.values()) == pytest.approx(15e6)


def test_an_early_sale_burns_cap_without_buying_a_full_exclusion():
    """The reduction is by *eligible* gain, not by excluded gain. A 3-year sale
    spends $15M of cap to exclude only $7.5M — and leaves nothing for later."""
    positions = [
        founder_grant(disposed_year=2028, exit_valuation=1e10),   # 3 years -> 50%
        option_grant(disposed_year=2036, exit_valuation=1e10),    # 11 years -> 100%
    ]
    disposals = {d.position: d for d in apply_issuer_caps(positions)}
    early = disposals["Specter founder grant"]
    later = disposals["Specter option grant"]

    assert early.exclusion_pct == 0.50
    assert early.eligible_gain == pytest.approx(15_000_000.0)
    assert early.excluded_gain == pytest.approx(7_500_000.0)

    # The fixed limit is exhausted, so the later sale is left with only the
    # 10x-basis branch: 10 x $10,500. A $15M gain shelters $105,000 of itself.
    assert later.eligible_gain == pytest.approx(105_000.0)
    assert later.capped_out == pytest.approx(later.gain - 105_000.0)

    (summary,) = issuer_summary(positions)
    assert summary["cap_wasted"] == pytest.approx(7_500_000.0)
    assert summary["cap_remaining"] == 0.0


# ---- the two branches of the limit ----------------------------------------


def test_ten_times_basis_governs_when_the_basis_is_large():
    """Specter's 10x basis is only $304,500, so the $15M floor governs there. With
    a big enough basis the alternative branch wins."""
    expensive = grant(
        "Specter option grant", 87_000, 0.00435, 4.0,
        strike_price=20.0, fmv_per_share=25.0,
        disposed_year=2036, exit_valuation=1e10,
    )
    assert expensive.basis == pytest.approx(1_740_000.0)

    (d,) = apply_issuer_caps([expensive])
    assert d.eligible_gain == pytest.approx(17_400_000.0), "10 x basis beats $15M"


def test_the_ten_times_branch_is_not_spent_down_by_prior_years():
    """The fixed limit is cumulative; the 10x-basis alternative is computed fresh
    on the basis of stock sold in the current year."""
    positions = [
        grant("early", 87_000, 0.00435, 4.0, strike_price=20.0, fmv_per_share=25.0,
              issuer="Specter", disposed_year=2031, exit_valuation=1e10),
        grant("later", 87_000, 0.00435, 4.0, strike_price=20.0, fmv_per_share=25.0,
              issuer="Specter", disposed_year=2033, exit_valuation=1e10),
    ]
    disposals = {d.position: d for d in apply_issuer_caps(positions)}

    assert disposals["early"].eligible_gain == pytest.approx(17_400_000.0)
    # $15M fixed is long gone, but 10 x $1.74M of basis sold in 2033 still applies.
    assert disposals["later"].eligible_gain == pytest.approx(17_400_000.0)


def test_capacity_goes_to_the_best_tier_first():
    """Two sales in one year at different tiers: cap spent on a 100% tier excludes
    twice as much, so that is where it goes."""
    positions = [
        # Exercised later, so 2029 is only three years for this one.
        founder_grant(exercise_date=dt.date(2026, 6, 1), disposed_year=2029,
                      exit_valuation=1e10),
        option_grant(disposed_year=2029, exit_valuation=1e10),  # 4 years -> 75%
    ]
    disposals = {d.position: d for d in apply_issuer_caps(positions)}

    best = disposals["Specter option grant"]
    worst = disposals["Specter founder grant"]

    assert worst.exclusion_pct == 0.50
    assert best.exclusion_pct == 0.75
    # The 75% sale fills up first, all $14,989,500 of it; the 50% sale gets the
    # $10,500 left over even though its own gain is far larger.
    assert best.eligible_gain == pytest.approx(best.gain)
    assert worst.eligible_gain == pytest.approx(15_000_000.0 - best.gain)
    assert worst.gain > best.gain, "size does not win, tier does"


# ---- the projection frame -------------------------------------------------


def test_cap_projection_corrects_the_ledger_and_leaves_everything_else_alone():
    house = Home(name="San Mateo house", as_of=dt.date(2026, 8, 8),
                 market_value=1_500_000, growth_rate=0.01)
    positions = [*both(disposed_year=2036, exit_valuation=5e9), house]

    df = cap_projection(positions, n_years=12)
    sale = df.filter(pl.col("year") == 2036, pl.col("kind") == "startup_equity")

    assert df.columns == [
        "name", "kind", "liquidity", "period", "year", "asset_value", "liability",
        "equity", "cash_flow", "taxable_income", "deductible_expense",
        "above_the_line_deduction", "realized_gain", "excluded_gain", "held",
    ]
    assert sale["excluded_gain"].sum() == pytest.approx(15_000_000.0)
    assert sale["realized_gain"].sum() == pytest.approx(
        0.00435 * 5e9 - 30_450.0 - 15_000_000.0, rel=0.001
    )
    # Untouched positions and untouched years project exactly as before.
    assert df.filter(pl.col("name") == "San Mateo house").equals(
        house.project(12)
    )
    assert df.filter(pl.col("year") == 2026)["realized_gain"].sum() == 0.0


def test_a_projection_with_no_qsbs_sale_is_unchanged():
    house = Home(name="house", as_of=dt.date(2026, 8, 8), market_value=1_000_000)
    assert cap_projection([house], n_years=5).equals(house.project(5))


def test_positions_that_never_sell_are_ignored():
    assert apply_issuer_caps(both()) == []


def test_a_worthless_exit_produces_no_disposal():
    """Below the preference stack there is no gain, so nothing consumes the cap."""
    assert apply_issuer_caps(both(disposed_year=2036, exit_valuation=1e8)) == []


def test_the_statutory_cap_can_be_overridden():
    """Married filing separately halves it; it is indexed after 2026."""
    positions = both(disposed_year=2036, exit_valuation=5e9)
    disposals = apply_issuer_caps(positions, statutory_cap=7_500_000.0)

    assert sum(d.eligible_gain for d in disposals) == pytest.approx(7_500_000.0)
