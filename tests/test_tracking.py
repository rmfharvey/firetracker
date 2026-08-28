"""Scenario directories: newest snapshot wins, `as_of` rewinds, the dated
vintages under equity_tracking/ are real (2026-08-09 is the newest)."""

import copy
import json
from pathlib import Path

import polars as pl
import pytest

from firetracker.tracking import Scenario, list_scenarios, load_positions

REPO = Path(__file__).resolve().parents[1]
TRACKING = REPO / "equity_tracking"


def snapshot(directory: Path, filename: str, **overrides) -> Path:
    data = {"type": "Home", "name": "condo", "market_value": 600_000}
    data.update(overrides)
    path = directory / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))
    return path


# ---- snapshot selection ----------------------------------------------------


def test_newest_snapshot_of_a_position_wins(tmp_path):
    snapshot(tmp_path, "condo.2026.json", as_of="2026-01-01", market_value=600_000)
    snapshot(tmp_path, "condo.2027.json", as_of="2027-06-01", market_value=640_000)

    positions = load_positions(tmp_path)
    assert len(positions) == 1
    assert positions[0].market_value == 640_000
    assert positions[0].start_year == 2027


def test_as_of_rewinds_to_what_was_known_then(tmp_path):
    snapshot(tmp_path, "condo.2026.json", as_of="2026-01-01", market_value=600_000)
    snapshot(tmp_path, "condo.2027.json", as_of="2027-06-01", market_value=640_000)

    positions = load_positions(tmp_path, as_of="2026-12-31")
    assert positions[0].market_value == 600_000


def test_a_dated_snapshot_beats_an_undated_one(tmp_path):
    snapshot(tmp_path, "condo.undated.json", market_value=600_000)
    snapshot(tmp_path, "condo.dated.json", as_of="2026-01-01", market_value=640_000)

    assert load_positions(tmp_path)[0].market_value == 640_000


def test_two_snapshots_on_the_same_date_are_ambiguous(tmp_path):
    snapshot(tmp_path, "a.json", as_of="2026-01-01", market_value=600_000)
    snapshot(tmp_path, "b.json", as_of="2026-01-01", market_value=640_000)

    with pytest.raises(ValueError, match="share as_of 2026-01-01"):
        load_positions(tmp_path)


def test_nested_directories_are_searched(tmp_path):
    snapshot(tmp_path / "2026-01-01", "condo.json", as_of="2026-01-01")
    snapshot(tmp_path / "2027-01-01", "condo.json", as_of="2027-01-01")

    assert load_positions(tmp_path)[0].start_year == 2027


def test_missing_directory_says_so(tmp_path):
    with pytest.raises(FileNotFoundError, match="no such scenario directory"):
        load_positions(tmp_path / "nope")


# ---- Scenario --------------------------------------------------------------


def test_scenario_projects_all_positions_together(tmp_path):
    snapshot(tmp_path, "condo.json", name="condo", as_of="2026-01-01", market_value=600_000)
    snapshot(tmp_path, "house.json", name="house", as_of="2026-01-01", market_value=1_000_000)

    scenario = Scenario.load(tmp_path)
    assert len(scenario) == 2
    assert scenario.start_year == 2026
    assert scenario["condo"].market_value == 600_000

    totals = scenario.totals(3)
    assert totals.height == 4
    assert totals.row(0, named=True)["asset_value"] == pytest.approx(1_600_000)


def test_mixed_vintages_are_refused_rather_than_averaged(tmp_path):
    snapshot(tmp_path, "condo.json", name="condo", as_of="2026-01-01")
    snapshot(tmp_path, "house.json", name="house", as_of="2027-01-01")

    with pytest.raises(ValueError, match="mixes start years"):
        _ = Scenario.load(tmp_path).start_year


def test_unknown_position_lists_what_is_there(tmp_path):
    snapshot(tmp_path, "condo.json", name="condo")
    with pytest.raises(KeyError, match="have: condo"):
        Scenario.load(tmp_path)["yacht"]


def test_scenario_round_trips_through_disk(tmp_path):
    source = tmp_path / "src"
    snapshot(source, "condo.json", name="Truckee condo", as_of="2026-08-08")
    original = Scenario.load(source)

    original.save(tmp_path / "copy")
    copied = Scenario.load(tmp_path / "copy")

    assert copied["Truckee condo"].project(10).equals(
        original["Truckee condo"].project(10)
    )


def test_list_scenarios_puts_reality_first(tmp_path):
    for name in ("buy_house", "2026-08-08", "move_to_condo"):
        snapshot(tmp_path / name, "condo.json")
    assert list_scenarios(tmp_path) == ["2026-08-08", "buy_house", "move_to_condo"]


# ---- the checked-in vintage directories ------------------------------------


