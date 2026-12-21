"""Settings, read from environment variables so that tests and deployments can change them."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

# The open-source REST Countries data file (MPL-2.0). No account or key is needed.
DEFAULT_REFERENCE_URL = (
    "https://gitlab.com/restcountries/restcountries/-/raw/master/src/main/resources/countriesV3.1.json"
)


@dataclass(frozen=True)
class Settings:
    """Where the model and the reference data come from, and how patient the download is."""

    reference_url: str = DEFAULT_REFERENCE_URL
    cache_path: Path = Path.home() / ".address_country" / "countries.json"
    model_path: Path = Path("models") / "model.joblib"
    timeout_seconds: float = 10.0
    retries: int = 2
    backoff_seconds: float = 0.5


def load_settings() -> Settings:
    """Return the settings, with any ADDRESS_COUNTRY_* environment variables applied."""
    defaults = Settings()
    env = os.environ.get
    return Settings(
        reference_url=env("ADDRESS_COUNTRY_REFERENCE_URL", defaults.reference_url),
        cache_path=Path(env("ADDRESS_COUNTRY_CACHE", str(defaults.cache_path))),
        model_path=Path(env("ADDRESS_COUNTRY_MODEL", str(defaults.model_path))),
        timeout_seconds=float(env("ADDRESS_COUNTRY_TIMEOUT", str(defaults.timeout_seconds))),
        retries=int(env("ADDRESS_COUNTRY_RETRIES", str(defaults.retries))),
        backoff_seconds=float(env("ADDRESS_COUNTRY_BACKOFF", str(defaults.backoff_seconds))),
    )
