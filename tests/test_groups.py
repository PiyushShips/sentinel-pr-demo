import pytest

from splitapp.errors import DuplicateError, InvalidInputError, NotFoundError, NotSettledError
from splitapp.groups import (
    add_member,
    create_group,
    find_by_name,
    find_group,
    remove_member,
    rename_member,
)


def test_create_group(trip):
    assert trip.name == "Goa trip"
    assert [(member.id, member.name) for member in trip.members] == [
        ("m1", "Asha"),
        ("m2", "Ravi"),
        ("m3", "Meera"),
    ]


def test_extra_spaces_are_removed():
    assert create_group("g1", "  Goa   trip ", [" Asha "]).members[0].name == "Asha"


@pytest.mark.parametrize("name", ["", "   ", "x" * 41])
def test_bad_names_are_refused(trip, name):
    with pytest.raises(InvalidInputError):
        add_member(trip, name)


def test_the_same_name_is_refused_in_any_case(trip):
    with pytest.raises(DuplicateError):
        add_member(trip, "ASHA")


def test_settled_member_can_leave_and_return(trip):
    remove_member(trip, "m2")
    assert [member.id for member in trip.active_members()] == ["m1", "m3"]
    assert add_member(trip, "ravi").id == "m2"
    assert [member.id for member in trip.active_members()] == ["m1", "m2", "m3"]
    assert len(trip.members) == 3


def test_member_with_a_balance_cannot_leave(hotel_trip):
    for member_id in ("m1", "m2"):
        with pytest.raises(NotSettledError):
            remove_member(hotel_trip, member_id)
    assert len(hotel_trip.active_members()) == 3


def test_member_cannot_leave_twice(trip):
    remove_member(trip, "m2")
    with pytest.raises(InvalidInputError):
        remove_member(trip, "m2")


def test_rename(trip):
    assert rename_member(trip, "m1", "Asha K").name == "Asha K"
    assert rename_member(trip, "m1", "ASHA K").name == "ASHA K"
    with pytest.raises(DuplicateError):
        rename_member(trip, "m1", "ravi")


def test_find_by_name(trip):
    assert find_by_name(trip, "meera").id == "m3"
    with pytest.raises(NotFoundError):
        find_by_name(trip, "Kabir")


def test_find_by_the_start_of_a_name(trip):
    add_member(trip, "Ravindra")
    assert find_by_name(trip, "me").id == "m3"
    assert find_by_name(trip, "ravi").id == "m2"
    assert find_by_name(trip, "Ravin").name == "Ravindra"
    with pytest.raises(InvalidInputError):
        find_by_name(trip, "Rav")


def test_find_group(trip):
    assert find_group([create_group("g2", "Flat", ["Asha"]), trip], " goa  TRIP ") is trip
    with pytest.raises(NotFoundError):
        find_group([trip], "Flat")
