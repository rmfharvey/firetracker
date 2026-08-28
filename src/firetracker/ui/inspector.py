"""A throwaway inspector for poking at one position and watching the curve move.

Parameters on the left, projection on the right. Change a number, the plot
redraws. That is the whole thing — it exists to build intuition for what each
parameter actually does, not to be an application.

**It never writes to disk.** Snapshots in ``equity_tracking/`` are the record of
what is true; this window is a scratchpad over a copy of them. Edits live only
until the window closes. Nothing here calls ``to_json``, and a test asserts the
source file is byte-identical after a session of editing.

Run it::

    uv run --extra ui python -m firetracker.ui equity_tracking/2026-08-08/hsa.json
    uv run --extra ui python -m firetracker.ui equity_tracking/2026-08-08
"""

from __future__ import annotations

import copy
import datetime as _dt
import math
import types
import typing
from dataclasses import fields
from pathlib import Path
from typing import Any, Union, get_args, get_origin

import pyqtgraph as pg
from PySide6 import QtCore, QtWidgets

from ..asset_classes.base import REGISTRY, EquityType, from_dict


# Ledger columns worth drawing, and whether they start switched on. Everything
# else in LEDGER_SCHEMA is either an identifier or a flag.
PLOTTABLE = {
    "asset_value": True,
    "liability": True,
    "equity": True,
    "cash_flow": False,
    "taxable_income": False,
    "deductible_expense": False,
    "above_the_line_deduction": False,
    "realized_gain": False,
    "excluded_gain": False,
}

CURVE_COLOURS = [
    "#4c9be8", "#e8734c", "#5fc27e", "#c94c8c",
    "#d8b84c", "#8c6fd6", "#4cc9c9", "#b8b8b8",
]

# Faint enough to read past, dark enough to sight along.
AXIS_LINE_COLOUR = "#6a6a6a"

# Gridlines at every tick. 0.2 was too faint to sight a value along, which is
# the only reason a grid is there.
GRID_ALPHA = 0.35


def _unit(span: float) -> tuple[float, str]:
    """Divisor and suffix for a whole axis, chosen from its largest value.

    One unit for the entire axis, not per tick: an axis reading $500k, $1M,
    $1.5M makes the reader do arithmetic to compare two labels.
    """
    span = abs(span)
    if span >= 1e9:
        return 1e9, "B"
    if span >= 1e6:
        return 1e6, "M"
    if span >= 1e3:
        return 1e3, "k"
    return 1.0, ""


class DollarAxis(pg.AxisItem):
    """Money axis: ``$2.5M`` rather than ``2.5e+06``.

    Everything plotted is dollars, and the default scientific notation makes a
    net-worth chart unreadable at a glance — which is the only thing these
    windows are for.
    """

    def tickStrings(self, values, scale, spacing):
        if not values:
            return []

        divisor, suffix = _unit(max(abs(v) for v in self.range or values))
        step = spacing / divisor
        decimals = 0 if step >= 1 else min(3, int(math.ceil(-math.log10(step))))

        labels = []
        for value in values:
            if value == 0:
                labels.append("$0")  # "$0M" is just noise
                continue
            scaled = value / divisor
            # Minus outside the dollar sign: "-$1.5M", not "$-1.5M".
            sign = "-" if scaled < 0 else ""
            labels.append(f"{sign}${abs(scaled):,.{decimals}f}{suffix}")
        return labels


def money_plot(**kwargs) -> pg.PlotWidget:
    """A plot with dollars on the left, years along the bottom, and a grid."""
    plot = pg.PlotWidget(axisItems={"left": DollarAxis(orientation="left")}, **kwargs)
    plot.showGrid(x=True, y=True, alpha=GRID_ALPHA)
    plot.setLabel("bottom", "year")
    plot.setLabel("left", "today's dollars")
    plot.addLegend()
    return plot


def add_axis_lines(plot: pg.PlotWidget):
    """Draw the two reference lines every one of these charts wants.

    Zero on the value axis, because a line crossing it means something real —
    net worth going negative, a mortgage retiring, cash flow turning positive —
    and gridlines alone do not say which one is zero.

    Today on the year axis, dashed, because period 0 is the only point in the
    series that is measured rather than assumed. Everything to its right is a
    projection.

    Returns the today line so the caller can move it when the start year changes.
    """
    plot.addLine(y=0, pen=pg.mkPen(AXIS_LINE_COLOUR, width=1))
    today = plot.addLine(
        x=0,
        pen=pg.mkPen(
            AXIS_LINE_COLOUR, width=1, style=QtCore.Qt.PenStyle.DashLine
        ),
    )
    return today


