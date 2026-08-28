"""Scenario events: parameterized transformations applied to base positions.

The base plan is a list of positions loaded from a snapshot, and it must stand
alone. A *scenario* is that same list with events applied at load time — "in
2028 sell the San Mateo house, pay the taxes, put the rest in an S&P fund".
Each :class:`Event` takes a list of positions and returns a modified **copy**
of it; the snapshot on disk and the objects loaded from it are never touched,
so the base plan and any number of scenarios can share one loaded snapshot.

**Applying is pure.** No event mutates the positions it is given or the list
they arrived in. Whenever an event needs a changed position, it rebuilds one
from the original's parameters via ``from_dict(to_dict())`` rather than
setting attributes — so ``__post_init__`` re-runs (a ``Home`` re-syncs its
mortgage) and the copy behaves exactly as the same numbers in a file would.
That is the repo's established rebuild-don't-mutate rule.

**Bookkeeping of a sale in year Y** (cash-flow sign: positive = into the
household). The sold position books the gross net-of-fees proceeds ``+P`` —
its existing sale logic already does, including mortgage payoff and any §121
or §1202 exclusion. The destination absorbs the after-tax amount and books
``−(P − T)``, and a :class:`~firetracker.asset_classes.flows.OneTimeFlow`
books the tax ``−T``. The household nets to zero in the sale year and the
cash pool's assets are up ``P − T``: money moved, none appeared.

Tax is priced by :func:`firetracker.tax.capital_gains.sale_tax` — flat rates
until the brackets/MAGI engine exists — and the rates sit on each sale event
as plain fields, so they are hand-editable per scenario.

Events serialize exactly like positions: ``"type"`` names the class, unknown
keys raise listing the valid ones, ``_``-prefixed keys are comments, and
every field is written on save so a saved scenario doubles as a menu of what
can be tuned.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field, fields

from .asset_classes.accounts import CashOnHand, InvestmentAccount
from .asset_classes.base import (
    LIQUIDITY_LEVELS,
    EquityType,
    split_type_key,
    strict_kwargs,
)
from .asset_classes.base import from_dict as position_from_dict
from .asset_classes.flows import OneTimeFlow
from .tax.capital_gains import sale_tax


# Every Event subclass registers itself here by class name — the same pattern
# as the position REGISTRY in asset_classes/base.py — so a scenario file
# carrying `"type": "SellPosition"` builds the right event.
EVENT_REGISTRY: dict[str, type["Event"]] = {}


@dataclass
class Event(ABC):
    """One parameterized transformation of the position list, in one year."""

    name: str
    """Human-readable label for this event, e.g. "Sell the condo"."""

    year: int
    """Calendar year the event happens."""

    description: str = ""
    """Hover text for plots. Empty falls back to a generated one-liner — see
    ``display_description``."""

    enabled: bool = True
    """Unticked events are skipped by :func:`apply_events`, so scenarios can be
    A/B-ed without deleting anything."""

    notes: str | None = None
    """Provenance: why this event is in the scenario, what is a guess."""

    def __init_subclass__(cls, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        EVENT_REGISTRY[cls.__name__] = cls

    @abstractmethod
    def apply(self, positions: list[EquityType]) -> list[EquityType]:
        """Return a new position list with this event applied.

        Pure: neither ``positions`` nor any position in it is mutated."""

    @property
    def display_description(self) -> str:
        """``description`` if set, else a one-liner generated from the parameters."""
        return self.description or self._describe()

    def _describe(self) -> str:
        """Generated fallback for ``display_description`` — static text from the
        parameters, no computed numbers. Override per class."""
        return f"{type(self).__name__} in {self.year}"

    # ---- strict JSON, same semantics as EquityType's ----------------------

    @classmethod
    def from_dict(cls, data: dict) -> "Event":
        """Build an event from a parsed scenario entry.

        Same strictness as ``EquityType.from_dict``: ``data["type"]`` names the
        class, unknown keys raise listing the valid ones, and ``_``-prefixed
        keys are comments.
        """
        type_name, payload = split_type_key(data)

        target = cls
        if type_name is not None:
            if type_name not in EVENT_REGISTRY:
                known = ", ".join(sorted(EVENT_REGISTRY))
                raise ValueError(
                    f"unknown event type {type_name!r}; known types: {known}"
                )
            target = EVENT_REGISTRY[type_name]
            if not issubclass(target, cls):
                raise TypeError(f"{type_name} is not a {cls.__name__}")
        elif target is Event:
            raise ValueError('event is missing a "type" key')

        return target(**strict_kwargs(target, payload))

    def to_dict(self) -> dict:
        """Round-trips through ``from_dict``. Every field is emitted, defaults
        included, so a saved scenario doubles as a menu of what can be tuned."""
        out = {"type": type(self).__name__}
        for f in fields(self):
            out[f.name] = getattr(self, f.name)
        return out


# ---- applying a scenario ---------------------------------------------------


def apply_events(
    positions: list[EquityType], events: list[Event]
) -> list[EquityType]:
    """Fold the enabled events over the positions, earliest year first.

    Events in the same year keep the order they were written in (the sort is
    stable). Each event returns a new list, so the input list and its
    positions come through untouched — the result shares only the positions
    no event modified.
    """
    current: list[EquityType] = list(positions)
    for event in sorted((e for e in events if e.enabled), key=lambda e: e.year):
        current = event.apply(current)
    return current


def _find(positions: list[EquityType], name: str) -> EquityType:
    """The position called ``name``, or a KeyError that lists what exists."""
    for p in positions:
        if p.name == name:
            return p
    available = ", ".join(sorted(p.name for p in positions)) or "none"
    raise KeyError(f"no position named {name!r}; available positions: {available}")


def _rebuilt(position: EquityType, **changes) -> EquityType:
    """A copy of ``position`` with ``changes`` applied.

    Goes through ``from_dict(to_dict())`` rather than setting attributes so
    ``__post_init__`` re-runs — the rebuild-don't-mutate rule.
    """
    data = position.to_dict()
    data.update(changes)
    return position_from_dict(data)


def _sale(
    source: EquityType,
    year: int,
    *,
    fed_ltcg_rate: float,
    ca_rate: float,
    niit_rate: float,
    ca_taxes_excluded_gain: bool,
) -> tuple[EquityType, float, float]:
    """Sell ``source`` in ``year``, on a copy. Returns ``(sold, P, T)``.

    ``P`` is the sale row's ``cash_flow`` — the position's own sale logic has
    already netted out disposal fees and any mortgage payoff. ``T`` is the
    flat-rate tax on that row's ``realized_gain`` / ``excluded_gain``.
    """
    if year <= source.start_year:
        raise ValueError(
            f"cannot sell {source.name!r} in {year}: the projection starts in "
            f"{source.start_year}, and period 0 is a snapshot rather than a "
            "year of activity"
        )
    sold = _rebuilt(source, disposed_year=year)
    n = year - sold.start_year
    row = sold.project(n).row(n, named=True)
    tax = sale_tax(
        row["realized_gain"],
        row["excluded_gain"],
        fed_ltcg_rate=fed_ltcg_rate,
        ca_rate=ca_rate,
        niit_rate=niit_rate,
        ca_taxes_excluded_gain=ca_taxes_excluded_gain,
    )
    return sold, row["cash_flow"], tax


def _tax_flow(position_name: str, tax: float, year: int, start_year: int) -> OneTimeFlow:
    """The ``−T`` ledger line for a sale's tax bill."""
    return OneTimeFlow(
        name=f"{position_name} sale tax",
        amount=-tax,
        flow_year=year,
        start_year=start_year,
    )


