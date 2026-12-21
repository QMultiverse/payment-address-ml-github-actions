"""Checks against the real reference data service on the internet: the staging stage of the pipeline.

They run only when LIVE_CHECK=1 (the staging stage), never on pull requests: the real service can be
slow or down for reasons that have nothing to do with our code. If the service changes its format, the
first test fails, which tells us to update data/countries_snapshot.json and the WireMock replies.
"""
from __future__ import annotations

import csv
import json
import os
import subprocess
from pathlib import Path

import pytest

from address_country.config import DEFAULT_REFERENCE_URL
from address_country.reference import download_countries

pytestmark = pytest.mark.live

SNAPSHOT = Path(__file__).parents[2] / "data" / "countries_snapshot.json"
APP_IMAGE = os.environ.get("APP_IMAGE", "address-country:local")


def test_real_service_still_matches_our_saved_copy():
    live = download_countries(DEFAULT_REFERENCE_URL, timeout=30, retries=2, backoff=2)
    saved = {entry["cca2"] for entry in json.loads(SNAPSHOT.read_text(encoding="utf-8"))}

    assert live["GB"].name == "United Kingdom"
    assert len(saved - set(live)) <= 5, f"countries missing from the live data: {sorted(saved - set(live))}"


@pytest.mark.docker
def test_image_to_be_released_verifies_against_the_real_service(tmp_path):
    """The exact image the pipeline will release, run as a customer would: real service, no test settings."""
    with (tmp_path / "in.csv").open("w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerows([["address"],
                                    ["10 DOWNING STREET\nLONDON SW1A 2AA\nUNITED KINGDOM"],
                                    ["1 RUE DE RIVOLI\n75001 PARIS\nFRANCE"]])
    command = ["docker", "run", "--rm", "--mount", f"type=bind,source={tmp_path},target=/data"]
    if hasattr(os, "getuid"):  # Linux: write the output as the current user, not the image's user
        command += ["--user", f"{os.getuid()}:{os.getgid()}"]
    command += [APP_IMAGE, "--input", "/data/in.csv", "--output", "/data/out.csv"]

    done = subprocess.run(command, capture_output=True, text=True, timeout=300)

    assert done.returncode == 0, f"exit code {done.returncode}:\n{done.stdout}{done.stderr}"
    with (tmp_path / "out.csv").open(newline="", encoding="utf-8") as file:
        results = [(row["country_code"], row["verified"]) for row in csv.DictReader(file)]
    assert results == [("GB", "True"), ("FR", "True")], "the real service should verify both countries"
