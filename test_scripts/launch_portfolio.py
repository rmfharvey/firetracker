"""Open the whole balance sheet: total assets, liabilities and net worth over time.

    uv run --extra ui python test_scripts/launch_portfolio.py

Every position is included by default; untick one in the window to see what it
was carrying disappear, or comment out a `drop(...)` line below to start without
it. The "open" button beside a position opens that position's own inspector.

Nothing here writes to disk. The snapshot directory is the record of what was
true on that date; this is a projection over a copy.
"""

from pathlib import Path

from firetracker.tracking import Scenario, latest_vintage

REPO = Path(__file__).resolve().parents[1]
TRACKING = REPO / "equity_tracking"

HORIZON_YEARS = 20

# The newest date-named snapshot directory. Point this at an older vintage to
# re-run the projection with the numbers as they stood then.
VINTAGE = latest_vintage(TRACKING)

portfolio = Scenario.load(VINTAGE)

# ---- positions to leave out entirely ------------------------------------
# Uncomment to build the portfolio without them. The base plan has to stand up
# with the startup at zero, so that pair is the interesting one to drop.
DROP: list[str] = [
    # "Specter founder grant",
    # "Specter option grant",
    # "San Mateo house",
    # "Truckee condo",
]
if DROP:
    portfolio = portfolio.without(*DROP)

print(f"{VINTAGE.name}: {len(portfolio)} positions")
for key, value in portfolio.summary(HORIZON_YEARS).items():
    print(f"  {key:20} {value}")

raise SystemExit(portfolio.launch_ui(n_years=HORIZON_YEARS))
