@real_model
Feature: Model quality
  Protects against the model getting worse after a change to the code, data or settings.
  The minimums are in tests/acceptance/data/thresholds.json.

  Scenario: Accuracy on new generated addresses
    Given 150 new generated addresses for each country
    When the model predicts their countries
    Then the overall accuracy is at least the agreed minimum for "generated_addresses"
    And every country's accuracy is at least the agreed minimum for "generated_addresses"

  Scenario: Accuracy on hand-written, real-style addresses
    The model is trained only on generated addresses, so real addresses are harder for it.
    This scenario shows that gap instead of hiding it.

    Given the hand-written addresses in "real_style_addresses.csv"
    When the model predicts their countries
    Then the overall accuracy is at least the agreed minimum for "real_style_addresses"
