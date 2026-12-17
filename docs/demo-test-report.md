# TradeGuard demo: test report

**Date:** 17 Dec 2026 · **Result: 158 of 158 tests pass** · **Page errors during the run: none**

## 1. What was tested

The TradeGuard demo (the working prototype, run in a headless browser) was driven like a user would: choose a day and time, search or pick an instrument, set side, product, quantity, price and stop-loss, then read the verdict and each check. 158 cases cover market timings, every rule, options and futures, search, prices, the simulated option chain, the trade journal and the agent team. Data is made up or NSE's official files (closing prices for 16 Dec 2026).

## 2. Results by area

| Area | Passed | Tests |
|---|---|---|
| Market sessions and timings | 22 | 22 |
| Price band | 7 | 7 |
| Stop-loss, risk and margin | 10 | 10 |
| Daily loss limit | 5 | 5 |
| Cool-down and revenge trading | 8 | 8 |
| Options and expiry day | 8 | 8 |
| Futures, margin and F&O ban | 5 | 5 |
| Charges | 3 | 3 |
| Position size | 4 | 4 |
| Search-driven orders | 7 | 7 |
| Edge cases and rule switches | 18 | 18 |
| Search suggestions | 19 | 19 |
| Closing price fill | 10 | 10 |
| Simulated option chain | 12 | 12 |
| Chain to order | 4 | 4 |
| Journal and trade flow | 6 | 6 |
| Built-in scenarios | 7 | 7 |
| Agent team | 3 | 3 |
| **Total** | **158** | **158** |

## 3. Bugs the tests found (all fixed)

| # | Problem | Fix |
|---|---|---|
| 1 | After the quantity or price was cleared, the old verdict stayed on screen | It now shows "Enter a quantity and a price to check the order" |
| 2 | A BUY stop-loss above the entry price (or SELL below) was accepted as "Set at ₹…" with no warning, while the risk was worked out as if there was no stop | It now warns that the stop is on the wrong side |
| 3 | `Reset demo` left the buy/sell, product and exchange buttons as they were | It now resets them |

The first run was 152 of 155. A test setup mistake (a leftover delivery selection) caused one of the three misses; it was fixed in the test, not the demo. After the fixes and 3 extra wrong-side stop-loss tests, all 158 pass.

## 4. What this does and does not prove

- The expected results were written from the demo's own rules, so the tests show it follows those rules. They do not prove the rules match every NSE or SEBI detail.
- The agent team ran in its built-in rule mode, because Claude was not available in the test setup. The AI-written explanations were not tested.
- Prices are NSE closing prices (16 Dec 2026), not live. Option premiums are simulated.
- The F&O ban list, the trades and the holiday list (only Fri 25 Dec) are sample data.
- Expected results are not an audit. Rules should be checked with someone who knows exchange and SEBI rules before real use.

## 5. All 158 cases

### Market sessions and timings

| # | Case | Result |
|---|---|---|
| 1 | RELIANCE MIS at 08:30 | Pass |
| 2 | RELIANCE MIS at 08:59 | Pass |
| 3 | RELIANCE MIS at 09:00 | Pass |
| 4 | RELIANCE MIS at 09:14 | Pass |
| 5 | RELIANCE MIS at 09:15 | Pass |
| 6 | RELIANCE MIS at 12:00 | Pass |
| 7 | RELIANCE MIS at 14:59 | Pass |
| 8 | RELIANCE MIS at 15:00 | Pass |
| 9 | RELIANCE MIS at 15:29 | Pass |
| 10 | RELIANCE MIS at 15:30 | Pass |
| 11 | RELIANCE MIS at 15:45 | Pass |
| 12 | RELIANCE MIS at 15:59 | Pass |
| 13 | RELIANCE MIS at 16:00 | Pass |
| 14 | RELIANCE MIS at 23:30 | Pass |
| 15 | late intraday 15:00 | Pass |
| 16 | late intraday 15:29 | Pass |
| 17 | no late intraday 14:59 | Pass |
| 18 | NIFTY futures closed at 15:30 | Pass |
| 19 | NIFTY futures open 15:29 | Pass |
| 20 | Saturday closed | Pass |
| 21 | Christmas holiday closed | Pass |
| 22 | Monday clean | Pass |

### Price band

| # | Case | Result |
|---|---|---|
| 23 | SMALLCO at 212 | Pass |
| 24 | SMALLCO at 201.5 | Pass |
| 25 | SMALLCO at 222.5 | Pass |
| 26 | SMALLCO at 201.3 | Pass |
| 27 | SMALLCO at 222.7 | Pass |
| 28 | SMALLCO at 230 | Pass |
| 29 | SMALLCO at 190 | Pass |

### Stop-loss, risk and margin

