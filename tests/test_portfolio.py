"""Portfolio: the household balance sheet, summed from the positions.

The arithmetic is meant to be dull. What these check is that it stays dull —
that the roll-up is exactly the sum of the parts, that a position switched off
takes its liabilities with it, and that mixed-vintage snapshots are refused
rather than silently added together.
"""

import polars as pl
import pytest

from firetracker.asset_classes import Cash, EquityType, Home, Mortgage
from firetracker.portfolio import Portfolio
from firetracker.tracking import Scenario

TRACKING = "equity_tracking"


@pytest.fixture
def house():
    return Home(
        name="house",
        market_value=1_000_000,
        cost_basis=1_000_000,
        growth_rate=0.02,
        start_year=2026,
        maintenance_rate=0.0,
        property_tax_rate=0.0,
        mortgage=Mortgage(
            name="house loan", balance=400_000, annual_rate=0.05,
            term_months_remaining=300,
        ),
    )


@pytest.fixture
def savings():
    return Cash(name="savings", market_value=100_000, growth_rate=0.01, start_year=2026)


@pytest.fixture
def book(house, savings):
    return Portfolio(name="test book", positions=[house, savings])


# ---- the roll-up -----------------------------------------------------------


def test_totals_are_the_sum_of_the_positions(book, house, savings):
    totals = book.totals(10)
    house_only = house.project(10)
    savings_only = savings.project(10)

    assert totals.height == 11
    for column in ("asset_value", "liability", "equity", "cash_flow"):
        assert totals[column].to_list() == pytest.approx(
            (house_only[column] + savings_only[column]).to_list()
        )


def test_net_worth_is_assets_less_liabilities(book):
    totals = book.totals(20)
    assert totals["net_worth"].to_list() == pytest.approx(
        (totals["asset_value"] - totals["liability"]).to_list()
    )


def test_growth_columns_are_null_in_the_first_row(book):
    """There is no prior year to compare period 0 against, and a zero there
    would read as "flat" rather than "unknown"."""
    totals = book.totals(5)
    assert totals["net_worth_change"][0] is None
    assert totals["net_worth_growth"][0] is None
    assert totals["net_worth_change"][1:].null_count() == 0


def test_growth_columns_describe_the_year_on_year_move(book):
    totals = book.totals(10)
    net_worth = totals["net_worth"].to_list()

    assert totals["net_worth_change"][3] == pytest.approx(net_worth[3] - net_worth[2])
    assert totals["net_worth_growth"][3] == pytest.approx(
        net_worth[3] / net_worth[2] - 1
    )


def test_a_levered_position_shows_up_on_both_sides(book):
    """Assets and liabilities are tracked separately, not netted at source —
    a $1M house with a $400k mortgage is not a $600k asset."""
    today = book.totals(1).row(0, named=True)

    assert today["asset_value"] == pytest.approx(1_100_000)
    assert today["liability"] == pytest.approx(400_000)
    assert today["net_worth"] == pytest.approx(700_000)


def test_growth_compounds_into_the_total(book):
    totals = book.totals(30)
    assert totals["asset_value"][-1] > totals["asset_value"][0]
    assert totals["liability"][-1] == pytest.approx(0.0, abs=1.0), "mortgage retires"


def test_an_empty_portfolio_projects_to_nothing():
    empty = Portfolio()
    assert empty.project(5).is_empty()
    assert empty.totals(5).is_empty()
    assert empty.summary(5) == {"positions": 0}


# ---- breakdowns ------------------------------------------------------------


def test_by_position_columns_add_back_up_to_the_total(book):
    wide = book.by_position(10)
    totals = book.totals(10)

    assert set(wide.columns) == {"year", "house", "savings"}
    assert wide["year"].dtype == pl.Int32, "filling nulls must not float the year"
    assert (wide["house"] + wide["savings"]).to_list() == pytest.approx(
        totals["equity"].to_list()
    )


def test_by_kind_groups_positions_of_the_same_class(book):
    wide = book.by_kind(5)
    assert set(wide.columns) == {"year", "real_estate", "cash"}


def test_a_breakdown_can_be_taken_on_any_summable_column(book):
    liabilities = book.by_position(5, "liability")
    assert liabilities["savings"].to_list() == pytest.approx([0.0] * 6)
    assert liabilities["house"][0] == pytest.approx(400_000)


def test_a_meaningless_breakdown_column_is_refused(book):
    with pytest.raises(ValueError, match="not summable"):
        book.by_position(5, "held")


# ---- subsets ---------------------------------------------------------------


def test_without_drops_a_position_and_everything_it_carried(book):
    base = book.without("house")

    assert len(base) == 1
    assert base.totals(5)["liability"].sum() == 0.0
    assert len(book) == 2, "the original is untouched"


