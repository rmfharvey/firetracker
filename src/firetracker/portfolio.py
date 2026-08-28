"""Everything you own and owe, projected as one balance sheet through time.

A single position answers "what happens to this house". A ``Portfolio`` answers
the question the plan is actually about: what the whole household's assets,
liabilities and net worth do year by year, once every position is growing,
amortizing, contributing and selling on its own schedule.

The arithmetic is deliberately dull — stack each position's ledger and sum by
year. All the interesting behaviour lives in the positions, which is where it
can be read and changed. What this class adds is the roll-up, the
per-position/per-kind breakdowns, and the growth of the total.

Everything stays in real (today's) dollars, so a rising net-worth line is real
purchasing power, not inflation.
"""

from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass, field

import polars as pl

from .asset_classes.base import LEDGER_SCHEMA, EquityType, combine


# Ledger columns that mean something when summed across positions. `held` is a
# flag and the identifiers are not additive.
SUMMABLE = [
    "asset_value",
    "liability",
    "equity",
    "cash_flow",
    "taxable_income",
    "deductible_expense",
    "above_the_line_deduction",
    "realized_gain",
    "excluded_gain",
]


@dataclass
class Portfolio:
    """A set of positions projected together.

    Positions keep their own parameters and their own timelines; this only
    aligns them on the calendar and adds them up.
    """

    name: str = "portfolio"
    positions: list[EquityType] = field(default_factory=list)

    events: list = field(default_factory=list)
    """The scenario's :class:`firetracker.events.Event` list, exactly as
    authored — disabled events included, so a UI can show every tick-box.
    ``positions`` is the *result* of applying the enabled ones to
    ``base_positions``. Empty on a plain portfolio. (Annotated as a plain
    ``list`` so this module never has to import ``events`` at runtime.)"""

    base_positions: list[EquityType] | None = None
    """The pre-event positions the scenario derives from, kept so the events
    can be re-applied after an edit — see ``reapply``. None on a plain
    portfolio."""

    # Not annotated, so dataclass leaves it alone — a cache, not a parameter.
    _ui = None

    # ---- access -----------------------------------------------------------

    def __len__(self) -> int:
        return len(self.positions)

    def __iter__(self):
        return iter(self.positions)

    def __getitem__(self, name: str) -> EquityType:
        for position in self.positions:
            if position.name == name:
                return position
        known = ", ".join(sorted(p.name for p in self.positions))
        raise KeyError(f"{name!r} not in {self.name!r}; have: {known}")

    def add(self, *positions: EquityType) -> "Portfolio":
        """Add positions in place. Returns self so calls can be chained."""
        self.positions.extend(positions)
        return self

    def reapply(self, events: list | None = None) -> "Portfolio":
        """Rebuild the projection from ``base_positions`` with ``events`` applied
        (default: this portfolio's own) — what the UI calls after an event edit.

        Returns a **new** plain :class:`Portfolio` carrying the same name, the
        given events and the same ``base_positions``; nothing on ``self`` is
        touched, so the before and after can sit side by side.
        """
        if self.base_positions is None:
            raise ValueError(
                f"{self.name!r} has no base_positions to reapply events to — "
                "only a portfolio built as an events-over-base scenario "
                "(e.g. loaded from a scenario.json plan) can be re-applied"
            )
        from .events import apply_events  # lazy: keeps portfolio import-light

        if events is None:
            events = self.events
        return Portfolio(
            name=self.name,
            positions=apply_events(self.base_positions, events),
            events=events,
            base_positions=self.base_positions,
        )

    def without(self, *names: str) -> "Portfolio":
        """A copy minus the named positions — the cheap way to ask "what if this
        one never happens", e.g. the base plan with the startup equity removed.
        Operates on the *applied* positions: the copy is a plain portfolio with
        no events and no ``base_positions``."""
        dropped = set(names)
        return Portfolio(
            name=f"{self.name} without {', '.join(sorted(dropped))}",
            positions=[p for p in self.positions if p.name not in dropped],
        )

    def only(self, *kinds: str) -> "Portfolio":
        """A copy of just the positions of the given ``KIND``s. Like ``without``,
        it filters the *applied* positions and drops the event/base machinery."""
        wanted = set(kinds)
        return Portfolio(
            name=f"{self.name} ({', '.join(sorted(wanted))})",
            positions=[p for p in self.positions if p.KIND in wanted],
        )

    @property
    def start_year(self) -> int:
        """The common period-0 year.

        Positions dated differently are an error rather than something to
        paper over: summing a 2026 snapshot with a 2027 one silently compares
        different years' dollars in the same row.
        """
        years = {p.start_year for p in self.positions}
        if len(years) > 1:
            raise ValueError(
                f"{self.name!r} mixes start years {sorted(years)}; "
                "re-date the snapshots or load with an explicit as_of"
            )
        return years.pop() if years else _dt.date.today().year

    # ---- projection -------------------------------------------------------

    def project(self, n_years: int) -> pl.DataFrame:
        """Every position, stacked: one row per position per year."""
        if not self.positions:
            return pl.DataFrame(schema=LEDGER_SCHEMA)
        return combine(*self.positions, n_years=n_years)

    def totals(self, n_years: int) -> pl.DataFrame:
        """The household balance sheet, one row per year.

        Adds three columns the per-position ledger has no opinion about:
        ``net_worth`` (assets less liabilities, the same thing as summed
        ``equity``, named for what it is at this level), and the year-on-year
        ``net_worth_change`` and ``net_worth_growth`` beside it. Both growth
        columns are null in the first row — there is no prior year to compare
        against, and a zero there would read as "flat" rather than "unknown".
        """
        rolled = (
            self.project(n_years)
            .group_by("year")
            .agg([pl.sum(column) for column in SUMMABLE])
            .sort("year")
        )
        previous = pl.col("net_worth").shift(1)
        return rolled.with_columns(net_worth=pl.col("equity")).with_columns(
            net_worth_change=pl.col("net_worth") - previous,
            net_worth_growth=pl.when(previous != 0)
            .then(pl.col("net_worth") / previous - 1.0)
            .otherwise(None),
        )

    def by_position(self, n_years: int, column: str = "equity") -> pl.DataFrame:
        """One column per position, one row per year. Shows who is carrying the total."""
        return self._pivot(n_years, column, "name")

    def by_kind(self, n_years: int, column: str = "equity") -> pl.DataFrame:
        """Same, grouped by asset class rather than by individual position."""
        return self._pivot(n_years, column, "kind")

    def by_liquidity(self, n_years: int, column: str = "equity") -> pl.DataFrame:
        """Same, grouped by how quickly the money could actually be reached."""
        return self._pivot(n_years, column, "liquidity")

    def _pivot(self, n_years: int, column: str, over: str) -> pl.DataFrame:
        if column not in SUMMABLE:
            raise ValueError(f"{column!r} is not summable; pick one of {SUMMABLE}")
        frame = self.project(n_years)
        if frame.is_empty():
            return pl.DataFrame({"year": []}, schema={"year": pl.Int32})
        return (
            frame.group_by(["year", over])
            .agg(pl.sum(column))
            .pivot(on=over, index="year", values=column)
            # A position absent from a year contributes nothing, not null. Only
            # the value columns — filling `year` would cast it to float.
            .with_columns(pl.exclude("year").fill_null(0.0))
            .sort("year")
        )

    def summary(self, n_years: int) -> dict:
        """Headline numbers for a horizon, for printing or asserting on."""
        totals = self.totals(n_years)
        if totals.is_empty():
            return {"positions": 0}

        first = totals.row(0, named=True)
        last = totals.row(-1, named=True)
        start, end = first["net_worth"], last["net_worth"]
        years = last["year"] - first["year"]

        cagr = None
        if years > 0 and start > 0 and end > 0:
            cagr = (end / start) ** (1.0 / years) - 1.0

        return {
            "positions": len(self.positions),
            "start_year": first["year"],
            "end_year": last["year"],
            "start_net_worth": start,
            "end_net_worth": end,
            # Real, because every dollar in the model is. A 4% figure here is
            # 4% above inflation.
            "real_cagr": cagr,
            "peak_liability": totals["liability"].max(),
            "lifetime_cash_flow": totals["cash_flow"].sum(),
        }

    # ---- the scratchpad UI ------------------------------------------------

    @property
    def ui(self):
        """The portfolio inspector: positions on the left, totals plotted on the
        right. Built on first access and cached; Qt is imported lazily so the
        model layer keeps working without the ``ui`` extra installed."""
        if self._ui is None:
            from .ui.portfolio_inspector import PortfolioInspector, ensure_app

            ensure_app()
            self._ui = PortfolioInspector(self)
        return self._ui

    def launch_ui(self, n_years: int = 40, block: bool = True) -> int:
        """Open the portfolio window. Blocks until closed unless told not to."""
        from .ui.inspector import ensure_app

        app = ensure_app()
        widget = self.ui
        widget.horizon.setValue(n_years)
        if not widget.isVisible():
            widget.resize(1500, 860)
        widget.show()
        widget.raise_()
        return app.exec() if block else 0
