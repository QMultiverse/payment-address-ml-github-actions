"""Unit tests of the predictor. The model is mocked, so no training is needed."""
from __future__ import annotations

import pytest

from address_country.predictor import Predictor
from address_country.reference import Country, ReferenceData

REFERENCE = ReferenceData({"GB": Country("GB", "United Kingdom"), "FR": Country("FR", "France")}, "service")


@pytest.fixture
def model(mocker):
    """A mock model that is 90% sure of GB, and records how it is called."""
    mock = mocker.Mock()
    mock.classes_ = ["FR", "GB", "XX"]
    mock.predict_proba.side_effect = lambda addresses: [[0.05, 0.9, 0.05] for _ in addresses]
    return mock


def test_prediction_is_checked_against_the_reference_data(model):
    prediction = Predictor(model, REFERENCE).predict("10 DOWNING STREET\nLONDON")

    assert (prediction.country_code, prediction.confidence) == ("GB", 0.9)
    assert (prediction.country_name, prediction.verified) == ("United Kingdom", True)


def test_country_unknown_to_the_reference_data_is_not_verified(model):
    model.predict_proba.side_effect = lambda addresses: [[0.05, 0.05, 0.9]]

    prediction = Predictor(model, REFERENCE).predict("SOMEWHERE")

    assert (prediction.country_code, prediction.country_name, prediction.verified) == ("XX", None, False)


def test_without_reference_data_the_prediction_is_not_verified(model):
    prediction = Predictor(model, reference=None).predict("10 DOWNING STREET\nLONDON")

    assert (prediction.country_code, prediction.verified) == ("GB", False)


@pytest.mark.parametrize("confidence, expected_code", [(0.49, None), (0.5, "GB"), (0.9, "GB")])
def test_low_confidence_gives_no_country(model, confidence, expected_code):
    other = (1 - confidence) / 2
    model.predict_proba.side_effect = lambda addresses: [[other, confidence, other]]

    prediction = Predictor(model, REFERENCE, min_confidence=0.5).predict("10 DOWNING STREET")

    assert prediction.country_code == expected_code
    assert prediction.verified is (expected_code is not None)


def test_many_addresses_are_sent_to_the_model_in_one_call(model):
    predictions = Predictor(model, REFERENCE).predict_many(["A", "B", "C"])

    assert len(predictions) == 3
    model.predict_proba.assert_called_once_with(["A", "B", "C"])


def test_no_addresses_gives_no_predictions_and_no_model_call(model):
    assert Predictor(model, REFERENCE).predict_many([]) == []
    model.predict_proba.assert_not_called()


@pytest.mark.parametrize("address", ["", "   ", "\n"])
def test_empty_address_is_rejected(model, address):
    with pytest.raises(ValueError, match="empty"):
        Predictor(model, REFERENCE).predict_many(["10 DOWNING STREET", address])
