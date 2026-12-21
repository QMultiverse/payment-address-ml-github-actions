"""Generates labelled payment addresses with Faker. No real or personal data is used."""
from __future__ import annotations

import random

from faker import Faker

# Country code -> Faker locale that writes addresses the way that country does.
LOCALES = {
    "GB": "en_GB", "FR": "fr_FR", "DE": "de_DE", "IT": "it_IT",
    "ES": "es_ES", "NL": "nl_NL", "US": "en_US", "CA": "en_CA",
}


def generate_addresses(per_country: int, seed: int, country_names: dict[str, list[str]] | None = None,
                       ) -> tuple[list[str], list[str]]:
    """Return upper-case addresses and their country codes.

    About half start with a person's name and about half end with a country name or alias.
    """
    chooser = random.Random(seed)
    addresses: list[str] = []
    countries: list[str] = []
    for index, (code, locale) in enumerate(sorted(LOCALES.items())):
        fake = Faker(locale)
        fake.seed_instance(seed * 100 + index)
        names = (country_names or {}).get(code, [])
        for _ in range(per_country):
            lines = fake.address().split("\n")
            if chooser.random() < 0.5:
                lines.insert(0, fake.name())
            if names and chooser.random() < 0.5:
                lines.append(chooser.choice(names))
            addresses.append("\n".join(lines).upper())
            countries.append(code)
    return addresses, countries
