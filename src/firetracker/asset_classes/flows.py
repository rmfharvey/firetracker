"""Single-year cash events: bookkeeping lines, not assets.

A scenario is mostly positions, but some things that happen to the household
are not positions at all — the tax bill on a sale, a year of tuition, a
wedding. :class:`OneTimeFlow` gives those a ledger line of their own so the
cash-flow picture is complete without hiding the event inside some account's
parameters. See ``flows.md``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from .base import EquityType, LedgerRow, today_year


@dataclass
class OneTimeFlow(EquityType):
    """One signed cash event in one year — a tax bill, tuition, a wedding.

    Not an asset: it never has a balance (``market_value`` must stay 0, and
    construction raises otherwise), so its equity is always zero and only
    ``cash_flow`` ever lights up. Positive ``amount`` is cash into the
    household, negative is cash out — the sign convention from ``base.py``.

    It also carries **no tax facts of its own**. Whatever event creates it
    (a sale, an exercise) decides the tax and books those columns on the
    position that owed them; this line only moves the cash.
    """

    amount: float = 0.0
    """Cash to the household in ``flow_year``, in today's dollars. Signed:
    positive in (a windfall), negative out (a bill)."""

    flow_year: int = field(default_factory=today_year)
    """Calendar year the cash moves."""

    KIND: ClassVar[str] = "flow"

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.market_value != 0.0:
            raise ValueError(
                f"{self.name}: a OneTimeFlow has no balance — market_value must "
                f"be 0.0, got {self.market_value}. Money that persists belongs "
                "in a position (e.g. CashOnHand)."
            )

    def _step(self, period: int, year: int, state: dict) -> LedgerRow:
        if not self.is_held(year):
            return LedgerRow(held=False)
        if year == self.flow_year:
            return LedgerRow(cash_flow=self.amount)
        return LedgerRow()
