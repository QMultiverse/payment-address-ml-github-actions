# Payment address country: ML testing with GitHub Actions

A small machine-learning product, used to show test automation and CI/CD practice:
pytest, pytest-bdd, mocking, WireMock, Docker and GitHub Actions.

## The product

`address-country` predicts the country of a payment address and checks it against public
country reference data.

1. **Predict:** a scikit-learn model reads the words and character patterns in the address
   (street words, postcode shapes, country names) and returns a country with a confidence score.
2. **Check:** the country is looked up in reference data downloaded from a web service (the
   open-source REST Countries data). Temporary problems are retried; if the download fails,
   the last good copy is used; if there is none, the prediction is still returned, marked
   *not verified*.

It can be used two ways:

```python
from address_country import Predictor             # as a library
```
```
address-country --input addresses.csv --output results.csv                 # on the command line
docker run --rm -v "$PWD:/data" address-country:local --input /data/in.csv --output /data/out.csv
```

The model is trained only on addresses generated with Faker; no real or personal data is used.

## Tests

| Level | Tool | What it checks |
|---|---|---|
| Unit (`tests/unit`) | pytest | One piece of code; the model, the web service and settings are mocked |
| Integration (`tests/integration`) | pytest | The download against a web service in every failure situation; training and loading the real model |
| Acceptance (`tests/acceptance`) | pytest-bdd | The product as users see it: predictions, reference-data problems, model quality, the command line and the Docker image |

### Two test profiles

The environment variable `TEST_PROFILE` decides how real the run is.

| | `fast` (default) | `full` |
|---|---|---|
| Model | A fake, from `tests/doubles.py` | The real model, trained at the start of the run |
| Reference service | Mocked in Python with `responses` | WireMock, running in Docker |
| Docker image | Not used | Built and run on a file |
| Used by | Every pull request | Every merge to `main`, nightly, on request |
| Time | Seconds | About a minute |

Tests that only make sense with the real model or Docker are marked `real_model` or `docker`
and are skipped in the fast profile, with the reason shown.

The `responses` mock is built from the same files as WireMock (`wiremock/mappings`), so the
fast and full runs serve identical replies: available, fails once then recovers, unavailable,
timeout, connection reset, not found, not JSON, incomplete data.

### Mocking tools and where they are used

| Tool | Used for |
|---|---|
| `pytest-mock` (`mocker`) | Mock model and mock functions, checking how they were called |
| `monkeypatch` | Environment variables for one test |
| `responses` | Web replies inside Python, including errors and timeouts |
| WireMock | A stand-in web service in Docker, including real delays and dropped connections |
| `FakeModel` | A simple working stand-in for the model |

## Running it

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"

pytest                                   # fast profile
ruff check .
mypy

# full profile (needs Docker Desktop running)
docker compose up -d --wait wiremock
docker compose --profile app build app
$env:TEST_PROFILE = "full"; pytest
docker compose down
```

Reports: add `--junitxml=results/junit.xml --html=results/report.html --self-contained-html --cov`.
For an Allure report, add `--alluredir=results/allure-results`, then (with Java and the
[Allure command line](https://allurereport.org/docs/install/)) run `allure serve results/allure-results`.

## GitHub Actions

Two workflows: fast checks that gate every pull request, and a staged delivery pipeline for `main`.

| Workflow | When | What |
|---|---|---|
| `pull-request.yml` | Every pull request and branch push | Lint, type check, fast profile on Python 3.12 and 3.13, coverage of at least 85%. Required to pass before merging (ruleset on `main`) |
| `full-tests.yml` (*Pipeline*) | Merges to `main`, nightly at 02:00 UTC, on request | The stages below |

```
1. Build and check  ->  2. Unit tests  ->  3. Integration tests  ->  4. Staging checks  ->  5. Release
   lint, mypy,          dev                 test                     staging                 production
   Docker image         tests/unit          real model, WireMock,    the image against       approval, then the image
   built once                               the image                the real service        pushed to GitHub
                                                                                             Container Registry
                         \_____________________ one Allure report, published to GitHub Pages __________/
```

- Each stage runs only if the one before it passed, and every stage tests the same image built in stage 1.
- Stages run in GitHub Environments (`dev`, `test`, `staging`, `production`), listed under *Deployments* on the
  repository's home page. `production` needs an approval, so nothing is released without a person deciding.
- The nightly run goes up to staging; it checks that `main` is still healthy but does not release.
- Shared set-up steps are a composite action: `.github/actions/setup-python-project`.

Each run shows a summary on its GitHub page, including the measured model accuracy.

### Test reports on GitHub Pages

Every pipeline run on `main` publishes an [Allure](https://allurereport.org/) report to GitHub Pages:
**https://qmultiverse.github.io/payment-address-ml-github-actions/**

- The page lists the last 10 runs, newest first, with their results; older reports are removed, like Jenkins'
  build history. Each report's trend charts (results, durations, flaky tests) reach further back.
- Acceptance scenarios appear under their feature, with each Given/When/Then step; the measured accuracy is shown
  on the model-quality scenarios.
- The reports live on the `gh-pages` branch, rewritten as a single commit on every publish
  (`.github/scripts/publish_report.py`), so old reports do not build up in the repository.
- Pull requests and other branches do not publish; their reports are downloadable from the run's page.

### Dashboard: trends across runs

**https://qmultiverse.github.io/payment-address-ml-github-actions/dashboard.html**

- Latest figures: last result, pass rate over the last 20 runs, model accuracy against its minimums, coverage and
  pipeline time.
- Charts over the last 100 runs: run results, **model accuracy against the agreed minimums**, combined coverage of the
  unit and integration stages, and time per stage. Each has hover details and a table view, and works in light and
  dark mode (`?theme=light` or `?theme=dark` to override); selecting a run opens its report.
- A table of failing tests, and which have passed again since (possibly flaky).
- Each pipeline run adds one small record to `data/history.json` on the `gh-pages` branch
  (`.github/scripts/collect_metrics.py`); the page (`.github/scripts/dashboard.html`) draws the charts in the browser,
  with no libraries.

## Data and credits

See [NOTICE.md](NOTICE.md).
