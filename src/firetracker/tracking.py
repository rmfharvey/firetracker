"""Loading a directory of position snapshots as a scenario.

Layout::

    equity_tracking/
      2026-08-08/         <- everything as it stood on that date
        san_mateo_house.json
        truckee_condo.json
      2027-01-15/         <- the next time the numbers were read off the portals
        ...
      move_to_condo/      <- a model of one future, not a date
        ...
      sell_sanmateo_2028/ <- a scenario PLAN: only a scenario.json, no positions
        scenario.json     <- {"base": "latest" | "<sibling dir>", "events": [...]}

**A directory named as an ISO date is a vintage of reality.** Take a new one by
copying the last and updating the numbers; the old one stays as the record of
what was true then. ``Scenario.reality()`` picks the newest of them, so nothing
needs re-pointing when a new snapshot is taken. Directories not named as dates
are alternative futures, and are loaded by name.

A non-date directory holding **only a ``scenario.json``** is a *scenario plan*:
a thin overlay naming a base vintage (``"latest"``, or a sibling directory by
name) and a list of :mod:`firetracker.events` entries applied to it at load
time. It stores no positions of its own, so taking a new reality vintage
automatically flows into every ``"latest"``-based plan. ``_``-prefixed keys are
comments, and unknown keys raise, exactly as in position snapshots.

Within a directory, one JSON file describes one position. The ``as_of`` inside
the file is what dates a snapshot — not the filename, not the directory — so a
vintage folder can also hold mixed dates if that is more convenient.
``load_positions`` takes the newest snapshot of each position, and ``as_of=``
rewinds to what was known on a given date.

Positions are identified across snapshots by their ``name``, so two files
describing the same asset must agree on it.
"""

from __future__ import annotations

import datetime as _dt
import json
from dataclasses import dataclass, field
from pathlib import Path

from .asset_classes import EquityType
from .events import Event, apply_events
from .portfolio import Portfolio


TRACKING_ROOT = Path("equity_tracking")

SCENARIO_FILE = "scenario.json"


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


def _vintage_date(directory: Path) -> _dt.date | None:
    """The date a directory name encodes, or None if it is not a vintage."""
    try:
        return _dt.date.fromisoformat(directory.name)
    except ValueError:
        return None


def snapshot_vintages(root: str | Path = TRACKING_ROOT) -> list[tuple[_dt.date, Path]]:
    """Every date-named directory under ``root``, newest first."""
    root = Path(root)
    if not root.is_dir():
        return []
    dated = [
        (stamp, d)
        for d in root.iterdir()
        if d.is_dir() and (stamp := _vintage_date(d)) is not None
    ]
    return sorted(dated, key=lambda pair: pair[0], reverse=True)


def latest_vintage(
    root: str | Path = TRACKING_ROOT, as_of: str | _dt.date | None = None
) -> Path:
    """The most recent snapshot directory, or the most recent one on or before
    ``as_of``. Picking it by date means taking a new snapshot needs no code change."""
    cutoff = _as_date(as_of)
    vintages = snapshot_vintages(root)
    if cutoff is not None:
        vintages = [(stamp, path) for stamp, path in vintages if stamp <= cutoff]
    if not vintages:
        raise FileNotFoundError(
            f"no date-named snapshot directory under {root}"
            + (f" on or before {cutoff}" if cutoff else "")
        )
    return vintages[0][1]


