@real_model
Feature: Predict the country of a payment address
  The real model predicts the country from the words and character patterns in the address.

  Scenario Outline: A typical address from <country>
    Given the address "<address>"
    And the reference service is "available"
    When the country is predicted
    Then the country is "<code>", verified as "<country>"

    Examples:
      | country        | code | address                                         |
      | France         | FR   | 1 RUE DE RIVOLI\n75001 PARIS\nFRANCE            |
      | United Kingdom | GB   | 10 DOWNING STREET\nLONDON SW1A 2AA\nUK          |
      | Germany        | DE   | UNTER DEN LINDEN 77\n10117 BERLIN\nGERMANY      |
      | Italy          | IT   | VIA DEL CORSO 12\n00186 ROMA RM\nITALY          |
      | Spain          | ES   | CALLE MAYOR 5\n28013 MADRID\nSPAIN              |
      | Netherlands    | NL   | DAMRAK 1\n1012 LG AMSTERDAM\nNETHERLANDS        |
      | United States  | US   | 350 FIFTH AVENUE\nNEW YORK, NY 10118\nUSA       |
      | Canada         | CA   | 100 QUEEN ST W\nTORONTO ON M5H 2N2\nCANADA      |
