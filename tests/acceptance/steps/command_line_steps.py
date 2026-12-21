"""Steps about running the command-line program on a file, directly or as a Docker container."""
from __future__ import annotations

import csv
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, then, when

from tests.acceptance.steps.prediction_steps import unescape

APP_IMAGE = os.environ.get("APP_IMAGE", "address-country:local")
DOCKER_NETWORK = os.environ.get("DOCKER_NETWORK", "address-country_default")  # created by docker compose
WIREMOCK_FROM_CONTAINER = os.environ.get("WIREMOCK_FROM_CONTAINER", "http://wiremock:8080")


@dataclass
class Run:
    exit_code: int
    output_file: Path
    messages: str


@given("a CSV file with these addresses", target_fixture="input_file")
def csv_file(tmp_path, datatable):
    path = tmp_path / "in.csv"
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["address"])
        writer.writerows([unescape(row[0])] for row in datatable[1:])
    return path


@given("an XML file instead of a CSV file", target_fixture="input_file")
def xml_file(tmp_path):
    path = tmp_path / "in.xml"
    path.write_text("<addresses><address>1 RUE DE RIVOLI</address></addresses>", encoding="utf-8")
    return path


@when(parsers.parse('the command-line program is run on the file with the reference service "{situation}"'),
      target_fixture="run")
def run_program(request, input_file, reference_service, situation):
    model_path = (request.getfixturevalue("real_model_path")
                  if request.node.get_closest_marker("real_model") else Path("no-model-needed"))
    output = input_file.parent / "out.csv"
    environment = {**os.environ,
                   "ADDRESS_COUNTRY_MODEL": str(model_path),
                   "ADDRESS_COUNTRY_REFERENCE_URL": reference_service.url(situation),
                   "ADDRESS_COUNTRY_CACHE": str(input_file.parent / "countries.json"),
                   "ADDRESS_COUNTRY_TIMEOUT": "1", "ADDRESS_COUNTRY_RETRIES": "1"}
    done = subprocess.run([sys.executable, "-m", "address_country.cli", "--input", str(input_file),
                           "--output", str(output)], env=environment, capture_output=True, text=True,
                          timeout=120)
    return Run(done.returncode, output, done.stdout + done.stderr)


@when(parsers.parse('the Docker image is run on the file with the reference service "{situation}"'),
      target_fixture="run")
def run_docker_image(input_file, reference_service, situation):
    if subprocess.run(["docker", "image", "inspect", APP_IMAGE], capture_output=True).returncode:
        pytest.fail(f"no Docker image {APP_IMAGE}: build it with 'docker compose --profile app build app'")
    folder = input_file.parent
    command = ["docker", "run", "--rm", "--network", DOCKER_NETWORK,
               "--mount", f"type=bind,source={folder},target=/data",
               "-e", f"ADDRESS_COUNTRY_REFERENCE_URL={WIREMOCK_FROM_CONTAINER}/countries/{situation}.json",
               "-e", "ADDRESS_COUNTRY_TIMEOUT=1", "-e", "ADDRESS_COUNTRY_RETRIES=1"]
    if hasattr(os, "getuid"):  # Linux: write the output as the current user, not the image's user
        command += ["--user", f"{os.getuid()}:{os.getgid()}"]
    command += [APP_IMAGE, "--input", f"/data/{input_file.name}", "--output", "/data/out.csv"]
    done = subprocess.run(command, capture_output=True, text=True, timeout=180)
    return Run(done.returncode, folder / "out.csv", done.stdout + done.stderr)


@then("the program succeeds")
def program_succeeds(run: Run):
    assert run.exit_code == 0, f"exit code {run.exit_code}:\n{run.messages}"


@then(parsers.parse('the program fails with the message "{message}"'))
def program_fails(run: Run, message):
    assert run.exit_code != 0, "the program should have failed"
    assert message in run.messages


@then("the output file has these results")
def output_results(run: Run, datatable):
    heading, *expected = datatable
    with run.output_file.open(newline="", encoding="utf-8") as file:
        actual = [[row[column] for column in heading] for row in csv.DictReader(file)]
    assert actual == expected
