"""``python -m firetracker.ui <snapshot.json | scenario-dir> [years]``."""

from __future__ import annotations

import sys

from .inspector import run


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        print(__doc__.strip())
        return 2
    target = args[0]
    n_years = int(args[1]) if len(args) > 1 else 40
    return run(target, n_years=n_years)


if __name__ == "__main__":
    raise SystemExit(main())
