# The agent team

TradeGuard's order check is a small team: four specialists report in parallel, a Supervisor decides, and a Review
Agent writes the weekly report. **Every number and every rule decision comes from the calculators** (milestone 3);
the agents only explain. A guardrail checks everything an agent says before the trader sees it.

| Agent | Prompt | Its one tool (a calculator) | Reports on |
|---|---|---|---|
| Market Rules | [`market_rules.md`](../tradeguard/agents/prompts/market_rules.md) | `exchange_checks` | Hours, product, lots, price band, F&O ban, margin, expiry day |
| Cost Analyst | [`cost_analyst.md`](../tradeguard/agents/prompts/cost_analyst.md) | `charges` | Round-trip charges, break-even move, charges vs risk |
| Risk Manager | [`risk_manager.md`](../tradeguard/agents/prompts/risk_manager.md) | `risk_checks` | Money at risk, stop-loss, the day's worst case, position size, largest allowed size |
| Behaviour Coach | [`behaviour_coach.md`](../tradeguard/agents/prompts/behaviour_coach.md) | `behaviour_checks` | Revenge trade, cool-down, overtrading |
| Supervisor | [`supervisor.md`](../tradeguard/agents/prompts/supervisor.md) | none: reads the four reports | Clear / Warning / Blocked, one action (Cancel, Resize, OK), the reason in rupees |
| Review | [`review.md`](../tradeguard/agents/prompts/review.md) | `week_summary` | The week's biggest pattern and what it cost |

| News and Events | none (plain code, [`news.py`](../tradeguard/news.py)) | trusted-outlet headlines | Headlines on the stock from trusted outlets only, with source and date, and a heads-up when a headline is an event (results, probe, merger) |

The News and Events agent only runs on a real check on the live service, never on live typing and never offline. It
shows headlines as published, and only from the publishers on the `TRUSTED` list in `news.py` (business press, wire
services, official bodies). It reads the outlets' own news feeds (`OUTLET_FEEDS`, once every ten minutes for all
stocks) plus a search feed filtered to the same trusted publishers; the same story from several outlets is shown once
with the others listed. Headlines that give advice (ratings, targets, "stocks to buy") and price-page listings
are dropped. Its heads-up **never changes the verdict**, which comes from the trader's own rules. The feeds are free
and can fail or be throttled; if no source can be read the agent says so, and one feed failing never hides the others.
To add an outlet, add its feed to `OUTLET_FEEDS` only after opening it and seeing fresh, readable headlines.

Each specialist returns a structured report: agent, area, level, its checks (name, level, message, numbers), a
summary, and whether the summary came from the code or from Claude.

## Two ways to run

- **Offline (default):** each report comes straight from the calculators. No key, no network, same verdicts. This is
  what the tests, the demo and the MCP tools use.
- **With Claude** (`tradeguard-order --ai`, needs `pip install -e ".[ai]"` and `ant auth login` or
  `ANTHROPIC_API_KEY`): each agent calls its calculator tool and writes the explanation; the Supervisor reads all four
  reports. Model `claude-opus-5-5`, with the API's refusal fallback on. If Claude is unavailable, declines or
  answers badly, that agent falls back to the code's report.

## The guardrail (`tradeguard/guardrail.py`)

- A verdict, a check's level and the action can only get **stricter** (OK → Resize → Cancel), never looser.
- A resize can't be larger than the size the trader's rules allow.
- A summary or reason that gives advice ("you should buy…", a target, a prediction), or uses a rupee amount the
  calculators didn't produce, is replaced by the code's own text.
- An agent can only make the trader's rules stricter (`tighten`); only the trader can loosen them.

## The order check screen and the journal

`tradeguard-order` shows the verdict and every check by agent, then asks **Cancel**, **Resize** or **Place anyway**
(a Blocked order needs a typed confirmation). TradeGuard places nothing: the choice, the verdict, the charges and
later the result go into `journal.db`, and placing the order is up to the trader. The website demo
([`site/demo.html`](../site/demo.html)) has the same screen in the browser.

The journal feeds the next check (today's trades, losses and cool-down) and the weekly review (`weekly_review`).
