"""Predicts the country of every address in a file.

    address-country --input addresses.csv --output results.csv

The input is a CSV file with an "address" column, or a text file with one address per line
(write a line break inside an address as \\n). If the reference data cannot be loaded, the
predictions are still written, marked as not verified.
"""
from __future__ import annotations

import argparse
import csv
import logging
import sys
from pathlib import Path

from address_country.config import load_settings
from address_country.model import load_model
from address_country.predictor import Predictor
from address_country.reference import ReferenceData, ReferenceDataError, load_reference

COLUMNS = ["address", "country_code", "country_name", "confidence", "verified"]
BAD_INPUT = 2

logger = logging.getLogger(__name__)


def read_addresses(path: Path) -> list[str]:
    if path.suffix.lower() == ".csv":
        with path.open(newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            if "address" not in (reader.fieldnames or []):
                raise ValueError(f'{path.name} has no "address" column')
            return [row["address"] for row in reader if row["address"].strip()]
    if path.suffix.lower() == ".txt":
        lines = path.read_text(encoding="utf-8").splitlines()
        return [line.replace("\\n", "\n") for line in lines if line.strip()]
    raise ValueError(f"unsupported file type {path.suffix!r}: use .csv or .txt")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Predict the country of each address in a file.")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    settings = load_settings()

    try:
        addresses = read_addresses(args.input)
    except (OSError, ValueError) as error:
        print(f"Cannot read {args.input}: {error}", file=sys.stderr)
        return BAD_INPUT

    reference: ReferenceData | None
    try:
        reference = load_reference(settings)
    except ReferenceDataError as error:
        logger.warning("Reference data unavailable, results are not verified: %s", error)
        reference = None

    predictions = Predictor(load_model(settings.model_path), reference).predict_many(addresses)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(COLUMNS)
        for p in predictions:
            writer.writerow([p.address, p.country_code or "", p.country_name or "", p.confidence, p.verified])
    print(f"Wrote {len(predictions)} predictions to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
