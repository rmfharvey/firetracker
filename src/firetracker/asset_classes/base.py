"""Base class for every position in the model.

CONVENTIONS — read these before changing anything downstream.

**Real dollars.** Every rate on an ``EquityType`` (``growth_rate``, income
growth, etc.) is a *real* rate — i.e. already net of inflation — and every
dollar column in a projection is in today's purchasing power. The one
deliberate exception is a debt contract's interest rate, which is nominal
because that is what the note actually says; those classes deflate their own
nominal schedule back into real dollars using ``inflation_rate``.

**Period 0 is today.** ``project(n)`` returns ``n + 1`` rows. Period 0 is a
snapshot of the position as it stands right now: current values, zero cash
flow. Periods 1..n are each a full elapsed year, so a period-``p`` row means
"``p`` years from now, after ``p`` years of growth and ``p`` years of cash
flows".

**Cash-flow sign.** Positive = cash into the household, negative = cash out.
A position owns its own carrying costs: a house reports its mortgage, taxes,
insurance and upkeep as negative cash flow, so household spending assumptions
elsewhere must *exclude* housing to avoid double-counting.

**Projections are pure.** ``project()`` never mutates the instance. Call it
twice with the same parameters and you get the same DataFrame. Any state that
has to be carried year to year (a loan balance, an assessed value) lives in a
local dict for the duration of one call — see ``_init_state``.
"""

from __future__ import annotations

import datetime as _dt
import json
import types
import typing
from abc import ABC
from dataclasses import asdict, dataclass, field, fields
from functools import lru_cache
from pathlib import Path
from typing import Any, ClassVar, Union, get_args, get_origin

import polars as pl


def today_year() -> int:
    """Calendar year the model extrapolates from."""
    return _dt.date.today().year


# Every EquityType subclass registers itself here by class name, so a JSON file
# carrying `"type": "Home"` can be turned back into the right class.
REGISTRY: dict[str, type["EquityType"]] = {}


# How quickly a position can be turned into spendable cash. "liquid" is days
# (bank and brokerage accounts), "semiliquid" is reachable but gated (retirement
# accounts before 59½), "illiquid" is months-to-never (houses, private stock).
LIQUIDITY_LEVELS = ("liquid", "semiliquid", "illiquid")


# Column order and dtypes of every projection DataFrame. Positions are designed
# to be vertically concat-ed and grouped by `year`, so this schema is fixed.
LEDGER_SCHEMA: dict[str, pl.DataType] = {
    "name": pl.String,
    "kind": pl.String,
    "liquidity": pl.String,
    "period": pl.Int32,
    "year": pl.Int32,
    "asset_value": pl.Float64,
    "liability": pl.Float64,
    "equity": pl.Float64,
    "cash_flow": pl.Float64,
    "taxable_income": pl.Float64,
    "deductible_expense": pl.Float64,
    "above_the_line_deduction": pl.Float64,
    "realized_gain": pl.Float64,
    "excluded_gain": pl.Float64,
    "held": pl.Boolean,
}


@dataclass
class LedgerRow:
    """One position, one year. All amounts in real (today's) dollars.

    ``equity`` is derived, not set by subclasses.
    """

    asset_value: float = 0.0
    """Gross market value of what is owned."""

    liability: float = 0.0
    """Outstanding debt secured by / attached to this position."""

    cash_flow: float = 0.0
    """Net cash to the household this year. Positive in, negative out."""

    taxable_income: float = 0.0
    """Income this position throws off that the tax model has to deal with."""

    deductible_expense: float = 0.0
    """Expenses that may be deductible (e.g. mortgage interest, if itemizing)."""

    above_the_line_deduction: float = 0.0
    """Deductions taken *before* AGI: HSA contributions, pre-tax retirement
    deferrals. Unlike ``deductible_expense`` these do not require itemizing, and
    because ACA MAGI starts from AGI they reduce it dollar for dollar — which makes
    this the only column that can lower the number the subsidy cliff is tested
    against."""

    realized_gain: float = 0.0
    """Capital gain actually realized this year, after any exclusion."""

    excluded_gain: float = 0.0
    """The part of this year's gain excluded from *federal* gross income — §121 on a
    primary residence, §1202 on QSBS. It never enters AGI, so it never enters ACA
    MAGI. Whether the *state* taxes it is a property of the position: California
    conforms to §121 but not to §1202, so a QSBS position's CA-taxable gain is
    ``realized_gain + excluded_gain`` while a home's is just ``realized_gain``."""

    held: bool = True
    """False before acquisition and from the year of disposal onward."""

    def as_record(
        self, *, name: str, kind: str, liquidity: str, period: int, year: int
    ) -> dict:
        rec = asdict(self)
        rec["equity"] = self.asset_value - self.liability
        rec.update(name=name, kind=kind, liquidity=liquidity, period=period, year=year)
        return {col: rec[col] for col in LEDGER_SCHEMA}


