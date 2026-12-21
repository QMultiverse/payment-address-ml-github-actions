"""Steps about predicting the country of one address and checking it against the reference data."""
from __future__ import annotations

from pathlib import Path

import pytest
from pytest_bdd import given, parsers, then, when

from address_country import Prediction, Predictor
from address_country.reference import ReferenceDataError, load_reference


def unescape(text: str) -> str:
    r"""Feature files write a line break inside an address as \n."""
    return text.replace("\\n", "\n")


@pytest.fixture
def cache_path(tmp_path: Path) -> Path:
    """Where the product keeps its saved copy of the reference data, fresh for each scenario."""
    return tmp_path / "countries.json"


@given(parsers.parse('the address "{address}"'), target_fixture="address")
def the_address(address):
    return unescape(address)


@given(parsers.parse('the reference service is "{situation}"'), target_fixture="situation")
def the_reference_service_is(situation):
    return situation


@given("the reference data was downloaded successfully in an earlier run")
def earlier_successful_download(settings_for, cache_path):
    load_reference(settings_for("available", cache=cache_path))


@when("the country is predicted", target_fixture="prediction")
def predict_country(model, address, situation, settings_for, cache_path):
    try:
        reference = load_reference(settings_for(situation, cache=cache_path))
    except ReferenceDataError:
        reference = None
    return Predictor(model, reference).predict(address)


@then(parsers.parse('the country is "{code}", verified as "{name}"'))
def verified_country(prediction: Prediction, code, name):
    assert (prediction.country_code, prediction.country_name, prediction.verified) == (code, name, True)


@then(parsers.parse('the country is "{code}", but not verified'))
def unverified_country(prediction: Prediction, code):
    assert (prediction.country_code, prediction.country_name, prediction.verified) == (code, None, False)


@then(parsers.parse("the reference service was called {count:d} times"))
def reference_service_calls(reference_service, situation, count):
    assert reference_service.calls(situation) == count
