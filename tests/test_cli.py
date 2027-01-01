import pytest

from splitapp.cli import main


@pytest.fixture
def run(tmp_path, capsys):
    """Run a command and return its exit code, output and error text."""

    def _run(*args):
        code = main(["--file", str(tmp_path / "data.json"), *args])
        captured = capsys.readouterr()
        return code, captured.out.strip(), captured.err.strip()

    return _run


@pytest.fixture
def goa(run):
    assert run("new", "Goa", "Asha", "Ravi", "Meera") == (0, "Created Goa", "")
    return run


def test_a_whole_trip(goa):
    hotel = goa("spend", "goa", "Hotel", "3,000", "asha", "--on", "2026-01-10")
    assert hotel == (0, "Added e4: Hotel, ₹3,000.00", "")
    assert goa("settle", "Goa")[1].splitlines() == [
        "Ravi pays Asha ₹1,000.00",
        "Meera pays Asha ₹1,000.00",
    ]
    assert goa("pay", "Goa", "Ravi", "Asha", "1000")[1] == "Added p5: Ravi paid Asha ₹1,000.00"
    assert goa("leave", "Goa", "Ravi")[1] == "Ravi has left Goa"
    assert goa("balances", "Goa")[1].splitlines() == [
        "Asha is owed ₹1,000.00",
        "Meera owes ₹1,000.00",
    ]
    assert goa("join", "Goa", "ravi")[1] == "Ravi is in Goa"


@pytest.mark.parametrize(
    ("options", "asha", "ravi"),
    [
        (["--among", "Asha", "--among", "Ravi"], "₹50.00", "₹50.00"),
        (["--parts", "Asha=3", "--parts", "Ravi=1"], "₹75.00", "₹25.00"),
        (["--percent", "Asha=62.5", "--percent", "Ravi=37.5"], "₹62.50", "₹37.50"),
        (["--exact", "Asha=99.50", "--exact", "Ravi=0.50"], "₹99.50", "₹0.50"),
    ],
)
def test_ways_to_split(goa, options, asha, ravi):
    assert goa("spend", "Goa", "Taxi", "100", "Meera", *options)[0] == 0
    assert f"Own share: {asha}" in goa("member", "Goa", "Asha")[1]
    assert f"Own share: {ravi}" in goa("member", "Goa", "Ravi")[1]
    assert "Own share: ₹0.00" in goa("member", "Goa", "Meera")[1]


def test_settle_all(goa):
    goa("spend", "Goa", "Hotel", "300", "Asha")
    assert goa("settle-all", "Goa", "--on", "2026-01-12")[1].splitlines() == [
        "Added p5: Ravi paid Asha ₹100.00",
        "Added p6: Meera paid Asha ₹100.00",
    ]
    assert goa("settle-all", "Goa")[1] == "Everyone is settled up"
    goa("leave", "Goa", "Ravi")
    goa("correct", "Goa", "e4", "600")
    assert "Ravi paid Asha ₹100.00" in goa("settle-all", "Goa")[1]
    assert goa("settle", "Goa")[1] == "Everyone is settled up"


def test_correct_and_delete(goa):
    goa("spend", "Goa", "Hotel", "300", "Asha")
    assert goa("correct", "Goa", "e4", "600")[1] == "e4 is now ₹600.00, split equally"
    goa("pay", "Goa", "Ravi", "Asha", "200")
    assert goa("delete", "Goa", "p5")[1] == "Deleted payment p5"
    assert goa("delete", "Goa", "e4")[1] == "Deleted expense e4"
    assert goa("history", "Goa")[1] == "Nothing recorded yet"


def test_spending_between_dates(goa):
    for day in ("09", "10", "11"):
        goa("spend", "Goa", "Tea", "10", "Asha", "--on", f"2026-01-{day}")
    report = goa("spending", "Goa", "--from", "2026-01-10", "--to", "2026-01-10")[1]
    assert report.startswith("Total: ₹10.00")
    assert goa("spending", "Goa")[1].startswith("Total: ₹30.00")


@pytest.mark.parametrize(
    "args",
    [
        ["new", "GOA", "Kabir"],
        ["balances", "Delhi"],
        ["join", "Goa", "asha"],
        ["leave", "Goa", "Kabir"],
        ["spend", "Goa", "Tea", "ten", "Asha"],
        ["spend", "Goa", "Tea", "10", "Kabir"],
        ["spend", "Goa", "Tea", "10", "Asha", "--on", "10/01/2026"],
        ["spend", "Goa", "Tea", "10", "Asha", "--category", "rent"],
        ["spend", "Goa", "Tea", "10", "Asha", "--parts", "Asha"],
        ["spend", "Goa", "Tea", "10", "Asha", "--parts", "Asha=two"],
        ["spend", "Goa", "Tea", "10", "Asha", "--exact", "Asha=5", "--exact", "asha=10"],
        ["pay", "Goa", "Ravi", "Asha", "10"],
        ["delete", "Goa", "e9"],
        ["delete", "Goa", "p9"],
        ["spending", "Goa", "--from", "2026-02-01", "--to", "2026-01-01"],
    ],
)
def test_refused_commands_explain_why_and_change_nothing(goa, tmp_path, args):
    before = (tmp_path / "data.json").read_text()
    code, output, error = goa(*args)
    assert (code, output) == (1, "")
    assert error.startswith("Error: ")
    assert (tmp_path / "data.json").read_text() == before
