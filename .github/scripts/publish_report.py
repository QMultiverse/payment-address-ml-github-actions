"""Adds a new Allure report to the GitHub Pages site and keeps only the most recent runs, like Jenkins' build history.

    python .github/scripts/publish_report.py <site folder> <new report folder> <run number> [--keep 10]
        [--metrics metrics.json --dashboard dashboard.html --keep-history 100]

The site folder (the gh-pages branch) holds:
    index.html      the list of kept runs, newest first, with their results
    runs.json       the same list as data, read and rewritten on every publish
    runs/<number>/  one Allure report per kept run
    history/        Allure's trend data, copied into the next run's results so the charts continue
    dashboard.html  trends across runs, drawn in the browser from data/history.json
    data/history.json  one small record per run (from collect_metrics.py), the last 100 runs

Details of the run come from the environment variables GitHub Actions sets (GITHUB_SHA and others).
"""
from __future__ import annotations

import argparse
import html
import json
import os
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def run_details(report: Path, number: int) -> dict[str, Any]:
    summary = json.loads((report / "widgets" / "summary.json").read_text(encoding="utf-8"))
    counts = summary["statistic"]
    timing = summary.get("time", {})
    server, repository = os.environ.get("GITHUB_SERVER_URL", ""), os.environ.get("GITHUB_REPOSITORY", "")
    sha = os.environ.get("GITHUB_SHA", "")
    return {
        "number": number,
        "started": timing.get("start") or int(datetime.now(UTC).timestamp() * 1000),
        "duration_ms": timing.get("duration", 0),
        "trigger": os.environ.get("GITHUB_EVENT_NAME", "local"),
        "branch": os.environ.get("GITHUB_REF_NAME", ""),
        "commit": sha[:7],
        "commit_url": f"{server}/{repository}/commit/{sha}" if sha else "",
        "run_url": f"{server}/{repository}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
        if "GITHUB_RUN_ID" in os.environ else "",
        **{name: counts.get(name, 0) for name in ("passed", "failed", "broken", "skipped", "total")},
    }


def add_to_history(site: Path, metrics: Path, dashboard: Path, keep: int) -> int:
    """Add this run's measurements to the dashboard's history, keeping the most recent runs."""
    record = json.loads(metrics.read_text(encoding="utf-8"))
    store = site / "data" / "history.json"
    store.parent.mkdir(exist_ok=True)
    history = json.loads(store.read_text(encoding="utf-8")) if store.exists() else []
    history = [run for run in history if run["number"] != record["number"]] + [record]
    history = sorted(history, key=lambda run: int(run["number"]))[-keep:]
    store.write_text(json.dumps(history, indent=1) + "\n", encoding="utf-8")
    shutil.copyfile(dashboard, site / "dashboard.html")
    return len(history)


def publish(site: Path, report: Path, number: int, keep: int) -> list[dict[str, Any]]:
    runs_folder = site / "runs"
    target = runs_folder / str(number)
    if target.exists():  # a re-run of the same workflow run replaces its report
        shutil.rmtree(target)
    shutil.copytree(report, target)

    if (report / "history").is_dir():
        shutil.rmtree(site / "history", ignore_errors=True)
        shutil.copytree(report / "history", site / "history")

    listing = site / "runs.json"
    runs = json.loads(listing.read_text(encoding="utf-8")) if listing.exists() else []
    runs = [run for run in runs if run["number"] != number] + [run_details(report, number)]
    runs.sort(key=lambda run: int(run["number"]), reverse=True)
    runs = runs[:keep]

    kept = {str(run["number"]) for run in runs}
    for folder in runs_folder.iterdir():
        if folder.is_dir() and folder.name not in kept:
            shutil.rmtree(folder)

    listing.write_text(json.dumps(runs, indent=2) + "\n", encoding="utf-8")
    (site / "index.html").write_text(index_page(runs, keep), encoding="utf-8")
    (site / ".nojekyll").touch()  # serve the files as they are, without GitHub's Jekyll step
    return runs


