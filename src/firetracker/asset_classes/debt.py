"""Debt positions.

A loan is the one place the model works in *nominal* dollars internally: the
note's rate and payment are contractual, so the amortization schedule is run
nominally and each year's result is deflated back into today's dollars with
``inflation_rate``. That deflation is the whole reason a fixed mortgage is a
good deal in a FIRE plan — the payment shrinks in real terms every year — so
it is modeled explicitly rather than assumed away. Set ``inflation_rate=0`` to
turn it off and read the schedule nominally.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from .base import EquityType, LedgerRow


@dataclass
class AmortizingLoan(EquityType):
    """Fixed-rate, fully-amortizing loan.

    ``market_value``/``growth_rate`` from the base class are unused — a loan
    owns no asset. Its balance sheet contribution is pure liability.
    """

    balance: float = 0.0
    """Outstanding principal today, nominal."""

    annual_rate: float = 0.0
    """Contract APR, NOMINAL (not real). 0.065 == 6.5%."""

    term_months_remaining: int = 360
    """Payments left on the note as of today. Only used when ``monthly_payment`` is None."""

    monthly_payment: float | None = None
    """Actual P&I payment, nominal. None derives it from balance/rate/term."""

    extra_annual_payment: float = 0.0
    """Voluntary principal paydown each year, in today's dollars."""

    payoff_year: int | None = None
    """Year the remaining balance is retired in a lump sum."""

    KIND: ClassVar[str] = "debt"
    LIQUIDITY: ClassVar[str] = "illiquid"

    # ---- amortization -----------------------------------------------------

    @property
    def scheduled_payment(self) -> float:
        """Monthly P&I in nominal dollars as of origination.

        ``balance`` and ``monthly_payment`` are both quoted in today's dollars,
        so for a loan written later they are inflated to the origination year
        before the nominal schedule is derived from them.
        """
        if self.monthly_payment is not None:
            return self.monthly_payment * (
                1.0 + self.inflation_rate
            ) ** self.origination_period
        return self.level_payment(
            self.origination_balance, self.annual_rate, self.term_months_remaining
        )

    @staticmethod
    def level_payment(principal: float, annual_rate: float, n_months: int) -> float:
        """Standard amortizing payment: P * r / (1 - (1+r)^-n)."""
        if n_months <= 0 or principal <= 0:
            return 0.0
        r = annual_rate / 12.0
        if r == 0.0:
            return principal / n_months
        return principal * r / (1.0 - (1.0 + r) ** -n_months)

    @property
    def origination_period(self) -> int:
        if self.acquired_year is None:
            return 0
        return max(0, self.acquired_year - self.start_year)

    @property
    def origination_balance(self) -> float:
        """Face value of the note in the nominal dollars of the year it is written."""
        return self.balance * (1.0 + self.inflation_rate) ** self.origination_period

    def _init_state(self) -> dict:
        return {"balance": float(self.origination_balance)}

    def _advance_one_year(self, period: int, state: dict) -> dict:
        """Run 12 nominal payments. Returns nominal interest/principal/paid for the year."""
        bal = state["balance"]
        if bal <= 0.0:
            return {"interest": 0.0, "principal": 0.0, "paid": 0.0}

        pmt = self.scheduled_payment
        monthly_rate = self.annual_rate / 12.0
        if pmt <= bal * monthly_rate:
            raise ValueError(
                f"{self.name}: payment {pmt:,.2f} does not cover monthly interest "
                f"{bal * monthly_rate:,.2f} — the loan would never amortize"
            )

        interest_total = 0.0
        principal_total = 0.0
        for _ in range(12):
            if bal <= 0.0:
                break
            interest = bal * monthly_rate
            principal = min(pmt - interest, bal)
            bal -= principal
            interest_total += interest
            principal_total += principal

        # Extra paydown is budgeted in today's dollars, so inflate it to nominal
        # before it hits a nominal balance.
        if self.extra_annual_payment and bal > 0.0:
            extra = min(
                self.extra_annual_payment * (1.0 + self.inflation_rate) ** period, bal
            )
            bal -= extra
            principal_total += extra

        state["balance"] = bal
        return {
            "interest": interest_total,
            "principal": principal_total,
            "paid": interest_total + principal_total,
        }

    # ---- projection -------------------------------------------------------

    def _step(self, period: int, year: int, state: dict) -> LedgerRow:
        if not self.is_held(year):
            return LedgerRow(held=False)

        if period == self.origination_period:
            # Snapshot year — the note exists but has not been serviced yet.
            return LedgerRow(liability=self.to_real(state["balance"], period))

        if self.payoff_year is not None and year >= self.payoff_year:
            payoff = state["balance"]
            state["balance"] = 0.0
            return LedgerRow(cash_flow=-self.to_real(payoff, period), held=payoff > 0.0)

        yr = self._advance_one_year(period, state)
        return LedgerRow(
            liability=self.to_real(state["balance"], period),
            cash_flow=-self.to_real(yr["paid"], period),
            deductible_expense=self.to_real(yr["interest"], period),
        )


@dataclass
class Mortgage(AmortizingLoan):
    """A mortgage. Same mechanics as any amortizing loan, named for readability."""

    KIND: ClassVar[str] = "mortgage"
