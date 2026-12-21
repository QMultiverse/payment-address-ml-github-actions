"""Runs every scenario in tests/acceptance/features."""
from pytest_bdd import scenarios

# The whole folder, so a feature file that is added or renamed is picked up without changing this file.
scenarios(".")
