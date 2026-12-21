"""Predicts the country of an address with the model, and checks it against the reference data."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from address_country.reference import ReferenceData


class CountryModel(Protocol):
    """What the predictor needs from a model. The real one is a scikit-learn pipeline."""

    classes_: Any

    def predict_proba(self, addresses: Sequence[str]) -> Any: ...


@dataclass(frozen=True)
class Prediction:
    address: str
    country_code: str | None  # None when the model is not confident enough
    confidence: float
    country_name: str | None  # from the reference data
    verified: bool  # True when the reference data knows the predicted country


class Predictor:
    def __init__(self, model: CountryModel, reference: ReferenceData | None,
                 min_confidence: float = 0.5) -> None:
        self._model = model
        self._reference = reference
        self._min_confidence = min_confidence

    def predict(self, address: str) -> Prediction:
        return self.predict_many([address])[0]

    def predict_many(self, addresses: Sequence[str]) -> list[Prediction]:
        if not addresses:
            return []
        if any(not address.strip() for address in addresses):
            raise ValueError("an address is empty")
        probabilities = self._model.predict_proba(list(addresses))
        return [self._prediction(address, row) for address, row in zip(addresses, probabilities, strict=True)]

    def _prediction(self, address: str, row: Any) -> Prediction:
        best = max(range(len(row)), key=lambda i: row[i])
        confidence = float(row[best])
        code = str(self._model.classes_[best]) if confidence >= self._min_confidence else None
        name = self._reference.name_of(code) if self._reference and code else None
        return Prediction(address, code, round(confidence, 4), name, name is not None)
