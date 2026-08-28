"""The whole balance sheet in one window: positions on the left, totals plotted.

The per-asset inspector answers "what does this parameter do". This one answers
"what does the household look like" — total assets, total liabilities and net
worth year by year, with the ability to switch a position off and watch what it
was carrying disappear.

A portfolio loaded from a scenario plan also brings its **events** — "sell the
house in 2028" — and those get their own panel: tick one off or edit its
parameters and the events are re-applied to the base positions, so derived
positions (the fund the proceeds bought, the tax line) appear and disappear
with them. Enabled events are marked on the plot as dashed vertical lines with
a hover description.

Like the asset inspector, it never writes to disk. Snapshot directories are the
record of what was true on a date; everything here is a projection over a copy,
and event edits live in working dicts that die with the window.
"""

from __future__ import annotations

import copy
import json
import typing
from dataclasses import fields
from pathlib import Path
from typing import get_origin

import pyqtgraph as pg
from PySide6 import QtCore, QtWidgets

from ..events import EVENT_REGISTRY, Event
from ..portfolio import Portfolio
from .inspector import (
    CURVE_COLOURS,
    EventMarkers,
    FieldEditors,
    _is_optional,
    _options,
    add_axis_lines,
    ensure_app,
    money_plot,
)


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
BY_LIQUIDITY = "By liquidity"

# What the breakdown views can break down. Net worth is the default because it
# is the question the plan turns on; the others are here for reading tax years.
BREAKDOWN_COLUMNS = [
    "equity",
    "asset_value",
    "liability",
    "cash_flow",
    "taxable_income",
]


class EventFieldEditors(FieldEditors):
    """The shared field editors plus what events need and positions never did:
    free-text strings (position names, descriptions) and raw-JSON dict payloads
    (``SellAndReinvest.target``). A new event class gets its editor for free."""

    def editor(self, key: str, values: dict, annotation) -> QtWidgets.QWidget | None:
        widget = super().editor(key, values, annotation)
        if widget is not None:
            return widget
        options = _options(annotation)
        if str in options:
            return self._text_editor(key, values, _is_optional(annotation))
        if any(o is dict or get_origin(o) is dict for o in options):
            return self._json_editor(key, values)
        return None

    def _text_editor(
        self, key: str, values: dict, optional: bool
    ) -> QtWidgets.QWidget:
        edit = QtWidgets.QLineEdit(values[key] if values[key] is not None else "")

        def commit() -> None:
            text = edit.text()
            self.set(values, key, None if optional and not text else text)

        # Commit on return/focus-out rather than per keystroke: renaming a
        # position through "test hou..." would re-apply a broken scenario at
        # every letter.
        edit.editingFinished.connect(commit)
        return edit

    def _json_editor(self, key: str, values: dict) -> QtWidgets.QWidget:
        """Raw-JSON fallback for dict payloads. Invalid JSON mid-edit just
        paints the border; the dict is only written once it parses."""
        edit = QtWidgets.QPlainTextEdit(json.dumps(values[key], indent=2))
        edit.setTabChangesFocus(True)

        def commit() -> None:
            try:
                parsed = json.loads(edit.toPlainText())
            except ValueError:
                edit.setStyleSheet("border: 1px solid #c05")
                return
            edit.setStyleSheet("")
            self.set(values, key, parsed)

        edit.textChanged.connect(commit)
        return edit


class EventEditor(QtWidgets.QDialog):
    """Parameters of one scenario event, generated from its dataclass fields.

    Same machinery as the asset inspector's panel: every control writes into
    the working dict the portfolio window keeps for this event, and
    ``on_change`` rebuilds the event via ``Event.from_dict`` and re-applies the
    scenario — rebuild-don't-mutate. ``enabled`` is deliberately absent here:
    the tick-box in the events panel owns it.
    """

    def __init__(self, values: dict, on_change, parent=None) -> None:
        super().__init__(parent)
        event_cls = EVENT_REGISTRY[values["type"]]
        self.setWindowTitle(f"{values.get('name', '')} — {event_cls.__name__}")
        self.setMinimumWidth(420)
        self._fields = EventFieldEditors(on_change)

        layout = QtWidgets.QVBoxLayout(self)
        form = QtWidgets.QFormLayout()
        form.setLabelAlignment(QtCore.Qt.AlignmentFlag.AlignRight)
        hints = typing.get_type_hints(event_cls)
        for f in fields(event_cls):
            if f.name == "enabled" or f.name not in values:
                continue
            widget = self._fields.editor(f.name, values, hints.get(f.name))
            if widget is not None:
                form.addRow(f.name, widget)
        layout.addLayout(form)

        layout.addWidget(
            QtWidgets.QLabel(
                "<span style='color:#888'>Edits re-apply the scenario in the "
                "window. Nothing is written to disk.</span>"
            )
        )