# ---- the concrete events ---------------------------------------------------


@dataclass
class SellPosition(Event):
    """Sell one existing position and bank the after-tax proceeds as cash.

    In ``year`` the position is disposed on a copy (its own sale logic decides
    the proceeds: disposal fees, mortgage payoff, the §121 exclusion, the QSBS
    waterfall), :func:`sale_tax` prices the gain at the flat rates below, and
    ``P − T`` is scheduled into the :class:`CashOnHand` named ``deposit_to`` —
    created at zero balance if no position of that name exists yet. When there
    is tax to pay, a ``OneTimeFlow`` books the ``−T`` so the household nets to
    zero in the sale year.
    """

    position: str = ""
    """Name of the position to sell."""

    deposit_to: str = "Cash on hand"
    """Name of the ``CashOnHand`` pool the after-tax proceeds land in. Naming
    any other kind of position is an error, not a coercion."""

    fed_ltcg_rate: float = 0.15
    ca_rate: float = 0.093
    niit_rate: float = 0.038
    """Flat rates handed to :func:`sale_tax` — hand-editable per event until the
    brackets/MAGI engine replaces them."""

    ca_taxes_excluded_gain: bool = False
    """True for a §1202 (QSBS) sale: California does not conform, so its taxable
    gain is ``realized_gain + excluded_gain``. Leave False for a §121 home sale
    — CA conforms there. See ``LedgerRow.excluded_gain``."""

    def _describe(self) -> str:
        return (
            f"Sell {self.position} in {self.year}; "
            f"after-tax proceeds to {self.deposit_to}"
        )

    def apply(self, positions: list[EquityType]) -> list[EquityType]:
        source = _find(positions, self.position)
        sold, proceeds, tax = _sale(
            source,
            self.year,
            fed_ltcg_rate=self.fed_ltcg_rate,
            ca_rate=self.ca_rate,
            niit_rate=self.niit_rate,
            ca_taxes_excluded_gain=self.ca_taxes_excluded_gain,
        )
        net = proceeds - tax

        pool = next((p for p in positions if p.name == self.deposit_to), None)
        if pool is not None and not isinstance(pool, CashOnHand):
            raise ValueError(
                f"{self.name}: deposit_to {self.deposit_to!r} is a "
                f"{type(pool).__name__}, not a CashOnHand — sale proceeds "
                "settle against the household cash pool"
            )
        if pool is None:
            new_pool = CashOnHand(
                name=self.deposit_to,
                start_year=source.start_year,
                scheduled_flows={self.year: net},
            )
        else:
            flows = dict(pool.scheduled_flows)
            flows[self.year] = flows.get(self.year, 0.0) + net
            new_pool = _rebuilt(pool, scheduled_flows=flows)

        out: list[EquityType] = []
        for p in positions:
            if p is source:
                out.append(sold)
            elif p is pool:
                out.append(new_pool)
            else:
                out.append(p)
        if pool is None:
            out.append(new_pool)
        if tax > 0.0:
            out.append(_tax_flow(self.position, tax, self.year, source.start_year))
        return out


