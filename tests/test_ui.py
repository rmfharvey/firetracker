"""The inspector is a scratchpad. The one thing it must never do is persist.

Qt is an optional extra, so these skip cleanly when it is not installed. They
run headless via the offscreen platform plugin.
"""

import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from types import SimpleNamespace  # noqa: E402

from firetracker.asset_classes import Cash, Home, Mortgage  # noqa: E402
from firetracker.asset_classes.base import EquityType  # noqa: E402
from firetracker.events import SellAndReinvest, apply_events  # noqa: E402
from firetracker.portfolio import Portfolio  # noqa: E402
from firetracker.tracking import Scenario  # noqa: E402
from firetracker.ui.inspector import (  # noqa: E402
    DollarAxis,
    EventMarkers,
    InspectorWindow,
    ensure_app,
    load_target,
    money_plot,
)

REPO = Path(__file__).resolve().parents[1]
REALITY = REPO / "equity_tracking" / "2026-08-08"


@pytest.fixture(scope="session")
def app():
    return ensure_app()


@pytest.fixture
def savings():
    return Cash(name="savings", market_value=100_000, growth_rate=0.01, start_year=2026)


@pytest.fixture
def house():
    return Home(
        name="test house",
        market_value=1_000_000,
        growth_rate=0.01,
        start_year=2026,
        mortgage=Mortgage(
            name="test loan", balance=600_000, annual_rate=0.05,
            term_months_remaining=300,
        ),
    )


# ---- the no-persistence guarantee ------------------------------------------


def test_editing_never_touches_the_snapshot_file(app, tmp_path):
    """The whole point of the window is that it is safe to fiddle with."""
    path = tmp_path / "house.json"
    Home(name="house", market_value=1_000_000, growth_rate=0.01).to_json(path)
    before = path.read_bytes()

    position = EquityType.from_json(path)
    inspector = position.ui
    inspector._set(inspector._values, "growth_rate", 0.25)
    inspector._set(inspector._values, "market_value", 4_000_000)

    assert path.read_bytes() == before


def test_editing_does_not_mutate_the_loaded_object(app, house):
    """Edits land on a copy, so the object you handed in is still the object you
    have — otherwise a scenario loaded once would drift as windows were opened."""
    inspector = house.ui
    inspector._set(inspector._values, "growth_rate", 0.25)

    assert house.growth_rate == 0.01
    assert inspector.current_position().growth_rate == 0.25


# ---- EquityType.ui / launch_ui ---------------------------------------------


def test_ui_is_built_lazily_and_cached(app, house):
    assert house._ui is None, "no Qt object until asked for"
    first = house.ui
    assert first is house.ui


def test_ui_is_not_a_parameter(app, house):
    """`_ui` is a cache hanging off the instance, not part of the model."""
    _ = house.ui
    assert "_ui" not in house.to_dict()
    assert "ui" not in house.to_dict()
    assert EquityType.from_dict(house.to_dict()).to_dict() == house.to_dict()


def test_launch_ui_without_blocking_sets_the_horizon(app, house):
    assert house.launch_ui(n_years=12, block=False) == 0
    assert house.ui.horizon.value() == 12


# ---- rebuild behaviour -----------------------------------------------------


def test_changing_a_parameter_moves_the_curve(app, house):
    inspector = house.ui
    inspector.horizon.setValue(20)
    before = inspector.current_position().project(20)["asset_value"].to_list()

    inspector._set(inspector._values, "growth_rate", 0.05)
    after = inspector.current_position().project(20)["asset_value"].to_list()

    assert after[-1] > before[-1]
    assert inspector._curves["asset_value"].getData()[1][-1] == pytest.approx(after[-1])


def test_rebuilding_re_runs_post_init(app, house):
    """A Home syncs its mortgage's timeline in `__post_init__`. Rebuilding from a
    dict keeps that; setting attributes directly would not."""
    inspector = house.ui
    inspector._set(inspector._values, "start_year", 2030)

    rebuilt = inspector.current_position()
    assert rebuilt.start_year == 2030
    assert rebuilt.mortgage.start_year == 2030


