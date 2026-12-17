# The rules engine owns every number

_From the parallel run in PR #37. On `main` this is enforced by `tradeguard/engine.py` and the server's instructions to Claude._

Every number shown to the Trader (maximum loss, % of capital at risk, margin used, Rules broken) is calculated by the Python rules engine. The AI explains the result in plain language but never calculates, rounds or quotes a number the engine did not produce.

We chose this over letting the AI do arithmetic because a wrong number in a risk check is worse than no check, and because it keeps every Verdict testable and explainable. It is hard to reverse: prompts, tests and the check log all assume it.

## Consequences

- The agent receives numbers from the engine as tool results and may only repeat them.
- A Verdict is never changed by the AI.
