"""Scenario plans on disk: a non-date directory holding only a scenario.json —
a base vintage named by "latest" or by name, plus events applied at load.

The plan stores no positions of its own, so a new reality vintage flows into
every "latest"-based plan with no code change. The loaded Scenario keeps all
three layers: base_positions (the vintage, untouched), events (all of them,
disabled included), positions (the applied result) — so `reapply` can rebuild
after an event edit without touching disk.
"""

import json
from pathlib import Path

import polars as pl
import pytest

from firetracker.events import Event
from firetracker.portfolio import Portfolio
from firetracker.tracking import (
    Scenario,
    latest_vintage,
    list_scenarios,
    load_positions,
)

REPO = Path(__file__).resolve().parents[1]
TRACKING = REPO / "equity_tracking"

START = 2026
SALE_YEAR = 2028


def write_position(directory: Path, filename: str, **overrides) -> Path:
    data = {
        "type": "Home",
        "name": "house",
        "as_of": f"{START}-01-01",
        "market_value": 1_500_000,
        "cost_basis": 700_000,
        "growth_rate": 0.01,
    }
    data.update(overrides)
    path = directory / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))
    return path


def sell_event(**overrides) -> dict:
    data = {
        "type": "SellAndReinvest",
        "name": "sell the house",
        "year": SALE_YEAR,
        "source": "house",
        "target": {
            "type": "TaxableBrokerage",
            "name": "index fund",
            "growth_rate": 0.05,
        },
    }
    data.update(overrides)
    return data


def write_plan(
    root: Path, name: str = "sell_the_house", base: str = "latest", events=None, **extra
) -> Path:
    directory = root / name
    directory.mkdir(parents=True, exist_ok=True)
    data = {
        "_comment": "underscore keys are comments, same as position snapshots",
        "base": base,
        "events": [sell_event()] if events is None else events,
    }
    data.update(extra)
    (directory / "scenario.json").write_text(json.dumps(data))
    return directory


@pytest.fixture
def root(tmp_path) -> Path:
    """One dated vintage holding one house, ready for plans to build on."""
    write_position(tmp_path / f"{START}-01-01", "house.json")
    return tmp_path


# ---- loading a plan --------------------------------------------------------


def test_loading_a_plan_applies_the_events(root):
    scenario = Scenario.load(write_plan(root))

    fund = scenario["index fund"]
    assert fund.acquired_year == SALE_YEAR
    assert scenario.path == root / "sell_the_house"
    assert scenario.name == "sell_the_house"
    assert [e.name for e in scenario.events] == ["sell the house"]

    df = scenario.project(5).filter(pl.col("name") == "house")
    assert df.filter(pl.col("year") < SALE_YEAR)["held"].all()
    assert not df.filter(pl.col("year") >= SALE_YEAR)["held"].any()


def test_base_positions_are_the_vintage_untouched(root):
    scenario = Scenario.load(write_plan(root))
    fresh = load_positions(root / f"{START}-01-01")

    assert [p.to_dict() for p in scenario.base_positions] == [
        p.to_dict() for p in fresh
    ], "applying the events must not have mutated the base"
    assert scenario.base_positions[0].disposed_year is None
    assert "index fund" not in {p.name for p in scenario.base_positions}


def test_a_disabled_event_is_kept_on_events_but_not_applied(root):
    scenario = Scenario.load(write_plan(root, events=[sell_event(enabled=False)]))

    assert len(scenario.events) == 1, "the UI needs the tick-box to show"
    assert scenario.events[0].enabled is False
    assert "index fund" not in {p.name for p in scenario.positions}
    assert scenario.project(5).filter(pl.col("name") == "house")["held"].all()


# ---- resolving the base ----------------------------------------------------


def test_base_latest_resolves_to_the_newest_vintage(root):
    write_position(
        root / "2027-01-01", "house.json", as_of="2027-01-01", market_value=1_600_000
    )
    scenario = Scenario.load(write_plan(root, base="latest"))

    assert latest_vintage(root).name == "2027-01-01"
    assert scenario.base_positions[0].market_value == 1_600_000
    assert scenario.start_year == 2027