@dataclass
class SellAndReinvest(Event):
    """Sell one position and put the after-tax proceeds into a NEW position.

    Same sale mechanics as :class:`SellPosition`, but ``P − T`` becomes the
    opening balance of a position built from the ``target`` payload, e.g.::

        {"type": "TaxableBrokerage", "name": "S&P 500 index fund",
         "growth_rate": 0.05}

    The new account gets ``acquired_year = year`` and ``market_value = P − T``
    — the amount put in *at acquisition*, not a today-value to pre-compound —
    and its own acquisition logic books the ``−(P − T)`` purchase outflow, so
    the sale's ``+P``, the purchase and the tax's ``OneTimeFlow`` still net
    the household to zero. Only :class:`InvestmentAccount` subclasses book
    that purchase correctly, so anything else is rejected (first cut).
    """

    source: str = ""
    """Name of the position to sell."""

    target: dict = field(default_factory=dict)
    """Snapshot-style payload of the position to build from the proceeds.
    ``acquired_year``, ``market_value`` and ``start_year`` are overwritten by
    the event, so leave them out."""

    fed_ltcg_rate: float = 0.15
    ca_rate: float = 0.093
    niit_rate: float = 0.038
    """Flat rates handed to :func:`sale_tax` — hand-editable per event."""

    ca_taxes_excluded_gain: bool = False
    """True for a §1202 (QSBS) sale — see :class:`SellPosition`."""

    def _describe(self) -> str:
        label = self.target.get("name") or self.target.get("type", "a new position")
        return f"Sell {self.source} in {self.year} and reinvest in {label}"

    def apply(self, positions: list[EquityType]) -> list[EquityType]:
        source = _find(positions, self.source)
        sold, proceeds, tax = _sale(
            source,
            self.year,
            fed_ltcg_rate=self.fed_ltcg_rate,
            ca_rate=self.ca_rate,
            niit_rate=self.niit_rate,
            ca_taxes_excluded_gain=self.ca_taxes_excluded_gain,
        )
        net = proceeds - tax

        payload = dict(self.target)
        payload.update(
            as_of=None,  # would override the forced start_year via __post_init__
            acquired_year=self.year,
            market_value=net,
            start_year=source.start_year,
        )
        new_position = position_from_dict(payload)
        if not isinstance(new_position, InvestmentAccount):
            raise ValueError(
                f"{self.name}: target {type(new_position).__name__!r} is not an "
                "InvestmentAccount — only accounts book the purchase outflow "
                "at acquisition, so only they can absorb sale proceeds "
                "(first cut)"
            )

        out = [sold if p is source else p for p in positions]
        out.append(new_position)
        if tax > 0.0:
            out.append(_tax_flow(self.source, tax, self.year, source.start_year))
        return out