def test_only_selects_by_asset_class(book):
    assert [p.name for p in book.only("cash")] == ["savings"]
    assert [p.name for p in book.only("real_estate", "cash")] == ["house", "savings"]


def test_add_appends_and_chains(savings):
    book = Portfolio().add(savings).add(
        Cash(name="checking", market_value=10_000, start_year=2026)
    )
    assert len(book) == 2
    assert book.totals(1).row(0, named=True)["asset_value"] == pytest.approx(110_000)


# ---- alignment -------------------------------------------------------------


def test_mixed_vintages_are_refused_rather_than_summed():
    """Adding a 2026 snapshot to a 2027 one puts different years' dollars in the
    same row, which no amount of downstream care can fix."""
    book = Portfolio(
        positions=[
            Cash(name="a", market_value=1.0, start_year=2026),
            Cash(name="b", market_value=1.0, start_year=2027),
        ]
    )
    with pytest.raises(ValueError, match="mixes start years"):
        _ = book.start_year


def test_unknown_position_lists_what_is_there(book):
    with pytest.raises(KeyError, match="have: house, savings"):
        book["yacht"]


# ---- summary ---------------------------------------------------------------


def test_summary_reports_real_cagr(book):
    summary = book.summary(20)
    start, end = summary["start_net_worth"], summary["end_net_worth"]

    assert summary["real_cagr"] == pytest.approx((end / start) ** (1 / 20) - 1)
    assert summary["end_year"] - summary["start_year"] == 20


def test_cagr_is_none_when_it_would_be_meaningless():
    """Starting from zero net worth, there is no growth rate to quote."""
    book = Portfolio(positions=[Cash(name="empty", market_value=0.0, start_year=2026)])
    assert book.summary(10)["real_cagr"] is None


# ---- against the checked-in snapshot ---------------------------------------


def test_reality_rolls_up_every_position():
    reality = Scenario.reality(TRACKING)
    totals = reality.totals(1)
    today = totals.row(0, named=True)

    assert today["net_worth"] == pytest.approx(
        sum(p.project(1).row(0, named=True)["equity"] for p in reality)
    )
    assert today["liability"] > 0, "the two mortgages"


def test_the_base_plan_stands_without_the_startup():
    """The spec's core requirement: the plan has to work with the startup at
    zero. Dropping those positions must leave a portfolio that still grows."""
    reality = Scenario.reality(TRACKING)
    startup = [p.name for p in reality if p.KIND == "startup_equity"]
    assert startup, "expected startup positions in the snapshot"

    base = reality.without(*startup)
    summary = base.summary(30)

    assert summary["end_net_worth"] > summary["start_net_worth"]
    assert summary["end_net_worth"] < reality.summary(30)["end_net_worth"]


def test_a_scenario_is_a_portfolio():
    """Scenario adds loading and provenance; the projection maths is shared."""
    reality = Scenario.reality(TRACKING)
    assert isinstance(reality, Portfolio)
    assert reality.path is not None


def test_saving_never_clobbers_an_existing_snapshot(tmp_path):
    """Snapshots are the record of what was true. A projection that overwrote
    one would destroy the only copy of what it was checked against."""
    book = Portfolio(positions=[Cash(name="savings", market_value=1.0, start_year=2026)])
    scenario = Scenario(name="v1", positions=book.positions)

    scenario.save(tmp_path / "2026-08-08")
    with pytest.raises(FileExistsError, match="snapshots are a record"):
        scenario.save(tmp_path / "2026-08-08")

    scenario.save(tmp_path / "2026-08-08", overwrite=True)


def test_the_real_snapshot_directory_is_never_written_to():
    """Belt and braces: projecting the checked-in vintage leaves it alone."""
    from pathlib import Path

    directory = Path(TRACKING) / "2026-08-08"
    before = {p: p.read_bytes() for p in directory.glob("*.json")}

    reality = Scenario.reality(TRACKING)
    reality.totals(50)
    reality.by_kind(50)
    reality.without("HSA").summary(50)

    assert {p: p.read_bytes() for p in directory.glob("*.json")} == before


def test_positions_are_not_mutated_by_projecting(book, house):
    """`project` is pure on a position, and stacking them must not change that."""
    before = house.to_dict()
    book.totals(40)
    book.by_position(40)
    assert house.to_dict() == before


def test_reality_is_the_newest_vintage(tmp_path):
    """Snapshot directories are named by date, so a new one is picked up without
    any code change."""
    for date, value in (("2026-08-08", 100.0), ("2027-01-15", 250.0)):
        savings = EquityType.from_dict(
            {"type": "Cash", "name": "savings", "as_of": date, "market_value": value}
        )
        Scenario(name=date, positions=[savings]).save(tmp_path / date)

    assert Scenario.reality(tmp_path)["savings"].market_value == 250.0
    assert Scenario.reality(tmp_path, as_of="2026-12-31")["savings"].market_value == 100.0
