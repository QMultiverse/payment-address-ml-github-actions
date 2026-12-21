"""The machine-learning model: words and character patterns in the address -> country."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline


def build_model(seed: int = 0) -> Pipeline:
    """Whole words (street types, town names) plus character patterns (postcode shapes, spellings)."""
    features = FeatureUnion([
        ("words", TfidfVectorizer(analyzer="word", token_pattern=r"[A-Z0-9]+", lowercase=False,
                                  sublinear_tf=True)),
        ("characters", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), min_df=2, sublinear_tf=True)),
    ])
    return Pipeline([("features", features),
                     ("classifier", LogisticRegression(max_iter=3000, alpha=0.1, random_state=seed))])


def train_model(addresses: list[str], countries: list[str], seed: int = 0) -> Pipeline:
    return build_model(seed).fit(addresses, countries)


def save_model(model: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, path)


def load_model(path: Path) -> Any:
    if not path.exists():
        raise FileNotFoundError(f"no model at {path}: train one with address-country-train")
    return joblib.load(path)
