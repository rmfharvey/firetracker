"""JSON snapshots: dispatch by type, round-tripping, and refusing bad input.

These files get hand-edited, so the loader is deliberately strict — a typo has
to fail loudly rather than fall back to a default and quietly change the answer.
"""

import datetime as dt
import json

import pytest

from firetracker.asset_classes import (
    REGISTRY,
    AmortizingLoan,
    EquityType,
    Home,
    Mortgage,
    from_dict,
    from_json,
)


def test_every_position_class_is_registered():
    assert {"EquityType", "AmortizingLoan", "Mortgage", "Home"} <= set(REGISTRY)


def test_type_key_picks_the_class():
    pos = from_dict({"type": "Home", "name": "condo", "market_value": 605_000})
    assert isinstance(pos, Home)
    assert pos.market_value == 605_000


def test_missing_type_is_an_error_at_the_top_level():
    with pytest.raises(ValueError, match='missing a "type" key'):
        from_dict({"name": "condo"})


def test_unknown_type_lists_what_is_known():
    with pytest.raises(ValueError, match="unknown type 'Yacht'"):
        from_dict({"type": "Yacht", "name": "x"})


def test_loading_through_the_wrong_class_is_rejected():
    with pytest.raises(TypeError, match="Mortgage is not a Home"):
        Home.from_dict({"type": "Mortgage", "name": "loan", "balance": 100})


def test_typos_are_rejected_not_ignored():
    with pytest.raises(ValueError, match=r"unknown parameter\(s\) \['grow_rate'\]"):
        from_dict({"type": "Home", "name": "condo", "grow_rate": 0.03})


def test_underscore_keys_are_comments():
    pos = from_dict(
        {"type": "Home", "name": "condo", "_source": "Zillow, 2026-08-08", "market_value": 1.0}
    )
    assert pos.market_value == 1.0


def test_as_of_parses_and_drives_start_year():
    pos = from_dict({"type": "Home", "name": "condo", "as_of": "2027-03-14"})
    assert pos.as_of == dt.date(2027, 3, 14)
    assert pos.start_year == 2027
    assert pos.project(1)["year"].to_list() == [2027, 2028]


def test_nested_mortgage_is_constructed_and_synced_to_the_home():
    home = from_dict(
        {
            "type": "Home",
            "name": "house",
            "as_of": "2026-01-01",
            "market_value": 1_500_000,
            "mortgage": {
                "type": "Mortgage",
                "name": "loan",
                "balance": 1_000_000,
                "annual_rate": 0.03,
                "term_months_remaining": 300,
            },
        }
    )
    assert isinstance(home.mortgage, Mortgage)
    assert home.mortgage.start_year == 2026, "__post_init__ aligns the loan's timeline"
    assert home.project(1).row(0, named=True)["liability"] == pytest.approx(1_000_000)


def test_nested_type_key_is_optional():
    home = from_dict(
        {"type": "Home", "name": "house", "mortgage": {"name": "loan", "balance": 10.0}}
    )
    assert isinstance(home.mortgage, Mortgage)


def test_round_trip_preserves_the_projection(tmp_path):
    home = Home(
        name="Truckee condo",
        as_of=dt.date(2026, 8, 8),
        market_value=605_000,
        growth_rate=0.01,
        hoa_monthly=650,
        rental_income_monthly=3_200,
        is_primary_residence=False,
        mortgage=Mortgage(
            name="condo loan", balance=251_791.54, annual_rate=0.0375,
            term_months_remaining=300,
        ),
    )
    path = home.to_json(tmp_path / "condo.json")
    reloaded = from_json(path)

    assert reloaded.project(20).equals(home.project(20))
    assert reloaded.to_dict() == home.to_dict()


def test_saved_snapshot_lists_every_parameter(tmp_path):
    """The file doubles as documentation of what can be tuned, so defaults are
    written out too rather than omitted."""
    path = AmortizingLoan(name="car", balance=20_000, annual_rate=0.06).to_json(
        tmp_path / "car.json"
    )
    data = json.loads(path.read_text())

    assert data["type"] == "AmortizingLoan"
    for expected in ("name", "as_of", "notes", "balance", "annual_rate", "payoff_year"):
        assert expected in data
    assert "KIND" not in data, "KIND is a class constant, not a parameter"


def test_bad_json_names_the_file(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text("{not json")
    with pytest.raises(ValueError, match="broken.json"):
        from_json(path)


def test_load_error_names_the_file(tmp_path):
    path = tmp_path / "typo.json"
    path.write_text(json.dumps({"type": "Home", "name": "x", "hoa_montly": 650}))
    with pytest.raises(ValueError, match="typo.json"):
        from_json(path)


def test_subclasses_inherit_loading():
    """Nothing in `from_dict` is class-specific, so a new position class gets
    JSON loading for free."""

    from dataclasses import dataclass

    @dataclass
    class Doubloons(EquityType):
        chest_count: int = 0

    pos = from_dict({"type": "Doubloons", "name": "loot", "chest_count": 3})
    assert isinstance(pos, Doubloons)
    assert pos.chest_count == 3
