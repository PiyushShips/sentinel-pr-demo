import json
from datetime import date

import pytest

from splitapp.errors import StorageError
from splitapp.groups import add_member, create_group, remove_member
from splitapp.settle import record_payment
from splitapp.storage import load_groups, save_groups


@pytest.fixture
def path(tmp_path):
    return tmp_path / "data.json"


def test_saved_groups_load_back_the_same(path, hotel_trip):
    record_payment(hotel_trip, "m2", "m1", 100_000, date(2026, 1, 12))
    remove_member(hotel_trip, "m2")
    add_member(hotel_trip, "ज़ोया")
    groups = [hotel_trip, create_group("g2", "Flat", ["Asha"])]
    save_groups(path, groups)
    assert load_groups(path) == groups


def test_saving_replaces_the_old_data_and_leaves_no_other_file(path, trip):
    save_groups(path, [trip])
    save_groups(path, [])
    assert load_groups(path) == []
    assert list(path.parent.iterdir()) == [path]


def test_missing_file_means_no_groups(path):
    assert load_groups(path) == []


@pytest.mark.parametrize(
    "text", ["", "{", "[]", "null", "{}", '{"version": 2, "groups": []}', '{"version": 1}']
)
def test_damaged_files_are_refused(path, text):
    path.write_text(text)
    with pytest.raises(StorageError):
        load_groups(path)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("amount", 1),
        ("amount", "300000"),
        ("paid_by", "m9"),
        ("spent_on", "yesterday"),
        ("shares", [{"member_id": "m9", "amount": 300_000}]),
    ],
)
def test_damaged_expenses_are_refused(path, hotel_trip, key, value):
    save_groups(path, [hotel_trip])
    data = json.loads(path.read_text())
    data["groups"][0]["expenses"][0][key] = value
    path.write_text(json.dumps(data))
    with pytest.raises(StorageError):
        load_groups(path)


def test_unusable_paths_are_refused(tmp_path, trip):
    with pytest.raises(StorageError):
        load_groups(tmp_path)
    with pytest.raises(StorageError):
        save_groups(tmp_path / "missing" / "data.json", [trip])
