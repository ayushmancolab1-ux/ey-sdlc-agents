# Contributing-factor analysis guide

## Blameless language
| Avoid | Write instead |
|---|---|
| "Engineer X ran the wrong command" | "The on-call engineer ran `<cmd>` against production; the tool gave no environment prompt" |
| "Human error" | The condition that made the error easy: missing guardrail, confusing UI, unclear runbook, fatigue |
| "Should have known" | "The information was in <place>, which wasn't part of the on-call workflow" |
| "Failed to test" | "The test suite had no case for <condition>, and review didn't require one" |

## 5 whys
Start from the user-visible impact, ask "why?" and answer with a fact supported by evidence. Branch when there is more than one answer. Stop when the answer is something the team can change.

Example:
1. Why did checkout fail? The payment service timed out on every request.
2. Why? Its database connection pool was exhausted.
3. Why? A new query held connections for 30 s under peak load.
   - 3b. Why wasn't it caught? The load test used a dataset 100x smaller than production.
4. Why did it reach production? Canary analysis watched error rate only, and timeouts were retried until they succeeded slowly.
5. Why? Latency isn't a rollback trigger in the deployment template.

Actions follow from branches 3, 3b and 5, not only from the last line.

## Factor categories
Check each category; most incidents have factors in several.

| Category | Questions |
|---|---|
| Technical | What failed? What made the failure possible or bigger (no timeout, no limit, single point of failure)? |
| Change | Which deploy, config or flag change was involved? Did review and testing have a chance to catch it? |
| Detection | How long until we knew? Did an alert fire, or did a customer tell us? Was the alert actionable? |
| Response | Did the runbook exist and help? Were access, tools and escalation paths ready? |
| Recovery | Why did mitigation take as long as it did? Was rollback available and rehearsed? |
| Organisational | Ownership gaps, competing priorities, handoffs, staffing, knowledge held by one person |

## Good actions
- **Specific:** "Add p95 latency > baseline + 20% to the canary analysis template", not "improve canary".
- **Verifiable:** someone can show it is done.
- **Owned:** one owner role, one due date, one ticket.
- **Prioritised:** P1 prevents recurrence of this impact; P2 reduces detection or recovery time; P3 general hardening.
- **Balanced:** at least one action each for prevention, detection and response where the analysis supports it.
- Avoid actions that rely on people trying harder ("be more careful", "remember to check"). Replace them with a check, a guardrail or automation.