@dataclass
class EquityType(ABC):
    """A parameterized financial position that knows how to project itself.

    The default behaviour is a plain asset that compounds at ``growth_rate``
    and, optionally, is sold in ``disposed_year``. Subclasses that need more
    (a mortgage, rental income, contributions) override ``_step``.
    """

    name: str
    """Human-readable label. Also the identity of the position across snapshots —
    two snapshot files sharing a name are two observations of the same thing."""

    as_of: _dt.date | None = None
    """Date this snapshot of the position was taken. When set it drives
    ``start_year``, so period 0 is the year the numbers were actually true."""

    notes: str | None = None
    """Provenance for the numbers above: where they came from, what is a guess."""

    market_value: float = 0.0
    """Market value today, in today's dollars."""

    growth_rate: float = 0.0
    """Expected real YoY growth, as a decimal. 0.05 == 5%/yr above inflation."""

    cost_basis: float | None = None
    """Basis for capital-gains math. Defaults to ``market_value`` (no embedded gain)."""

    start_year: int = field(default_factory=today_year)
    """Calendar year of period 0. Keep this identical across positions so they align."""

    acquired_year: int | None = None
    """Year the position is bought. None means it is already held today."""

    disposed_year: int | None = None
    """Year the position is sold. None means held for the whole projection."""

    disposal_cost_pct: float = 0.0
    """Transaction cost on sale, as a fraction of gross value (realtor fees, etc.)."""

    liquidity: str | None = None
    """One of ``LIQUIDITY_LEVELS``, overriding the class default. None means use
    ``LIQUIDITY`` — e.g. a ``TaxableBrokerage`` is liquid unless told otherwise."""

    liquidity_changes: dict[int, str] = field(default_factory=dict)
    """Year → new liquidity status, applied from that year onward — e.g. a startup
    exit makes the stock liquid in the exit year. Later years override earlier."""

    inflation_rate: float = 0.025
    """Only used to deflate genuinely nominal contract amounts back into real dollars."""

    KIND: ClassVar[str] = "equity"
    LIQUIDITY: ClassVar[str] = "liquid"

    # Not annotated, so dataclass leaves it alone: it is a cache, not a
    # parameter, and must never reach ``to_dict``.
    _ui = None

    def __init_subclass__(cls, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        REGISTRY[cls.__name__] = cls

    def __post_init__(self) -> None:
        # A snapshot dated 2026-08-08 describes 2026, so that is period 0.
        if self.as_of is not None:
            self.start_year = self.as_of.year

        for level in (self.liquidity, *self.liquidity_changes.values()):
            if level is not None and level not in LIQUIDITY_LEVELS:
                raise ValueError(
                    f"liquidity {level!r} is not one of {LIQUIDITY_LEVELS}"
                )

    # ---- overridable hooks ------------------------------------------------

    def _init_state(self) -> dict:
        """Mutable state carried across periods within a single ``project()`` call."""
        return {}

    def _step(self, period: int, year: int, state: dict) -> LedgerRow:
        """Compute one year for this position. Override for anything non-trivial."""
        if not self.is_held(year):
            return LedgerRow(held=False)

        value = self.value_at(period)

        if self.disposed_year is not None and year == self.disposed_year:
            return self._dispose(period, value)

        return LedgerRow(asset_value=value)

    def _dispose(self, period: int, gross_value: float) -> LedgerRow:
        """Sale year: asset leaves the balance sheet, proceeds land as cash."""
        proceeds = gross_value * (1.0 - self.disposal_cost_pct)
        gain = max(0.0, proceeds - self.basis)
        return LedgerRow(cash_flow=proceeds, realized_gain=gain, held=False)

    # ---- shared helpers ---------------------------------------------------

    @property
    def basis(self) -> float:
        return self.market_value if self.cost_basis is None else self.cost_basis

    def is_held(self, year: int) -> bool:
        if self.acquired_year is not None and year < self.acquired_year:
            return False
        if self.disposed_year is not None and year > self.disposed_year:
            return False
        return True

    def value_at(self, period: int) -> float:
        """Real value after ``period`` years of compounding, ignoring cash flows."""
        return self.market_value * (1.0 + self.growth_rate) ** period

    def liquidity_at(self, year: int) -> str:
        """Liquidity status in a given year, after any scheduled changes."""
        status = self.liquidity or self.LIQUIDITY
        for change_year in sorted(self.liquidity_changes):
            if change_year <= year:
                status = self.liquidity_changes[change_year]
        return status

    def to_real(self, nominal_amount: float, period: int) -> float:
        """Convert a nominal dollar amount ``period`` years out into today's dollars."""
        return nominal_amount / (1.0 + self.inflation_rate) ** period

    # ---- the temporal component ------------------------------------------

    def project(self, n_years: int) -> pl.DataFrame:
        """Extrapolate from today out ``n_years``. Returns ``n_years + 1`` rows."""
        if n_years < 0:
            raise ValueError("n_years must be >= 0")

        state = self._init_state()
        records = []
        for period in range(n_years + 1):
            year = self.start_year + period
            row = self._step(period, year, state)
            records.append(
                row.as_record(
                    name=self.name,
                    kind=self.KIND,
                    liquidity=self.liquidity_at(year),
                    period=period,
                    year=year,
                )
            )
        return pl.DataFrame(records, schema=LEDGER_SCHEMA)

    def project_to_age(self, current_age: int, through_age: int) -> pl.DataFrame:
        """Convenience wrapper for the way FIRE questions are actually asked."""
        return self.project(through_age - current_age)

    def describe(self) -> dict:
        """Every parameter, flat, so a scenario can be printed or diffed."""
        return {f.name: getattr(self, f.name) for f in fields(self)}

    # ---- the scratchpad UI ------------------------------------------------

    @property
    def ui(self):
        """This position's inspector: parameters on the left, projection on the right.

        Built on first access and cached. Qt is imported here rather than at
        module scope so the model itself keeps working with nothing but polars
        installed — the UI is an optional extra (``uv sync --extra ui``).

        The inspector edits a *copy* of these parameters and never writes to
        disk, so nothing you do in the window changes this object or its
        snapshot file.
        """
        if self._ui is None:
            from ..ui.inspector import AssetInspector, ensure_app

            ensure_app()
            self._ui = AssetInspector(self)
        return self._ui

    def launch_ui(self, n_years: int = 40, block: bool = True) -> int:
        """Open the inspector window. Blocks until it is closed unless told not to."""
        from ..ui.inspector import ensure_app

        app = ensure_app()
        widget = self.ui
        widget.horizon.setValue(n_years)
        if not widget.isVisible():
            # Only on first open, so a window you have already resized stays put.
            widget.resize(1400, 820)
        widget.show()
        widget.raise_()
        return app.exec() if block else 0

    # ---- snapshots on disk -----------------------------------------------

    @classmethod
    def from_dict(cls, data: dict) -> "EquityType":
        """Build a position from a parsed snapshot.

        ``data["type"]`` names the class. Called on a subclass it also acts as a
        check — loading a ``Mortgage`` payload through ``Home.from_dict`` is an
        error, not a silent coercion.

        Unknown keys are rejected rather than ignored. These files are edited by
        hand, and a typo that silently becomes a default is a wrong answer with
        no symptom. Keys starting with ``_`` are treated as comments and skipped.
        """
        type_name, payload = split_type_key(data)

        target = cls
        if type_name is not None:
            if type_name not in REGISTRY:
                known = ", ".join(sorted(REGISTRY))
                raise ValueError(f"unknown type {type_name!r}; known types: {known}")
            target = REGISTRY[type_name]
            if not issubclass(target, cls):
                raise TypeError(f"{type_name} is not a {cls.__name__}")
        elif target is EquityType:
            raise ValueError("snapshot is missing a \"type\" key")

        return target(**strict_kwargs(target, payload))

    @classmethod
    def from_json(cls, path: str | Path) -> "EquityType":
        """Load a single snapshot file."""
        path = Path(path)
        try:
            data = json.loads(path.read_text())
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}: invalid JSON — {exc}") from exc
        try:
            return cls.from_dict(data)
        except (ValueError, TypeError) as exc:
            raise type(exc)(f"{path}: {exc}") from exc

    def to_dict(self) -> dict:
        """Round-trips through ``from_dict``.

        Every parameter is emitted, including the ones left at their default, so
        a saved file doubles as a menu of what can be tuned.
        """
        out = {"type": type(self).__name__}
        for f in fields(self):
            value = getattr(self, f.name)
            if isinstance(value, EquityType):
                value = value.to_dict()
            elif isinstance(value, _dt.date):
                value = value.isoformat()
            out[f.name] = value
        return out

    def to_json(self, path: str | Path) -> Path:
        """Write a snapshot file. Creates parent directories."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2) + "\n")
        return path


REGISTRY["EquityType"] = EquityType


# ---- strict JSON loading, shared with the scenario events ------------------
#
# ``EquityType.from_dict`` and ``events.Event.from_dict`` load the same kind of
# hand-edited JSON, so they share the same front door: comment keys stripped,
# ``"type"`` pulled out, unknown keys rejected loudly, scalars coerced into the
# annotated field types. Only the registry lookup differs, and that stays with
# each class.


def split_type_key(data: dict) -> tuple[str | None, dict]:
    """Strip ``_``-prefixed comment keys and pull out the ``"type"`` name."""
    if not isinstance(data, dict):
        raise TypeError(f"expected a JSON object, got {type(data).__name__}")
    payload = {k: v for k, v in data.items() if not k.startswith("_")}
    return payload.pop("type", None), payload


def strict_kwargs(cls: type, payload: dict) -> dict:
    """Constructor kwargs for a dataclass, refusing anything it does not declare.

    A typo that silently became a default would be a wrong answer with no
    symptom, so unknown keys raise and the message lists what would have been
    valid. Values are coerced per the field annotations (dates, int-keyed
    dicts, nested positions) by :func:`_coerce`.
    """
    known_fields = {f.name for f in fields(cls)}
    unknown = set(payload) - known_fields
    if unknown:
        raise ValueError(
            f"{cls.__name__}: unknown parameter(s) {sorted(unknown)}; "
            f"valid parameters are {sorted(known_fields)}"
        )
    hints = _resolved_hints(cls)
    return {k: _coerce(v, hints.get(k)) for k, v in payload.items()}


# ---- JSON -> python coercion ----------------------------------------------


@lru_cache(maxsize=None)
def _resolved_hints(cls: type) -> dict:
    """Field annotations as real types. ``from __future__ import annotations``
    makes them strings, so they have to be resolved against the defining module."""
    return typing.get_type_hints(cls)


def _options(annotation) -> list:
    """Concrete types inside a possibly-optional annotation, e.g. ``Mortgage | None``."""
    if get_origin(annotation) in (Union, types.UnionType):
        return [a for a in get_args(annotation) if a is not type(None)]
    return [annotation]


def _coerce(value: Any, annotation) -> Any:
    """Turn a JSON scalar into whatever the field is annotated as."""
    if annotation is None or value is None:
        return value

    options = _options(annotation)

    if isinstance(value, dict):
        nested = next(
            (o for o in options if isinstance(o, type) and issubclass(o, EquityType)),
            None,
        )
        if nested is not None:
            return nested.from_dict(value)

        # A dict-annotated field, e.g. ``dict[int, str]``. JSON object keys are
        # always strings, so int-keyed dicts have to get their keys back.
        mapping = next((o for o in options if get_origin(o) is dict), None)
        if mapping is not None:
            key_type, value_type = get_args(mapping)
            return {
                key_type(k) if key_type is int else k: _coerce(v, value_type)
                for k, v in value.items()
            }

    if isinstance(value, str) and any(o is _dt.date for o in options):
        return _dt.date.fromisoformat(value)

    return value


def from_dict(data: dict) -> EquityType:
    """Build whichever position ``data["type"]`` names."""
    return EquityType.from_dict(data)


def from_json(path: str | Path) -> EquityType:
    """Load whichever position the file's ``type`` names."""
    return EquityType.from_json(path)


def combine(*positions: EquityType, n_years: int) -> pl.DataFrame:
    """Project several positions over the same horizon and stack them.

    Group by ``year`` and sum to get household totals::

        combine(house, condo, n_years=50).group_by("year").agg(pl.sum("equity"))
    """
    if not positions:
        return pl.DataFrame(schema=LEDGER_SCHEMA)
    return pl.concat([p.project(n_years) for p in positions], how="vertical")
