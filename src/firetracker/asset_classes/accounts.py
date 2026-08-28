"""Accounts with a balance: cash, taxable brokerage, Traditional, Roth, HSA.

All five share the same mechanics — a balance that grows, contributions in,
withdrawals out — and differ **only** in tax treatment. Keeping them in one file
is deliberate: the four tax buckets are easiest to understand side by side, and
the differences are then a dozen lines each rather than four scattered modules.

| Class | In | Growth | Out |
|---|---|---|---|
| ``Cash`` | after-tax | interest taxed yearly | free |
| ``TaxableBrokerage`` | after-tax | dividends taxed yearly | gain taxed, basis free |
| ``TraditionalAccount`` | **above-the-line** | untaxed | **100% ordinary income** |
| ``RothAccount`` | after-tax | untaxed | **free** |
| ``HSA`` | **above-the-line** | untaxed (federally) | free if medical |

Read ``base.py`` first for the conventions. Two that matter here:

**Order of operations inside a year.** Growth applies to the opening balance, then
contributions land and withdrawals leave. So a contribution does not earn a return
in the year it is made — a deliberately conservative, and easily explained, choice.

**Cash-flow sign.** A contribution is cash *out* of the household (negative) and a
withdrawal is cash *in* (positive). An **employer match never touches household
cash** — it is compensation that goes straight into the account — so it grows the
balance without appearing in ``cash_flow``.

One more class lives here that is deliberately **not** an ``InvestmentAccount``:
:class:`CashOnHand`, the household cash pool that scenario events settle
against. It cannot grow at all, so it gets none of the compounding machinery.

Notes for each class, including the strategy and the inheritance consequences:
``cash.md``, ``cash_on_hand.md``, ``taxable_brokerage.md``,
``retirement_accounts.md``, ``hsa.md``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from .base import EquityType, LedgerRow


@dataclass
class InvestmentAccount(EquityType):
    """A balance that compounds, takes contributions and pays withdrawals.

    Subclasses add tax treatment by overriding :meth:`_tax`. Everything else —
    growth, contribution and withdrawal windows, the cash sleeve, running out of
    money — is handled once, here.
    """

    annual_contribution: float = 0.0
    """Contribution per year in today's dollars. Real, so it is assumed to keep
    pace with inflation without being restated every year."""

    employer_match: float = 0.0
    """Employer contribution per year, today's dollars. Grows the balance but is
    not household cash, so it stays out of ``cash_flow``."""

    contribution_start_year: int | None = None
    contribution_end_year: int | None = None
    """Inclusive window for contributions. ``None`` on either side means unbounded —
    so leaving both unset contributes for the whole projection, which is rarely
    what you want past a retirement date."""

    annual_withdrawal: float = 0.0
    """Withdrawal per year in today's dollars, capped at the available balance."""

    withdrawal_start_year: int | None = None
    withdrawal_end_year: int | None = None

    cash_sleeve: float = 0.0
    """Dollars inside the account held in cash rather than invested. Does not grow.
    Most HSAs force one; an uninvested sleeve is the most common way an account
    quietly underperforms for a decade."""

    distribution_yield: float = 0.0
    """Fraction of the balance thrown off each year as dividends or interest. What
    that *costs* depends on the bucket — see each subclass."""

    KIND: ClassVar[str] = "account"

    # ---- mechanics --------------------------------------------------------

    def _init_state(self) -> dict:
        return {"balance": float(self.market_value), "basis": float(self.basis)}

    def _in_window(self, year: int, start: int | None, end: int | None) -> bool:
        if start is not None and year < start:
            return False
        if end is not None and year > end:
            return False
        return True

    def contribution_for(self, year: int) -> float:
        if not self._in_window(year, self.contribution_start_year, self.contribution_end_year):
            return 0.0
        return self.annual_contribution

    def match_for(self, year: int) -> float:
        if not self._in_window(year, self.contribution_start_year, self.contribution_end_year):
            return 0.0
        return self.employer_match

    def withdrawal_for(self, year: int) -> float:
        if not self._in_window(year, self.withdrawal_start_year, self.withdrawal_end_year):
            return 0.0
        return self.annual_withdrawal

    def grow(self, balance: float) -> float:
        """One year of real growth. The cash sleeve sits it out."""
        invested = max(0.0, balance - self.cash_sleeve)
        return invested * (1.0 + self.growth_rate) + min(balance, self.cash_sleeve)

    def distributions(self, balance: float) -> float:
        """Dividends or interest thrown off this year, on the opening balance."""
        return balance * self.distribution_yield

    # ---- tax hook ---------------------------------------------------------

    def _tax(
        self, *, contribution: float, withdrawal: float, opening: float, state: dict
    ) -> dict:
        """Tax consequences of one year. Override per bucket.

        Return any of ``taxable_income``, ``above_the_line_deduction``,
        ``realized_gain``, ``excluded_gain``.
        """
        return {}

    # ---- projection -------------------------------------------------------

    def _step(self, period: int, year: int, state: dict) -> LedgerRow:
        if not self.is_held(year):
            return LedgerRow(held=False)

        if period == 0:
            # Today's snapshot: balance sheet only, no flows yet.
            return LedgerRow(asset_value=state["balance"])

        opening = state["balance"]
        opening_cash = 0.0
        if self.acquired_year is not None and year == self.acquired_year:
            # The account opens this year: ``market_value`` is the amount put in
            # *at acquisition*, not a today-value to pre-compound, so it has not
            # grown yet. Putting it in absorbs that much household cash; growth
            # starts next year.
            grown = opening
            opening_cash = -opening
        else:
            grown = self.grow(opening)

        contribution = self.contribution_for(year)
        match = self.match_for(year)
        withdrawal = min(self.withdrawal_for(year), grown + contribution + match)

        tax = self._tax(
            contribution=contribution, withdrawal=withdrawal, opening=opening, state=state
        )

        state["balance"] = grown + contribution + match - withdrawal
        return LedgerRow(
            asset_value=state["balance"],
            cash_flow=opening_cash + withdrawal - contribution,
            **tax,
        )

    # ---- reading it by hand ----------------------------------------------

    def balance_at(self, year: int) -> float:
        """Projected balance in a given year, without building a frame by hand."""
        n = max(0, year - self.start_year)
        return self.project(n).row(n, named=True)["asset_value"]

    def depletion_year(self, n_years: int = 60) -> int | None:
        """First year the balance hits zero, or None if it survives the horizon."""
        df = self.project(n_years)
        empty = df.filter(df["asset_value"] <= 0.0)
        return None if empty.height == 0 else int(empty["year"][0])


