"""Collects one pipeline run's measurements into a small JSON record for the dashboard's history.

    python .github/scripts/collect_metrics.py <stages folder> --jobs jobs.json [--coverage coverage.json] \
        -o metrics.json

<stages folder> holds one folder per test stage, as downloaded from the run's artifacts (results-dev, results-test,
results-staging), each with the stage's junit.xml. jobs.json is GitHub's list of the run's jobs
(GET /repos/{repo}/actions/runs/{id}/attempts/{attempt}/jobs). coverage.json is `coverage json` output for the
combined coverage of the stages. Details of the run come from the environment variables GitHub Actions sets.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import xml.etree.ElementTree as ElementTree
from datetime import datetime
from pathlib import Path
from typing import Any

# The pipeline's stages: the job name's leading number, the short name used in the history, and the artifact folder.
STAGES = [("1", "build", None), ("2", "unit", "results-dev"), ("3", "integration", "results-test"),
          ("4", "staging", "results-staging")]
MEASURE = re.compile(r"^(?P<value>[0-9.]+) \(minimum (?P<minimum>[0-9.]+)\)$")


def stage_tests(junit: Path) -> tuple[dict[str, Any], list[str], dict[str, dict[str, float]]]:
    """Counts, failed test names and recorded measures (such as model accuracy) from one stage's junit.xml."""
    root = ElementTree.parse(junit).getroot()
    suite = root.find("testsuite") if root.tag == "testsuites" else root
    assert suite is not None
    failed = int(suite.get("failures", 0)) + int(suite.get("errors", 0))
    skipped = int(suite.get("skipped", 0))
    counts = {"passed": int(suite.get("tests", 0)) - failed - skipped, "failed": failed, "skipped": skipped,
              "seconds": round(float(suite.get("time", 0)), 1)}
    failures = [f"{case.get('classname')}.{case.get('name')}" for case in suite.iter("testcase")
                if case.find("failure") is not None or case.find("error") is not None]
    measures = {}
    for prop in suite.iter("property"):
        found = MEASURE.match(prop.get("value", ""))
        if found:
            measures[prop.get("name", "")] = {"value": float(found["value"]), "minimum": float(found["minimum"])}
    return counts, failures, measures


def seconds_between(start: str | None, end: str | None) -> float | None:
    if not start or not end:
        return None
    return round((datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds())


def collect(stages: Path, jobs: list[dict[str, Any]], coverage: dict[str, Any] | None) -> dict[str, Any]:
    server, repository = os.environ.get("GITHUB_SERVER_URL", ""), os.environ.get("GITHUB_REPOSITORY", "")
    sha = os.environ.get("GITHUB_SHA", "")
    record: dict[str, Any] = {
        "number": int(os.environ.get("GITHUB_RUN_NUMBER", 0)),
        "started": min((job["started_at"] for job in jobs if job.get("started_at")), default=None),
        "trigger": os.environ.get("GITHUB_EVENT_NAME", "local"),
        "commit": sha[:7],
        "commit_url": f"{server}/{repository}/commit/{sha}" if sha else "",
        "run_url": f"{server}/{repository}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
        if "GITHUB_RUN_ID" in os.environ else "",
        "stages": {}, "failed_tests": [], "measures": {},
        "coverage": round(coverage["totals"]["percent_covered"], 2) if coverage else None,
    }
    by_number = {job["name"].split(".", 1)[0]: job for job in jobs}
    for number, name, folder in STAGES:
        job = by_number.get(number, {})
        stage: dict[str, Any] = {"result": job.get("conclusion") or "not run",
                                 "seconds": seconds_between(job.get("started_at"), job.get("completed_at"))}
        junit = stages / folder / "junit.xml" if folder else None
        if junit and junit.exists():
            counts, failures, measures = stage_tests(junit)
            stage["tests"] = counts
            record["failed_tests"] += failures
            record["measures"].update(measures)
        record["stages"][name] = stage
    results = [stage["result"] for stage in record["stages"].values()]
    record["result"] = "failed" if "failure" in results else "passed" if all(r == "success" for r in results) \
        else "incomplete"
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("stages", type=Path)
    parser.add_argument("--jobs", type=Path, required=True)
    parser.add_argument("--coverage", type=Path)
    parser.add_argument("-o", "--output", type=Path, required=True)
    arguments = parser.parse_args()
    jobs = json.loads(arguments.jobs.read_text(encoding="utf-8"))["jobs"]
    coverage = (json.loads(arguments.coverage.read_text(encoding="utf-8"))
                if arguments.coverage and arguments.coverage.exists() else None)
    record = collect(arguments.stages, jobs, coverage)
    arguments.output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"Run {record['number']}: {record['result']}, coverage {record['coverage']}, "
          f"measures {sorted(record['measures'])}, {len(record['failed_tests'])} failed tests")


if __name__ == "__main__":
    main()
