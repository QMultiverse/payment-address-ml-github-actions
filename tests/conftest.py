"""Shared test set-up: test levels, the test profile, and the doubles for the model and the reference service.

Test levels (marker added from the folder):
    tests/unit         one piece of code; everything around it mocked
    tests/integration  pieces working together
    tests/acceptance   the product as users see it (pytest-bdd)

Test profile (environment variable TEST_PROFILE):
    fast (default)  the model is a fake and the reference service is mocked in Python with `responses`.
                    Tests marked real_model or docker are skipped. Used for pull requests: seconds.
    full            the real trained model, and WireMock in Docker as the reference service. Everything runs.

Pipeline stage (environment variable PIPELINE_STAGE, set by the pipeline workflow): each test is labelled with it,
so the combined Allure report groups the tests by the stage that ran them.

Both profiles serve the same replies: the `responses` mock is built from the WireMock files in
wiremock/mappings, so the fast and full runs cannot drift apart.
"""
from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import allure
import pytest
import requests

from address_country.config import Settings
from address_country.model import load_model, save_model, train_model
from address_country.train import country_names
from address_country.training_data import generate_addresses
from tests.doubles import FakeModel, MockReferenceService, WireMockReferenceService

ROOT = Path(__file__).parents[1]
TESTS = Path(__file__).parent
PROFILE = os.environ.get("TEST_PROFILE", "fast").lower()
if PROFILE not in ("fast", "full"):
    raise pytest.UsageError(f"TEST_PROFILE must be fast or full, not {PROFILE!r}")


def pytest_report_header() -> str:
    return f"test profile: {PROFILE} (set TEST_PROFILE=fast or full)"


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Add each test's level marker, and skip what the current profile cannot run."""
    live = os.environ.get("LIVE_CHECK") == "1"
    stage = os.environ.get("PIPELINE_STAGE")
    for item in items:
        if stage:
            item.add_marker(allure.parent_suite(stage))
        level = Path(item.path).resolve().relative_to(TESTS.resolve()).parts[0]
        if level in ("unit", "integration", "acceptance"):
            item.add_marker(getattr(pytest.mark, level))
        if PROFILE == "fast" and (item.get_closest_marker("real_model") or item.get_closest_marker("docker")):
            item.add_marker(pytest.mark.skip(reason="needs the full profile (TEST_PROFILE=full)"))
        if item.get_closest_marker("live") and not live:
            item.add_marker(pytest.mark.skip(reason="calls the real service; set LIVE_CHECK=1"))


# ---- the model ----

@pytest.fixture(scope="session")
def real_model_path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Train the real model once per session (a few seconds) and save it."""
    path = tmp_path_factory.mktemp("model") / "model.joblib"
    addresses, countries = generate_addresses(1000, 7, country_names(ROOT / "data" / "countries_snapshot.json"))
    save_model(train_model(addresses, countries, seed=7), path)
    return path


@pytest.fixture
def model(request: pytest.FixtureRequest) -> Any:
    """A fake model in the fast profile; the real trained model in the full profile."""
    if PROFILE == "fast":
        return FakeModel()
    return load_model(request.getfixturevalue("real_model_path"))


# ---- the reference service ----

@pytest.fixture
def reference_service() -> Iterator[MockReferenceService | WireMockReferenceService]:
    """The country reference service: mocked in Python (fast) or WireMock in Docker (full).

    Use reference_service.url("unavailable") for the address of one of the situations in wiremock/mappings.
    """
    if PROFILE == "fast":
        with MockReferenceService(ROOT / "wiremock" / "mappings", ROOT / "data") as service:
            yield service
        return
    service = WireMockReferenceService(os.environ.get("WIREMOCK_URL", "http://localhost:8089"))
    try:
        service.reset()
    except requests.ConnectionError:
        pytest.fail("WireMock is not running: start it with 'docker compose up -d wiremock'")
    yield service


@pytest.fixture
def settings_for(tmp_path: Path, reference_service: Any) -> Any:
    """Return settings that use one reference-service situation, with short timeouts so tests stay quick."""
    def make(situation: str, cache: Path | None = None) -> Settings:
        return Settings(reference_url=reference_service.url(situation),
                        cache_path=cache or tmp_path / "countries.json",
                        timeout_seconds=1.0, retries=2, backoff_seconds=0.0)
    return make
