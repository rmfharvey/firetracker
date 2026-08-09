"""The whole balance sheet in one window: positions on the left, totals plotted.

The per-asset inspector answers "what does this parameter do". This one answers
"what does the household look like" — total assets, total liabilities and net
worth year by year, with the ability to switch a position off and watch what it
was carrying disappear.

Like the asset inspector, it never writes to disk. Snapshot directories are the
record of what was true on a date; everything here is a projection over a copy.
"""

from __future__ import annotations

from pathlib import Path

import pyqtgraph as pg
from PySide6 import QtCore, QtWidgets

from ..portfolio import Portfolio
from .inspector import CURVE_COLOURS, add_axis_lines, ensure_app, money_plot


# Totals-view series, and whether each starts switched on.
TOTALS_SERIES = {
    "asset_value": True,
    "liability": True,
    "net_worth": True,
    "cash_flow": False,
    "net_worth_change": False,
    "taxable_income": False,
    "realized_gain": False,
}

TOTALS = "Totals"
BY_POSITION = "By position"
BY_KIND = "By asset class"

# What the breakdown views can break down. Net worth is the default because it
# is the question the plan turns on; the others are here for reading tax years.
BREAKDOWN_COLUMNS = [
    "equity",
    "asset_value",
    "liability",
    "cash_flow",
    "taxable_income",
]


