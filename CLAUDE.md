# Notes for Claude Code

## Purpose
A deliberately small showcase project, owned by the user, to demonstrate GitHub Actions, CI/CD,
pytest, pytest-bdd and mocking (including WireMock and Docker) for their CV and interviews.
Keep the product thin; the effort goes into the testing and the pipeline.

It is separate from the user's main project (an ISO 20022 address-structuring model published by
Swift, kept local only because of its licence). Never copy code, data or the Swift name from it.

## Decisions already made (built and tested on 21 December 2026)
- Product: `src/address_country` - scikit-learn model (word + character TF-IDF, logistic regression)
  trained on Faker addresses for 8 countries; checks predictions against REST Countries data
  downloaded from GitLab (the restcountries.com API now needs an account and key, so it is not used).
  Two entry points: Python library and command line (also as a Docker image). No web API (FastAPI
  was considered and rejected as unnecessary).
- Test profiles via `TEST_PROFILE`: `fast` (fake model + `responses`; pull requests) and `full`
  (real model + WireMock + Docker image; main, nightly, manual). `responses` is built from the
  WireMock mapping files so both serve identical replies.
- Markers: unit/integration/acceptance (from the folder), real_model, docker, live, smoke.
  Warnings are errors; junit_family is xunit1 so measured accuracy goes into junit.xml.
- Quality minimums in `tests/acceptance/data/thresholds.json`, set just below measured results.

## Results when handed over
- fast: 59 passed, 18 skipped, ~7 s; full: 76 passed, 1 skipped (live), ~50 s; live check passed.
- Coverage: 89% fast, 99% full (branch). ruff, mypy (strict) and actionlint clean.
- Deliberately broken code was caught (retry logic: 5 failures; verification: 9 failures).

## Status and next steps
- Local Git repository only, no remote, nothing committed. The user creates the GitHub repository
  and does the first push themselves.
- Not yet proven on GitHub: the two workflows have only been checked with actionlint. Expect small
  fixes after the first runs.
- Ideas the user may want next: branch protection with required checks, Docker layer caching,
  pushing the image to GitHub Container Registry, a release workflow on version tags, reports on
  GitHub Pages, Dependabot, CodeQL, pre-commit.

## Working here (Windows)
- Use `.venv\Scripts\python.exe -m ...`. Docker Desktop must be running for the full profile.
- The computer has limited free memory; don't run heavy jobs in parallel.
- WireMock listens on http://localhost:8089 (port 8080 is used by another project's container).
