"""Trains the model on generated addresses and saves it: address-country-train --output models/model.joblib"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from address_country.model import save_model, train_model
from address_country.training_data import LOCALES, generate_addresses


def country_names(snapshot: Path) -> dict[str, list[str]]:
    """Country names and aliases from a saved copy of the reference data, used in the training addresses."""
    names: dict[str, list[str]] = {}
    for entry in json.loads(snapshot.read_text(encoding="utf-8")):
        if entry["cca2"] in LOCALES:
            names[entry["cca2"]] = [entry["name"]["common"], *entry.get("altSpellings", [])]
    return names


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("models/model.joblib"))
    parser.add_argument("--countries", type=Path, default=Path("data/countries_snapshot.json"))
    parser.add_argument("--per-country", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args(argv)

    start = time.perf_counter()
    addresses, countries = generate_addresses(args.per_country, args.seed, country_names(args.countries))
    save_model(train_model(addresses, countries, args.seed), args.output)
    print(f"Trained on {len(addresses)} addresses in {time.perf_counter() - start:.1f} s -> {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
