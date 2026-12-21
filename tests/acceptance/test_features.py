"""Runs every scenario in tests/acceptance/features."""
from pytest_bdd import scenarios

scenarios("reference_data.feature", "prediction.feature", "model_quality.feature", "command_line.feature")
