"""Unit tests of the command-line program. The model and the reference data are mocked."""
from __future__ import annotations

import csv

import pytest

from address_country import cli
from address_country.reference import Country, ReferenceData, ReferenceDataError
from tests.doubles import FakeModel

REFERENCE = ReferenceData({"GB": Country("GB", "United Kingdom"), "FR": Country("FR", "France"),
                           "DE": Country("DE", "Germany")}, "service")


@pytest.fixture
def mocked_product(mocker):
    """Replace the model and the reference data, so the program runs in milliseconds."""
    mocker.patch.object(cli, "load_model", return_value=FakeModel())
    return mocker.patch.object(cli, "load_reference", return_value=REFERENCE)


def read_output(path):
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def test_csv_file_is_processed(mocked_product, tmp_path):
    source = tmp_path / "in.csv"
    source.write_text('address,id\n"1 RUE DE RIVOLI\nPARIS",1\n10 DOWNING STREET,2\n', encoding="utf-8", newline="")

    assert cli.main(["--input", str(source), "--output", str(tmp_path / "out.csv")]) == 0

    rows = read_output(tmp_path / "out.csv")
    assert [(r["country_code"], r["country_name"], r["verified"]) for r in rows] == [
        ("FR", "France", "True"), ("GB", "United Kingdom", "True")]
    assert rows[0]["address"] == "1 RUE DE RIVOLI\nPARIS"


def test_text_file_is_processed_and_blank_lines_skipped(mocked_product, tmp_path):
    source = tmp_path / "in.txt"
    source.write_text("UNTER DEN LINDEN 77\\nBERLIN\n\n10 DOWNING STREET\n", encoding="utf-8")

    assert cli.main(["--input", str(source), "--output", str(tmp_path / "out.csv")]) == 0

    rows = read_output(tmp_path / "out.csv")
    assert [r["country_code"] for r in rows] == ["DE", "GB"]
    assert rows[0]["address"] == "UNTER DEN LINDEN 77\nBERLIN"


def test_results_are_written_unverified_when_the_reference_data_is_unavailable(mocked_product, tmp_path):
    mocked_product.side_effect = ReferenceDataError("service unavailable")
    source = tmp_path / "in.txt"
    source.write_text("10 DOWNING STREET\n", encoding="utf-8")

    assert cli.main(["--input", str(source), "--output", str(tmp_path / "out.csv")]) == 0

    row = read_output(tmp_path / "out.csv")[0]
    assert (row["country_code"], row["country_name"], row["verified"]) == ("GB", "", "False")


@pytest.mark.parametrize("name, content, problem", [
    pytest.param("in.csv", "street,town\nA,B\n", 'no "address" column', id="missing column"),
    pytest.param("in.xml", "<addresses/>", "unsupported file type '.xml'", id="unsupported type"),
])
def test_unreadable_input_is_reported_without_running_the_model(mocked_product, tmp_path, capsys,
                                                                name, content, problem):
    source = tmp_path / name
    source.write_text(content, encoding="utf-8")

    assert cli.main(["--input", str(source), "--output", str(tmp_path / "out.csv")]) == cli.BAD_INPUT

    assert problem in capsys.readouterr().err
    mocked_product.assert_not_called()
    assert not (tmp_path / "out.csv").exists()


def test_missing_input_file_is_reported(mocked_product, tmp_path, capsys):
    assert cli.main(["--input", str(tmp_path / "nowhere.csv"), "--output", str(tmp_path / "o.csv")]) == 2

    assert "Cannot read" in capsys.readouterr().err


def test_model_path_comes_from_the_environment(mocked_product, mocker, monkeypatch, tmp_path):
    monkeypatch.setenv("ADDRESS_COUNTRY_MODEL", str(tmp_path / "special.joblib"))
    load_model = mocker.patch.object(cli, "load_model", return_value=FakeModel())
    source = tmp_path / "in.txt"
    source.write_text("10 DOWNING STREET\n", encoding="utf-8")

    cli.main(["--input", str(source), "--output", str(tmp_path / "out.csv")])

    load_model.assert_called_once_with(tmp_path / "special.joblib")
