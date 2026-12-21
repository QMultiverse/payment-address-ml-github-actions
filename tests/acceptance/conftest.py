"""Acceptance tests (pytest-bdd): the sentences are in features/, the Python behind them in steps/.

Importing the steps here lets every scenario use every step.
"""
from tests.acceptance.steps.command_line_steps import *  # noqa: F403
from tests.acceptance.steps.prediction_steps import *  # noqa: F403
from tests.acceptance.steps.quality_steps import *  # noqa: F403
