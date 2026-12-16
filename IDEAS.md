# Ideas and decisions

This file is the running list of what we might build into TradeGuard, what we've ruled out, and what we still need to find out. Add new ideas at the bottom of the backlog and move them up when the group agrees.

## Chosen idea

**TradeGuard: an AI trading copilot for retail traders in India.** It checks a planned trade against the trader's own risk rules, flags risky behaviour, and leaves the final decision to the trader.

## Feature backlog

| # | Idea | What it does | Priority |
| --- | --- | --- | --- |
| 1 | Pre-trade check | Max loss, % of capital at risk, rules broken, all for a trade the user describes | MVP |
| 2 | Personal rule set | User sets limits such as 2% risk per trade, 3 trades a day, no options in the last hour before expiry | MVP |
| 3 | Revenge-trade alert | Flags a new trade straight after consecutive losses, or size doubled after a loss | MVP |
| 4 | Trade journal | Logs every trade with the reason the trader gave | MVP |
| 5 | Weekly review | Plain-language summary of where money was lost and which rule would have saved it | Next |
| 6 | Practice mode | Paper-trade or backtest an idea before real money goes in | Next |
| 7 | Daily loss lock | After a self-set daily loss limit is hit, every further check comes back "Breaks a rule" for the rest of the day | Next |
| 8 | Event warnings | Warns when results, an expiry or a big data release falls inside the trade's holding period | Next |
| 9 | Cost explainer | Shows brokerage, taxes and option time decay as rupees lost per day | Later |
| 10 | Telegram bot | Run the check from a phone chat | Later |
| 11 | Broker white-label | Version a broker can embed in its own app | Later |
| 12 | Hindi and regional languages | Checks and reviews in the trader's own language | Later |
| 13 | Overtrading heads-up | A Warning on the last allowed trade of the day, before the limit is hit (from PR #37) | Next |
| 14 | Revenge trade by size | Also warn when a trade is bigger than the last losing trade (from PR #37) | Next |
| 15 | Expiry impulse alert | Warn about buying options close to expiry without a stated reason (from PR #37) | Next |
| 16 | Verdict card | Pick a layout from `docs/prototype/verdict-card.html` for a future app or Telegram front end (from PR #37) | Later |

## Ideas we ruled out

| Idea | Why we dropped it |
| --- | --- |
| Buy/sell signal or tip bot | Only SEBI-registered research analysts may give recommendations, and SEBI treats algorithm-generated calls as recommendations. Most tip tools also fail to beat the market. |
| Fully automatic order placement | Kite MCP is read-only. Automated API trading also falls under SEBI's retail algo framework, which brings registration and broker duties. We'd rather keep a human in the loop. |
| Another strategy builder or backtester | Streak, Tradetron and AlgoTest already do this well. Building one would not solve the discipline problem. |

## Open questions

- [ ] Can the rules engine work from manually entered trades if a group member has no Zerodha account?
- [ ] Which front end can we finish in the course timeline: Streamlit or Telegram?
- [ ] What default rules should a new user start with?
- [ ] Would a broker actually pay? We plan to ask 2–3 people who work at or with brokers.
- [ ] Where exactly is the legal line between "checking the user's own trade" and "giving advice"? This needs a quick check with the instructor or a legal source.

## Decision log

| Date | Decision |
| --- | --- |
| 2026-12-11 | Locked the idea: TradeGuard, a guardrail rather than a tip service |
| 2026-12-11 | Agent access is read-only; the human places every order |