class PortfolioInspector(QtWidgets.QWidget):
    """Totals for a set of positions, with each position switchable.

    Unchecking a position rebuilds the projection without it rather than
    subtracting its line, so anything that depends on which positions exist
    stays correct.
    """

    def __init__(
        self,
        portfolio: Portfolio,
        n_years: int = 40,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self._portfolio = portfolio
        self._curves: dict[str, pg.PlotDataItem] = {}
        self._boxes: dict[str, QtWidgets.QCheckBox] = {}
        self._contributions: dict[str, QtWidgets.QLabel] = {}
        self._building = True

        self.setWindowTitle(f"{portfolio.name} — portfolio")
        splitter = QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal)
        splitter.addWidget(self._build_position_panel())
        splitter.addWidget(self._build_plot_panel())
        splitter.setSizes([420, 1080])

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(splitter)

        self.horizon.setValue(n_years)
        self._building = False
        self.refresh()

    # ---- left: the positions ----------------------------------------------

    def _build_position_panel(self) -> QtWidgets.QWidget:
        inner = QtWidgets.QWidget()
        column = QtWidgets.QVBoxLayout(inner)
        column.setContentsMargins(10, 10, 10, 10)

        header = QtWidgets.QLabel(
            f"<b>{self._portfolio.name}</b><br>"
            f"<span style='color:#888'>{len(self._portfolio)} positions</span>"
        )
        header.setWordWrap(True)
        column.addWidget(header)

        for position in self._portfolio:
            column.addLayout(self._position_row(position))

        buttons = QtWidgets.QHBoxLayout()
        for label, state in (("All", True), ("None", False)):
            button = QtWidgets.QPushButton(label)
            button.clicked.connect(lambda _=False, s=state: self._set_all(s))
            buttons.addWidget(button)
        column.addLayout(buttons)

        self.summary = QtWidgets.QLabel()
        self.summary.setWordWrap(True)
        self.summary.setTextFormat(QtCore.Qt.TextFormat.RichText)
        column.addWidget(self.summary)

        column.addWidget(
            QtWidgets.QLabel(
                "<span style='color:#888'>Projections only. Snapshots on disk "
                "are never modified.</span>"
            )
        )
        column.addStretch(1)

        scroll = QtWidgets.QScrollArea()
        scroll.setWidget(inner)
        scroll.setWidgetResizable(True)
        scroll.setMinimumWidth(400)
        return scroll

    def _position_row(self, position) -> QtWidgets.QHBoxLayout:
        """A position: include it or not, what it ends up worth, and a way in."""
        row = QtWidgets.QHBoxLayout()

        box = QtWidgets.QCheckBox(position.name)
        box.setChecked(True)
        box.setToolTip(f"{type(position).__name__} · {position.KIND}")
        box.toggled.connect(self.refresh)
        self._boxes[position.name] = box
        row.addWidget(box, 1)

        contribution = QtWidgets.QLabel()
        contribution.setStyleSheet("color:#888")
        contribution.setAlignment(QtCore.Qt.AlignmentFlag.AlignRight)
        self._contributions[position.name] = contribution
        row.addWidget(contribution)

        open_button = QtWidgets.QPushButton("open")
        open_button.setFixedWidth(52)
        open_button.setToolTip("Open this position's own inspector")
        open_button.clicked.connect(
            lambda _=False, p=position: p.launch_ui(
                n_years=self.horizon.value(), block=False
            )
        )
        row.addWidget(open_button)
        return row

    def _set_all(self, state: bool) -> None:
        self._building = True
        for box in self._boxes.values():
            box.setChecked(state)
        self._building = False
        self.refresh()

    # ---- right: the plot --------------------------------------------------

    def _build_plot_panel(self) -> QtWidgets.QWidget:
        panel = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(panel)

        controls = QtWidgets.QHBoxLayout()
        controls.addWidget(QtWidgets.QLabel("horizon (years)"))
        self.horizon = QtWidgets.QSpinBox()
        self.horizon.setRange(1, 100)
        self.horizon.setKeyboardTracking(False)
        self.horizon.valueChanged.connect(self.refresh)
        controls.addWidget(self.horizon)

        controls.addSpacing(20)
        controls.addWidget(QtWidgets.QLabel("view"))
        self.mode = QtWidgets.QComboBox()
        self.mode.addItems([TOTALS, BY_POSITION, BY_KIND])
        self.mode.currentTextChanged.connect(self._on_mode_changed)
        controls.addWidget(self.mode)

        self.breakdown_column = QtWidgets.QComboBox()
        self.breakdown_column.addItems(BREAKDOWN_COLUMNS)
        self.breakdown_column.currentTextChanged.connect(self.refresh)
        self.breakdown_column.setVisible(False)
        controls.addWidget(self.breakdown_column)

        controls.addStretch(1)
        layout.addLayout(controls)

        self._series_boxes: dict[str, QtWidgets.QCheckBox] = {}
        self._series_bar = QtWidgets.QWidget()
        series = QtWidgets.QHBoxLayout(self._series_bar)
        series.setContentsMargins(0, 0, 0, 0)
        for column, on_by_default in TOTALS_SERIES.items():
            box = QtWidgets.QCheckBox(column)
            box.setChecked(on_by_default)
            box.toggled.connect(self.refresh)
            self._series_boxes[column] = box
            series.addWidget(box)
        series.addStretch(1)
        layout.addWidget(self._series_bar)

        pg.setConfigOptions(antialias=True)
        self.plot = money_plot()
        self._today_line = add_axis_lines(self.plot)
        layout.addWidget(self.plot, 1)

        self.status = QtWidgets.QLabel()
        self.status.setStyleSheet("color:#888")
        layout.addWidget(self.status)
        return panel

    def _on_mode_changed(self, mode: str) -> None:
        self._series_bar.setVisible(mode == TOTALS)
        self.breakdown_column.setVisible(mode != TOTALS)
        self.refresh()

    # ---- rebuild ----------------------------------------------------------

    def active_portfolio(self) -> Portfolio:
        """Just the ticked positions, as a portfolio in its own right."""
        return Portfolio(
            name=self._portfolio.name,
            positions=[p for p in self._portfolio if self._boxes[p.name].isChecked()],
        )

    def refresh(self) -> None:
        if self._building:
            return

        portfolio = self.active_portfolio()
        n_years = self.horizon.value()

        try:
            series = self._series_for(portfolio, n_years)
        except Exception as exc:  # a mixed-vintage load, a bad parameter
            self.status.setText(f"<span style='color:#c05'>{exc}</span>")
            return

        self._draw(series)
        self._update_side_panel(portfolio, n_years)

    def _series_for(self, portfolio: Portfolio, n_years: int) -> dict[str, tuple]:
        """``{label: (years, values)}`` for whichever view is selected."""
        mode = self.mode.currentText()

        if mode == TOTALS:
            frame = portfolio.totals(n_years)
            if frame.is_empty():
                return {}
            years = frame["year"].to_list()
            return {
                column: (years, frame[column].fill_null(0.0).to_list())
                for column, box in self._series_boxes.items()
                if box.isChecked() and column in frame.columns
            }

        column = self.breakdown_column.currentText()
        frame = (
            portfolio.by_position(n_years, column)
            if mode == BY_POSITION
            else portfolio.by_kind(n_years, column)
        )
        if frame.is_empty() or frame.width < 2:
            return {}
        years = frame["year"].to_list()
        return {name: (years, frame[name].to_list()) for name in frame.columns[1:]}

    def _draw(self, series: dict[str, tuple]) -> None:
        for _, (years, _values) in list(series.items())[:1]:
            self._today_line.setPos(years[0])

        for label in list(self._curves):
            if label not in series:
                self.plot.removeItem(self._curves.pop(label))

        for index, (label, (years, values)) in enumerate(series.items()):
            curve = self._curves.get(label)
            if curve is None:
                pen = pg.mkPen(CURVE_COLOURS[index % len(CURVE_COLOURS)], width=2)
                self._curves[label] = self.plot.plot(
                    years, values, pen=pen, name=label
                )
            else:
                curve.setData(years, values)

    def _update_side_panel(self, portfolio: Portfolio, n_years: int) -> None:
        summary = portfolio.summary(n_years)
        if summary.get("positions"):
            cagr = summary["real_cagr"]
            self.summary.setText(
                f"<b>{summary['start_year']}–{summary['end_year']}</b><br>"
                f"net worth ${summary['start_net_worth']:,.0f} "
                f"&rarr; ${summary['end_net_worth']:,.0f}<br>"
                f"real CAGR {'—' if cagr is None else f'{cagr:.2%}'}<br>"
                f"peak liability ${summary['peak_liability']:,.0f}<br>"
                f"lifetime cash flow ${summary['lifetime_cash_flow']:,.0f}"
            )
            self.status.setText(
                f"{len(portfolio)} of {len(self._portfolio)} positions · "
                f"final net worth ${summary['end_net_worth']:,.0f}"
            )
        else:
            self.summary.setText("<span style='color:#888'>nothing selected</span>")
            self.status.setText("nothing selected")

        # What each position is worth at the end, whether or not it is switched on.
        for position in self._portfolio:
            final = position.project(n_years).row(-1, named=True)
            label = self._contributions[position.name]
            label.setText(f"${final['equity']:,.0f}")
            label.setToolTip(
                f"assets ${final['asset_value']:,.0f} · "
                f"liability ${final['liability']:,.0f}"
            )


def portfolio_from(directory: str | Path | None = None) -> Portfolio:
    """The newest snapshot vintage, as a portfolio. Convenience for the CLI."""
    from ..tracking import Scenario

    return Scenario.load(directory) if directory else Scenario.reality()


def run(directory: str | Path | None = None, n_years: int = 40) -> int:
    app = ensure_app()
    window = PortfolioInspector(portfolio_from(directory), n_years=n_years)
    window.resize(1500, 860)
    window.show()
    return app.exec()
