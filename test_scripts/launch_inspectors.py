"""Open an inspector window for each position. Comment out the ones you don't want.

    uv run --extra ui python test_scripts/launch_inspectors.py

Every uncommented `show(...)` opens its own window; they all stay live until you
close them. Nothing here writes to disk — the windows are a scratchpad over a
copy of each snapshot, so edit freely.
"""

from pathlib import Path

from firetracker.asset_classes.base import EquityType
from firetracker.tracking import latest_vintage
from firetracker.ui.inspector import ensure_app

REPO = Path(__file__).resolve().parents[1]

# The newest date-named directory, so taking a new snapshot needs no edit here.
VINTAGE = latest_vintage(REPO / "equity_tracking")

HORIZON_YEARS = 40

# Qt garbage-collects a widget the moment nothing references it, so windows have
# to be held somewhere for the length of the session.
_open: list[EquityType] = []


def show(filename: str, n_years: int = HORIZON_YEARS) -> EquityType:
    """Load one snapshot and put its inspector on screen."""
    position = EquityType.from_json(VINTAGE / filename)
    position.launch_ui(n_years=n_years, block=False)

    # Cascade, or every window lands on top of the last one. Wraps back to the
    # top-left every eight so a long list does not march off the screen.
    offset = 30 * (len(_open) % 8)
    position.ui.move(60 + offset, 60 + offset)

    _open.append(position)
    return position


app = ensure_app()

# ---- cash --------------------------------------------------------------
# show("joint_checking.json")
# show("joint_savings.json")

# ---- retirement accounts -----------------------------------------------
show("ross_401k_traditional.json")
show("ross_401k_roth.json")
show("ross_roth_ira.json")
show("hsa.json")

# ---- real estate --------------------------------------------------------
show("san_mateo_house.json")
# show("truckee_condo.json")

# ---- startup equity -----------------------------------------------------
# show("specter_founder_grant.json")
# show("specter_option_grant.json")

print(f"{len(_open)} window(s) open. Close them all to exit.")
raise SystemExit(app.exec())