# Event markers are amber so they cannot be mistaken for the grey dashed
# today-line: today is where measurement stops, an event is where the scenario
# intervenes.
EVENT_LINE_COLOUR = "#cc8b2d"


class EventMarkers:
    """Vertical markers for scenario events on a money plot.

    One dashed line per *enabled* event year, plus a hoverable triangle pinned
    just under the top of the view showing the events' ``display_description``.
    Several events in one year share one marker, their descriptions joined with
    newlines. ``set_events`` rebuilds everything from scratch, so a refresh can
    hand in the current working events and the plot stays truthful.

    Takes anything with ``enabled``, ``year`` and ``display_description`` —
    duck-typed on purpose, so this module never imports the events model.
    """

    def __init__(self, plot: pg.PlotWidget) -> None:
        self._plot = plot
        self._lines: list[pg.InfiniteLine] = []
        self._descriptions: dict[int, str] = {}
        self._scatter = pg.ScatterPlotItem(
            symbol="t",
            size=13,
            pen=pg.mkPen(EVENT_LINE_COLOUR),
            brush=pg.mkBrush(EVENT_LINE_COLOUR),
            hoverable=True,
            hoverSize=17,
            tip=lambda x, y, data: data,  # hover shows the description(s)
        )
        self._scatter.setZValue(20)
        # ignoreBounds: the markers ride whatever view the data decides on;
        # they must not feed back into the autorange.
        plot.plotItem.addItem(self._scatter, ignoreBounds=True)
        plot.getViewBox().sigRangeChanged.connect(self._reposition)

    def years(self) -> list[int]:
        """The marked years, ascending."""
        return list(self._descriptions)

    def set_events(self, events) -> None:
        """Rebuild the markers. Disabled events get nothing."""
        for line in self._lines:
            self._plot.removeItem(line)
        self._lines = []

        grouped: dict[int, list[str]] = {}
        for event in events:
            if event.enabled:
                grouped.setdefault(event.year, []).append(event.display_description)
        self._descriptions = {year: "\n".join(grouped[year]) for year in sorted(grouped)}

        pen = pg.mkPen(EVENT_LINE_COLOUR, width=1, style=QtCore.Qt.PenStyle.DashLine)
        for year, text in self._descriptions.items():
            line = pg.InfiniteLine(pos=year, angle=90, movable=False, pen=pen)
            line.setToolTip(text)
            self._plot.plotItem.addItem(line, ignoreBounds=True)
            self._lines.append(line)
        self._reposition()

    def _reposition(self, *_args) -> None:
        """Keep the hover triangles pinned just under the top of the view."""
        if not self._descriptions:
            self._scatter.setData([])
            return
        (_x0, _x1), (y0, y1) = self._plot.getViewBox().viewRange()
        y = y1 - 0.04 * (y1 - y0)
        self._scatter.setData(
            x=list(self._descriptions),
            y=[y] * len(self._descriptions),
            data=list(self._descriptions.values()),
        )


# Parameters that describe the snapshot rather than the model. Shown, but as
# text — editing them here would only invite confusion about what got saved.
TEXT_FIELDS = {"issuer"}

# Handled outside the form: the name is the panel heading, and `notes` runs to
# paragraphs on a well-documented snapshot, which would push every actual
# parameter off the bottom of the panel.
SKIP_FIELDS = {"name", "notes"}


def _options(annotation) -> list:
    """Concrete types inside a possibly-optional annotation."""
    if get_origin(annotation) in (Union, types.UnionType):
        return [a for a in get_args(annotation) if a is not type(None)]
    return [annotation]


def _is_optional(annotation) -> bool:
    return get_origin(annotation) in (Union, types.UnionType) and type(None) in get_args(
        annotation
    )


def _spin_style(field_name: str) -> dict:
    """Range/step/precision that suit what this parameter means.

    A rate wants five decimals and 25bp steps; a balance wants thousands. One
    generic spinbox for both is unusable, and this is cheaper than annotating
    every field with units.
    """
    lowered = field_name.lower()
    if lowered.endswith(("_rate", "_pct", "_yield")):
        return {"decimals": 5, "step": 0.0025, "low": -1.0, "high": 10.0}
    if "years" in lowered:
        return {"decimals": 2, "step": 0.5, "low": 0.0, "high": 100.0}
    if "price" in lowered or "share" in lowered:
        return {"decimals": 4, "step": 0.5, "low": -1e9, "high": 1e12}
    return {"decimals": 2, "step": 1000.0, "low": -1e12, "high": 1e12}


