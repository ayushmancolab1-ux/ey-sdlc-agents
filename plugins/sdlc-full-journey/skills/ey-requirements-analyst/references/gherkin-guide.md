# Gherkin guide for acceptance criteria

Acceptance criteria are examples of behaviour that a tester, a developer and the business all read the same way. Gherkin gives them a fixed shape so they can later become automated tests (Cucumber, SpecFlow/Reqnroll, behave, Playwright BDD, or plain unit tests tagged with the story ID).

## Structure
```gherkin
Feature: Saved cards at checkout
  Returning customers can save a card so that future payments are faster.

  Background:
    Given the customer "Ana Test" is signed in

  Scenario: Card is saved after a successful payment
    Given Ana has no saved cards
    When she pays 25.00 EUR with a valid card and ticks "Save this card"
    Then the payment succeeds
    And her saved cards list shows one card ending "4242"

  Scenario: Expired card is not saved
    Given Ana enters a card that expired last month
    When she ticks "Save this card" and pays
    Then the payment is rejected with the message "This card has expired"
    And no card is saved

  Scenario Outline: Saved card limit
    Given Ana already has <saved> saved cards
    When she pays with a new card and ticks "Save this card"
    Then the save option is <result>

    Examples:
      | saved | result                                         |
      | 4     | accepted                                       |
      | 5     | refused with "You can save up to 5 cards"      |
```

## Rules
1. **One behaviour per scenario, one `When` per scenario.** Two actions mean two scenarios (or the first action becomes a `Given`).
2. **Declarative, not imperative.** Write what the user achieves ("she pays with a saved card"), not UI clicks ("she clicks the button with id pay-btn"). UI detail changes; behaviour doesn't.
3. **Concrete values.** "pays 25.00 EUR" beats "pays an amount". Use `Scenario Outline` with an `Examples` table for boundaries.
4. **Observable outcomes in `Then`.** Something a user or a downstream system can see: a message, a status, a record, an event. Not internal state ("the flag is set in the database") unless the actor is a system.
5. **Third person, present tense,** with named personas that are obviously fictional.
6. **`Background` only for shared preconditions** of every scenario in the file, and keep it short.
7. **Name scenarios after the rule they prove,** so a failing test name says what broke.

## Coverage per story
| Type | Covers | Example |
|---|---|---|
| Happy path | The main success flow | Card is saved after a successful payment |
| Edge case | Boundaries, limits, empty or maximum values, time cut-offs | 5th card accepted, 6th refused |
| Negative case | Invalid input, missing permission, downstream failure | Expired card; payment provider unavailable |
| Permission (if roles differ) | Who may not do it | Guest checkout has no save option |

## Non-functional criteria
Keep NFRs in the NFR table, but when an NFR applies to one story, add a measurable scenario:
```gherkin
  Scenario: Saved cards load quickly
    Given Ana has 5 saved cards
    When she opens the payment step
    Then her saved cards are shown within 1 second at the 95th percentile
```

## Anti-patterns
| Avoid | Why | Prefer |
|---|---|---|
| `Then it works correctly` | Not testable | `Then the order status is "Paid"` |
| `When I click "Next" and fill the form and click "Submit"` | Several actions, UI-coupled | `When she submits a valid address` |
| `Given the database has row id=17` | Implementation detail | `Given an order "ORD-1001" awaiting payment` |
| Scenarios that depend on each other's order | Brittle | Each scenario sets up its own context |
| Hidden rules in the values | Readers miss the rule | State the rule in the scenario name |

## Tagging
Tag scenarios with the story ID so tests and traceability tools can link them: `@STORY-001` above the `Scenario`, or the equivalent tag in the test framework.
