Feature: Predict the countries of the addresses in a file
  Customers can run the command-line program directly, or as a Docker container.

  Background:
    Given a CSV file with these addresses
      | address                                  |
      | 1 RUE DE RIVOLI\n75001 PARIS\nFRANCE     |
      | VIA DEL CORSO 12\n00186 ROMA RM\nITALY   |

  @real_model
  Scenario: The command-line program processes the file
    When the command-line program is run on the file with the reference service "available"
    Then the program succeeds
    And the output file has these results
      | country_code | country_name | verified |
      | FR           | France       | True     |
      | IT           | Italy        | True     |

  Scenario: An unsupported file type is rejected
    Given an XML file instead of a CSV file
    When the command-line program is run on the file with the reference service "available"
    Then the program fails with the message "unsupported file type"
