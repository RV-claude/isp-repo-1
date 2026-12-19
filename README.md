# TradeGuard

**An AI trading copilot that checks every trade against the trader's own risk rules, before they place it.**

TradeGuard is our group's agent for the Agentic AI course (finance domain). Retail traders in India tell it the trade they plan to make. TradeGuard reads their account in read-only mode and runs the numbers. It flags rules the trade breaks and risky habits like revenge trading. The trader always makes the final decision.

> **Status:** Version 1 works: the pre-trade check, your own rule set and the revenge-trade alert, inside the Claude desktop app with sample or typed-in trades. Kite MCP comes in v2. Sections marked *(planned)* describe what we intend to build.

**Project links**

- **Presentation:** [TradeGuard slides](#) *(TODO: replace `#` with the link to our deck)*
- **Plan and progress:** [milestones](https://github.com/ispclaude25-ux/repo-3/milestones) and [issues](https://github.com/ispclaude25-ux/repo-3/issues)
- **Feature backlog and decisions:** [IDEAS.md](IDEAS.md)

---

## The problem

All sources on this page, plus the rest of our verified research, are listed in [docs/research.md](docs/research.md).

Most retail derivatives traders in India lose money, and they keep losing year after year.

| Fact | Figure | Source |
| --- | --- | --- |
| Individual F&O traders who lost money in FY26 | 87.7% | [SEBI study via Business Today](https://www.businesstoday.in/personal-finance/story/87-7-of-fo-traders-lost-money-in-fy26-despite-sebi-curbs-why-retail-investors-keep-losing-567419-2026-11-14) |
| Aggregate net loss of individual traders, FY26 | ₹91,685 crore | [Moneylife](https://www.moneylife.in/article/92-percentage-of-aggregate-losses-incurred-by-individuals-are-from-options-trading-sebi-study/81429.html) |
| Individuals active in equity derivatives, FY26 | 78.6 lakh | [Business Today](https://www.businesstoday.in/personal-finance/story/87-7-of-fo-traders-lost-money-in-fy26-despite-sebi-curbs-why-retail-investors-keep-losing-567419-2026-11-14) |
| Traders active FY22–FY26 who lost money every year | 65.6% | [Business Today](https://www.businesstoday.in/personal-finance/story/87-7-of-fo-traders-lost-money-in-fy26-despite-sebi-curbs-why-retail-investors-keep-losing-567419-2026-11-14) |

Our view is that traders don't lose for lack of tools or data. They lose discipline at the moment of the trade, and today nothing sits with them at that moment.

## What TradeGuard does

1. **Pre-trade check.** The trader types the trade they plan to make. The agent pulls margin, positions and price. It shows the maximum loss, the share of capital at risk, and which of the trader's own rules the trade breaks.
2. **Behaviour alerts.** It flags revenge trading and overtrading, for example a fourth trade after three losses in a day, doubling size after a loss, or impulse buys of options close to expiry.
3. **Journal and weekly review.** It logs each trade with the reason the trader gave. Each week it writes a plain-language review: where money was lost, and which rule would have saved it.
4. **Practice mode.** It runs an idea on paper or on past data before any real money goes in.

## What TradeGuard does not do

These limits are deliberate design choices.

- **No buy/sell tips.** Only SEBI-registered research analysts and investment advisers may give recommendations. SEBI has [treated algorithm-generated calls as research recommendations](https://www.moneylife.in/article/research-analyst-registrations-of-prerna-sharma-and-priyanka-yadav-cancelled-by-sebi-over-serious-regulatory-lapses/81628.html). TradeGuard only checks the trader's own idea.
- **No order placement.** The agent's account access is [read-only through Kite MCP](https://zerodha.com/products/mcp/). The trader places every order.
- **No black box.** Every warning names the rule it applied and the numbers behind it, and every check is logged.

## How it works *(planned)*

```mermaid
flowchart LR
    A[Trader asks:<br/>"Can I buy 2 lots of a NIFTY call?"] --> B[Claude agent<br/>plans the check]
    B --> C[Kite MCP<br/>read-only: positions,<br/>margins, quotes]
    B --> D[Rules engine<br/>Python]
    B --> E[Trade journal<br/>SQLite]
    C --> F[Verdict card:<br/>OK / Warning / Breaks a rule<br/>+ the numbers]
    D --> F
    E --> F
    F --> G[Trader decides]
```

**Example.** A trader asks about a new trade after three losing trades that day. TradeGuard shows the maximum loss as a share of capital and flags the revenge-trading pattern. It also points out that the trade breaks the trader's own 2%-per-trade rule. The trader decides whether to go ahead.

## Tech stack *(planned)*

| Part | Choice |
| --- | --- |
| Agent | Claude (Pro) |
| Account and market data | Zerodha Kite MCP (read-only) |
| Risk rules | Python rules engine |
| Closed trades and check log | SQLite |
| Front end | The Claude desktop app (v1); Streamlit or Telegram later |

## Repository layout

```
├── README.md · IDEAS.md · GLOSSARY.md · CLAUDE.md
├── tradeguard/
│   ├── engine.py       # rules engine: every number and rule, pure Python
│   ├── service.py      # trader operations: rule set, closed trades, check log
│   ├── server.py       # MCP server that the Claude app talks to
│   ├── demo.py         # prints verdicts for the sample trades
│   └── sample_trades.json   # made-up trades with expected verdicts
├── tests/              # tests at the two seams in docs/grilling.md
└── docs/               # research, compliance, grilling, ADRs
```

## Getting started

TradeGuard v1 runs inside the Claude desktop app as a local MCP server ([ADR 0001](docs/adr/0001-agent-runs-inside-claude-as-mcp-server.md)).

1. Install Python 3.11 or newer, then from this folder:

   ```bash
   python -m venv .venv
   .venv/bin/pip install -e ".[dev]"     # Windows: .venv\Scripts\pip install -e ".[dev]"
   .venv/bin/pytest                      # all tests should pass
   ```

2. In the Claude desktop app open **Settings → Developer → Edit Config** and add TradeGuard to `claude_desktop_config.json`, using the full path to this folder:

   ```json
   {
     "mcpServers": {
       "tradeguard": {
         "command": "/full/path/to/repo-3/.venv/bin/tradeguard-server"
       }
     }
   }
   ```

   On Windows, use the path to `.venv\Scripts\tradeguard-server.exe` and write each `\` as `\\` inside the JSON.

3. Restart Claude. Ask it: *"I'm planning to buy 75 NIFTY 24000 CE at 120 with a stop-loss at 90. Check it."*

### Run the live web service

```bash
pip install -e ".[dev]"
tradeguard-web          # http://localhost:8080 serves the website and the JSON API
```

It checks orders against NSE contract data (lot sizes, price bands, F&O bans, expiries), keeps each trader's rules and journal in SQLite, and runs the agent team. Numbers always come from Python. Set `ANTHROPIC_API_KEY` on the host to let the agents word their findings with AI; without it they use the engine's own wording. See [docs/deploy.md](docs/deploy.md).

### Try it without Claude

`.venv/bin/tradeguard-demo` runs eight made-up sample trades (in `tradeguard/sample_trades.json`) through the rules and prints each verdict.

### What you can ask Claude

- "Show my rules." / "Set my capital to ₹3,00,000 and my limit to 3 trades a day."
- "I'm planning to buy 35 BANKNIFTY 52000 PE at 300, stop-loss 200. Check it."
- "I just closed a trade for a loss of ₹800." (TradeGuard uses this for the daily limits and the revenge-trade alert.)
- "Show my check log."

TradeGuard keeps your rule set, closed trades and check log in `~/.tradeguard/` (change it with the `TRADEGUARD_DATA_DIR` environment variable). Nothing is sent anywhere else.

## Roadmap

The detailed plan is tracked as [GitHub milestones](https://github.com/ispclaude25-ux/repo-3/milestones).

- [ ] **1. Rules engine on sample trades.** Max loss, % of capital, rule checks, tested on a CSV of sample trades.
- [ ] **2. Connect Kite MCP (read-only).** Live positions, margins and quotes feed the rules engine.
- [ ] **3. Journal and weekly review.** Log trades, detect behaviour patterns, generate the weekly summary.
- [ ] **4. Demo on paper trades.** End-to-end demo for the final presentation.

## Why this, why now

- **Who else solves it?** Streak, Tradetron, AlgoTest and Sensibull help people build strategies and trade more. None of them checks the trader's behaviour at the moment of the trade.
- **Who would pay?** Brokers would pay first, because traders who blow up their accounts close them. Our rough estimate is ₹20–50 per active user per month as a white-label product. Traders themselves could pay a small Pro subscription, roughly ₹299 a month. Both prices are our assumptions and still need testing.
- **Why now?** SEBI's [retail algo framework](https://www.business-standard.com/markets/news/sebi-extends-retail-algo-trading-framework-rollout-to-2026-125093000956_1.html) has applied to all brokers since 1 April 2026. [Kite MCP](https://zerodha.com/products/mcp/) lets AI assistants read a trading account. SEBI has also said its upcoming [AI guidelines](https://yourstory.com/2026/11/sebi-issue-ai-usage-guidelines-investor-protection) will keep a human in the loop.

## Team

| Name | Role | GitHub |
| --- | --- | --- |
| [Name] | [Role] | [@handle] |
| [Name] | [Role] | [@handle] |
| [Name] | [Role] | [@handle] |

## Disclaimer

TradeGuard is a student project built for learning. It is not investment advice, and it is not a SEBI-registered research analyst or investment adviser. Trading in derivatives carries a high risk of loss.
