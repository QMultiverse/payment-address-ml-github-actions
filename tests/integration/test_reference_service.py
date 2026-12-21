"""The reference-data download working against a web service, in every situation in wiremock/mappings.

Fast profile: the replies come from `responses`, inside Python.
Full profile: the replies come from WireMock over a real network connection, including the real
3-second delay and the dropped connection.
"""
from __future__ import annotations

import json

import pytest

from address_country.reference import ReferenceDataError, load_reference

TRIES = 3  # the first attempt plus 2 retries


def test_available_service(settings_for, reference_service):
    reference = load_reference(settings_for("available"))

    assert reference.source == "service"
    assert reference.name_of("GB") == "United Kingdom"
    assert reference_service.calls("available") == 1


def test_service_that_fails_once_then_recovers(settings_for, reference_service):
    reference = load_reference(settings_for("flaky"))

    assert reference.source == "service"
    assert reference_service.calls("flaky") == 2


@pytest.mark.parametrize("situation, problem, calls", [
    pytest.param("unavailable", "did not respond after 3 attempts", TRIES, id="unavailable"),
    pytest.param("timeout", "did not respond after 3 attempts", TRIES, id="timeout"),
    pytest.param("connection-reset", "did not respond after 3 attempts", TRIES, id="connection reset"),
    pytest.param("not-found", "HTTP 404", 1, id="not found"),
    pytest.param("not-json", "not valid JSON", 1, id="not JSON"),
    pytest.param("incomplete", "only 2 valid countries", 1, id="incomplete data"),
])
def test_service_problem_without_a_saved_copy(settings_for, reference_service, situation, problem, calls):
    with pytest.raises(ReferenceDataError, match=problem):
        load_reference(settings_for(situation))

    assert reference_service.calls(situation) == calls


@pytest.mark.parametrize("situation", ["unavailable", "not-json"])
def test_service_problem_with_a_saved_copy(settings_for, tmp_path, situation):
    copy = tmp_path / "earlier.json"
    load_reference(settings_for("available", cache=copy))  # an earlier, successful run saves the copy

    reference = load_reference(settings_for(situation, cache=copy))

    assert reference.source == "saved copy"
    assert reference.name_of("FR") == "France"
    assert json.loads(copy.read_text(encoding="utf-8"))  # the good copy is not overwritten
