"""Open an inspector.

    python -m firetracker.ui                          # the whole portfolio, newest vintage
    python -m firetracker.ui portfolio <dir>          # the whole portfolio, one vintage
    python -m firetracker.ui <scenario-plan-dir>      # the portfolio with the plan's events applied
    python -m firetracker.ui <snapshot.json>          # one position
    python -m firetracker.ui <vintage-dir>            # one position, with a picker

A trailing integer sets the horizon in years (default 40).
"""

from __future__ import annotations

import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)

    n_years = 40
    if args and args[-1].isdigit():
        n_years = int(args.pop())

    if not args or args[0] == "portfolio":
        from .portfolio_inspector import run as run_portfolio

        directory = args[1] if len(args) > 1 else None
        return run_portfolio(directory, n_years=n_years)

    from ..tracking import SCENARIO_FILE

    target = Path(args[0])
    if target.is_dir() and (target / SCENARIO_FILE).is_file():
        # A scenario plan holds no positions of its own — only the portfolio
        # view can show base + events, so route it there.
        from .portfolio_inspector import run as run_portfolio

        return run_portfolio(target, n_years=n_years)

    from .inspector import run as run_position

    return run_position(args[0], n_years=n_years)


if __name__ == "__main__":
    raise SystemExit(main())
