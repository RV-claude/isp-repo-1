# Sources for TradeGuard research (Milestone 1)

> **Team rule:** a group member must open each link and check it before it goes into `docs/research.md`. Nothing here counts as verified until a team member has opened it.

> **Status of this list (19 Dec 2026):** Claude could not open any of these pages. The session's network blocked every site tried: sebi.gov.in, nsearchives.nseindia.com, businesstoday.in, business-standard.com, yourstory.com. Every entry below is marked "Not opened: from search results only". The numbers come from search-result summaries and news coverage. Please open each link and check the numbers before you use them.

> Three sources were already verified by the team earlier: Business Today (87.7%), Business Standard (algo framework) and YourStory (SEBI AI). They are reused below, not duplicated. Claude could not re-open them today either.

---

## 1. SEBI FY26 F&O study (trader losses)

**Main source (already team-verified):**
- **Title:** 87.7% of F&O traders lost money in FY26 despite SEBI curbs: why retail investors keep losing
- **Publisher:** Business Today
- **URL:** https://www.businesstoday.in/personal-finance/story/87-7-of-fo-traders-lost-money-in-fy26-despite-sebi-curbs-why-retail-investors-keep-losing-567419-2026-11-14
- **Date:** 14 Nov 2026 (from the URL)
- **Supports:** Most retail F&O traders lose money, even after SEBI's 2024–25 curbs.
- **Status:** Not opened: from search results only (team verified it earlier).

**Primary source to add (SEBI study PDF):**
- **Title:** Trading Behaviour of Individual Traders in the Equity Derivatives Segment (FY26), per news reports
- **URL:** https://www.sebi.gov.in/sebi_data/attachdocs/aug-2026/1787233601328.pdf
- **Date:** August 2026 (from the URL path; news coverage is dated ~21 Aug 2026)
- **Supports:** The official numbers behind all the news stories.
- **Status:** Not opened: from search results only. The search result only showed the link, so check that it really is the FY26 study.

**Backup news source:**
- **Title:** Rs 91,685 cr lost: 88% of individual traders lost money in FY26; options drove 92% of losses
- **Publisher:** Business Today
- **URL:** https://www.businesstoday.in/markets/story/rs91685-cr-lost-88-of-individual-traders-lost-money-in-fy26-options-drove-92-of-losses-550474-2026-08-21
- **Date:** 21 Aug 2026
- **Status:** Not opened: from search results only.