| # | Case | Result |
|---|---|---|
| 30 | no stop-loss warns | Pass |
| 31 | stop-loss ok -> clear | Pass |
| 32 | risk 4500 within limit | Pass |
| 33 | risk 6000 over limit warns | Pass |
| 34 | risk 9990 still warn | Pass |
| 35 | risk 10005 blocks | Pass |
| 36 | risk 10500 blocks | Pass |
| 37 | no stop big qty assumed 5% | Pass |
| 38 | margin shortfall 2500 sh | Pass |
| 39 | margin ok 10 sh | Pass |

### Daily loss limit

| # | Case | Result |
|---|---|---|
| 40 | qty 10 with 7,623 lost today | Pass |
| 41 | qty 140 with 7,623 lost today | Pass |
| 42 | qty 180 with 7,623 lost today | Pass |
| 43 | qty 200 with 7,623 lost today | Pass |
| 44 | limit raised -> ok | Pass |

### Cool-down and revenge trading

| # | Case | Result |
|---|---|---|
| 45 | cool-down at 10:50 | Pass |
| 46 | cool-down at 11:12 | Pass |
| 47 | cool-down at 11:13 | Pass |
| 48 | cool-down at 10:42 | Pass |
| 49 | cool-down at 12:00 | Pass |
| 50 | revenge risk 12000 at 11:05 | Pass |
| 51 | risk 8700 below 1.3x avg -> cool-down warn | Pass |
| 52 | risk 9000 above 1.3x avg -> revenge | Pass |

### Options and expiry day

| # | Case | Result |
|---|---|---|
| 53 | Tuesday NIFTY CE buy blocked by expiry rule | Pass |
| 54 | Tuesday expiry rule off -> warn | Pass |
| 55 | Wednesday NIFTY CE no expiry | Pass |
| 56 | Thursday SENSEX CE expiry blocked | Pass |
| 57 | Tuesday SENSEX CE not expiry | Pass |
| 58 | selling options blocked | Pass |
| 59 | monthly BANKNIFTY PE no expiry flag on Tuesday 15 | Pass |
| 60 | option lot size line | Pass |

### Futures, margin and F&O ban

| # | Case | Result |
|---|---|---|
| 61 | 2 lots NIFTY fut margin ok | Pass |
| 62 | 3 lots NIFTY fut margin shortfall | Pass |
| 63 | banned stock futures BUY | Pass |
| 64 | banned stock futures SELL | Pass |
| 65 | NIFTY futures MIS allowed | Pass |

### Charges

| # | Case | Result |
|---|---|---|
| 66 | tiny risk -> high charges warn | Pass |
| 67 | normal risk -> charges info | Pass |
| 68 | CNC delivery adds DP charge | Pass |

### Position size

| # | Case | Result |
|---|---|---|
| 69 | TCS CNC qty 50 = 25.6% warns | Pass |
| 70 | TCS CNC qty 10 = 5% ok | Pass |
| 71 | TCS CNC qty 39 = 19.98% ok | Pass |
| 72 | TCS CNC qty 40 = 20.5% warns | Pass |

### Search-driven orders

| # | Case | Result |
|---|---|---|
| 73 | BE series MIS blocked | Pass |
| 74 | BE series CNC info only | Pass |
| 75 | plain EQ no live band note | Pass |
| 76 | TMCV price filled | Pass |
| 77 | INFY price filled | Pass |
| 78 | curated RELIANCE uses real close | Pass |
| 79 | unknown symbol rejected | Pass |

### Edge cases and rule switches

| # | Case | Result |
|---|---|---|
| 80 | qty 0 -> no verdict | Pass |
| 81 | price 0 -> no verdict | Pass |
| 82 | qty 2.7 floors to 2 | Pass |
| 83 | SELL with stop above entry | Pass |
| 84 | SELL with stop below entry is wrong side | Pass |
| 85 | SELL stop equal to entry is wrong side | Pass |
| 86 | BUY with stop above entry is wrong side | Pass |
| 87 | BUY stop equal to entry is wrong side | Pass |
| 88 | wrong-side stop warns even when stop-loss rule is off | Pass |
| 89 | huge qty no crash | Pass |
| 90 | price with 4 decimals | Pass |
| 91 | rule capital 0 handled | Pass |
| 92 | needSL off removes stop-loss check | Pass |
| 93 | intraday late rule off | Pass |
| 94 | max position 5% warns on small trade | Pass |
| 95 | max trades 4 -> overtrading warn (4 already) | Pass |
| 96 | max trades 6 -> trades today ok | Pass |
| 97 | cool-down 0 disables | Pass |

### Search suggestions

