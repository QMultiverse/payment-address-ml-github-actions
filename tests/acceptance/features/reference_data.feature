Feature: Check predictions against country reference data
  Each predicted country is checked against public country reference data, which is
  downloaded from a web service. When the service has a problem, the country is still
  predicted, but marked as not verified.

  Background:
    Given the address "10 DOWNING STREET\nLONDON SW1A 2AA\nUNITED KINGDOM"

  @smoke
  Scenario: The reference service is available
    Given the reference service is "available"
    When the country is predicted
    Then the country is "GB", verified as "United Kingdom"

  Scenario: The reference service fails once, then recovers
    Given the reference service is "flaky"
    When the country is predicted
    Then the country is "GB", verified as "United Kingdom"
    And the reference service was called 2 times

  Scenario Outline: The reference service has a problem: <problem>
    Given the reference service is "<problem>"
    When the country is predicted
    Then the country is "GB", but not verified

    Examples:
      | problem          |
      | unavailable      |
      | timeout          |
      | connection-reset |
      | not-json         |
      | incomplete       |

  Scenario: A saved copy from an earlier run is used when the service is unavailable
    Given the reference data was downloaded successfully in an earlier run
    And the reference service is "unavailable"
    When the country is predicted
    Then the country is "GB", verified as "United Kingdom"
