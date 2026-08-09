"""The §1202 per-issuer cap, applied across positions.

**The cap is per taxpayer, per issuer, and cumulative** — §1202(b)(1). For any one
corporation, the eligible gain a taxpayer may take into account is the *greater*
of:

1. **\\$15M** (2026, post-OBBBA; \\$7.5M married filing separately; indexed after
   2026), **reduced by eligible gain already taken into account for that same
   corporation in prior years**, or
2. **10× the aggregate adjusted basis** of that issuer's stock disposed of *during
   the current year*.

Grants, certificates and tax lots do not appear in that test. Two grants in one
company share one cap; two different companies each get their own.

Two details that a per-position model cannot express, and which this module
exists to get right:

- **The reduction is by *eligible gain*, not by excluded gain.** At the 3-year
  50% tier, \\$15M of eligible gain excludes only \\$7.5M — and still exhausts the
  cap. Selling early therefore wastes cap as well as exclusion.
- **The \\$15M branch is cumulative; the 10× branch is not.** Prior years reduce
  the fixed-dollar limit but not the 10×-basis alternative, so a taxpayer with a
  large basis can have annual capacity after the \\$15M is gone.

Positions report their *own* view of the cap (correct when they are the only
position for that issuer). Feeding them through :func:`apply_issuer_caps` or
:func:`cap_projection` re-decides the allocation with all of them in view::

    from firetracker.tax import cap_projection
    df = cap_projection(scenario.positions, n_years=20)
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

import polars as pl

from ..asset_classes.base import LEDGER_SCHEMA, EquityType, combine

__all__ = [
    "STATUTORY_CAP_2026",
    "QsbsDisposal",
    "collect_disposals",
    "apply_issuer_caps",
    "cap_projection",
    "issuer_summary",
]


STATUTORY_CAP_2026 = 15_000_000.0
"""Fixed-dollar per-issuer limit for stock acquired after 7/4/2025. Halve it for
married filing separately; it is inflation-indexed for tax years after 2026."""

BASIS_MULTIPLE = 10.0
"""The alternative limit: 10× the basis of the issuer's stock sold this year."""


@dataclass
class QsbsDisposal:
    """One position's sale, after the issuer-level cap has been applied."""

    position: str
    issuer: str
    year: int
    gain: float
    """Total capital gain realized on the sale."""

    basis: float
    exclusion_pct: float
    """Tier from the holding period: 0.50 / 0.75 / 1.00, or 0 if too early."""

    eligible_gain: float = 0.0
    """Gain that fit under the cap. This is what consumes the \\$15M."""

    excluded_gain: float = 0.0
    """``eligible_gain × exclusion_pct`` — excluded from federal gross income, so
    absent from AGI and from ACA MAGI."""

    capped_out: float = 0.0
    """Gain that would have been excluded but for the cap. Worth reporting: it is
    the part taxed at the §1202 28% rate rather than at the usual LTCG rates."""

    @property
    def taxable_gain(self) -> float:
        """Federally taxable gain after the exclusion."""
        return self.gain - self.excluded_gain

    @property
    def state_taxable_gain(self) -> float:
        """California does not conform to §1202, so it taxes the whole gain."""
        return self.gain


def _qsbs_positions(positions) -> list:
    """Positions that dispose of QSBS during the projection."""
    out = []
    for p in positions:
        if not getattr(p, "qsbs_eligible", False):
            continue
        if getattr(p, "disposed_year", None) is None:
            continue
        out.append(p)
    return out


def collect_disposals(positions) -> list[QsbsDisposal]:
    """Read each QSBS position's sale, *before* any cap is applied.

    The gain and tier come from the position — it owns its own waterfall and its
    own holding period. Only the cap is decided here.
    """
    disposals = []
    for p in _qsbs_positions(positions):
        period = max(0, p.disposed_year - p.start_year)
        if p.exit_valuation is None:
            proceeds = p.value_at(period) * (1.0 - p.disposal_cost_pct)
        else:
            proceeds = p.proceeds_for_valuation(p.exit_valuation, period=period)

        gain = proceeds - p.basis
        if gain <= 0.0:
            continue

        disposals.append(
            QsbsDisposal(
                position=p.name,
                issuer=p.issuer or p.name,
                year=p.disposed_year,
                gain=gain,
                basis=p.basis,
                exclusion_pct=p.qsbs_exclusion_pct(),
            )
        )
    return disposals