@dataclass
class Cash(InvestmentAccount):
    """Checking, savings, money market, T-bills.

    The one account whose job is not growth: it buys the ability to not sell
    something else at a bad moment. ``growth_rate`` should be ~0 in real terms and
    ``distribution_yield`` is the **nominal** interest rate, because that interest
    is taxed whether or not you spend it.

    Interest is the least tax-efficient income there is — ordinary rates, no
    deferral — and it lands in ACA MAGI, so a large balance manufactures MAGI you
    never chose. Spending the principal, by contrast, is invisible to the ACA test.
    """

    KIND: ClassVar[str] = "cash"
    LIQUIDITY: ClassVar[str] = "liquid"

    def _tax(self, *, contribution, withdrawal, opening, state) -> dict:
        return {"taxable_income": self.distributions(opening)}


@dataclass
class TaxableBrokerage(InvestmentAccount):
    """An ordinary after-tax investment account. The FIRE bridge.

    ``growth_rate`` is the **total** real return including reinvested dividends;
    ``distribution_yield`` is the slice of it that is taxable each year. Dividends
    are assumed reinvested, so they raise the basis rather than the balance twice.

    Withdrawals realize gain **pro rata on basis**, which is the average-cost
    answer. Real lot selection (HIFO) does better and is not modeled — see
    ``taxable_brokerage.md``.
    """

    KIND: ClassVar[str] = "brokerage"
    LIQUIDITY: ClassVar[str] = "liquid"

    def _tax(self, *, contribution, withdrawal, opening, state) -> dict:
        dividends = self.distributions(opening)
        state["basis"] += contribution + dividends  # reinvested dividends add basis

        gain = 0.0
        if withdrawal > 0.0:
            balance = self.grow(opening) + contribution
            basis_fraction = min(1.0, state["basis"] / balance) if balance > 0 else 1.0
            gain = withdrawal * (1.0 - basis_fraction)
            state["basis"] -= withdrawal * basis_fraction

        return {"taxable_income": dividends, "realized_gain": gain}

    def gain_fraction(self, opening: float, state: dict | None = None) -> float:
        """Share of a dollar withdrawn that is taxable gain — the number that makes
        this account cheap or expensive to spend from under the ACA cliff."""
        basis = self.basis if state is None else state["basis"]
        return 0.0 if opening <= 0 else max(0.0, 1.0 - min(1.0, basis / opening))


