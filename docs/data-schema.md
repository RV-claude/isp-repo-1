# Data schema

What an order check works on (#6). The types are in [`tradeguard/models.py`](../tradeguard/models.py); the data
files are in [`tradeguard/data/`](../tradeguard/data/). All money is in rupees and all times are India time (IST).

## Order: the trade the trader is about to place

| Field | Type | Example | Notes |
|---|---|---|---|
| `instrument` | instrument id | `NIFTY25700CE` | Looked up in `instruments.json` |
| `side` | `BUY` / `SELL` | `BUY` | |
| `product` | `CNC` / `MIS` / `NRML` | `NRML` | CNC = delivery shares, MIS = intraday, NRML = carry F&O |
| `quantity` | whole number | `2` | **Shares** for cash stocks, **lots** for F&O |
| `price` | rupees | `45` | Limit price per unit |
| `stop_loss` | rupees or none | `30` | Price at which the trader will exit |

Derived: units = quantity × lot size, order value = price × units.

## Account state

| Field | Type | Notes |
|---|---|---|
| `capital` | rupees | From the trader's rules |
| `margin_used` | rupees | Margin blocked by open positions |
| `free_margin` | rupees | capital − margin used |

## Trader rules (the trader's own; TradeGuard only checks them)

| Field | Default | Meaning |
|---|---|---|
| `capital` | ₹5,00,000 | Trading capital |
| `max_daily_loss` | ₹10,000 | Stop trading for the day past this loss (after charges) |
| `max_risk_per_trade` | ₹5,000 | Most a single trade may lose if the stop is hit |
| `max_position_pct` | 20 | Largest order value as % of capital |
| `max_trades_per_day` | 6 | |
| `cooldown_minutes` | 30 | Wait this long after a losing trade |
| `max_cost_pct_of_risk` | 15 | Warn when charges are more than this % of the money at risk |
| `no_options_on_expiry_day` | yes | No buying options on the day they expire |
| `require_stop_loss` | yes | Every trade needs a stop-loss |
| `no_mis_after_1500` | yes | No new intraday trades after 15:00 |

## Today's trades

| Field | Type | Notes |
|---|---|---|
| `at` | HH:MM | When it was taken |
| `instrument_id` | text | |
| `risk` | rupees | Money at risk when it was placed |
| `charges` | rupees | Round-trip charges |
| `pnl` | rupees or none | Profit/loss before charges; none while still open |
| `margin` | rupees | Margin it blocks while open |
| `flags` | list | Checks it failed when placed |
| `overridden` | yes/no | The trader placed it despite a Warning or Blocked verdict |

## Data files

| File | What | Issue |
|---|---|---|
| `instruments.json` | Market sessions, holidays, expiry days, lot sizes, price bands, products, margin, F&O ban list, sample instruments | #7 |
| `charges.json` | Brokerage, STT (2026 rates), exchange fees, SEBI fee, stamp duty, GST, DP charge | #8 |
| `scenarios.json` | The 7 demo scenarios with expected verdicts and numbers | #9 |

Prices, the ban list and the trades are sample data, not live. The rules and rates are the real 2026 ones; check
`as_of` in each file and update them when the exchange changes a rule.

## Secrets

Keys go in `.env`, which git ignores; copy [`.env.example`](../.env.example). No key is needed to run the tests or
the demo (#10).