def apply_issuer_caps(
    positions, *, statutory_cap: float | None = None
) -> list[QsbsDisposal]:
    """Allocate each issuer's one cap across every sale of that issuer's stock.

    ``statutory_cap`` overrides the limit for every issuer; by default each
    issuer's limit is the largest ``qsbs_cap`` among its own positions, so a
    hand-edited snapshot still governs.

    Within a year, capacity goes to the **highest exclusion tier first** — that is
    the allocation a taxpayer would choose, and the choice is theirs to make. Ties
    are split pro rata by gain.
    """
    disposals = collect_disposals(positions)
    by_issuer: dict[str, list[QsbsDisposal]] = defaultdict(list)
    for d in disposals:
        by_issuer[d.issuer].append(d)

    caps = _issuer_caps(positions, statutory_cap)

    for issuer, group in by_issuer.items():
        fixed_cap = caps.get(issuer, STATUTORY_CAP_2026)
        eligible_used = 0.0

        by_year: dict[int, list[QsbsDisposal]] = defaultdict(list)
        for d in group:
            by_year[d.year].append(d)

        for year in sorted(by_year):
            in_year = by_year[year]
            basis_sold = sum(d.basis for d in in_year)

            # The statute's "greater of": the fixed limit is spent down by prior
            # years, the 10x-basis alternative is not.
            remaining_fixed = fixed_cap - eligible_used
            capacity = max(remaining_fixed, BASIS_MULTIPLE * basis_sold)

            # Best tier first — cap spent on a 50% tier excludes half as much.
            for d in sorted(in_year, key=lambda d: (-d.exclusion_pct, -d.gain)):
                d.eligible_gain = max(0.0, min(d.gain, capacity))
                d.excluded_gain = d.eligible_gain * d.exclusion_pct
                d.capped_out = (d.gain - d.eligible_gain) * d.exclusion_pct
                capacity -= d.eligible_gain
                eligible_used += d.eligible_gain

    return disposals


def _issuer_caps(positions, statutory_cap: float | None) -> dict[str, float]:
    caps: dict[str, float] = {}
    for p in _qsbs_positions(positions):
        issuer = p.issuer or p.name
        cap = statutory_cap if statutory_cap is not None else p.qsbs_cap
        caps[issuer] = max(caps.get(issuer, 0.0), cap)
    return caps


def cap_projection(
    positions, n_years: int, *, statutory_cap: float | None = None
) -> pl.DataFrame:
    """Project every position, then correct the QSBS split at issuer level.

    Same shape as :func:`~firetracker.asset_classes.base.combine`; only the
    ``realized_gain`` / ``excluded_gain`` of QSBS sale rows change.
    """
    df = combine(*positions, n_years=n_years)
    corrected = [d for d in apply_issuer_caps(positions, statutory_cap=statutory_cap)]
    if not corrected:
        return df

    fixes = pl.DataFrame(
        {
            "name": [d.position for d in corrected],
            "year": [d.year for d in corrected],
            "_realized": [d.taxable_gain for d in corrected],
            "_excluded": [d.excluded_gain for d in corrected],
        },
        schema_overrides={"year": pl.Int32},
    )

    return (
        df.with_row_index("_row")
        .join(fixes, on=["name", "year"], how="left")
        .sort("_row")
        .with_columns(
            realized_gain=pl.coalesce("_realized", "realized_gain"),
            excluded_gain=pl.coalesce("_excluded", "excluded_gain"),
        )
        .select(list(LEDGER_SCHEMA))
    )


def issuer_summary(
    positions, *, statutory_cap: float | None = None
) -> list[dict]:
    """One row per issuer: cap, what was used, what was left, what it cost.

    ``cap_wasted`` is the part of the cap consumed by a below-100% tier — cap
    spent without buying a full exclusion, which is the hidden cost of selling
    before five years.
    """
    disposals = apply_issuer_caps(positions, statutory_cap=statutory_cap)
    caps = _issuer_caps(positions, statutory_cap)

    rows = []
    for issuer in sorted({d.issuer for d in disposals}):
        mine = [d for d in disposals if d.issuer == issuer]
        eligible = sum(d.eligible_gain for d in mine)
        cap = caps.get(issuer, STATUTORY_CAP_2026)
        rows.append(
            {
                "issuer": issuer,
                "fixed_cap": cap,
                "gain": sum(d.gain for d in mine),
                "eligible_gain": eligible,
                "excluded_gain": sum(d.excluded_gain for d in mine),
                "federal_taxable_gain": sum(d.taxable_gain for d in mine),
                "state_taxable_gain": sum(d.state_taxable_gain for d in mine),
                "cap_remaining": max(0.0, cap - eligible),
                "cap_wasted": sum(
                    d.eligible_gain * (1.0 - d.exclusion_pct) for d in mine
                ),
            }
        )
    return rows