def test_nested_positions_get_their_own_editors(app, house):
    """The mortgage's parameters have to be reachable, or a levered home is
    half-inspectable."""
    inspector = house.ui
    inspector._set(inspector._values["mortgage"], "annual_rate", 0.09)

    rebuilt = inspector.current_position()
    assert rebuilt.mortgage.annual_rate == 0.09
    assert rebuilt.mortgage.scheduled_payment > house.mortgage.scheduled_payment


def test_a_broken_parameter_set_reports_instead_of_crashing(app, house):
    """Mid-edit states are normal — a payment too small to amortize should show
    up in the status line, not take the window down."""
    inspector = house.ui
    inspector._set(inspector._values["mortgage"], "monthly_payment", 1.0)

    assert "amortize" in inspector.status.text()


def test_reset_restores_the_loaded_values(app, house):
    inspector = house.ui
    inspector._set(inspector._values, "growth_rate", 0.25)
    inspector._reset()

    assert inspector.current_position().growth_rate == 0.01


def test_toggling_a_series_adds_and_removes_a_curve(app, house):
    inspector = house.ui
    assert "cash_flow" not in inspector._curves

    inspector._series_boxes["cash_flow"].setChecked(True)
    assert "cash_flow" in inspector._curves

    inspector._series_boxes["cash_flow"].setChecked(False)
    assert "cash_flow" not in inspector._curves


# ---- against the real snapshots --------------------------------------------


def test_every_reality_snapshot_opens_and_plots(app):
    positions = load_target(REALITY)
    assert positions

    for position in positions:
        inspector = position.ui
        assert "color:#c05" not in inspector.status.text(), position.name
        assert inspector._curves, position.name


def test_a_directory_gives_a_picker(app):
    window = InspectorWindow(load_target(REALITY))
    assert window._picker.count() == len(list(REALITY.glob("*.json")))


# ---- the portfolio inspector -----------------------------------------------


def test_portfolio_ui_is_lazy_cached_and_not_a_parameter(app, house, savings):
    book = Portfolio(name="book", positions=[house, savings])
    assert book._ui is None
    assert book.ui is book.ui
    assert book.launch_ui(n_years=15, block=False) == 0
    assert book.ui.horizon.value() == 15


def test_portfolio_totals_view_plots_the_balance_sheet(app, house, savings):
    inspector = Portfolio(positions=[house, savings]).ui
    inspector.horizon.setValue(20)

    assert set(inspector._curves) == {"asset_value", "liability", "net_worth"}
    totals = inspector.active_portfolio().totals(20)
    plotted = inspector._curves["net_worth"].getData()[1]
    assert plotted[-1] == pytest.approx(totals["net_worth"][-1])


def test_unchecking_a_position_removes_what_it_carried(app, house, savings):
    """Switching off the levered house has to take its mortgage with it, which
    is why the projection is rebuilt rather than the line subtracted."""
    inspector = Portfolio(positions=[house, savings]).ui
    before = inspector.active_portfolio().totals(10)
    assert before["liability"].sum() > 0

    inspector._boxes[house.name].setChecked(False)
    after = inspector.active_portfolio().totals(10)

    assert after["liability"].sum() == 0.0
    assert "1 of 2 positions" in inspector.status.text()


def test_selecting_nothing_says_so_instead_of_crashing(app, house, savings):
    inspector = Portfolio(positions=[house, savings]).ui
    inspector._set_all(False)

    assert len(inspector.active_portfolio()) == 0
    assert "nothing selected" in inspector.status.text()


def test_breakdown_views_give_one_curve_per_group(app, house, savings):
    inspector = Portfolio(positions=[house, savings]).ui

    inspector.mode.setCurrentText("By position")
    assert set(inspector._curves) == {house.name, savings.name}

    inspector.mode.setCurrentText("By asset class")
    assert set(inspector._curves) == {"real_estate", "cash"}

    inspector.mode.setCurrentText("Totals")
    assert set(inspector._curves) == {"asset_value", "liability", "net_worth"}


def test_the_real_portfolio_opens_and_plots(app):
    inspector = Scenario.reality(REPO / "equity_tracking").ui
    assert "color:#c05" not in inspector.status.text()
    assert inspector._curves
    assert "real CAGR" in inspector.summary.text()