def _int_range(field_name: str) -> tuple[int, int]:
    if "year" in field_name.lower():
        return 1900, 2200
    return -1_000_000, 1_000_000


class FieldEditors:
    """One Qt control per dataclass field, each writing into a plain dict.

    Extracted from :class:`AssetInspector` so the portfolio window's event
    editors reuse the same controls rather than growing a second copy. Every
    control is wired the same way: it writes its value into ``values[key]``
    and then calls ``on_change``, whose job is to rebuild whatever depends on
    the dict — rebuild-don't-mutate, never attribute-setting.
    """

    def __init__(self, on_change) -> None:
        self._on_change = on_change

    def set(self, values: dict, key: str, value: Any) -> None:
        values[key] = value
        self._on_change()

    def editor(self, key: str, values: dict, annotation) -> QtWidgets.QWidget | None:
        """Build the right control for one parameter, wired to write into ``values``."""
        current = values[key]
        options = _options(annotation)
        optional = _is_optional(annotation)

        if key in TEXT_FIELDS or (current is None and not optional):
            label = QtWidgets.QLabel(str(current) if current is not None else "—")
            label.setWordWrap(True)
            label.setStyleSheet("color:#888")
            return label

        if bool in options:
            box = QtWidgets.QCheckBox()
            box.setChecked(bool(current))
            box.toggled.connect(lambda v, k=key, d=values: self.set(d, k, v))
            return box

        if _dt.date in options:
            return self._date_editor(key, values, optional)

        if float in options or int in options:
            return self._number_editor(key, values, options, optional)

        return None

    def _number_editor(
        self, key: str, values: dict, options: list, optional: bool
    ) -> QtWidgets.QWidget:
        current = values[key]
        is_int = int in options and float not in options

        if is_int:
            spin: QtWidgets.QAbstractSpinBox = QtWidgets.QSpinBox()
            low, high = _int_range(key)
            spin.setRange(low, high)
            spin.setValue(int(current) if current is not None else _dt.date.today().year)
        else:
            style = _spin_style(key)
            spin = QtWidgets.QDoubleSpinBox()
            spin.setDecimals(style["decimals"])
            spin.setRange(style["low"], style["high"])
            spin.setSingleStep(style["step"])
            spin.setValue(float(current) if current is not None else 0.0)

        # Thousands separators help on balances and hurt on years: "2,026".
        spin.setGroupSeparatorShown("year" not in key.lower())
        spin.setKeyboardTracking(False)
        spin.valueChanged.connect(lambda v, k=key, d=values: self.set(d, k, v))

        if not optional:
            return spin
        return self._optional_wrapper(key, values, spin, current is not None, spin.value)

    def _date_editor(self, key: str, values: dict, optional: bool) -> QtWidgets.QWidget:
        current = values[key]
        edit = QtWidgets.QDateEdit()
        edit.setCalendarPopup(True)
        edit.setDisplayFormat("yyyy-MM-dd")
        edit.setDate(
            QtCore.QDate.fromString(current, "yyyy-MM-dd")
            if current
            else QtCore.QDate.currentDate()
        )
        edit.dateChanged.connect(
            lambda d, k=key, v=values: self.set(v, k, d.toString("yyyy-MM-dd"))
        )
        if not optional:
            return edit
        return self._optional_wrapper(
            key, values, edit, current is not None,
            lambda: edit.date().toString("yyyy-MM-dd"),
        )

    def _optional_wrapper(
        self,
        key: str,
        values: dict,
        widget: QtWidgets.QWidget,
        enabled: bool,
        read,
    ) -> QtWidgets.QWidget:
        """A None-able parameter needs somewhere to say "not set" — a spinbox
        showing 0 is a different model from one showing nothing at all.
        ``read`` returns the widget's current value when the box is re-ticked."""
        wrapper = QtWidgets.QWidget()
        row = QtWidgets.QHBoxLayout(wrapper)
        row.setContentsMargins(0, 0, 0, 0)

        toggle = QtWidgets.QCheckBox("set")
        toggle.setChecked(enabled)
        widget.setEnabled(enabled)
        row.addWidget(widget, 1)
        row.addWidget(toggle)

        def on_toggle(checked: bool) -> None:
            widget.setEnabled(checked)
            self.set(values, key, read() if checked else None)

        toggle.toggled.connect(on_toggle)
        return wrapper


