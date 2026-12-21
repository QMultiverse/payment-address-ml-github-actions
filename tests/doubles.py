"""Test doubles: stand-ins for the model and the reference service.

FakeModel                 a fake: answers instantly from a few key words, so no training is needed
MockReferenceService      `responses` intercepts web requests inside Python; no network, no Docker
WireMockReferenceService  WireMock, a stand-in web service running in Docker

Both reference-service doubles serve the replies described in wiremock/mappings.
"""
from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from types import TracebackType
from typing import Any

import requests
import responses

MOCK_BASE_URL = "http://reference-service.test"


class FakeModel:
    """Answers like the real model, from key words: FRANCE or PARIS -> FR, GERMANY or BERLIN -> DE, else GB."""

    classes_ = ["DE", "FR", "GB"]

    def __init__(self) -> None:
        self.calls = 0

    def predict_proba(self, addresses: Sequence[str]) -> list[list[float]]:
        self.calls += 1
        return [self._row(address.upper()) for address in addresses]

    @staticmethod
    def _row(address: str) -> list[float]:
        if "FRANCE" in address or "PARIS" in address:
            return [0.05, 0.9, 0.05]
        if "GERMANY" in address or "BERLIN" in address:
            return [0.9, 0.05, 0.05]
        return [0.05, 0.05, 0.9]


class MockReferenceService:
    """Registers each WireMock mapping with `responses`, so the fast profile serves the same replies.

    How WireMock features are copied:
        a delay (fixedDelayMilliseconds)  -> a timeout straight away
        a fault (connection reset)        -> a connection error
        a scenario (fail, then recover)   -> the replies in order, the last one repeating
    """

    def __init__(self, mappings: Path, files: Path) -> None:
        self._mock = responses.RequestsMock(assert_all_requests_are_fired=False)
        self._files = files
        stubs = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(mappings.glob("*.json"))]
        # Scenario steps in order: the "Started" state first.
        stubs.sort(key=lambda stub: stub.get("requiredScenarioState") not in (None, "Started"))
        for stub in stubs:
            self._register(stub)

    def _register(self, stub: dict[str, Any]) -> None:
        url = MOCK_BASE_URL + stub["request"]["urlPath"]
        reply = stub["response"]
        if "fault" in reply:
            self._mock.add(responses.GET, url, body=requests.ConnectionError("connection reset by peer"))
        elif "fixedDelayMilliseconds" in reply:
            self._mock.add(responses.GET, url, body=requests.ReadTimeout("no reply in time"))
        elif "bodyFileName" in reply:
            body = (self._files / reply["bodyFileName"]).read_text(encoding="utf-8")
            self._mock.add(responses.GET, url, body=body, status=reply["status"], content_type="application/json")
        elif "jsonBody" in reply:
            self._mock.add(responses.GET, url, json=reply["jsonBody"], status=reply["status"])
        else:
            self._mock.add(responses.GET, url, body=reply.get("body", ""), status=reply["status"])

    def __enter__(self) -> MockReferenceService:
        self._mock.start()
        return self

    def __exit__(self, kind: type[BaseException] | None, error: BaseException | None,
                 trace: TracebackType | None) -> None:
        self._mock.stop()
        self._mock.reset()

    def url(self, situation: str) -> str:
        return f"{MOCK_BASE_URL}/countries/{situation}.json"

    def calls(self, situation: str) -> int:
        return sum(call.request.url == self.url(situation) for call in self._mock.calls)


class WireMockReferenceService:
    """WireMock in Docker. Its admin API resets the scenarios and counts the requests it received."""

    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    def reset(self) -> None:
        requests.post(f"{self.base_url}/__admin/scenarios/reset", timeout=5).raise_for_status()
        requests.delete(f"{self.base_url}/__admin/requests", timeout=5).raise_for_status()

    def url(self, situation: str) -> str:
        return f"{self.base_url}/countries/{situation}.json"

    def calls(self, situation: str) -> int:
        reply = requests.post(f"{self.base_url}/__admin/requests/count", timeout=5,
                              json={"method": "GET", "url": f"/countries/{situation}.json"})
        reply.raise_for_status()
        return int(reply.json()["count"])