def test_the_portfolio_window_writes_nothing(app):
    """Same guarantee as the asset inspector, at the level where it matters most."""
    directory = REPO / "equity_tracking" / "2026-08-08"
    before = {p: p.read_bytes() for p in directory.glob("*.json")}

    inspector = Scenario.reality(REPO / "equity_tracking").ui
    inspector.horizon.setValue(60)
    inspector.mode.setCurrentText("By position")
    inspector._set_all(False)
    inspector._set_all(True)

    assert {p: p.read_bytes() for p in directory.glob("*.json")} == before


# ---- scenario events in the portfolio window --------------------------------


@pytest.fixture
def sell_event():
    return SellAndReinvest(
        name="Sell the house",
        year=2030,
        source="test house",
        target={
            "type": "TaxableBrokerage",
            "name": "index fund",
            "growth_rate": 0.05,
        },
    )


@pytest.fixture
def scenario_book(house, savings, sell_event):
    """A scenario portfolio the way Scenario._load_plan builds one: base
    positions kept, events kept, positions = the applied result."""
    base = [house, savings]
    return Portfolio(
        name="plan",
        positions=apply_events(base, [sell_event]),
        events=[sell_event],
        base_positions=base,
    )


def test_events_panel_only_for_scenario_portfolios(app, house, savings, scenario_book):
    plain = Portfolio(positions=[house, savings]).ui
    assert plain._event_boxes == []
    assert plain._markers.years() == []

    inspector = scenario_book.ui
    assert len(inspector._event_boxes) == 1
    assert inspector._event_boxes[0].isChecked()
    assert "Sell test house in 2030" in inspector._event_boxes[0].toolTip()
    assert "index fund" in inspector._boxes, "the derived position is listed"
    assert inspector._markers.years() == [2030]


def test_unticking_an_event_reapplies_without_it(app, scenario_book):
    inspector = scenario_book.ui
    inspector._event_boxes[0].setChecked(False)

    assert "index fund" not in inspector._boxes
    assert "test house" in inspector._boxes
    assert "index fund" not in [p.name for p in inspector.active_portfolio()]
    assert inspector._markers.years() == [], "a disabled event loses its marker"

    inspector._event_boxes[0].setChecked(True)
    assert "index fund" in inspector._boxes
    assert inspector._markers.years() == [2030]


def test_editing_the_event_year_moves_marker_and_disposal(app, scenario_book):
    inspector = scenario_book.ui
    editor = inspector._open_event_editor(0)
    editor._fields.set(inspector._event_values[0], "year", 2032)

    assert inspector._markers.years() == [2032]
    sold = next(p for p in inspector._applied if p.name == "test house")
    assert sold.disposed_year == 2032
    fund = next(p for p in inspector._applied if p.name == "index fund")
    assert fund.acquired_year == 2032


def test_position_ticks_survive_an_event_reapply(app, scenario_book):
    inspector = scenario_book.ui
    inspector._boxes["savings"].setChecked(False)

    editor = inspector._open_event_editor(0)
    editor._fields.set(inspector._event_values[0], "year", 2031)

    assert not inspector._boxes["savings"].isChecked(), "tick state carries by name"
    assert inspector._boxes["index fund"].isChecked(), "derived names default ticked"
    assert "savings" not in [p.name for p in inspector.active_portfolio()]


def test_event_edits_never_touch_the_loaded_objects(app, scenario_book, sell_event):
    """Same copy-on-edit rule as the asset inspector: the working dicts change,
    the events handed in do not."""
    inspector = scenario_book.ui
    editor = inspector._open_event_editor(0)
    editor._fields.set(inspector._event_values[0], "year", 2033)

    assert sell_event.year == 2030
    assert scenario_book.events[0].year == 2030
    assert [p.name for p in scenario_book] != [], "applied list on the portfolio kept"


def test_two_events_in_one_year_share_one_marker(app):
    markers = EventMarkers(money_plot())
    markers.set_events(
        [
            SimpleNamespace(enabled=True, year=2030, display_description="sell A"),
            SimpleNamespace(enabled=True, year=2030, display_description="sell B"),
            SimpleNamespace(enabled=False, year=2031, display_description="never"),
        ]
    )

    assert markers.years() == [2030]
    assert markers._descriptions[2030] == "sell A\nsell B"
    assert len(markers._lines) == 1

    markers.set_events([])
    assert markers.years() == []
    assert markers._lines == []