class AssetInspector(QtWidgets.QWidget):
    """Editable parameters for one position, next to its projection.

    Edits are applied by rebuilding the position from a dict, exactly the way a
    JSON snapshot is loaded, rather than by setting attributes. That keeps
    ``__post_init__`` in play — a ``Home`` re-syncs its mortgage's timeline, a
    snapshot's ``as_of`` still drives ``start_year`` — so what you see is what
    the same numbers in a file would give you.
    """

    def __init__(
        self,
        position: EquityType,
        n_years: int = 40,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self._values = position.to_dict()
        self._defaults = copy.deepcopy(self._values)
        self._position = position
        self._fields = FieldEditors(self.refresh)
        self._curves: dict[str, pg.PlotDataItem] = {}
        self._building = True

        self.setWindowTitle(f"{position.name} — {type(position).__name__}")
        self._param_panel = self._build_parameter_panel()
        self._splitter = QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal)
        self._splitter.addWidget(self._param_panel)
        self._splitter.addWidget(self._build_plot_panel())
        self._splitter.setSizes([460, 940])

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._splitter)

        self.horizon.setValue(n_years)
        self._building = False
        self.refresh()

    # ---- left: parameters -------------------------------------------------

    def _build_parameter_panel(self) -> QtWidgets.QWidget:
        inner = QtWidgets.QWidget()
        self._form = QtWidgets.QVBoxLayout(inner)
        self._form.setContentsMargins(10, 10, 10, 10)

        header = QtWidgets.QLabel(
            f"<b>{self._position.name}</b><br>"
            f"<span style='color:#888'>{type(self._position).__name__}</span>"
        )
        header.setWordWrap(True)
        self._form.addWidget(header)

        self._add_group(type(self._position), self._values, self._form)
        self._add_notes()

        reset = QtWidgets.QPushButton("Reset to loaded values")
        reset.clicked.connect(self._reset)
        self._form.addWidget(reset)

        disclaimer = QtWidgets.QLabel(
            "<span style='color:#888'>Nothing here is written to disk.</span>"
        )
        disclaimer.setWordWrap(True)
        self._form.addWidget(disclaimer)
        self._form.addStretch(1)

        scroll = QtWidgets.QScrollArea()
        scroll.setWidget(inner)
        scroll.setWidgetResizable(True)
        scroll.setMinimumWidth(440)
        return scroll

    def _add_notes(self) -> None:
        """Provenance, folded away. It is the most important text in the file and
        the least useful thing to have permanently occupying the panel."""
        notes = self._values.get("notes")
        if not notes:
            return
        box = QtWidgets.QGroupBox("notes")
        box.setCheckable(True)
        box.setChecked(False)
        body = QtWidgets.QVBoxLayout(box)
        label = QtWidgets.QLabel(str(notes))
        label.setWordWrap(True)
        label.setStyleSheet("color:#888")
        label.setVisible(False)
        body.addWidget(label)
        box.toggled.connect(label.setVisible)
        self._form.addWidget(box)

    def _add_group(
        self, cls: type, values: dict, layout: QtWidgets.QVBoxLayout
    ) -> None:
        """One editor per dataclass field, recursing into nested positions."""
        hints = typing.get_type_hints(cls)
        form = QtWidgets.QFormLayout()
        form.setLabelAlignment(QtCore.Qt.AlignmentFlag.AlignRight)
        layout.addLayout(form)

        for f in fields(cls):
            if f.name not in values or f.name in SKIP_FIELDS:
                continue
            annotation = hints.get(f.name)
            nested = next(
                (
                    o
                    for o in _options(annotation)
                    if isinstance(o, type) and issubclass(o, EquityType)
                ),
                None,
            )
            if nested is not None:
                child = values[f.name]
                if not isinstance(child, dict):
                    continue
                box = QtWidgets.QGroupBox(f.name)
                box_layout = QtWidgets.QVBoxLayout(box)
                self._add_group(REGISTRY.get(child.get("type"), nested), child, box_layout)
                layout.addWidget(box)
                continue

            widget = self._fields.editor(f.name, values, annotation)
            if widget is not None:
                form.addRow(f.name, widget)

    def _set(self, values: dict, key: str, value: Any) -> None:
        self._fields.set(values, key, value)

    # ---- right: plot ------------------------------------------------------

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
        controls.addStretch(1)
        layout.addLayout(controls)

        self._series_boxes: dict[str, QtWidgets.QCheckBox] = {}
        series = QtWidgets.QHBoxLayout()
        for column, on_by_default in PLOTTABLE.items():
            box = QtWidgets.QCheckBox(column)
            box.setChecked(on_by_default)
            box.toggled.connect(self.refresh)
            self._series_boxes[column] = box
            series.addWidget(box)
        series.addStretch(1)
        layout.addLayout(series)

        pg.setConfigOptions(antialias=True)
        self.plot = money_plot()
        self._today_line = add_axis_lines(self.plot)
        layout.addWidget(self.plot, 1)

        self.status = QtWidgets.QLabel()
        self.status.setStyleSheet("color:#888")
        layout.addWidget(self.status)
        return panel

    # ---- rebuild ----------------------------------------------------------

    def current_position(self) -> EquityType:
        """The position as currently parameterized, rebuilt from the edited dict."""
        return from_dict(copy.deepcopy(self._values))

    def refresh(self) -> None:
        if self._building:
            return

        try:
            position = self.current_position()
            frame = position.project(self.horizon.value())
        except Exception as exc:  # a half-edited parameter set is normal here
            self.status.setText(f"<span style='color:#c05'>{exc}</span>")
            return

        years = frame["year"].to_list()
        # start_year is editable, so today can move.
        self._today_line.setPos(years[0])

        for index, (column, box) in enumerate(self._series_boxes.items()):
            curve = self._curves.get(column)
            if not box.isChecked():
                if curve is not None:
                    self.plot.removeItem(curve)
                    del self._curves[column]
                continue
            values = frame[column].to_list()
            if curve is None:
                pen = pg.mkPen(CURVE_COLOURS[index % len(CURVE_COLOURS)], width=2)
                self._curves[column] = self.plot.plot(
                    years, values, pen=pen, name=column
                )
            else:
                curve.setData(years, values)

        final = frame.row(-1, named=True)
        self.status.setText(
            f"{years[0]}–{years[-1]}   "
            f"final equity ${final['equity']:,.0f}   "
            f"assets ${final['asset_value']:,.0f}   "
            f"liability ${final['liability']:,.0f}   "
            f"lifetime cash flow ${frame['cash_flow'].sum():,.0f}"
        )

    def _reset(self) -> None:
        """Back to the numbers as loaded. The panel is rebuilt rather than
        back-filled: every widget writes straight into the values dict, so
        replacing the dict means replacing the widgets that point at it."""
        self._building = True
        self._values = copy.deepcopy(self._defaults)
        old = self._param_panel
        self._param_panel = self._build_parameter_panel()
        self._splitter.replaceWidget(0, self._param_panel)
        old.deleteLater()
        self._splitter.setSizes([460, 940])
        self._building = False
        self.refresh()


