"""Startup equity: shares acquired by exercising options, sold through a waterfall.

Three things make this position unlike every other one in the model, and each is
modeled explicitly rather than approximated:

**The mark is not a price.** While the company is private, ``asset_value`` is
``shares × fmv_per_share`` — a 409A valuation, which exists for tax purposes and
is not an amount anyone will pay you. ``KIND`` is ``"startup_equity"`` so a
household total can filter this position out and ask "does the plan work without
it?", which is how the base plan is supposed to be read.

**Proceeds come from the waterfall, not from the mark.** At an exit the preferred
stack is paid first, and only then does common split what is left. The payout
curve is therefore flat at \\$0 up to the stack and then linear — a cliff, not a
ramp. ``proceeds_for_valuation()`` implements the standard 1× non-participating
mechanic: preferred takes the *greater* of its preference or its as-converted
share, whichever is better for them, which is what makes a \\$250M exit worth
roughly nothing and a \\$1B exit worth millions.

**Tax at exit is QSBS-tiered by holding period.** Under OBBBA, stock acquired
after 7/4/2025 gets a 50% / 75% / 100% federal exclusion at 3 / 4 / 5 years, and
the excluded portion never enters AGI — so it never enters ACA MAGI either. The
exclusion is capped at the greater of \\$15M or 10× basis. California does not
conform, so the excluded amount is reported separately in ``excluded_gain``: CA
taxes ``realized_gain + excluded_gain``, the federal return and the ACA
calculation see only ``realized_gain``.

Not modeled, on purpose: the exercise itself. An exercise that has already
happened generates no future cash flow, and where the spread was zero at exercise
there is no AMT preference to carry either. Model a *future* exercise as a
position with ``acquired_year`` set and the cash cost booked separately.
"""

from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass
from typing import ClassVar

from .base import EquityType, LedgerRow

__all__ = ["StartupEquity", "QSBS_TIERS"]


# §1202 as amended by OBBBA, for stock acquired after 7/4/2025: (years held,
# fraction of eligible gain excluded from federal income). Checked longest-first.
# Stock acquired on or before 7/4/2025 is all-or-nothing at 5 years — for that,
# set this to ((5, 1.0),).
QSBS_TIERS: tuple[tuple[float, float], ...] = ((5.0, 1.00), (4.0, 0.75), (3.0, 0.50))


