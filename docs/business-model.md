# Testing the "broker pays ₹20 per trader" assumption

> **Team rule:** a group member must open each link before it goes into `docs/research.md`.

> **Status (19 Dec 2026):** Claude could not open any web pages in this session (the network blocked them). All facts below come from search results only. Check each number against Groww's own investor filings before using it.

## Part A: Sourced facts (from search results, not opened)

### Groww's active F&O traders
- **9.8 lakh** — this number appears in news reports. It is Groww's count of active F&O traders **on NSE**, out of 35.3 lakh in total (27.8% share), which made Groww the largest F&O broker by number of active traders, ahead of Zerodha.
- **Period is not clear.** Some reports call it the September quarter (Q2 FY27). Marketcalls says it is a **one-month count for September 2026**, not a quarterly total. Reports date to late November 2026.
- **It is not an FY26 figure.** It is from FY27 (Sep 2026).
- Groww's own filing reportedly gives a **different count: 15.8 lakh** users traded equity derivatives at least once in the three months to 30 Sep 2026.
- So "9.8 lakh" is **partly confirmed**: it is real, but it is a one-month NSE count, not Groww's full count of F&O users.
- Sources: Trak.in, https://trak.in/stories/groww-beats-zerodha-to-become-indias-biggest-fo-brokerage-with-9-8-lakh-active-traders/ ; Inc42, https://inc42.com/buzz/groww-beats-zerodha-to-lead-fo-trading/ ; Marketcalls, https://www.marketcalls.in/technology/fintech/groww-overtakes-zerodha-active-fo-traders.html

### Groww (Billionbrains Garage Ventures) FY26 results
- **Operating revenue FY26:** ₹4,644.6 crore (up 19% year on year). Rounded to "about ₹4,600 crore" in some reports.
- **Net profit (PAT) FY26:** ₹2,083 crore (up 14%).
- **Q4 FY26:** PAT ₹686 crore (up 122%); revenue about ₹1,500 crore.
- **F&O share of revenue:** "about half" or "about 55%", depending on the source.
- **Since then:** Groww's equity derivatives revenue fell 14.3% quarter on quarter in Q2 FY27; Groww blamed mainly the closing auction system SEBI introduced for F&O stocks (3 Aug 2026).
- Sources: Inc42, https://inc42.com/buzz/groww-q4-profit-zooms-122-to-%E2%82%B9686-cr/ ; Entrackr, https://entrackr.com/fintrackr/groww-reports-rs-686-cr-profit-on-rs-1500-cr-revenue-in-q4-fy26-11745719 ; Business Today, https://www.businesstoday.in/markets/stocks/story/groww-q4-fy26-results-net-profit-jumps-122-yoy-to-rs-686-crore-income-rises-81-526463-2026-04-20
- **Better primary source to find:** Groww's FY26 results and Q2 FY27 shareholder letter on its investor-relations page or the BSE/NSE filings page.

### Market context
- Unique active individual derivatives traders fell 18%, from 106.2 lakh (FY25) to 87.5 lakh (FY26) (SEBI FY26 study, via news; see `sources.md`).
- 87.7% of individual F&O traders lost money in FY26 (see `sources.md`).

## Part B: Calculation (team assumption applied to sourced numbers)

Formula: traders × price per month × 12 months.
Note: the trader count is from Sep 2026 (FY27) and the revenue is FY26, so this is a rough comparison only.

| Trader base | Price / trader / month | Cost per year | % of FY26 revenue (₹4,644.6 cr) | % of FY26 PAT (₹2,083 cr) |
|---|---|---|---|---|
| 9.8 lakh (NSE, Sep 2026) | ₹20 | ₹23.5 crore | 0.51% | 1.13% |
| 9.8 lakh | ₹50 | ₹58.8 crore | 1.27% | 2.82% |
| 15.8 lakh (Groww filing, 3 months to Sep 2026) | ₹20 | ₹37.9 crore | 0.82% | 1.82% |
| 15.8 lakh | ₹50 | ₹94.8 crore | 2.04% | 4.55% |

**What this means:** at ₹20, the cost is about half a percent of revenue. That is small but not trivial: ₹24–38 crore a year is a real budget line that someone must approve. At ₹50, it reaches 1–2% of revenue and 3–5% of profit, which is a harder sell.

A more realistic deal may be a pilot on a small group (for example, traders who lost money last month), not all F&O traders.

## Part C: Who at a broker would buy, and from which budget (team assumptions)

These are **the team's assumptions**, not sourced facts. They need to be tested in interviews with brokers.

| Buyer | Budget | Why they might buy | Why they might not |
|---|---|---|---|
| **Risk / RMS head** | Risk and technology budget | Fewer blown-up accounts and debit balances; fits beside existing pre-trade checks. | RMS cares about margin and broker loss, not trader behaviour. May see it as "not my job". |
| **Compliance head** | Compliance / regulatory budget | Shows SEBI that the broker acts on investor protection (SEBI's FY26 study shows 87.7% of traders lose money; SEBI is preparing AI rules with human oversight). | Compliance usually buys what is required. This is not required by SEBI today. |
| **Product / retention head** | Product or growth budget | Traders who blow up their accounts often stop trading. Keeping them alive longer may keep them as clients (for example, moving them to investing products). | F&O trades earn brokerage. A tool that reduces overtrading may cut revenue in the short term. |
| **Customer experience head** | CX / support budget | Fewer angry complaints after big losses; a "caring broker" brand. | Hard to measure the effect; low budget. |

**Most likely first buyer (assumption):** compliance or product, with risk as a supporter. The pitch: "a low-cost investor-protection feature that SEBI will like and that keeps traders active for longer".

## Part D: Main risks to the ₹20 assumption

1. **Conflict of interest.** Brokers earn more when traders trade more. A tool that reduces overtrading cuts brokerage. This is the biggest risk.
2. **Build vs buy.** Large brokers like Groww and Zerodha have big tech teams and already show some warnings ("nudges"). They may build it themselves.
3. **Shrinking market.** Active F&O traders fell 18% in FY26, and Groww's derivatives revenue fell 14.3% in Q2 FY27. Budgets may be tight.
4. **Per-trader pricing may not fit.** Brokers may prefer a flat licence fee or pricing per active user per month only for users who see a warning.
5. **No SEBI requirement yet.** If SEBI does not require behaviour checks, compliance may not pay.
6. **Data access.** TradeGuard needs order and P&L data at the moment of the order. The broker must integrate it into its order flow, which is slow and needs security reviews.
7. **Number risk.** The 9.8 lakh figure is a one-month NSE count. The real billable base could be smaller (only traders who opt in) or larger (15.8 lakh in Groww's own filing).

## Summary

- **Confirmed (from search results):** Groww FY26 operating revenue ₹4,644.6 crore and PAT ₹2,083 crore; 9.8 lakh active F&O traders on NSE.
- **Corrected:** 9.8 lakh is not an FY26 number. It is a Sep 2026 (FY27) NSE count, probably for one month. Groww's own filing says 15.8 lakh traded derivatives in the three months to 30 Sep 2026.
- **Not verified:** none of the pages were opened by Claude. A team member must open each link.
