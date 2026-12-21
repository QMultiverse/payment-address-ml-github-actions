"""A check against the real reference data service on the internet.

It runs only when LIVE_CHECK=1 (the nightly workflow), never on pull requests: the real service can be
slow or down for reasons that have nothing to do with our code. If the service changes its format, this
test fails, which tells us to update data/countries_snapshot.json and the WireMock replies.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from address_country.config import DEFAULT_REFERENCE_URL
from address_country.reference import download_countries

pytestmark = pytest.mark.live

SNAPSHOT = Path(__file__).parents[2] / "data" / "countries_snapshot.json"


def test_real_service_still_matches_our_saved_copy():
    live = download_countries(DEFAULT_REFERENCE_URL, timeout=30, retries=2, backoff=2)
    saved = {entry["cca2"] for entry in json.loads(SNAPSHOT.read_text(encoding="utf-8"))}

    assert live["GB"].name == "United Kingdom"
    assert len(saved - set(live)) <= 5, f"countries missing from the live data: {sorted(saved - set(live))}"