def test_reality_holds_every_position_we_know_about():
    assert {p.name for p in Scenario.reality(TRACKING)} == {
        "San Mateo house",
        "Truckee condo",
        "Specter option grant",
        "Specter founder grant",
        "Tesla 401(k) traditional",
        "Tesla 401(k) Roth",
        "Roth IRA",
        "Cash on hand",
        "HSA",
        "Emily Fidelity 401(k) traditional",
        "Emily Fidelity 401(k) Roth",
        "Emily TIAA 401(k) traditional",
        "Emily TIAA 401(k) Roth",
        "Emily Summitry 401(k) traditional",
        "Emily Summitry 401(k) Roth",
        "Emily Roth IRA",
        "Emily HSA",
        "Summitry investment",
    }


def test_reality_is_now_the_2026_08_09_vintage():
    """The 2026-08-09 vintage merged the two bank accounts into one CashOnHand
    pool; the 2026-08-08 directory keeps them separate, as the record of what
    was true then."""
    from firetracker.tracking import latest_vintage

    assert latest_vintage(TRACKING).name == "2026-08-09"

    old = Scenario.load(TRACKING / "2026-08-08")
    assert {"Joint savings", "Joint checking"} <= {p.name for p in old}


def test_the_cash_pool_is_the_sum_of_what_it_replaced():
    """$27,619.32 savings + $26,336.31 checking, read off the portals on
    2026-08-08, merged into one pool on 2026-08-09."""
    scenario = Scenario.load(TRACKING / "2026-08-09")
    cash = [p for p in scenario if p.KIND == "cash"]

    assert [p.name for p in cash] == ["Cash on hand"]
    today = scenario.project(1).filter(pl.col("period") == 0)
    assert today.filter(pl.col("kind") == "cash")["equity"].sum() == pytest.approx(
        53_955.63
    )


def test_account_balances_match_the_statements():
    """Pinned to what Ross read off the portals on 2026-08-08. Property values and
    mortgage terms are deliberately NOT pinned here — those get revised as real
    statements arrive, and `test_home.py` holds the mechanics instead."""
    reality = Scenario.reality(TRACKING)
    balance = {p.name: p.market_value for p in reality}

    # The portal shows one plan total; the traditional/Roth split is a guess, so
    # what must hold is that the two files still add up to it.
    assert balance["Tesla 401(k) traditional"] + balance["Tesla 401(k) Roth"] == (
        pytest.approx(365_520.93)
    )
    assert balance["Roth IRA"] == pytest.approx(52_237.63)
    assert balance["Cash on hand"] == pytest.approx(53_955.63), "savings + checking"
    assert balance["HSA"] == pytest.approx(79_739.55)
    assert reality["HSA"].cash_sleeve == 2_000.0, "all but $2k is invested"

    # 87,000 shares at the $3.52 409A, across the two grants.
    startup = sum(
        p.market_value for p in reality if p.KIND == "startup_equity"
    )
    assert startup == pytest.approx(306_240.0)


def test_positions_taken_from_memory_say_so():
    """Emily's accounts and the Summitry stake came off Ross's memory, not off a
    statement. Round numbers in a plan look exactly like precise ones once they
    are in a chart, so the file has to admit which it is."""
    reality = Scenario.reality(TRACKING)
    from_memory = [p for p in reality if p.name.startswith("Emily")]
    from_memory.append(reality["Summitry investment"])

    for position in from_memory:
        notes = position.notes.upper()
        assert "FROM MEMORY" in notes or "PLACEHOLDER" in notes, position.name

    assert reality["Emily Roth IRA"].market_value == pytest.approx(124_000.0)
    assert reality["Emily HSA"].market_value == pytest.approx(11_000.0)


def test_emily_401k_plans_are_split_60_40_on_a_guess():
    """Three separate plans, each split traditional/Roth on the same 60/40 ratio
    Ross gave for his own Tesla plan. The plan TOTALS are what he is confident
    in; the split is not, and it is the split that decides how much of each
    withdrawal is ordinary income and ACA MAGI. Each file has to say so."""
    reality = Scenario.reality(TRACKING)
    plans = {"Fidelity": 192_000.0, "TIAA": 130_000.0, "Summitry": 274_000.0}

    for plan, total in plans.items():
        traditional = reality[f"Emily {plan} 401(k) traditional"]
        roth = reality[f"Emily {plan} 401(k) Roth"]

        assert traditional.KIND == "tax_deferred"
        assert roth.KIND == "tax_free"
        assert traditional.market_value == pytest.approx(0.60 * total)
        assert roth.market_value == pytest.approx(0.40 * total)
        assert traditional.market_value + roth.market_value == pytest.approx(total)
        for position in (traditional, roth):
            assert "SPLIT IS A GUESS" in position.notes.upper(), position.name