@dataclass
class AcquirePosition(Event):
    """Inject a position bought in ``year`` — a Truckee house, a new account.

    The position is built from the ``position`` payload with ``acquired_year``
    set to the event year and ``start_year`` aligned to the rest of the plan.
    Positions that cost money book their own purchase outflow at acquisition —
    a ``Home`` books the down payment and closing costs, an
    ``InvestmentAccount`` books its opening balance — so this event adds
    nothing beyond the position itself.
    """

    position: dict = field(default_factory=dict)
    """Snapshot-style payload of the position to acquire, e.g.
    ``{"type": "Home", "name": "Truckee house", "market_value": 1_500_000}``.
    ``acquired_year`` and ``start_year`` are overwritten by the event."""

    def _describe(self) -> str:
        label = self.position.get("name") or self.position.get("type", "a position")
        return f"Acquire {label} in {self.year}"

    def apply(self, positions: list[EquityType]) -> list[EquityType]:
        payload = dict(self.position)
        payload.update(as_of=None, acquired_year=self.year)
        if positions:
            payload["start_year"] = positions[0].start_year
        return [*positions, position_from_dict(payload)]


@dataclass
class ChangeLiquidity(Event):
    """Change a position's liquidity status from ``year`` onward.

    The use case: a startup exit or IPO makes :class:`StartupEquity` liquid —
    the shares become sellable without the position being sold. Implemented as
    ``liquidity_changes[year] = to`` on a copy, which the ledger's
    ``liquidity`` column picks up from that year forward.
    """

    position: str = ""
    """Name of the position whose liquidity changes."""

    to: str = "liquid"
    """New status, one of ``LIQUIDITY_LEVELS``. Checked at construction."""

    def __post_init__(self) -> None:
        if self.to not in LIQUIDITY_LEVELS:
            raise ValueError(
                f"{self.name}: liquidity {self.to!r} is not one of {LIQUIDITY_LEVELS}"
            )

    def _describe(self) -> str:
        return f"{self.position} becomes {self.to} in {self.year}"

    def apply(self, positions: list[EquityType]) -> list[EquityType]:
        target = _find(positions, self.position)
        changes = dict(target.liquidity_changes)
        changes[self.year] = self.to
        rebuilt = _rebuilt(target, liquidity_changes=changes)
        return [rebuilt if p is target else p for p in positions]