**Key numbers (as reported in search results, not checked against the PDF):**
- 87.7% of individual F&O traders had net losses in FY26 (many outlets round to "88%" or "nearly 9 in 10").
- Total net loss of individuals: about ₹91,685 crore, down about 18% from about ₹1.12 lakh crore in FY25.
- Average net loss per trader: about ₹1.17 lakh. Business Today reportedly gives ₹1.47 lakh as the average for loss-makers only. Check which base is used.
- Options caused about 92% of total individual losses.
- About 89% of traders under 30 lost money; under-30s were about 43% of all individual traders.
- Unique active individual derivatives traders fell 18%, from 106.2 lakh (FY25) to 87.5 lakh (FY26).
- Transaction costs pushed about 4.4 lakh traders from a gross profit into a net loss. (This supports TradeGuard's "charges vs risk" check.)
- Of traders active in every year FY22–FY26, 65.6% lost money every year; only 0.5% were profitable every year.

---

## 2. NSE STT circular (31 Mar 2026)

- **Title:** Changes in rates of Securities Transaction Tax (NSE circular NSE/FATAX/73524, Circular No. 02/2026)
- **Publisher:** NSE
- **URL:** https://nsearchives.nseindia.com/content/circulars/FATAX73524.pdf
- **Date:** 31 Mar 2026. Effective for trades from 1 Apr 2026 (Finance Act, 2026).
- **Supports:** The tax cost of each F&O sell trade went up from 1 Apr 2026.
- **Status:** Not opened: from search results only.
- **Backup:** Zerodha bulletin, "Revision in STT from 1st April 2026", https://zerodha.com/marketintel/bulletin/445377/revision-in-stt-securities-transaction-tax-from-1st-april-2026 (1 Apr 2026). Not opened: from search results only.

**Key numbers (old → new):**
| Item | Old | New (from 1 Apr 2026) |
|---|---|---|
| Futures, sell side (on traded price) | 0.02% | **0.05%** |
| Options, sell side (on premium) | 0.10% | **0.15%** |
| Options exercised (on intrinsic value) | 0.125% | 0.15% |

**Team belief check:** futures 0.05% and options 0.15% on sell from 1 Apr 2026 → **Confirmed** by search results. Note: the exercised-option rate (0.15%) also changed; add it to the charges model.

---

## 3. Lot-size revision

- **Title:** Revision in market lot of derivative contracts on indices (NSE circular NSE/FAOP/70616)
- **Publisher:** NSE
- **Date:** 3 Oct 2025. Applied from 30 Dec 2025 (monthly/quarterly contracts) and from the first weekly expiry in January 2026 (6 Jan 2026 for NIFTY weeklies).
- **URL (news, as NSE archive was blocked):** Business Standard, "NSE announces reduction in derivative lot size for four key indices", https://www.business-standard.com/markets/capital-market-news/nse-announces-reduction-in-derivative-lot-size-for-four-key-indices-125100701081_1.html (Oct 2025)
- **Backup:** Zerodha bulletin, https://zerodha.com/marketintel/bulletin/429705/revision-in-lot-size-of-index-derivative-contracts-from-december-30-2025 (4 Oct 2025)
- **Supports:** Current lot sizes used in TradeGuard's position-size and risk checks.
- **Status:** Not opened: from search results only. Get the NSE circular PDF itself before final use.

**Key numbers (old → new):**
| Index | Old | New |
|---|---|---|
| NIFTY | 75 | **65** |
| BANKNIFTY | 35 | **30** |
| FINNIFTY | 65 | **60** |
| MIDCPNIFTY | 140 | 120 |
| NIFTYNXT50 | 25 | 25 (no change) |

**Team belief check:**
- NIFTY 65, BANKNIFTY 30, FINNIFTY 60 → **Confirmed** by search results. No later 2026 revision was found, but NSE reviews lot sizes twice a year, so a team member must check the NSE site for any newer circular.
- SENSEX 20 → **Not verified.** SENSEX is a BSE contract, and the searches did not return a BSE lot-size circular. Check BSE notices.

---

## 4. Weekly expiry days

- **Title:** Bye, Thursday Nifty expiry! New NSE derivatives expiry start next Tuesday
- **Publisher:** Business Standard
- **URL:** https://www.business-standard.com/markets/news/nse-bids-adieu-to-thursday-expiry-as-dates-swap-come-into-effect-explained-125082800635_1.html
- **Date:** 28 Aug 2025 (from the URL)
- **Supports:** Which day is expiry day for TradeGuard's "expiry-day option buying" check.
- **Status:** Not opened: from search results only.
- **Background:** SEBI circular of 26 May 2025 asked each exchange to pick one expiry day for all equity derivatives: Tuesday or Thursday. (Not opened. Link not captured; find it on sebi.gov.in → Legal → Circulars.)
- **Backup:** All India Radio News, "NSE, BSE swap derivatives expiry days", https://www.newsonair.gov.in/nse-bse-swap-derivatives-expiry-days (1 Sep 2025). Not opened.

**Key facts:**
- NSE: from 1 Sep 2025, all NSE equity derivatives expire on **Tuesday**. NIFTY weekly = every Tuesday; monthly = last Tuesday.
- BSE: SENSEX weekly expiry = **Thursday**; monthly = last Thursday.
- If the expiry day is a trading holiday, contracts usually expire on the trading day before.

**Team belief check:** NIFTY Tuesday on NSE, SENSEX Thursday on BSE → **Confirmed** by search results. Note: only NIFTY has a weekly contract on NSE; BANKNIFTY and FINNIFTY have only monthly expiries since SEBI's Nov 2024 rules (team should confirm this too).

---

## 5. SEBI retail algo framework

**Main source (already team-verified):**
- **Title:** SEBI extends retail algo trading framework rollout to 2026
- **Publisher:** Business Standard
- **URL:** https://www.business-standard.com/markets/news/sebi-extends-retail-algo-trading-framework-rollout-to-2026-125093000956_1.html
- **Date:** 30 Sep 2025 (from the URL)
- **Status:** Not opened: from search results only (team verified it earlier).

**Primary source to add:**
- **Title:** Extension of timeline for implementation of SEBI circular dated February 04, 2025 on safer participation of retail investors in algorithmic trading
- **Publisher:** SEBI (circular SEBI/HO/MIRSD/MIRSD-PoD/P/CIR/2025/132)
- **URL:** https://www.sebi.gov.in/legal/circulars/sep-2025/extension-of-timeline-for-implementation-of-sebi-circular-dated-february-04-2025-on-safer-participation-of-retail-investors-in-algorithmic-trading-_96979.html
- **Date:** 30 Sep 2025
- **Status:** Not opened: from search results only.

**Key facts:**
- Original framework: SEBI circular of 4 Feb 2025 (retail algo trading through brokers, via approved APIs).
- Start date moved from 1 Aug 2025 → 1 Oct 2025 → phased glide path.
- Brokers missing milestones could not onboard new retail API-algo clients from 5 Jan 2026.
- Applies to all stock brokers from **1 Apr 2026**.
- Nothing found on what happened after April 2026. Check SEBI's site for later circulars.
- **Why it matters for TradeGuard:** TradeGuard is not an algo. It does not place orders. This source helps explain that difference.

---

## 6. SEBI AI oversight remarks

**Main source (already team-verified):**
- **Title:** Sebi to issue AI usage guidelines for capital markets, focus on investor protection
- **Publisher:** YourStory
- **URL:** https://yourstory.com/2026/11/sebi-issue-ai-usage-guidelines-investor-protection
- **Date:** November 2026 (from the URL)
- **Status:** Not opened: from search results only (team verified it earlier).

**Backup:**
- **Title:** AI in Markets: SEBI to Mandate Human Oversight, Kill Switches and Data Controls, Says Pandey
- **Publisher:** Moneylife
- **URL:** https://www.moneylife.in/article/ai-in-markets-sebi-to-mandate-human-oversight-kill-switches-and-data-controls-says-pandey/81406.html
- **Status:** Not opened: from search results only.
- **Background:** SEBI consultation paper on responsible AI/ML use (June 2025). Business Today: https://www.businesstoday.in/markets/story/sebi-releases-draft-guidelines-for-responsible-ai-use-in-markets-seeks-public-input-by-july-481229-2025-06-20. Not opened.

**Key facts (from search results):**
- SEBI Chairman Tuhin Kanta Pandey said around mid-November 2026 that SEBI will issue AI guidelines for capital markets.
- Reported focus: disclosure, accountability, "human-in-the-loop" for critical decisions, kill switches, data controls.
- Stated aim: balance innovation with investor protection.
- Pandey (Aug 2026, reported): regulated entities stay responsible for the AI tools they use.
- No report found that the final guidelines have been published as of 19 Dec 2026.
- **Why it matters for TradeGuard:** supports a design where the trader always decides, and the tool only explains risks.

---

## Summary of team beliefs

| Belief | Result |
|---|---|
| STT futures 0.05% on sell from 1 Apr 2026 | Confirmed (search results) |
| STT options 0.15% on sell from 1 Apr 2026 | Confirmed (search results). Also: exercised options now 0.15% |
| NIFTY lot 65 | Confirmed (search results) |
| BANKNIFTY lot 30 | Confirmed (search results) |
| FINNIFTY lot 60 | Confirmed (search results) |
| SENSEX lot 20 | Not verified: no BSE source found |
| NIFTY weekly expiry Tuesday (NSE) | Confirmed (search results) |
| SENSEX weekly expiry Thursday (BSE) | Confirmed (search results) |
| 87.7% of F&O traders lost money in FY26 | Confirmed in news coverage of the SEBI study |