@dataclass
class TraditionalAccount(InvestmentAccount):
    """Pre-tax 401(k) or IRA. Deduct now, pay ordinary income later.

    Every dollar out is ordinary income — principal included — so the balance is
    **not** its spending power. Withdrawals are the most MAGI-expensive funding
    source in the plan: \\$1 spent costs \\$1 of ACA subsidy room.

    A **Roth conversion** is modeled as ``annual_withdrawal`` here paired with an
    equal ``annual_contribution`` on a :class:`RothAccount`. The taxable income
    shows up, the cash nets to zero, which is exactly what a conversion is.
    """

    contributions_pre_tax: bool = True
    """True for a deductible deferral. False models after-tax (non-Roth) basis,
    which this class does not otherwise track."""

    KIND: ClassVar[str] = "tax_deferred"
    LIQUIDITY: ClassVar[str] = "semiliquid"

    def _tax(self, *, contribution, withdrawal, opening, state) -> dict:
        return {
            "taxable_income": withdrawal,
            "above_the_line_deduction": contribution if self.contributions_pre_tax else 0.0,
        }


@dataclass
class RothAccount(InvestmentAccount):
    """Roth 401(k) or Roth IRA. After-tax in, nothing ever again.

    Invisible to the tax return and to ACA MAGI, which makes it both the ideal
    thing to spend under the subsidy cliff and the best asset to leave the
    daughters (10 more years of tax-free compounding, then a tax-free lump).

    The 59½ rule and the per-conversion 5-year clocks are **not** modeled — see
    ``retirement_accounts.md``. Put the highest-growth holdings here.
    """

    KIND: ClassVar[str] = "tax_free"
    LIQUIDITY: ClassVar[str] = "semiliquid"


@dataclass
class HSA(InvestmentAccount):
    """Health Savings Account — triple tax-advantaged, federally.

    Contributions are above-the-line, so they are the only lever in the model that
    **lowers** ACA MAGI. Qualified medical withdrawals are free and invisible to
    MAGI as well.

    **California does not recognize HSAs**: contributions get no state deduction and
    the account's internal dividends and interest are CA-taxable every year. That
    is what ``distribution_yield`` is for here — it feeds
    :meth:`state_taxable_income`, not the federal columns.
    """

    qualified_medical_withdrawals: bool = True
    """False models spending it on something else: taxable, plus a 20% penalty
    before 65 that this class does not compute."""

    KIND: ClassVar[str] = "hsa"
    LIQUIDITY: ClassVar[str] = "semiliquid"

    def _tax(self, *, contribution, withdrawal, opening, state) -> dict:
        return {
            "above_the_line_deduction": contribution,
            "taxable_income": 0.0 if self.qualified_medical_withdrawals else withdrawal,
        }

    def state_taxable_income(self, opening_balance: float) -> float:
        """CA-taxable internal income. Federal sees none of this."""
        return self.distributions(opening_balance)


@dataclass
class CashOnHand(EquityType):
    """The household cash pool: checking and savings rolled into one balance.

    This is the account scenario events settle against — sale proceeds land
    here, tax bills and purchases draw it down. It earns **nothing by
    construction**: ``growth_rate`` must be 0.0 (construction raises otherwise),
    ``market_value`` is the balance, and the balance only moves when a scheduled
    flow moves it. Anything actually earning a yield belongs in :class:`Cash`
    (where the interest is taxable income every year) or
    :class:`TaxableBrokerage` — not here, where a yield would be invisible to
    the tax model.

    A plan that overdraws the pool is a wrong answer, not a warning, so
    projecting past a negative balance raises and names the year.
    """

    scheduled_flows: dict[int, float] = field(default_factory=dict)
    """Year → amount *into* the account, in today's dollars. Positive is a
    deposit (which absorbs household cash, so ``cash_flow`` books the negative);
    negative is a withdrawal the household gets to spend. A flow scheduled for
    period 0 does not book — period 0 is a snapshot, not a year of activity."""

    KIND: ClassVar[str] = "cash"
    LIQUIDITY: ClassVar[str] = "liquid"

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.growth_rate != 0.0:
            raise ValueError(
                f"{self.name}: CashOnHand cannot grow — growth_rate must be 0.0, "
                f"got {self.growth_rate}. A yield-bearing balance belongs in "
                "Cash or TaxableBrokerage."
            )

    def _init_state(self) -> dict:
        return {"balance": float(self.market_value)}

    def _step(self, period: int, year: int, state: dict) -> LedgerRow:
        if not self.is_held(year):
            return LedgerRow(held=False)

        if period == 0:
            # Today's snapshot: balance sheet only, no flows yet.
            return LedgerRow(asset_value=state["balance"])

        flow = self.scheduled_flows.get(year, 0.0)
        state["balance"] += flow
        if state["balance"] < 0.0:
            raise ValueError(
                f"{self.name}: overdrawn in {year} — balance "
                f"{state['balance']:,.2f} after a scheduled flow of {flow:,.2f}"
            )

        # A 0% yield means there is nothing to tax: no interest, no gain.
        return LedgerRow(asset_value=state["balance"], cash_flow=-flow)