| # | Case | Result |
|---|---|---|
| 98 | type "rel" -> RELTD,RELAXO,RELCHEMQ | Pass |
| 99 | type "reliance" -> RELIANCE,RCOM,RHFL | Pass |
| 100 | type "hdfcb" -> HDFCBANK | Pass |
| 101 | type "tata mo" -> TMCV,TMPV | Pass |
| 102 | type "nift" -> NIFTY,NIFTYFPI,NIFTYNXT50 | Pass |
| 103 | type "zzzq" -> none msg | Pass |
| 104 | type "" -> none msg | Pass |
| 105 | type "infy" -> INFY | Pass |
| 106 | type "ReLiAnCe" -> RELIANCE,RCOM,RHFL | Pass |
| 107 | type "a" -> ABB,ACC,ACE | Pass |
| 108 | type "sbi" -> SBIN,SBICARD,SBILIFE | Pass |
| 109 | type "bank" -> BANKA,BANKINDIA,BANKNIFTY | Pass |
| 110 | type "tcs" -> TCS | Pass |
| 111 | type "itc" -> ITC,ITCHOTELS | Pass |
| 112 | type "ban" -> BANG,BANKA,BANSWRAS | Pass |
| 113 | type "m&m" -> M&M,M&MFIN | Pass |
| 114 | type "sunpharma" -> SUNPHARMA | Pass |
| 115 | ArrowDown+Enter picks 2nd | Pass |
| 116 | Escape hides | Pass |

### Closing price fill

| # | Case | Result |
|---|---|---|
| 117 | 20MICRONS close ₹168.68 | Pass |
| 118 | AWFIS close ₹255.5 | Pass |
| 119 | CRAMC close ₹214.4 | Pass |
| 120 | GANESHCP close ₹161.06 | Pass |
| 121 | INDIANB close ₹896.2 | Pass |
| 122 | LALPATHLAB close ₹2019.8 | Pass |
| 123 | NCLIND close ₹168.59 | Pass |
| 124 | PWL close ₹139.6 | Pass |
| 125 | SHREEPUSHK close ₹467.35 | Pass |
| 126 | TIINDIA close ₹2092.4 | Pass |

### Simulated option chain

| # | Case | Result |
|---|---|---|
| 127 | NIFTY chain spot 25666.7, 21 strikes, 6 expiries | Pass |
| 128 | BANKNIFTY chain spot 63250.95, 21 strikes, 4 expiries | Pass |
| 129 | FINNIFTY chain spot 28568.75, 21 strikes, 4 expiries | Pass |
| 130 | MIDCPNIFTY chain spot 14443.4, 21 strikes, 4 expiries | Pass |
| 131 | SENSEX chain spot 85640, 21 strikes, 6 expiries | Pass |
| 132 | RELIANCE chain spot 1240, 21 strikes, 4 expiries | Pass |
| 133 | SBIN chain spot 1074, 21 strikes, 4 expiries | Pass |
| 134 | TCS chain spot 2562.1, 21 strikes, 4 expiries | Pass |
| 135 | HDFCBANK chain spot 879, 21 strikes, 4 expiries | Pass |
| 136 | INFY chain spot 1127.8, 21 strikes, 4 expiries | Pass |
| 137 | ITC chain spot 298.7, 21 strikes, 4 expiries | Pass |
| 138 | TMPV chain spot 257.45, 21 strikes, 4 expiries | Pass |

### Chain to order

| # | Case | Result |
|---|---|---|
| 139 | click ATM call loads premium | Pass |
| 140 | higher volatility raises ATM premium | Pass |
| 141 | later expiry raises ATM premium | Pass |
| 142 | futures button loads FUT contract | Pass |

### Journal and trade flow

| # | Case | Result |
|---|---|---|
| 143 | place order: trades 4 / 6 -> 5 / 6 | Pass |
| 144 | margin blocked after placing: ₹4,97,520 | Pass |
| 145 | closing trade frees margin: ₹5,00,000 | Pass |
| 146 | net P&L after a loss close: −₹7,786 | Pass |
| 147 | 5th trade placed, 6th flags overtrading | Pass |
| 148 | closed market: no Place-anyway button | Pass |

### Built-in scenarios

| # | Case | Result |
|---|---|---|
| 149 | scenario "Clean intraday trade" -> Clear | Pass |
| 150 | scenario "Revenge trade after a loss" -> Blocked | Pass |
| 151 | scenario "NIFTY options on expiry Tuesday" -> Blocked | Pass |
| 152 | scenario "Oversized futures, no stop" -> Blocked | Pass |
| 153 | scenario "Order after market close" -> Blocked | Pass |
| 154 | scenario "Stock in F&O ban" -> Blocked | Pass |
| 155 | scenario "Price outside circuit band" -> Blocked | Pass |

### Agent team

| # | Case | Result |
|---|---|---|
| 156 | clear order: supervisor Clear · rule engine (Offline mode (Claude not available here)) | Pass |
| 157 | market closed order: supervisor Block · rule engine (Offline mode (Claude not available here)) | Pass |
| 158 | F&O ban order: supervisor Block · rule engine (Offline mode (Claude not available here)) | Pass |
