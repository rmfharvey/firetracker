"""Real-estate positions: a home, optionally levered, optionally rented out.

A ``Home`` carries its own costs. Its yearly ``cash_flow`` is the all-in number
you would actually write cheques for — mortgage P&I, property tax, insurance,
HOA, maintenance, utilities — netted against any rent. Household spending
assumptions elsewhere must therefore *exclude* housing.

Property tax follows California's Prop 13 shape: it is charged on an *assessed*
value that resets to the purchase price on acquisition and then grows at a
capped nominal rate (2%), not on market value. Over a 45-year projection that
gap is large and compounds in the owner's favour, so it is modeled rather than
approximated as a flat percentage of market value.

Timing conventions: a purchase or a sale happens at the *start* of its year, so
the transaction year books the cash and no operating costs.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from .base import EquityType, LedgerRow
from .debt import Mortgage


@dataclass
class Home(EquityType):
    """A house or condo.

    Inherited parameters worth restating: ``market_value`` is today's market
    value (or, for a home bought later, its price in today's dollars),
    ``growth_rate`` is *real* appreciation above inflation, ``acquired_year`` /
    ``disposed_year`` bracket ownership, and ``disposal_cost_pct`` is the
    realtor-and-fees haircut on sale.
    """

    mortgage: Mortgage | None = None
    """Loan secured by this property. Its cash flows are folded into this position."""

    # ---- acquisition ------------------------------------------------------

    price_grows_until_purchase: bool = True
    """For a future purchase: True means the target price appreciates at ``growth_rate``
    until ``acquired_year`` (realistic); False means the price is locked in today's dollars."""

    purchase_cost_pct: float = 0.01
    """Closing costs on purchase, as a fraction of price."""

    # ---- property tax (Prop 13 shape) -------------------------------------

    assessed_value: float | None = None
    """Current assessed value. None defaults to ``market_value``. Resets to the
    purchase price if the home is acquired during the projection."""

    property_tax_rate: float = 0.0125
    """Annual tax as a fraction of assessed value."""

    assessment_growth_nominal: float = 0.02
    """Nominal cap on assessed-value growth. 2% is the CA Prop 13 cap."""

    # ---- carrying costs (all in today's dollars) --------------------------

    insurance_annual: float = 0.0
    hoa_monthly: float = 0.0
    utilities_monthly: float = 0.0

    maintenance_rate: float = 0.01
    """Upkeep as a fraction of market value per year. 1% is the usual rule of thumb."""

    # ---- rental -----------------------------------------------------------

    rental_income_monthly: float = 0.0
    """Gross market rent today. Non-zero flips this into a rental property for tax purposes."""

    vacancy_rate: float = 0.08
    """Fraction of gross rent lost to vacancy and non-payment."""

    management_fee_rate: float = 0.0
    """Property-management cut of collected rent."""

    rent_growth_rate: float | None = None
    """Real rent growth. None tracks ``growth_rate``."""

    # ---- taxes on sale ----------------------------------------------------

    is_primary_residence: bool = True
    capital_gains_exclusion: float = 500_000.0
    """Section 121 exclusion. $500k married filing jointly, $250k single. Only
    applied when ``is_primary_residence``."""

    KIND: ClassVar[str] = "real_estate"
    LIQUIDITY: ClassVar[str] = "illiquid"

    def __post_init__(self) -> None:
        super().__post_init__()  # resolves start_year from as_of
        # The mortgage must share the home's timeline, or the loan would start
        # amortizing before the house is owned.
        if self.mortgage is not None:
            self.mortgage.start_year = self.start_year
            self.mortgage.acquired_year = self.acquired_year
            self.mortgage.inflation_rate = self.inflation_rate

    # ---- values -----------------------------------------------------------

    @property
    def acquired_period(self) -> int:
        if self.acquired_year is None:
            return 0
        return max(0, self.acquired_year - self.start_year)

    def value_at(self, period: int) -> float:
        """Real market value at ``period``.

        A home bought later appreciates from today until purchase (unless
        ``price_grows_until_purchase`` is off), then from purchase onward.
        Either way this is just ``market_value`` compounded, so the two cases
        only differ in where the clock starts.
        """
        if self.price_grows_until_purchase:
            return self.market_value * (1.0 + self.growth_rate) ** period
        elapsed = max(0, period - self.acquired_period)
        return self.market_value * (1.0 + self.growth_rate) ** elapsed

    def purchase_price(self) -> float:
        """Price paid, in today's dollars, at ``acquired_year``."""
        return self.value_at(self.acquired_period)

    @property
    def basis(self) -> float:
        if self.cost_basis is not None:
            return self.cost_basis
        if self.acquired_year is not None:
            return self.purchase_price()
        return self.market_value

    def annual_rent(self, period: int) -> float:
        """Collected rent, net of vacancy and management, in today's dollars."""
        if not self.rental_income_monthly:
            return 0.0
        growth = self.growth_rate if self.rent_growth_rate is None else self.rent_growth_rate
        elapsed = max(0, period - self.acquired_period)
        gross = self.rental_income_monthly * 12.0 * (1.0 + growth) ** elapsed
        collected = gross * (1.0 - self.vacancy_rate)
        return collected * (1.0 - self.management_fee_rate)

    def operating_costs(self, period: int, assessed_real: float) -> float:
        """Everything except debt service, as a positive number."""
        return (
            self.property_tax_rate * assessed_real
            + self.insurance_annual
            + self.hoa_monthly * 12.0
            + self.utilities_monthly * 12.0
            + self.maintenance_rate * self.value_at(period)
        )

    # ---- projection -------------------------------------------------------

    def _init_state(self) -> dict:
        assessed = self.market_value if self.assessed_value is None else self.assessed_value
        return {
            "assessed_real": float(assessed),
            "mortgage": self.mortgage._init_state() if self.mortgage else {},
        }

    def _age_assessment(self, state: dict) -> None:
        """Prop 13: assessed value grows at a capped *nominal* rate, so in real
        terms it drifts down whenever inflation exceeds the cap."""
        state["assessed_real"] *= (
            1.0 + self.assessment_growth_nominal
        ) / (1.0 + self.inflation_rate)

    def _step(self, period: int, year: int, state: dict) -> LedgerRow:
        if not self.is_held(year):
            return LedgerRow(held=False)

        value = self.value_at(period)
        just_bought = self.acquired_year is not None and year == self.acquired_year

        if just_bought:
            # Reassessment on change of ownership.
            state["assessed_real"] = value
        elif period > 0:
            self._age_assessment(state)

        if self.disposed_year is not None and year == self.disposed_year:
            return self._sell(period, value, state)

        if just_bought:
            # Bought at the start of the year: book the down payment and closing
            # costs, skip a year of carry. The loan is not serviced yet, so it
            # must not be advanced either.
            loan_amount = self.mortgage.balance if self.mortgage else 0.0
            down = value - loan_amount
            return LedgerRow(
                asset_value=value,
                liability=loan_amount,
                cash_flow=-(down + value * self.purchase_cost_pct),
            )

        loan = self._mortgage_year(period, year, state)

        if period == 0:
            # Today's snapshot: balance sheet only, no flows yet.
            return LedgerRow(asset_value=value, liability=loan["liability"])

        rent = self.annual_rent(period)
        opex = self.operating_costs(period, state["assessed_real"])
        taxable = rent - opex - loan["interest"] if rent else 0.0

        return LedgerRow(
            asset_value=value,
            liability=loan["liability"],
            cash_flow=rent - opex + loan["cash_flow"],
            taxable_income=max(0.0, taxable),
            deductible_expense=0.0 if rent else loan["interest"],
        )

    def _mortgage_year(self, period: int, year: int, state: dict) -> dict:
        """Advance the loan one year and translate it into this position's terms."""
        if self.mortgage is None:
            return {"liability": 0.0, "cash_flow": 0.0, "interest": 0.0}

        row = self.mortgage._step(period, year, state["mortgage"])
        return {
            "liability": row.liability,
            "cash_flow": row.cash_flow,
            "interest": row.deductible_expense,
        }

    def _sell(self, period: int, value: float, state: dict) -> LedgerRow:
        """Sale year: net the mortgage out of the proceeds and realize the gain."""
        payoff = 0.0
        if self.mortgage is not None:
            payoff = self.to_real(state["mortgage"].get("balance", 0.0), period)
            state["mortgage"]["balance"] = 0.0

        net_of_fees = value * (1.0 - self.disposal_cost_pct)
        gain = max(0.0, net_of_fees - self.basis)

        excluded = 0.0
        if self.is_primary_residence:
            # California conforms to §121, so this exclusion is free of both federal
            # and state tax — and being excluded from gross income, free of ACA MAGI.
            excluded = min(gain, self.capital_gains_exclusion)

        return LedgerRow(
            cash_flow=net_of_fees - payoff,
            realized_gain=gain - excluded,
            excluded_gain=excluded,
            held=False,
        )
