"""Unit tests of the settings and of the generated training addresses."""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from address_country.config import DEFAULT_REFERENCE_URL, load_settings
from address_country.training_data import LOCALES, generate_addresses


def test_default_settings(monkeypatch):
    for name in ("REFERENCE_URL", "CACHE", "MODEL", "TIMEOUT", "RETRIES", "BACKOFF"):
        monkeypatch.delenv(f"ADDRESS_COUNTRY_{name}", raising=False)

    settings = load_settings()

    assert settings.reference_url == DEFAULT_REFERENCE_URL
    assert (settings.timeout_seconds, settings.retries) == (10.0, 2)


def test_settings_come_from_environment_variables(monkeypatch):
    monkeypatch.setenv("ADDRESS_COUNTRY_REFERENCE_URL", "http://wiremock:8080/countries/available.json")
    monkeypatch.setenv("ADDRESS_COUNTRY_MODEL", "/app/models/model.joblib")
    monkeypatch.setenv("ADDRESS_COUNTRY_TIMEOUT", "1.5")
    monkeypatch.setenv("ADDRESS_COUNTRY_RETRIES", "0")

    settings = load_settings()

    assert settings.reference_url == "http://wiremock:8080/countries/available.json"
    assert settings.model_path == Path("/app/models/model.joblib")
    assert (settings.timeout_seconds, settings.retries) == (1.5, 0)


def test_same_seed_gives_the_same_addresses():
    assert generate_addresses(5, seed=3) == generate_addresses(5, seed=3)
    assert generate_addresses(5, seed=3) != generate_addresses(5, seed=4)


def test_every_country_gets_the_same_number_of_upper_case_addresses():
    addresses, countries = generate_addresses(20, seed=1)

    assert Counter(countries) == {code: 20 for code in LOCALES}
    assert all(address == address.upper() for address in addresses)


def test_country_names_are_added_to_some_addresses():
    addresses, countries = generate_addresses(40, seed=1, country_names={"FR": ["FRANCE"]})

    french = [a for a, c in zip(addresses, countries, strict=True) if c == "FR"]
    with_name = sum(a.endswith("\nFRANCE") for a in french)
    assert 0 < with_name < len(french)