def index_page(runs: list[dict[str, Any]], keep: int) -> str:
    rows = []
    for run in runs:
        problems = int(run["failed"]) + int(run["broken"])
        result = "failed" if problems else "passed"
        started = datetime.fromtimestamp(int(run["started"]) / 1000, UTC).strftime("%d %b %Y %H:%M UTC")
        seconds = int(run["duration_ms"]) / 1000
        commit = html.escape(str(run["commit"]))
        if run["commit_url"]:
            commit = f'<a href="{html.escape(str(run["commit_url"]))}"><code>{commit}</code></a>'
        github = f'<a href="{html.escape(str(run["run_url"]))}">run log</a>' if run["run_url"] else ""
        rows.append(
            f'<tr><td><a href="runs/{run["number"]}/">#{run["number"]}</a></td>'
            f'<td><span class="badge {result}">{result}</span></td>'
            f'<td>{started}</td><td>{html.escape(str(run["trigger"]))}</td><td>{commit}</td>'
            f'<td class="n">{run["passed"]}</td><td class="n">{problems}</td><td class="n">{run["skipped"]}</td>'
            f'<td class="n">{seconds:.0f} s</td><td>{github}</td></tr>'
        )
    latest = f'<p><a class="latest" href="runs/{runs[0]["number"]}/">Open the latest report</a></p>' if runs else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Test reports: payment address country</title>
<style>
  body {{ font-family: system-ui, sans-serif; margin: 2rem auto; max-width: 64rem; padding: 0 1rem; color: #1f2328; }}
  h1 {{ font-size: 1.5rem; margin-bottom: .25rem; }}
  p {{ color: #59636e; }}
  table {{ border-collapse: collapse; width: 100%; font-size: .9rem; }}
  th, td {{ text-align: left; padding: .5rem .6rem; border-bottom: 1px solid #d1d9e0; }}
  th {{ background: #f6f8fa; }}
  td.n, th.n {{ text-align: right; font-variant-numeric: tabular-nums; }}
  a {{ color: #0969da; }}
  .badge {{ padding: .1rem .5rem; border-radius: 1rem; font-weight: 600; font-size: .8rem; }}
  .passed {{ background: #dafbe1; color: #116329; }}
  .failed {{ background: #ffebe9; color: #a40e26; }}
  .latest {{ font-weight: 600; }}
  nav {{ margin: .5rem 0 1rem; }}
</style>
</head>
<body>
<h1>Test reports: payment address country</h1>
<nav><a href="dashboard.html">Dashboard: trends across runs</a></nav>
<p>Allure reports from the pipeline on <code>main</code> (unit tests, integration tests with the real model,
WireMock and the Docker image, and staging checks against the real service): after every merge, every night
and on request. The last {keep} runs are kept; each report's trend charts reach further back.</p>
{latest}
<table>
<thead><tr><th>Run</th><th>Result</th><th>Started</th><th>Trigger</th><th>Commit</th>
<th class="n">Passed</th><th class="n">Failed</th><th class="n">Skipped</th><th class="n">Time</th>
<th>GitHub</th></tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody>
</table>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("site", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("number", type=int)
    parser.add_argument("--keep", type=int, default=10)
    parser.add_argument("--metrics", type=Path, help="this run's record from collect_metrics.py")
    parser.add_argument("--dashboard", type=Path, default=Path(__file__).parent / "dashboard.html")
    parser.add_argument("--keep-history", type=int, default=100)
    arguments = parser.parse_args()
    if arguments.metrics:
        kept = add_to_history(arguments.site, arguments.metrics, arguments.dashboard, arguments.keep_history)
        print(f"Dashboard history: {kept} runs")
    runs = publish(arguments.site, arguments.report, arguments.number, arguments.keep)
    print(f"Published run {arguments.number}; keeping runs {', '.join(str(run['number']) for run in runs)}")


if __name__ == "__main__":
    main()
