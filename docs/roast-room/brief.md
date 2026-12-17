# Brief: How should TradeGuard make money after the course?

**The decision:** which business model to pursue for TradeGuard once the course ends.

- **A. Broker white-label first.** Sell TradeGuard to Indian brokers to embed in their apps. Our rough guess: ₹20–50 per active user per month.
- **B. Direct-to-trader Pro subscription first.** Sell to retail F&O traders directly, about ₹299 a month (our guess, untested).
- **C. Free trader pilot first, then brokers.** Give it free to about 50 real traders for 8 weeks, measure whether it changes behaviour (fewer rule breaks, smaller daily losses, retention), then take that evidence to brokers.
- **D. Don't build a business.** Keep it as an open-source student project and portfolio piece.

**The business:** TradeGuard is an AI copilot that checks a retail trader's planned index F&O trade against the trader's own risk rules (risk per trade, trades per day, daily loss limit, revenge-trade alert) before they place it. It never gives tips and never places orders: only SEBI-registered advisers may recommend trades, and SEBI has treated algorithm-generated calls as recommendations. v1 works today inside the Claude desktop app as a local MCP server; v2 will read the trader's Zerodha account read-only through Kite MCP. Stage: working prototype, 0 users, ₹0 revenue. Team: 4 university students (assumed).

**The market:** SEBI's study says 87.7% of individual F&O traders lost money in FY26, ₹91,685 crore in total, across 78.6 lakh active traders; 65.6% of those active FY22–FY26 lost money every year. Competitors (Streak, Tradetron, AlgoTest, Sensibull) help people build strategies and trade more; none checks behaviour at the moment of the trade. Brokers lose customers who blow up their accounts.

**The resources:** ₹0 cash (assumed), about 10 hours a week per student while studying (assumed), course ends around May 2027 (assumed).

**What success looks like:** by December 2027, either one signed paid broker pilot or 100 paying traders (assumed), and proof that TradeGuard users break fewer of their own rules.

**Which way we lean, and why:** A, brokers first, because brokers have the money, the users and a reason to care (churned traders), and a B2B deal avoids paying to acquire traders one by one. Worry: no broker will talk to students with 0 users.

## Weights

| Seat | Weight | Why |
|---|---|---|
| Hormozi | 3 | This is a pricing, offer and who-pays decision. |
| Graham | 3 | The real question is whether anyone wants it; 0 users today. |
| Buffett | 2 | Downside guard: cash, regulatory risk, long-term value. |
| Gary V | 2 | Distribution: where traders' attention comes from, and the seat most likely to push back on broker-first. |

Mode: quick (4 seats).
