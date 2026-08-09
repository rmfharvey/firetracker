"""Loading a directory of position snapshots as a scenario.

Layout::

    equity_tracking/
      reality/            <- what is actually true right now
        san_mateo_house.json
        truckee_condo.json
      move_to_condo/      <- a model of one future
        ...
      buy_truckee_house/
        ...

One JSON file describes one position as of one date. ``as_of`` inside the file
is what dates it, not the filename or the directory, so snapshot history can be
kept however is convenient — overwrite a file and let git hold the history, or
keep ``truckee_condo.2026-08-08.json`` alongside ``truckee_condo.2027-01-01.json``
in the same folder. Either way ``Scenario.load`` takes the newest snapshot of
each position, and ``as_of=`` rewinds to what was known on a given date.

Positions are identified across snapshots by their ``name``, so two files
describing the same asset must agree on it.
"""

from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass, field
from pathlib import Path

import polars as pl

from .asset_classes import EquityType, combine
from .asset_classes.base import LEDGER_SCHEMA


TRACKING_ROOT = Path("equity_tracking")
REALITY = "reality"


def _as_date(value: str | _dt.date | None) -> _dt.date | None:
    if value is None or isinstance(value, _dt.date):
        return value
    return _dt.date.fromisoformat(value)


def load_positions(
    directory: str | Path, as_of: str | _dt.date | None = None
) -> list[EquityType]:
    """Load every ``*.json`` under ``directory``, newest snapshot per position.

    ``as_of`` rewinds the world: only snapshots dated on or before it are
    considered, so you can re-run a projection with the information you actually
    had at the time. Snapshots with no ``as_of`` are treated as undated and lose
    to any dated one.
    """
    directory = Path(directory)
    if not directory.is_dir():
        raise FileNotFoundError(f"no such scenario directory: {directory}")

    cutoff = _as_date(as_of)
    newest: dict[str, tuple[_dt.date | None, Path, EquityType]] = {}

    for path in sorted(directory.rglob("*.json")):
        position = EquityType.from_json(path)
        stamp = position.as_of
        if cutoff is not None and stamp is not None and stamp > cutoff:
            continue

        current = newest.get(position.name)
        if current is None or _supersedes(stamp, current[0]):
            newest[position.name] = (stamp, path, position)
        elif stamp == current[0]:
            raise ValueError(
                f"two snapshots of {position.name!r} share as_of {stamp}: "
                f"{current[1]} and {path}"
            )

    return [entry[2] for entry in newest.values()]


def _supersedes(candidate: _dt.date | None, incumbent: _dt.date | None) -> bool:
    """A dated snapshot always beats an undated one; otherwise later wins."""
    if candidate is None:
        return False
    if incumbent is None:
        return True
    return candidate > incumbent


@dataclass
class Scenario:
    """A named directory of positions, projected together.

    ``reality/`` is the base case. Anything else is a model of a possible
    future, and is only interesting relative to it.
    """

    name: str
    positions: list[EquityType] = field(default_factory=list)
    path: Path | None = None
    as_of: _dt.date | None = None

    @classmethod
    def load(
        cls,
        directory: str | Path,
        as_of: str | _dt.date | None = None,
    ) -> "Scenario":
        directory = Path(directory)
        return cls(
            name=directory.name,
            positions=load_positions(directory, as_of=as_of),
            path=directory,
            as_of=_as_date(as_of),
        )

    @classmethod
    def reality(
        cls, root: str | Path = TRACKING_ROOT, as_of: str | _dt.date | None = None
    ) -> "Scenario":
        """The base case: what is actually true right now."""
        return cls.load(Path(root) / REALITY, as_of=as_of)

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
        raise KeyError(f"{name!r} not in scenario {self.name!r}; have: {known}")

    @property
    def start_year(self) -> int:
        """The common period-0 year. Positions dated differently are an error —
        a projection that mixes vintages silently is a projection you cannot trust."""
        years = {p.start_year for p in self.positions}
        if len(years) > 1:
            raise ValueError(
                f"scenario {self.name!r} mixes start years {sorted(years)}; "
                "re-date the snapshots or load with an explicit as_of"
            )
        return years.pop() if years else _dt.date.today().year

    # ---- projection -------------------------------------------------------

    def project(self, n_years: int) -> pl.DataFrame:
        """Every position, stacked, one row per position per year."""
        if not self.positions:
            return pl.DataFrame(schema=LEDGER_SCHEMA)
        return combine(*self.positions, n_years=n_years)

    def totals(self, n_years: int) -> pl.DataFrame:
        """Household roll-up: one row per year."""
        return (
            self.project(n_years)
            .group_by("year")
            .agg(
                pl.sum("asset_value"),
                pl.sum("liability"),
                pl.sum("equity"),
                pl.sum("cash_flow"),
                pl.sum("taxable_income"),
                pl.sum("realized_gain"),
                pl.sum("excluded_gain"),
            )
            .sort("year")
        )

    def save(self, directory: str | Path | None = None) -> list[Path]:
        """Write each position back out as ``<slug>.json``."""
        target = Path(directory) if directory is not None else self.path
        if target is None:
            raise ValueError("no directory to save into")
        return [
            position.to_json(target / f"{_slug(position.name)}.json")
            for position in self.positions
        ]


def _slug(name: str) -> str:
    return "".join(c if c.isalnum() else "_" for c in name.lower()).strip("_")


def list_scenarios(root: str | Path = TRACKING_ROOT) -> list[str]:
    """Names of every scenario directory under ``root``, ``reality`` first."""
    root = Path(root)
    if not root.is_dir():
        return []
    names = sorted(d.name for d in root.iterdir() if d.is_dir() and not d.name.startswith("."))
    return sorted(names, key=lambda n: (n != REALITY, n))