def test_a_named_base_resolves_to_that_sibling(root):
    write_position(
        root / "2027-01-01", "house.json", as_of="2027-01-01", market_value=1_600_000
    )
    scenario = Scenario.load(write_plan(root, base=f"{START}-01-01"))

    assert scenario.base_positions[0].market_value == 1_500_000
    assert scenario.start_year == START


def test_a_missing_base_names_what_exists(root):
    plan = write_plan(root, base="2030-01-01")
    with pytest.raises(FileNotFoundError, match="does not exist"):
        Scenario.load(plan)


# ---- strictness ------------------------------------------------------------


def test_unknown_top_level_keys_are_rejected_not_ignored(root):
    plan = write_plan(root, bass="latest")
    with pytest.raises(ValueError, match=r"unknown key\(s\) \['bass'\]"):
        Scenario.load(plan)


def test_missing_required_keys_are_rejected(root):
    directory = root / "half_a_plan"
    directory.mkdir()
    (directory / "scenario.json").write_text(json.dumps({"base": "latest"}))
    with pytest.raises(ValueError, match=r"missing required key\(s\) \['events'\]"):
        Scenario.load(directory)


def test_a_plan_beside_position_files_is_ambiguous(root):
    plan = write_plan(root)
    write_position(plan, "stray.json", name="stray condo")
    with pytest.raises(ValueError, match="not both"):
        Scenario.load(plan)


# ---- reapply: the UI's edit loop -------------------------------------------


def test_reapply_with_a_moved_sale_year_changes_the_projection(root):
    scenario = Scenario.load(write_plan(root))
    moved = Event.from_dict({**scenario.events[0].to_dict(), "year": SALE_YEAR + 1})

    redone = scenario.reapply([moved])
    assert redone["index fund"].acquired_year == SALE_YEAR + 1
    held = redone.project(5).filter(pl.col("name") == "house")
    assert held.filter(pl.col("year") == SALE_YEAR)["held"].item() is True
    assert not scenario.totals(5).equals(redone.totals(5))

    assert redone.events == [moved]
    assert redone.base_positions is scenario.base_positions
    assert scenario["index fund"].acquired_year == SALE_YEAR, "self untouched"


def test_reapply_with_no_arguments_reproduces_the_loaded_projection(root):
    scenario = Scenario.load(write_plan(root))
    assert scenario.reapply().totals(10).equals(scenario.totals(10))


def test_reapply_on_a_plain_portfolio_raises():
    with pytest.raises(ValueError, match="no base_positions"):
        Portfolio(name="plain").reapply()


# ---- a plan is never saved as positions ------------------------------------


def test_save_on_a_plan_raises_rather_than_minting_a_fake_vintage(root, tmp_path):
    scenario = Scenario.load(write_plan(root))
    with pytest.raises(NotImplementedError, match="scenario.json"):
        scenario.save(tmp_path / "somewhere_new")


def test_list_scenarios_shows_plans_with_the_other_models(root):
    write_plan(root)
    assert list_scenarios(root) == [f"{START}-01-01", "sell_the_house"]


# ---- the checked-in example ------------------------------------------------


def test_the_checked_in_sell_sanmateo_plan_loads_against_reality():
    scenario = Scenario.load(TRACKING / "sell_sanmateo_2028")

    fund = scenario["S&P 500 index fund"]
    assert fund.acquired_year == 2028
    house = scenario.project(5).filter(pl.col("name") == "San Mateo house")
    assert not house.filter(pl.col("year") >= 2028)["held"].any()

    # The base is "latest", loaded exactly as reality would be.
    fresh = load_positions(latest_vintage(TRACKING))
    assert [p.to_dict() for p in scenario.base_positions] == [
        p.to_dict() for p in fresh
    ]


def test_the_checked_in_plan_pays_no_tax_as_its_notes_claim():
    """~$229k gain after two years of growth, inside the $500k §121 exclusion:
    realized_gain 0, tax exactly $0, so no sale-tax flow position appears."""
    scenario = Scenario.load(TRACKING / "sell_sanmateo_2028")
    assert not any("sale tax" in p.name for p in scenario.positions)

    sale_year = scenario.totals(4).filter(pl.col("year") == 2028).row(0, named=True)
    assert sale_year["realized_gain"] == 0.0
    assert sale_year["excluded_gain"] == pytest.approx(229_487, abs=1.0)
