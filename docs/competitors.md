# Competitor comparison: what each tool does and what it misses

> **Team rule:** a group member must open each link before it goes into `docs/research.md`.

> **Status (19 Dec 2026):** Claude could not open any web pages in this session (the network blocked them). All links and prices below come from search results only. Several prices come from third-party or rival sites, not the vendor's own pricing page. Check every price on the vendor's site before using it.

## What TradeGuard does (for comparison)

TradeGuard checks the trader's **own rules and behaviour** at the moment they place an order:
- revenge trading (trading again right after a loss),
- overtrading (too many trades in a day),
- buying options on expiry day,
- charges compared with the risk of the trade.

It never recommends trades, never gives tips, and never places orders.

## Comparison table

| Product | What it does | Who it's for | Price (if known) | What it misses vs TradeGuard |
|---|---|---|---|---|
| **Sensibull** | Options trading platform: option chain, strategy builder, payoff charts, analysis of options strategies. | Options traders, mostly retail. Works with several brokers. | Free for Zerodha users (Sensibull help centre). For other brokers, Pro is about ₹800 + GST per month (5paisa support article); an older page says ₹900 per month. Not confirmed on Sensibull's own site. | Analyses the **trade** (payoff, Greeks), not the **trader's behaviour**. No check found for revenge trading, overtrading or the trader's own daily rules. It helps build trades, so it is closer to a trade tool than a guardrail. |
| **Tradetron** | No-code platform to build, backtest and run automated (algo) strategies through brokers. | Traders who want to automate strategies; strategy creators who sell them. | Not confirmed. Search results disagree: ₹300/month Starter (AlgoTest blog) vs ₹1,000–1,500/month (other pages). AlgoTest is a rival, so treat with care. | Places orders automatically, which TradeGuard never does. Focus is strategy execution, not stopping a human's impulsive manual trade. No behaviour check found. |
| **TradingView** | Charting and analysis platform, with alerts, indicators, screeners and broker links for placing orders. | Very wide: retail traders and investors worldwide. | Third-party sites list about ₹995 (Essential), ₹1,995–2,095 (Plus), ₹3,995–4,195 (Premium) per month; lower figures often mean annual billing. Official site shows USD in search results (Essential $12.95/month billed annually). Not confirmed. | Helps analyse the market. Does not know the trader's P&L history or rules and does not warn before an order about revenge trading, overtrading or charges. Not specific to Indian F&O rules (STT, lot size, expiry days). |
| **Broker RMS** (risk management system, e.g. Zerodha, Groww, Kotak Neo) | Checks every order before it goes to the exchange: enough margin, position limits, blocked contracts (e.g. OI-based blocks), product restrictions. Rejects orders that break these rules. | All clients of the broker. Required to protect the broker and the market. | Free to the trader (part of the broker's service). | Checks the **broker's and exchange's** rules (money, limits), not the **trader's own** rules. An order with full margin passes, even if it is the 15th revenge trade of the day. Does not explain charges vs risk in plain words. |
| **Streak** (Zerodha partner) | Build, backtest and deploy technical strategies without code; sends signals or automated orders. | Retail traders who use technical rules, mostly Zerodha clients. | Not confirmed. One table: Basic ₹500, Premium ₹900, Ultimate ₹1,400 per month; another source: ₹690 and ₹1,400 + GST. | Strategy and signal tool. Does not watch the trader's behaviour or stop impulsive manual orders. |
| **AlgoTest** | Options strategy backtesting, paper trading and algo execution. | Options traders who want to test and automate strategies. | Paid plans reported from about ₹499/month; free tier with limited backtests (AlgoTest's own blog). Not confirmed on pricing page. | Tests and runs strategies. No check found for the trader's own behaviour (revenge trading, overtrading, expiry-day buying). |

## Key gap (summary)

- All the tools above either **help the trader make or automate trades** (Sensibull, Tradetron, TradingView, Streak, AlgoTest) or **check money and limits for the broker** (RMS).
- None of them, as far as we found, checks the **trader's own behaviour and rules at the moment of the order** without recommending a trade.
- This is a search-based finding, not a full product review. Some of these tools may have features we did not find (for example, broker "nudges"). A team member should check each product's latest features.

### Note on broker "nudges"
Zerodha shows warnings ("nudges") on some orders, and its help pages list many RMS block messages. Search did not show a nudge that looks at the trader's past behaviour (revenge trading, overtrading). **Not found** — please check Zerodha's Kite help pages directly.

## Sources (all "Not opened: from search results only")

- Sensibull help centre (Zerodha users free): https://sensibull.freshdesk.com/support/solutions/articles/43000586718-what-are-the-charges-of-sensibull-
- 5paisa support, Sensibull charges: https://forum.5paisa.com/portal/en/kb/articles/what-are-the-subscription-and-brokerage-charges-for-sensibull
- Abfspl support, Sensibull charges (older ₹900 figure): https://abfspl.freshdesk.com/support/solutions/articles/81000406990-what-are-the-charges-for-sensibull-
- AlgoTest blog, algo software prices (Tradetron, AlgoTest): https://algotest.in/blog/algo-trading-software-price-in-india/
- AlgoTest blog, Streak vs Tradetron: https://algotest.in/blog/streak-vs-tradetron
- Chittorgarh, Zerodha Streak review: https://chittorgarh.com/article/zerodha-streak-review-algo-trading-for-retail/516
- TradingView India pricing: https://in.tradingview.com/pricing/
- Spendflo, TradingView pricing (₹ figures): https://www.spendflo.com/vendors/tradingview
- Alice Blue, why F&O orders are rejected by RMS: https://aliceblueonline.com/blog/fo-order-rms-rejection
- Zerodha support, OI-based restrictions: https://support.zerodha.com/category/trading-and-markets/alerts-and-nudges/kite-error-messages/articles/oi-based-restrictions
- Groww help, why was my order rejected: https://groww.in/help/stocks/order/why-was-my-order-rejected--94
