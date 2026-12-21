"""The real model: training, saving and loading, and repeatability. Runs in the full profile only."""
from __future__ import annotations

from pathlib import Path

import pytest

from address_country import Predictor
from address_country.model import load_model
from address_country.train import main as train

pytestmark = pytest.mark.real_model

ROOT = Path(__file__).parents[2]
SAMPLES = ["1 RUE DE RIVOLI\n75001 PARIS\nFRANCE", "10 DOWNING STREET\nLONDON SW1A 2AA\nUNITED KINGDOM"]


@pytest.fixture(scope="module")
def trained_twice(tmp_path_factory):
    """Train two small models with the same settings, through the training command."""
    folder = tmp_path_factory.mktemp("trained")
    for name in ("first", "second"):
        train(["--output", str(folder / f"{name}.joblib"), "--per-country", "200", "--seed", "11",
               "--countries", str(ROOT / "data" / "countries_snapshot.json")])
    return folder / "first.joblib", folder / "second.joblib"


def test_training_command_saves_a_model_that_can_be_loaded(trained_twice):
    model = load_model(trained_twice[0])

    assert sorted(model.classes_) == ["CA", "DE", "ES", "FR", "GB", "IT", "NL", "US"]


def test_same_training_settings_give_the_same_answers(trained_twice):
    first, second = (load_model(path) for path in trained_twice)

    assert (first.predict_proba(SAMPLES) == second.predict_proba(SAMPLES)).all()


def test_real_model_works_with_the_predictor(real_model_path):
    predictions = Predictor(load_model(real_model_path), reference=None).predict_many(SAMPLES)

    assert [p.country_code for p in predictions] == ["FR", "GB"]


def test_missing_model_file_is_reported_clearly(tmp_path):
    with pytest.raises(FileNotFoundError, match="train one with address-country-train"):
        load_model(tmp_path / "missing.joblib")
