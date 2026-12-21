"""Steps about the model's accuracy, compared with the minimums in data/thresholds.json."""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

import allure
import pytest
from pytest_bdd import given, parsers, then, when

from address_country.train import country_names
from address_country.training_data import generate_addresses

DATA = Path(__file__).parents[1] / "data"
ROOT = Path(__file__).parents[3]
NEW_SEED = 2024  # different from the training seed, so these addresses are new to the model


def record_measure(record_property, name: str, value: str) -> None:
    """Keep a measured result in junit.xml and show it in the Allure report."""
    record_property(name, value)
    allure.dynamic.parameter(name, value)


@pytest.fixture(scope="session")
def thresholds() -> dict:
    return json.loads((DATA / "thresholds.json").read_text(encoding="utf-8"))


@given(parsers.parse("{count:d} new generated addresses for each country"), target_fixture="labelled")
def new_generated_addresses(count):
    addresses, countries = generate_addresses(count, NEW_SEED,
                                              country_names(ROOT / "data" / "countries_snapshot.json"))
    return list(zip(addresses, countries, strict=True))


@given(parsers.parse('the hand-written addresses in "{file_name}"'), target_fixture="labelled")
def hand_written_addresses(file_name):
    with (DATA / file_name).open(newline="", encoding="utf-8") as file:
        return [(row["address"], row["country"]) for row in csv.DictReader(file)]


@when("the model predicts their countries", target_fixture="results")
def predict_countries(model, labelled):
    predicted = model.predict_proba([address for address, _ in labelled])
    classes = list(model.classes_)
    return [(country, classes[max(range(len(row)), key=lambda i: row[i])])
            for (_, country), row in zip(labelled, predicted, strict=True)]


@then(parsers.parse('the overall accuracy is at least the agreed minimum for "{data_set}"'))
def overall_accuracy(results, thresholds, data_set, record_property):
    accuracy = sum(expected == got for expected, got in results) / len(results)
    minimum = thresholds[data_set]["overall"]
    record_measure(record_property, f"{data_set} accuracy", f"{accuracy:.4f} (minimum {minimum})")
    assert accuracy >= minimum, f"accuracy {accuracy:.4f} is below the minimum {minimum}"


@then(parsers.parse('every country\'s accuracy is at least the agreed minimum for "{data_set}"'))
def every_country_accuracy(results, thresholds, data_set, record_property):
    total, right = Counter(), Counter()
    for expected, got in results:
        total[expected] += 1
        right[expected] += expected == got
    accuracy = {country: right[country] / total[country] for country in total}
    minimum = thresholds[data_set]["every_country"]
    record_measure(record_property, f"{data_set} lowest country", f"{min(accuracy.values()):.4f} (minimum {minimum})")
    below = {country: round(value, 4) for country, value in accuracy.items() if value < minimum}
    assert not below, f"countries below the minimum {minimum}: {below}"