def test_summitry_is_held_at_a_loss_and_taxed_as_an_ordinary_investment():
    """$65,000 in, ~$61,500 today. Modeled as a plain taxable investment on Ross's
    instruction — no QSBS — so the basis has to survive loading, or a future sale
    would compute its gain off the current value and look tax-free."""
    summitry = Scenario.reality(TRACKING)["Summitry investment"]

    assert summitry.KIND == "brokerage"
    assert summitry.market_value == pytest.approx(61_500.0)
    assert summitry.basis == pytest.approx(65_000.0)
    assert summitry.basis > summitry.market_value, "underwater"
    assert summitry.distribution_yield == 0.0, "no dividend stream — confirm K-1"

    # Known gap: the ~$3,500 loss is not harvestable in the model. TaxableBrokerage
    # caps the basis fraction at 1.0, so a sale below basis realizes zero gain
    # rather than a capital loss. Documented in the file's notes.
    assert summitry.gain_fraction(summitry.market_value) == 0.0


def test_real_estate_equity_is_self_consistent():
    """Value less loan balance, computed from the loaded objects rather than pinned
    to a constant — the point is that the arithmetic holds after Ross revises a
    value or a rate, not that any particular value is current."""
    reality = Scenario.reality(TRACKING)
    today = reality.project(1).filter(pl.col("period") == 0)
    homes = [p for p in reality if p.KIND == "real_estate"]

    expected = sum(h.market_value - (h.mortgage.balance if h.mortgage else 0.0)
                   for h in homes)
    by_kind = dict(today.group_by("kind").agg(pl.sum("equity")).iter_rows())
    assert by_kind["real_estate"] == pytest.approx(expected, abs=0.01)


def test_the_illiquid_position_can_be_excluded_from_the_household_total():
    """The base plan has to stand up without the startup. `kind` is what makes
    that one filter rather than a fork of the model."""
    reality = Scenario.reality(TRACKING)
    today = reality.project(1).filter(pl.col("period") == 0)

    total = today["equity"].sum()
    liquid = today.filter(pl.col("kind") != "startup_equity")["equity"].sum()
    assert total - liquid == pytest.approx(306_240.0), "exactly the startup equity"


def test_both_homes_carry_a_real_basis_so_the_gain_is_knowable():
    """`market_value` is today's market value, `cost_basis` is the purchase price.
    Confusing the two is the difference between a tax-free sale and a taxable one."""
    reality = Scenario.reality(TRACKING)

    for name in ("San Mateo house", "Truckee condo"):
        home = reality[name]
        assert home.cost_basis, f"{name} has no purchase price"
        assert home.cost_basis < home.market_value, f"{name} basis above market"


def test_selling_the_primary_residence_today_is_tax_free_but_the_condo_is_not():
    """$1.57M less 4.5% costs less the $1.3M basis is ~$199k of gain — inside the
    $500k §121 exclusion. The condo gets no exclusion at all."""
    reality = Scenario.reality(TRACKING)

    house = copy.deepcopy(reality["San Mateo house"])
    house.disposed_year = house.start_year
    sale = house.project(1).row(0, named=True)
    assert sale["realized_gain"] == 0.0, "fully excluded by §121"
    assert sale["excluded_gain"] == pytest.approx(199_350.0, abs=1.0)

    condo = copy.deepcopy(reality["Truckee condo"])
    condo.disposed_year = condo.start_year
    sale = condo.project(1).row(0, named=True)
    assert sale["excluded_gain"] == 0.0, "not a primary residence"
    assert sale["realized_gain"] == pytest.approx(155_800.0, abs=1.0)


def test_the_four_tax_buckets_are_all_represented():
    """Every strategy in the notes turns on which bucket a dollar sits in, so a
    household roll-up has to be able to see them separately."""
    reality = Scenario.reality(TRACKING)
    kinds = {p.KIND for p in reality}

    assert {"cash", "tax_deferred", "tax_free", "hsa", "brokerage"} <= kinds

    # The only "brokerage" position is Emily's stake in Summitry, which is
    # taxed like one but cannot be sold like one — there is still no ordinary,
    # liquid taxable brokerage account, and that is the FIRE bridge between
    # retiring and turning 59.5. See summitry_investment.json.
    brokerage = [p.name for p in reality if p.KIND == "brokerage"]
    assert brokerage == ["Summitry investment"], "no liquid taxable brokerage yet — confirm"


def test_reality_carrying_costs_are_in_the_right_ballpark():
    """Spec quotes ~$8,500/mo for the house and ~$3,000/mo for the condo, both
    excluding maintenance. These are placeholder mortgage terms, so this is a
    sanity band, not a pinned number — see the notes in the JSON files."""
    reality = Scenario.reality(TRACKING)

    for name, spec_monthly in (("San Mateo house", 8_500), ("Truckee condo", 3_000)):
        home = reality[name]
        year_one = home.project(1).row(1, named=True)
        maintenance = home.maintenance_rate * home.value_at(1)
        monthly = (-year_one["cash_flow"] - maintenance) / 12
        assert 0.6 * spec_monthly < monthly < 1.2 * spec_monthly, name


def test_every_reality_file_has_provenance_notes():
    """These numbers are hand-entered. A file with no note about where its
    figures came from is a file nobody can check."""
    for position in Scenario.reality(TRACKING):
        assert position.notes, position.name
        assert position.as_of is not None, position.name