class InspectorWindow(QtWidgets.QMainWindow):
    """Wraps the inspector with a picker when there is more than one position."""

    def __init__(self, positions: list[EquityType], n_years: int = 40) -> None:
        super().__init__()
        if not positions:
            raise ValueError("nothing to inspect")

        self._positions = positions
        self._n_years = n_years
        self.setWindowTitle("firetracker — asset inspector")

        central = QtWidgets.QWidget()
        self._layout = QtWidgets.QVBoxLayout(central)
        self.setCentralWidget(central)

        self._picker = QtWidgets.QComboBox()
        for position in positions:
            self._picker.addItem(f"{position.name}  ({type(position).__name__})")
        self._picker.currentIndexChanged.connect(self._show)
        if len(positions) > 1:
            self._layout.addWidget(self._picker)

        self._inspector: AssetInspector | None = None
        self._show(0)
        self.resize(1400, 820)

    def _show(self, index: int) -> None:
        if self._inspector is not None:
            self._layout.removeWidget(self._inspector)
            self._inspector.deleteLater()
        self._inspector = AssetInspector(self._positions[index], n_years=self._n_years)
        self._layout.addWidget(self._inspector, 1)


def ensure_app() -> QtWidgets.QApplication:
    """Qt needs exactly one application object before any widget exists."""
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def load_target(target: str | Path) -> list[EquityType]:
    """A single snapshot file, or every snapshot in a scenario directory."""
    path = Path(target)
    if path.is_dir():
        from ..tracking import load_positions

        return sorted(load_positions(path), key=lambda p: p.name)
    return [EquityType.from_json(path)]


def run(target: str | Path, n_years: int = 40) -> int:
    app = ensure_app()
    window = InspectorWindow(load_target(target), n_years=n_years)
    window.show()
    return app.exec()
