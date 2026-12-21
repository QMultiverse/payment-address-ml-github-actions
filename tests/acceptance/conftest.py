"""Acceptance tests (pytest-bdd): the sentences are in features/, the Python behind them in steps/.

Importing the steps here lets every scenario use every step.
The hooks below show each scenario in the Allure report under its feature, with its Given/When/Then steps.
"""
from typing import Any

import allure
import pytest

from tests.acceptance.steps.command_line_steps import *  # noqa: F403
from tests.acceptance.steps.prediction_steps import *  # noqa: F403
from tests.acceptance.steps.quality_steps import *  # noqa: F403

_open_step = pytest.StashKey[Any]()


def pytest_bdd_before_scenario(request: pytest.FixtureRequest, feature: Any, scenario: Any) -> None:
    allure.dynamic.feature(feature.name)
    allure.dynamic.title(scenario.name)


def pytest_bdd_before_step(request: pytest.FixtureRequest, feature: Any, scenario: Any, step: Any,
                           step_func: Any) -> None:
    allure_step = allure.step(f"{step.keyword} {step.name}")
    allure_step.__enter__()
    request.node.stash[_open_step] = allure_step


def pytest_bdd_after_step(request: pytest.FixtureRequest, feature: Any, scenario: Any, step: Any, step_func: Any,
                          step_func_args: dict[str, object]) -> None:
    request.node.stash[_open_step].__exit__(None, None, None)


def pytest_bdd_step_error(request: pytest.FixtureRequest, feature: Any, scenario: Any, step: Any, step_func: Any,
                          step_func_args: dict[str, object], exception: Exception) -> None:
    request.node.stash[_open_step].__exit__(type(exception), exception, exception.__traceback__)