@dataclass
class StartupEquity(EquityType):
    """Shares in a private company, held to an exit.

    Inherited parameters worth restating: ``growth_rate`` is the *real* growth of
    the 409A mark (informational only — it does not drive the exit), ``cost_basis``
    is the tax basis and defaults to ``shares × strike_price``, ``disposed_year``
    is the exit year, and ``disposal_cost_pct`` covers escrow/fees on the way out.
    """

    # ---- the shares ------------------------------------------------------

    shares: float = 0.0
    """Shares owned outright today. Early-exercised options are shares, not options."""

    strike_price: float = 0.0
    """Price paid per share on exercise. Sets the tax basis."""

    fmv_per_share: float = 0.0
    """Latest 409A fair market value per share. Sets ``market_value``."""

    exercise_date: _dt.date | None = None
    """When the shares were acquired. Starts both the long-term-gain and the QSBS
    clocks — for option-exercised stock, acquisition is the exercise date, not the
    grant date."""

    # ---- vesting ---------------------------------------------------------

    vesting_start: _dt.date | None = None
    """Start of the vesting schedule — the grant's own start date, which is usually
    *earlier* than the exercise date. None means treat the position as fully vested."""

    vesting_years: float = 4.0
    cliff_years: float = 1.0

    value_vested_only: bool = False
    """False values every share owned — correct after an early exercise with an
    83(b), where the shares are yours and only the *unvested* ones are subject to
    repurchase at cost if you leave. Set True to model the leave-early case."""

    # ---- cap table and waterfall ----------------------------------------

    ownership_pct: float = 0.0
    """Your fully-diluted, as-converted ownership — pro-forma at exit, so
    post-SAFE-conversion and post-pool-refresh. ``shares / shares_outstanding``
    overstates this badly and must not be used."""

    common_pool_pct: float = 1.0
    """Fraction of the fully-diluted cap table that is common + options (i.e.
    1 − preferred). This is what decides where the preferred's conversion
    threshold sits, and therefore where common's payout stops being zero."""

    preference_stack: float = 0.0
    """Dollars paid ahead of common at exit, in today's dollars. Also pro-forma at
    exit: the stack grows with every future round, so this is not today's number."""

    participating: bool = False
    """True if the preferred takes its preference *and then also* shares the
    remainder pro rata. 1× non-participating (False) is the usual term, and the
    single assumption most worth confirming from the charter."""

    exit_valuation: float | None = None
    """Total equity value of the company at ``disposed_year``, in today's dollars.
    None means the disposal is a secondary sale at the 409A mark instead."""

    annual_dilution_rate: float = 0.0
    """Extra ownership decay per year, if ``ownership_pct`` is today's figure rather
    than a pro-forma-at-exit one. Leave at 0 when the percentage is already
    pro-forma, or the dilution is counted twice."""

    # ---- QSBS ------------------------------------------------------------

    qsbs_eligible: bool = False
    """§1202 qualified small business stock. Requires a written company
    attestation — assuming it is the most expensive mistake available here."""

    qsbs_cap: float = 15_000_000.0
    """Per-issuer exclusion cap floor (2026: \\$15M, inflation-indexed after 2026).
    The cap actually applied is ``max(qsbs_cap, 10 × basis)``.

    **The real cap is per taxpayer per issuer, not per position.** Two grants in the
    same company modeled as two positions would each claim a full cap and shelter
    twice what the law allows. Until the household layer enforces this across
    positions sharing an ``issuer``, split the cap between them in proportion to
    their shares — which is exact when the lots share a strike and sell together."""

    issuer: str | None = None
    """The company. Positions sharing an issuer share ONE §1202 cap and one
    5-year clock per acquisition date — see ``qsbs_cap``."""

    state_conforms_to_qsbs: bool = False
    """California does not conform. Kept as a parameter so a move to a conforming
    state can be modeled, and so the household tax layer can read the answer off
    the position rather than hardcoding it."""

    disposal_date: _dt.date | None = None
    """Exact sale date, when it matters. The holding period defaults to whole years
    (``disposed_year − exercise year``), which implicitly assumes the sale happens
    on or after the exercise anniversary. A sale in January of the fifth year is
    only four years and drops from a 100% to a 75% exclusion — set this to pin it."""

    KIND: ClassVar[str] = "startup_equity"
    LIQUIDITY: ClassVar[str] = "illiquid"

    def __post_init__(self) -> None:
        super().__post_init__()  # resolves start_year from as_of

        # `market_value` and `cost_basis` are derivable from the share facts, so
        # they are filled in when omitted and *checked* when supplied. A file
        # carrying both a share count and a stale total should fail loudly rather
        # than quietly project the wrong one.
        self._reconcile("market_value", self.shares * self.fmv_per_share)
        self._reconcile("cost_basis", self.shares * self.strike_price)

        if self.qsbs_eligible and self.exercise_date is None:
            raise ValueError(
                f"{self.name}: qsbs_eligible needs an exercise_date — the §1202 "
                "holding period runs from acquisition, and for option-exercised "
                "stock that is the exercise date"
            )
        if self.disposal_date is not None and self.disposed_year is None:
            self.disposed_year = self.disposal_date.year
        if (
            self.disposal_date is not None
            and self.disposal_date.year != self.disposed_year
        ):
            raise ValueError(
                f"{self.name}: disposal_date {self.disposal_date} is not in "
                f"disposed_year {self.disposed_year}"
            )
        if not 0.0 < self.common_pool_pct <= 1.0:
            raise ValueError(
                f"{self.name}: common_pool_pct must be in (0, 1], got "
                f"{self.common_pool_pct}"
            )

    def _reconcile(self, field_name: str, derived: float) -> None:
        supplied = getattr(self, field_name)
        if not derived:
            return
        if not supplied:
            setattr(self, field_name, derived)
        elif abs(supplied - derived) > 0.01:
            raise ValueError(
                f"{self.name}: {field_name} is {supplied:,.2f} but shares × price "
                f"is {derived:,.2f} — fix one of them rather than guessing which "
                f"is right"
            )

    # ---- values ----------------------------------------------------------

    def fmv_at(self, period: int) -> float:
        """409A mark per share after ``period`` years at ``growth_rate``."""
        return self.fmv_per_share * (1.0 + self.growth_rate) ** period

    def _same_day_in(self, year: int) -> _dt.date:
        """The projection's reference day inside ``year``.

        A period-``p`` row means "``p`` years from ``as_of``", so the honest day to
        measure a vesting schedule against is the same month and day as ``as_of``.
        Without an ``as_of`` there is nothing better than the start of the year.
        """
        if self.as_of is None:
            return _dt.date(year, 1, 1)
        try:
            return self.as_of.replace(year=year)
        except ValueError:  # Feb 29 in a non-leap year
            return _dt.date(year, self.as_of.month, 28)

    def vested_fraction(self, year: int, on: _dt.date | None = None) -> float:
        """Fraction vested as of ``year`` (or exactly ``on``, if given).

        Measured in real days from ``vesting_start``, because the grants have real
        dates and a year-granular answer would be wrong by up to twelve months
        either side of the cliff. Vesting is treated as continuous after the cliff
        rather than monthly, so it can run up to one month ahead of a monthly
        schedule.
        """
        if self.vesting_start is None or self.vesting_years <= 0:
            return 1.0
        reference = self._same_day_in(year) if on is None else on
        elapsed = (reference - self.vesting_start).days / 365.25
        if elapsed < self.cliff_years:
            return 0.0
        return min(1.0, max(0.0, elapsed) / self.vesting_years)

    def vested_shares(self, year: int, on: _dt.date | None = None) -> float:
        return self.shares * self.vested_fraction(year, on=on)

    def shares_counted(self, year: int) -> float:
        """Shares carried on the balance sheet. All of them after an early exercise
        with an 83(b); only the vested ones if ``value_vested_only``."""
        if not self.value_vested_only:
            return self.shares
        return self.shares * self.vested_fraction(year)

    def value_at(self, period: int) -> float:
        year = self.start_year + period
        return self.shares_counted(year) * self.fmv_at(period)

    def ownership_at(self, period: int) -> float:
        return self.ownership_pct * (1.0 - self.annual_dilution_rate) ** period

    # ---- the waterfall ---------------------------------------------------

    @property
    def conversion_threshold(self) -> float:
        """Exit value at which the preferred prefers converting to taking its
        preference. Below it, common splits ``exit − preference``; above it,
        everyone converts and common just gets its pro-rata share."""
        preferred_pct = 1.0 - self.common_pool_pct
        if preferred_pct <= 0.0:
            return 0.0
        return self.preference_stack / preferred_pct

    def proceeds_for_valuation(
        self, exit_valuation: float, *, period: int = 0, gross: bool = False
    ) -> float:
        """Your cash from an exit at ``exit_valuation`` (today's dollars).

        The mechanic for 1× non-participating preferred: they take the greater of
        their preference or their as-converted share, and common gets whatever
        that leaves. Set ``gross`` to skip ``disposal_cost_pct``.
        """
        my_pct = self.ownership_at(period)
        my_share_of_common = my_pct / self.common_pool_pct

        if self.participating:
            # Preference off the top, then everyone (preferred included) pro rata.
            residual = max(0.0, exit_valuation - self.preference_stack)
            proceeds = my_pct * residual
        elif exit_valuation > self.conversion_threshold:
            # Preferred converts; the preference stops mattering.
            proceeds = my_pct * exit_valuation
        else:
            # Preferred takes its money off the top; common splits the remainder.
            residual = max(0.0, exit_valuation - self.preference_stack)
            proceeds = my_share_of_common * residual

        year = self.start_year + period
        if self.value_vested_only:
            proceeds *= self.vested_fraction(year)
        return proceeds if gross else proceeds * (1.0 - self.disposal_cost_pct)

    # ---- QSBS ------------------------------------------------------------

    def holding_years(self) -> float:
        """Years from acquisition to sale. Uses ``disposal_date`` when given,
        otherwise whole calendar years."""
        if self.exercise_date is None or self.disposed_year is None:
            return 0.0
        if self.disposal_date is not None:
            return (self.disposal_date - self.exercise_date).days / 365.25
        return float(self.disposed_year - self.exercise_date.year)

    def qsbs_exclusion_pct(self, held_years: float | None = None) -> float:
        """Fraction of eligible gain excluded from federal income."""
        if not self.qsbs_eligible:
            return 0.0
        held = self.holding_years() if held_years is None else held_years
        for threshold, pct in QSBS_TIERS:
            if held >= threshold:
                return pct
        return 0.0

    @property
    def qsbs_cap_applied(self) -> float:
        """Per-issuer cap: the greater of the statutory floor or 10× basis."""
        return max(self.qsbs_cap, 10.0 * self.basis)

    def split_gain(self, gain: float) -> tuple[float, float]:
        """Split a gain into (taxable federally, excluded). Excluded gain is out of
        gross income entirely, so it is also out of AGI and out of ACA MAGI."""
        if gain <= 0.0 or not self.qsbs_eligible:
            return max(0.0, gain), 0.0
        eligible = min(gain, self.qsbs_cap_applied)
        excluded = eligible * self.qsbs_exclusion_pct()
        return gain - excluded, excluded

    def state_taxable_gain(self, gain: float) -> float:
        """What California actually taxes — it does not conform to §1202."""
        if self.state_conforms_to_qsbs:
            return self.split_gain(gain)[0]
        return max(0.0, gain)

    # ---- projection ------------------------------------------------------

    def _step(self, period: int, year: int, state: dict) -> LedgerRow:
        if not self.is_held(year):
            return LedgerRow(held=False)

        if self.disposed_year is not None and year == self.disposed_year:
            return self._exit(period)

        return LedgerRow(asset_value=self.value_at(period))

    def _exit(self, period: int) -> LedgerRow:
        """Exit year: the waterfall decides the cash, QSBS decides the tax."""
        if self.exit_valuation is None:
            # No company-level exit given, so treat the disposal as a secondary
            # sale at the current mark.
            proceeds = self.value_at(period) * (1.0 - self.disposal_cost_pct)
        else:
            proceeds = self.proceeds_for_valuation(self.exit_valuation, period=period)

        taxable, excluded = self.split_gain(proceeds - self.basis)
        return LedgerRow(
            cash_flow=proceeds,
            realized_gain=taxable,
            excluded_gain=excluded,
            held=False,
        )

    # ---- reading the position by hand ------------------------------------

    def exit_table(self, valuations: list[float]) -> list[dict]:
        """Rows of {valuation, proceeds, federal-taxable gain, excluded gain,
        CA-taxable gain} — the scenario table, without a projection.

        Because the payout is a cliff, one number is never enough::

            for row in specter.exit_table([1e8, 2.5e8, 5e8, 1e9]):
                print(row)
        """
        rows = []
        period = 0 if self.disposed_year is None else self.disposed_year - self.start_year
        for v in valuations:
            proceeds = self.proceeds_for_valuation(v, period=max(0, period))
            gain = proceeds - self.basis
            taxable, excluded = self.split_gain(gain)
            rows.append(
                {
                    "exit_valuation": v,
                    "proceeds": proceeds,
                    "federal_taxable_gain": taxable,
                    "excluded_gain": excluded,
                    "state_taxable_gain": self.state_taxable_gain(gain),
                }
            )
        return rows