def test_the_scenario_plan_on_disk_opens_with_events(app):
    inspector = Scenario.load(REPO / "equity_tracking" / "sell_sanmateo_2028").ui
    assert len(inspector._event_boxes) == 1
    assert inspector._markers.years() == [2028]
    assert "S&P 500 index fund" in inspector._boxes
    assert "color:#c05" not in inspector.status.text()


# ---- by-liquidity view -------------------------------------------------------


def test_by_liquidity_view_groups_by_reachability(app, house, savings):
    inspector = Portfolio(positions=[house, savings]).ui
    inspector.mode.setCurrentText("By liquidity")

    assert set(inspector._curves) == {"illiquid", "liquid"}

    series = inspector._series_for(inspector.active_portfolio(), 10)
    years, values = series["liquid"]
    assert years[0] == 2026
    assert values[0] == pytest.approx(100_000), "the cash account is the liquid line"
    _, illiquid = series["illiquid"]
    assert illiquid[0] == pytest.approx(400_000), "house equity net of the mortgage"


# ---- the no-persistence guarantee, at the source level -----------------------


def test_nothing_under_ui_can_write_a_snapshot():
    """Scans every file under ui/ rather than naming them, so a new module is
    covered the day it is added."""
    ui_dir = REPO / "src" / "firetracker" / "ui"
    offenders = [
        path.name for path in ui_dir.rglob("*.py") if "to_json(" in path.read_text()
    ]
    assert offenders == []


# ---- axis lines ------------------------------------------------------------


def test_today_line_marks_period_zero(app, house):
    """Everything right of it is a projection; period 0 is the measured point."""
    inspector = house.ui
    assert inspector._today_line.value() == house.start_year


def test_today_line_follows_an_edited_start_year(app, house):
    inspector = house.ui
    inspector._set(inspector._values, "start_year", 2031)
    assert inspector._today_line.value() == 2031


def test_portfolio_today_line_tracks_the_snapshot_year(app, house, savings):
    inspector = Portfolio(positions=[house, savings]).ui
    assert inspector._today_line.value() == 2026

    inspector.mode.setCurrentText("By position")
    assert inspector._today_line.value() == 2026, "survives a view change"


# ---- money axis ------------------------------------------------------------


def test_dollar_axis_labels_millions(app):
    axis = DollarAxis(orientation="left")
    axis.range = [0, 90_000_000]

    assert axis.tickStrings([0, 2e7, 4e7, 9e7], 1.0, 2e7) == [
        "$0", "$20M", "$40M", "$90M"
    ]


def test_dollar_axis_picks_one_unit_for_the_whole_axis(app):
    """An axis reading $500k, $1M, $1.5M makes the reader do arithmetic to
    compare two labels, so the unit comes from the axis range, not per tick."""
    axis = DollarAxis(orientation="left")
    axis.range = [0, 2_000_000]

    # Decimals stay constant across the axis so the labels line up: "$1.0M",
    # not "$1M" between "$0.5M" and "$1.5M".
    assert axis.tickStrings([500_000, 1_000_000, 1_500_000], 1.0, 500_000) == [
        "$0.5M", "$1.0M", "$1.5M"
    ]


def test_dollar_axis_scales_down_for_a_small_account(app):
    axis = DollarAxis(orientation="left")
    axis.range = [0, 27_000]

    assert axis.tickStrings([0, 5_000, 25_000], 1.0, 5_000) == ["$0", "$5k", "$25k"]


def test_dollar_axis_puts_the_minus_outside_the_dollar_sign(app):
    axis = DollarAxis(orientation="left")
    axis.range = [-2_000_000, 2_000_000]

    assert axis.tickStrings([-1_500_000], 1.0, 500_000) == ["-$1.5M"]


def test_both_windows_use_the_money_axis_and_a_grid(app, house, savings):
    """Scientific notation on a net-worth chart defeats the point of the window."""
    for widget in (house.ui, Portfolio(positions=[house, savings]).ui):
        assert isinstance(widget.plot.getAxis("left"), DollarAxis)
        assert widget.plot.plotItem.ctrl.xGridCheck.isChecked()
        assert widget.plot.plotItem.ctrl.yGridCheck.isChecked()
