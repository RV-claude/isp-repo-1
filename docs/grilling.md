# Grilling session: TradeGuard v1

Stage 2 of Matt Pocock's procedure (`/grill-with-docs`). The agent asked questions in rounds. Each question shows the recommended answer and the decision the group took.

> **How the decisions were taken:** the group told the agent to go ahead with its recommended answers. Every decision below is open to change: edit this file, and update `GLOSSARY.md`, the ADRs and the spec issue to match.

## Setup (`/setup-matt-pocock-skills`)

| # | Question | Decision |
| --- | --- | --- |
| S1 | Where do specs and tickets live? | GitHub Issues in this repo |
| S2 | Triage labels? | The five defaults |
| S3 | Agent instructions file? | Create `CLAUDE.md` |

## Round 1: scope and shape

| # | Question | Decision |
| --- | --- | --- |
| Q1 | What does v1 include? | Only the three MVP features: **pre-trade check**, **personal rule set**, **revenge-trade alert**. Plus a minimal log of checks. Journal reviews, practice mode etc. come later. |
| Q2 | Where does trade data come from in v1? | The trader types the planned trade, and logs closed trades by hand. Kite MCP (read-only) comes in v2. This also works for group members without a Zerodha account. |
| Q3 | How does the agent run? | **Inside the Claude app.** Our rules engine is a local MCP server. Claude talks to the trader, calls our tools for every number, and explains the verdict. Works with Claude Pro, no paid API key. See [ADR 0001](adr/0001-agent-runs-inside-claude-as-mcp-server.md). |
| Q4 | Which trades does v1 support? | Index F&O only: **buying options** and **index futures**. No option selling, no stocks. |
| Q5 | Does "Breaks a rule" block the trade? | **No. Warn only.** The trader always decides. See [ADR 0002](adr/0002-verdicts-warn-never-block.md). |
| Q6 | Default rules for a new trader? | 2% of capital at risk per trade · 3 trades a day · daily loss limit 5% of capital · revenge-trade window 30 minutes after 2 losses in a row · stop-loss required for futures. The trader can change them. |
| Q7 | How many traders use one copy? | One trader, one rule set, on their own computer. No login. |

## Round 2: the numbers and the data

These questions opened up once Round 1 was settled.

| # | Question | Decision |
| --- | --- | --- |
| Q8 | Where does "capital" come from? | The trader enters it in their rule set. (From Kite in v2.) |
| Q9 | How is the risk of an option buy worked out? | With a stop-loss: (entry − stop-loss) × quantity. Without one: the whole premium (entry × quantity), because that is what the trader can lose. TradeGuard always also shows the **maximum loss** (whole premium). |
| Q10 | How is the risk of a futures trade worked out? | (entry − stop-loss) × quantity for a buy, (stop-loss − entry) × quantity for a sell. A futures trade with no stop-loss **breaks a rule** (its loss has no limit). |
| Q11 | Quantity in lots or units? | **Units** (e.g. 75, not "1 lot"). Lot sizes change, so v1 doesn't keep a lot-size table. |
| Q12 | How do daily counts and losses know what happened today? | The trader logs each **closed trade** (time and profit or loss). The daily trade count, daily loss and revenge-trade alert use those records. |
| Q13 | What counts as "today"? | The calendar day in India time (IST). |
| Q14 | Which rules give which verdict? | **Breaks a rule:** risk over the per-trade limit · daily trade limit reached · daily loss limit reached · futures with no stop-loss. **Warning:** revenge-trade pattern · option buy with no stop-loss. Otherwise **OK**. The overall verdict is the worst one. |
| Q15 | Where is data stored? | Rule set in a JSON file, closed trades and the check log in a SQLite file, both in a local data folder that git ignores. |
| Q16 | Is the "size doubled after a loss" alert in v1? | No. Only "new trade within 30 minutes of 2 losses in a row". Doubling comes later. |
| Q17 | What happens when a trader asks for a tip? | The agent refuses, says why, and offers to check a trade the trader already has in mind. |

## Round 3: testing seams (`/to-spec` step 2)

| # | Question | Decision |
| --- | --- | --- |
| Q18 | Where do tests sit? | Two seams. **(1) The trade check:** the function that takes a rule set, today's closed trades, a planned trade and the time, and returns the verdict. This catches every rule and number. **(2) The TradeGuard tools:** the functions the MCP server exposes, run against a temporary data folder. This catches saving, loading and the check log. The MCP wiring itself is not unit-tested (it is a thin layer); we check it once by listing its tools. |

## Result

Frontier empty: every branch visited. Shared understanding confirmed by the group's "go ahead". Next: [spec issue](https://github.com/ispclaude25-ux/repo-3/issues?q=label%3Aready-for-agent+Spec).
