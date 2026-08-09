"""Scratchpad UI for poking at a position. Optional extra: ``uv sync --extra ui``.

Importing this pulls in Qt, so nothing in the model layer imports it at module
scope — see ``EquityType.ui`` and ``EquityType.launch_ui``.
"""

from .inspector import AssetInspector, InspectorWindow, ensure_app, load_target, run
from .portfolio_inspector import PortfolioInspector

__all__ = [
    "AssetInspector",
    "InspectorWindow",
    "PortfolioInspector",
    "ensure_app",
    "load_target",
    "run",
]
