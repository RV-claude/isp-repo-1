# TradeGuard: website and demo

**Course:** Reimagining Finance with Agentic AI, Ahmedabad University (ISP, December 2026)
**Team:** BigBulls · **Status:** early prototype with sample data. Not investment advice.

## 1. In one paragraph

TradeGuard is an AI copilot for Indian retail F&O traders. Before an order is placed, it checks the order against exchange rules, full charges and the trader's own risk limits, then explains the risk in plain rupees. **It never gives tips, never places orders, and the trader always decides.**

## 2. What exists today

| Item | What it is | Where |
|---|---|---|
| Website | Landing page that explains the problem, the agent and the pricing | [TradeGuard website](https://claude.ai/artifact/VqXrWDXT8bMTSANfT6zo8u) |
| Demo | Working prototype where you enter an order and see the checks | [TradeGuard demo](https://claude.ai/artifact/3LNe8V2TWNMrpj4sboSSnm) |
| Wireframe | Low-fidelity layout of the website | [Figma file](https://www.figma.com/design/avd7AEjCIDd8TkC6cgrsaj) and the image in section 5 |
| Rules engine | Small tested Python core (3 rules, 2 warnings, verdict card) | `repo-3`, folder `rules/` |

The website and demo links are private to the account owner and named people, so they may not open for everyone.

## 3. The demo

**What you do:** search any NSE-listed share (suggestions appear as you type: "rel" finds RELIANCE, "tata mo" finds the two Tata Motors listings), or pick a demo scenario. The last closing price fills in automatically. Then set the exchange, buy or sell, product type, quantity and optional stop-loss. The checks update as you type.

**Stock list and prices:** all 2,656 shares in NSE's official equity list and 224 F&O underlyings with their lot sizes (NSE files, 17 Dec 2026). Prices are NSE's official **closing prices for 16 Dec 2026**, not live. BSE-only companies are not included.

**Option chain:** every F&O underlying gets a **simulated** chain (calls and puts, 21 strikes, real expiry dates and lot sizes). Premiums are worked out from the spot price and an assumed volatility, so they are for practice. Clicking a premium loads it into the order.

**Market timings:** pre-open 09:00 to 09:15, normal 09:15 to 15:30, a closing-price session for shares until 16:00 (futures and options close at 15:30). Weekends and exchange holidays (the demo marks Fri 25 Dec) are closed. Expiry-day warnings follow each contract's real expiry date.

**What it checks**
- Market session: pre-open, open, closed.
- Expiry day, lot size, product type (CNC, MIS, NRML) and price band.
- F&O ban list and margin available.
- Full charges: brokerage, STT, exchange fees, SEBI fee, stamp duty and GST, plus the move needed to break even.
- The trader's own rules: max loss per day, max risk per trade, position size, trades per day, cool-down after a loss, stop-loss required, no new intraday trades after 15:00.
- Behaviour: revenge trading and overtrading, from today's trades.

**What you see:** a verdict (Clear, Warning or Blocked) with a reason for each check, then an explanation in rupees and the actions: cancel, resize or place anyway.

**The AI agent team** (each does a job a person does today). Exchange and market rules (hours, product type, price band, margin, expiry) are checked by the rules engine, not by an agent. The Supervisor reads those results too.

| Agent | Job a person does today |
|---|---|
| Cost Analyst | Accountant |
| Risk Manager | Personal risk manager |
| Behaviour Coach | Trading coach |
| Supervisor | Senior risk officer: signs off Clear, Warning or Block. It can make a decision stricter, never looser. |
| Review Agent | Mentor: weekly review |

**Also in the demo:** a trade journal (every order with charges, flags and overrides), a "My risk rules" panel the trader controls, and a weekly behaviour report with patterns spotted.

**Limits to know:** prices are one day old, option prices are simulated, and the F&O ban list and trades are sample data. Live prices and open interest need a market-data account. Charges use 2026 rates for a typical discount broker. There is no connection to a real broker.

## 4. The website

Six sections after the changes we made this week:

1. **Hero:** "Stops the bad trade before you place it", a sample verdict card, and two paths: *For traders: see pricing* and *For the course: try the demo*.
2. **Problem:** SEBI's FY26 study: 87.7% of individual F&O traders lost money, ₹91,685 crore in total losses, ₹1.17 lakh average loss per trader.
3. **How it works:** five steps (connect, set rules, check every order, explain in rupees, weekly review), then the agent team.
4. **Features:** exchange rules, every rupee of cost, margin and size, revenge-trade detection, plain-language AI, journal and weekly review.
5. **Pricing, traders first:** ₹299 a month pilot, monthly only. Reservations are not open yet.
6. **Team and demo link.**

**What changed and why**
- Trimmed from 9 sections to 6, so a first-time visitor reaches the ask sooner. The comparison table and "Why now" were removed (still in version history).
- Pricing moved from "the broker pays" to "traders pay first". The Roast Room council (five simulated advisors) scored traders-first 7.7 out of 10 and brokers-first 3.6. Brokers earn when traders trade, so they are research only for now.
- Success test for the pilot: at least 10 payers within 60 days, and at least 60% still paying at day 60. If not, stop and rethink. These numbers are assumptions, not data.

## 5. Wireframe

![TradeGuard website wireframe](images/tradeguard-wireframe.png)

## 6. Design choices we made

| Question | Choice |
|---|---|
| Who is the site for? | Both traders and the course, with two clear buttons |
| Verdict card layout | **A**: one-line verdict, then reasons |
| Length | 6 sections |
| Pricing | Traders only, ₹299 a month pilot |

## 7. Next steps

- Add a working reservation link (a form or payment page we set up ourselves).
- Add live prices and a real option chain through a market-data provider (Upstox or Dhan) and a small server that keeps the access key private.
- Make the demo use the tested Python rules engine, so every number comes from one place.
- Ask 20 named traders for ₹299 by 2026-12-25, then reach 100 by 2027-01-31.
- Check all site and demo text with someone who knows SEBI's rules, so nothing reads as advice.
