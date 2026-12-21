"""Country reference data: downloaded from a web service, checked, and kept as a local copy.

Temporary problems (no connection, a timeout, a 5xx server error) are retried with a growing pause.
Permanent problems (a 4xx error, data that is not valid) are not retried. When the download fails,
the last good local copy is used if there is one.
"""
from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests

from address_country.config import Settings

logger = logging.getLogger(__name__)

# Fewer countries than this means the reply is incomplete, not just a short list.
MINIMUM_COUNTRIES = 100


class ReferenceDataError(Exception):
    """The reference data could not be downloaded, or what came back is not valid."""


@dataclass(frozen=True)
class Country:
    code: str
    name: str
    aliases: tuple[str, ...] = ()


@dataclass(frozen=True)
class ReferenceData:
    countries: dict[str, Country]
    source: str  # "service" or "saved copy"

    def name_of(self, code: str) -> str | None:
        country = self.countries.get(code)
        return country.name if country else None


def parse_countries(payload: Any) -> dict[str, Country]:
    """Turn the service's JSON into countries, or raise ReferenceDataError if it is not valid."""
    if not isinstance(payload, list):
        raise ReferenceDataError(f"expected a list of countries, got {type(payload).__name__}")
    countries: dict[str, Country] = {}
    for entry in payload:
        try:
            code, name = entry["cca2"], entry["name"]["common"]
        except (KeyError, TypeError):
            continue  # one odd entry is skipped; too few good ones is caught below
        if isinstance(code, str) and len(code) == 2 and code.isalpha() and isinstance(name, str):
            aliases = tuple(a for a in entry.get("altSpellings", []) if isinstance(a, str))
            countries[code.upper()] = Country(code.upper(), name, aliases)
    if len(countries) < MINIMUM_COUNTRIES:
        raise ReferenceDataError(f"only {len(countries)} valid countries in the reply, expected at least "
                                 f"{MINIMUM_COUNTRIES}")
    return countries


def download_countries(url: str, timeout: float, retries: int, backoff: float,
                       sleep: Callable[[float], None] = time.sleep) -> dict[str, Country]:
    """Download and check the reference data, retrying temporary problems up to `retries` times."""
    problem = "no attempt made"
    for attempt in range(retries + 1):
        if attempt:
            sleep(backoff * 2 ** (attempt - 1))
        try:
            response = requests.get(url, timeout=timeout)
        except (requests.ConnectionError, requests.Timeout) as error:
            problem = f"{type(error).__name__}"
            logger.warning("Reference data attempt %d failed: %s", attempt + 1, problem)
            continue
        if response.status_code >= 500:
            problem = f"server error {response.status_code}"
            logger.warning("Reference data attempt %d failed: %s", attempt + 1, problem)
            continue
        if response.status_code != 200:
            raise ReferenceDataError(f"the service refused the request: HTTP {response.status_code}")
        try:
            payload = response.json()
        except ValueError as error:
            raise ReferenceDataError("the reply is not valid JSON") from error
        return parse_countries(payload)
    raise ReferenceDataError(f"the service did not respond after {retries + 1} attempts ({problem})")


def save_copy(countries: dict[str, Country], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [{"cca2": c.code, "name": {"common": c.name}, "altSpellings": list(c.aliases)}
            for c in countries.values()]
    path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")


def load_reference(settings: Settings) -> ReferenceData:
    """Download the reference data and save a copy; if that fails, use the last good copy."""
    try:
        countries = download_countries(settings.reference_url, settings.timeout_seconds,
                                       settings.retries, settings.backoff_seconds)
    except ReferenceDataError as error:
        if not settings.cache_path.exists():
            raise
        logger.warning("Using the saved copy of the reference data: %s", error)
        saved = json.loads(settings.cache_path.read_text(encoding="utf-8"))
        return ReferenceData(parse_countries(saved), "saved copy")
    save_copy(countries, settings.cache_path)
    return ReferenceData(countries, "service")