@dataclass
class Scenario(Portfolio):
    """A directory of positions on disk, projected together.

    Everything about the projection comes from :class:`Portfolio`; this adds
    where the numbers were loaded from and how to mint a new vintage. The
    snapshot directories are a *record*, so nothing that models a future ever
    writes back into one — see ``save``.
    """

    path: Path | None = None
    as_of: _dt.date | None = None

    @classmethod
    def load(
        cls,
        directory: str | Path,
        as_of: str | _dt.date | None = None,
    ) -> "Scenario":
        """Load ``directory`` — a snapshot of positions, or, when it holds a
        ``scenario.json``, a scenario plan overlaid on a base vintage."""
        directory = Path(directory)
        if (directory / SCENARIO_FILE).is_file():
            return cls._load_plan(directory, as_of=_as_date(as_of))
        return cls(
            name=directory.name,
            positions=load_positions(directory, as_of=as_of),
            path=directory,
            as_of=_as_date(as_of),
        )

    @classmethod
    def _load_plan(cls, directory: Path, as_of: _dt.date | None) -> "Scenario":
        """A scenario plan: base positions from a sibling vintage, events on top.

        The loaded scenario keeps all three layers — ``base_positions`` as the
        vintage gave them, ``events`` exactly as authored (disabled ones
        included), and ``positions`` as the applied result — so the events can
        be edited and re-applied (``reapply``) without touching disk.
        """
        plan = directory / SCENARIO_FILE
        strays = [p for p in directory.rglob("*.json") if p != plan]
        if strays:
            raise ValueError(
                f"{directory} holds {SCENARIO_FILE} alongside "
                f"{sorted(p.name for p in strays)} — a directory is either a "
                "scenario plan (scenario.json only) or a snapshot of position "
                "files, not both"
            )

        data = json.loads(plan.read_text())
        payload = {k: v for k, v in data.items() if not k.startswith("_")}
        unknown = set(payload) - {"base", "events"}
        if unknown:
            raise ValueError(
                f"{plan}: unknown key(s) {sorted(unknown)}; "
                "valid keys are ['base', 'events']"
            )
        missing = {"base", "events"} - set(payload)
        if missing:
            raise ValueError(f"{plan} is missing required key(s) {sorted(missing)}")
        if not isinstance(payload["events"], list):
            raise ValueError(f'{plan}: "events" must be a list of event objects')

        base = payload["base"]
        if base == "latest":
            base_dir = latest_vintage(directory.parent, as_of=as_of)
        else:
            base_dir = directory.parent / base
            if not base_dir.is_dir():
                raise FileNotFoundError(
                    f"scenario {directory.name!r} builds on base {base!r}, but "
                    f"{base_dir} does not exist; use \"latest\" or one of the "
                    f"sibling directories: {list_scenarios(directory.parent)}"
                )

        events = [Event.from_dict(entry) for entry in payload["events"]]
        base_positions = load_positions(base_dir, as_of=as_of)
        return cls(
            name=directory.name,
            positions=apply_events(base_positions, events),
            events=events,
            base_positions=base_positions,
            path=directory,
            as_of=as_of,
        )

    @classmethod
    def reality(
        cls, root: str | Path = TRACKING_ROOT, as_of: str | _dt.date | None = None
    ) -> "Scenario":
        """The newest vintage: what is actually true right now.

        With ``as_of``, the newest vintage that existed then — the base case as
        you would have run it on that date.
        """
        return cls.load(latest_vintage(root, as_of=as_of), as_of=as_of)

    def save(self, directory: str | Path, overwrite: bool = False) -> list[Path]:
        """Write the positions out as a new snapshot directory.

        The target is always explicit and existing files are never clobbered
        without ``overwrite=True``. A snapshot records what was true on a date;
        a projection that quietly rewrote one would destroy the only copy of the
        thing the projection was checked against.

        A scenario *plan* refuses to save at all: its positions are the base
        vintage with the events already applied, so writing them out would bake
        the overlay into something that looks like a vintage of reality.
        """
        if self.events:
            raise NotImplementedError(
                f"{self.name!r} is a scenario plan — it is authored as a "
                f"{SCENARIO_FILE} overlay on a base vintage, not saved as "
                "position snapshots; writing the applied positions out would "
                "bake the events into a fake vintage"
            )
        target = Path(directory)
        paths = [target / f"{_slug(p.name)}.json" for p in self.positions]

        if not overwrite:
            existing = [p for p in paths if p.exists()]
            if existing:
                raise FileExistsError(
                    f"{target} already holds {[p.name for p in existing]}; "
                    "snapshots are a record — write a new dated directory, or "
                    "pass overwrite=True if you really mean to correct this one"
                )

        return [
            position.to_json(path) for position, path in zip(self.positions, paths)
        ]


def _slug(name: str) -> str:
    return "".join(c if c.isalnum() else "_" for c in name.lower()).strip("_")


def list_scenarios(root: str | Path = TRACKING_ROOT) -> list[str]:
    """Every directory under ``root``: dated vintages newest-first, then models."""
    root = Path(root)
    if not root.is_dir():
        return []
    directories = [d for d in root.iterdir() if d.is_dir() and not d.name.startswith(".")]
    vintages = sorted(
        (d for d in directories if _vintage_date(d) is not None),
        key=lambda d: d.name,
        reverse=True,
    )
    models = sorted(d for d in directories if _vintage_date(d) is None)
    return [d.name for d in vintages] + [d.name for d in models]
