# Limits and disclaimers

**TradeGuard is a student project. It is not investment advice, and the team is not a SEBI-registered research
analyst or investment adviser. Trading in futures and options carries a high risk of loss: SEBI found that 87.7% of
individual F&O traders lost money in FY26.**

## What TradeGuard never does

| Never | How we make sure |
|---|---|
| **Investment advice.** It doesn't tell anyone what to buy or sell, when, at what price, or which strike. | Every agent prompt forbids it; the guardrail replaces any agent text that reads as advice (`tradeguard/guardrail.py`); `tests/test_guardrail.py` and `tests/test_agents.py` check it. |
| **Stock tips or predictions.** It never says where the market or a stock will go. | Same prompts and guardrail ("will go up", "target price", …). |
| **Auto-trading.** It has no way to place, change or close an order. | No tool touches orders (`tests/test_server.py`); "Place anyway" only writes a journal entry. |
| **Decide for the trader.** "Blocked" is a label: the trader can still place the trade in their broker app. | [ADR 0002](adr/0002-verdicts-warn-never-block.md), [ADR 0004](adr/0004-blocked-is-a-label-not-a-lock.md). |

## Why the trader decides

The trader knows things TradeGuard doesn't: why they are trading, their full portfolio, their taxes, and what the
broker app shows right now. TradeGuard only holds a mirror to the trader's **own** rules and recent behaviour. SEBI's
coming AI guidelines also point to keeping a human in the loop for decisions like this. And a tool that took the
decision away would need order access, which we never take.

## What TradeGuard can get wrong

**The numbers (calculators)**

- **Sample data, not live data.** Prices, the F&O ban list and the sample instruments are made up or old closing
  prices. The price-band check uses the previous close; a real broker uses the live band.
- **Rules change.** Lot sizes, STT rates, expiry days and holidays are fixed in `tradeguard/data/` as of their `as_of`
  date. Only December 2026 holidays are listed. When the exchange changes a rule, the file has to be updated.
- **Estimates, not the broker's figures.** Futures margin is a flat 12% estimate (the broker uses SPAN + exposure).
  Charges assume a typical discount broker and an exit at the entry price. The break-even move is approximate.
- **No stop-loss means an assumption.** Without a usable stop-loss, risk is the full premium for a bought option and
  a 5% move for everything else. The real loss can be bigger.
- **What it isn't told, it can't see.** Trades placed outside TradeGuard aren't in the journal, so the cool-down,
  overtrading and daily-loss checks miss them. Kite read-only data would fix this; it isn't connected yet.
- **Behaviour rules are simple.** "Revenge trade" means 1.3× the day's usual risk inside the cool-down after a loss.
  Real behaviour is more varied; the rule will miss some cases and flag some innocent ones.

**The words (agents)**

- With Claude switched on, an agent can explain a check badly or vaguely. The guardrail stops advice and invented
  rupee amounts, and it can't make a verdict looser, but it can't judge whether an explanation is clear.
- If Claude is unavailable or declines, the agents fall back to the code's own wording, which is plainer.

## Data and privacy

Rules, the journal and the check log stay on the trader's computer (`~/.tradeguard/`). The repository never holds
real account data or keys (`.env` is git-ignored; see [`.env.example`](../.env.example)). With `--ai`, the order
details are sent to the Claude API to write the explanation.
