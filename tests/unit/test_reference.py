"""Unit tests of downloading and checking the reference data. Web requests are mocked with `responses`."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import requests
import responses

from address_country.config import Settings
from address_country.reference import (
    ReferenceDataError,
    download_countries,
    load_reference,
    parse_countries,
)

URL = "http://reference.test/countries.json"
SNAPSHOT = json.loads((Path(__file__).parents[2] / "data" / "countries_snapshot.json").read_text(encoding="utf-8"))


@pytest.fixture
def no_wait(mocker):
    """A stand-in for time.sleep that records the pauses instead of waiting."""
    return mocker.Mock()


def download(no_wait, retries: int = 2):
    return download_countries(URL, timeout=1, retries=retries, backoff=0.5, sleep=no_wait)


# ---- checking the data ----

def test_parse_reads_codes_names_and_aliases():
    countries = parse_countries(SNAPSHOT)

    assert len(countries) == 250
    assert countries["GB"].name == "United Kingdom"
    assert "UK" in countries["GB"].aliases


@pytest.mark.parametrize("payload, problem", [
    pytest.param({"countries": []}, "expected a list", id="not a list"),
    pytest.param(SNAPSHOT[:50], "only 50 valid countries", id="too few countries"),
    pytest.param([{"name": "no code"}] * 300, "only 0 valid countries", id="entries without a code"),
])
def test_parse_rejects_data_that_is_not_valid(payload, problem):
    with pytest.raises(ReferenceDataError, match=problem):
        parse_countries(payload)


def test_parse_skips_a_few_odd_entries():
    countries = parse_countries([*SNAPSHOT, {"cca2": "XYZ", "name": {"common": "Bad code"}}, "not a country"])

    assert len(countries) == 250


# ---- downloading: what is retried and what is not ----

@responses.activate
def test_download_succeeds_first_time(no_wait):
    responses.get(URL, json=SNAPSHOT)

    assert len(download(no_wait)) == 250
    no_wait.assert_not_called()


@responses.activate
@pytest.mark.parametrize("first_reply", [
    pytest.param({"status": 503}, id="server error"),
    pytest.param({"body": requests.ConnectionError("reset")}, id="connection error"),
    pytest.param({"body": requests.ReadTimeout("slow")}, id="timeout"),
])
def test_temporary_problem_is_retried(no_wait, first_reply):
    responses.get(URL, **first_reply)
    responses.get(URL, json=SNAPSHOT)

    assert len(download(no_wait)) == 250
    assert len(responses.calls) == 2


@responses.activate
def test_pause_grows_between_retries(no_wait):
    responses.get(URL, status=503)

    with pytest.raises(ReferenceDataError, match="did not respond after 3 attempts"):
        download(no_wait)

    assert [call.args[0] for call in no_wait.call_args_list] == [0.5, 1.0]
    assert len(responses.calls) == 3


@responses.activate
@pytest.mark.parametrize("reply, problem", [
    pytest.param({"status": 404}, "refused the request: HTTP 404", id="not found"),
    pytest.param({"status": 401}, "refused the request: HTTP 401", id="not authorised"),
    pytest.param({"body": "<html>maintenance</html>"}, "not valid JSON", id="not JSON"),
    pytest.param({"json": SNAPSHOT[:3]}, "only 3 valid countries", id="incomplete data"),
])
def test_permanent_problem_is_not_retried(no_wait, reply, problem):
    responses.get(URL, **reply)

    with pytest.raises(ReferenceDataError, match=problem):
        download(no_wait)

    assert len(responses.calls) == 1


# ---- the saved copy ----

def test_successful_download_is_saved_for_later(mocker, tmp_path):
    countries = parse_countries(SNAPSHOT)
    mocker.patch("address_country.reference.download_countries", return_value=countries)
    settings = Settings(cache_path=tmp_path / "copy.json")

    reference = load_reference(settings)

    assert reference.source == "service"
    assert settings.cache_path.exists()


def test_saved_copy_is_used_when_the_download_fails(mocker, tmp_path):
    copy = tmp_path / "copy.json"
    copy.write_text(json.dumps(SNAPSHOT), encoding="utf-8")
    mocker.patch("address_country.reference.download_countries", side_effect=ReferenceDataError("down"))

    reference = load_reference(Settings(cache_path=copy))

    assert reference.source == "saved copy"
    assert reference.name_of("FR") == "France"


def test_download_failure_without_a_saved_copy_is_reported(mocker, tmp_path):
    mocker.patch("address_country.reference.download_countries", side_effect=ReferenceDataError("down"))

    with pytest.raises(ReferenceDataError, match="down"):
        load_reference(Settings(cache_path=tmp_path / "missing.json"))