class PortfolioInspector(QtWidgets.QWidget):
    """Totals for a set of positions, with each position switchable.

    Unchecking a position rebuilds the projection without it rather than
    subtracting its line, so anything that depends on which positions exist
    stays correct. Likewise unchecking or editing an *event* re-applies the
    remaining events to the base positions rather than patching curves.
    """

    def __init__(
        self,
        portfolio: Portfolio,
        n_years: int = 40,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self._portfolio = portfolio
        # The applied positions currently on show. For a plain portfolio this
        # is just its positions; for a scenario it is base + working events,
        # recomputed by _events_changed after every event edit.
        self._applied: list = list(portfolio.positions)
        self._events: list = list(portfolio.events)
        # One working to_dict() per event — edits land here, never on the
        # loaded objects, exactly as the asset inspector treats a position.
        self._event_values: list[dict] = [
            copy.deepcopy(e.to_dict()) for e in portfolio.events
        ]
        self._event_boxes: list[QtWidgets.QCheckBox] = []
        self._event_editors: dict[int, EventEditor] = {}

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

        self._positions_box = QtWidgets.QVBoxLayout()
        column.addLayout(self._positions_box)
        self._rebuild_position_rows()

        if self._event_values:
            column.addWidget(self._build_events_panel())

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

    def _rebuild_position_rows(self) -> None:
        """(Re)build one row per applied position.

        Called at start-up and after every event change, when derived positions
        can appear, vanish or be renamed. Tick state carries over by name; a
        name not seen before — a freshly derived fund, a new tax line — starts
        ticked.
        """
        previous = {name: box.isChecked() for name, box in self._boxes.items()}
        while self._positions_box.count():
            item = self._positions_box.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()
        self._boxes.clear()
        self._contributions.clear()
        for position in self._applied:
            self._positions_box.addWidget(
                self._position_row(position, previous.get(position.name, True))
            )

    def _position_row(self, position, checked: bool = True) -> QtWidgets.QWidget:
        """A position: include it or not, what it ends up worth, and a way in."""
        widget = QtWidgets.QWidget()
        row = QtWidgets.QHBoxLayout(widget)
        row.setContentsMargins(0, 0, 0, 0)

        box = QtWidgets.QCheckBox(position.name)
        box.setChecked(checked)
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
        return widget

    def _set_all(self, state: bool) -> None:
        self._building = True
        for box in self._boxes.values():
            box.setChecked(state)
        self._building = False
        self.refresh()

    # ---- left: the events --------------------------------------------------

    def _build_events_panel(self) -> QtWidgets.QWidget:
        panel = QtWidgets.QGroupBox("Events")
        column = QtWidgets.QVBoxLayout(panel)
        for index, (values, event) in enumerate(
            zip(self._event_values, self._events)
        ):
            row = QtWidgets.QHBoxLayout()

            box = QtWidgets.QCheckBox(values["name"])
            box.setChecked(bool(values["enabled"]))
            box.setToolTip(event.display_description)
            box.toggled.connect(lambda v, i=index: self._set_event(i, "enabled", v))
            self._event_boxes.append(box)
            row.addWidget(box, 1)

            edit = QtWidgets.QPushButton("edit")
            edit.setFixedWidth(52)
            edit.setToolTip("Edit this event's parameters")
            edit.clicked.connect(lambda _=False, i=index: self._open_event_editor(i))
            row.addWidget(edit)
            column.addLayout(row)
        return panel

    def _set_event(self, index: int, key: str, value) -> None:
        self._event_values[index][key] = value
        self._events_changed()

    def _open_event_editor(self, index: int) -> EventEditor:
        """The editor writes into the same working dict the tick-box uses, so
        one dialog per event is enough and it survives re-applies."""
        editor = self._event_editors.get(index)
        if editor is None:
            editor = EventEditor(
                self._event_values[index], self._events_changed, parent=self
            )
            self._event_editors[index] = editor
        editor.show()
        editor.raise_()
        return editor

    def _events_changed(self) -> None:
        """Rebuild the working events from their dicts and re-apply them to the
        base positions. Derived positions can appear, disappear or change name,
        so the position rows are rebuilt — not patched — afterwards."""
        try:
            events = [Event.from_dict(copy.deepcopy(v)) for v in self._event_values]
            reapplied = self._portfolio.reapply(events)
        except Exception as exc:  # a half-edited event is normal here
            self.status.setText(f"<span style='color:#c05'>{exc}</span>")
            return

        self._events = events
        self._applied = list(reapplied.positions)

        self._building = True
        for box, event in zip(self._event_boxes, events):
            box.setText(event.name)
            box.setToolTip(event.display_description)
        self._rebuild_position_rows()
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
        self.mode.addItems([TOTALS, BY_POSITION, BY_KIND, BY_LIQUIDITY])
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
        self._markers = EventMarkers(self.plot)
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
        """The ticked positions of the re-applied scenario, as a portfolio in
        its own right. For a plain portfolio that is just the ticked positions."""
        return Portfolio(
            name=self._portfolio.name,
            positions=[p for p in self._applied if self._boxes[p.name].isChecked()],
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
        self._markers.set_events(self._events)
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
        if mode == BY_POSITION:
            frame = portfolio.by_position(n_years, column)
        elif mode == BY_KIND:
            frame = portfolio.by_kind(n_years, column)
        else:
            frame = portfolio.by_liquidity(n_years, column)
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
                f"{len(portfolio)} of {len(self._applied)} positions · "
                f"final net worth ${summary['end_net_worth']:,.0f}"
            )
        else:
            self.summary.setText("<span style='color:#888'>nothing selected</span>")
            self.status.setText("nothing selected")

        # What each position is worth at the end, whether or not it is switched on.
        for position in self._applied:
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
