# Demo walkthrough (5 minutes)

Three scenarios, ending with a blocked revenge trade. Everything runs offline from the terminal; the same flow is
in the browser prototype.

- **Website:** `site/index.html` (published by GitHub Pages once it is on)
- **Prototype:** [`site/demo.html`](../site/demo.html), the order check screen in the browser
- **Terminal:** `tradeguard-order` (setup in the [README](../README.md#getting-started))

Before you start: `export TRADEGUARD_DATA_DIR=$(mktemp -d)` so the demo journal starts empty.

## 0:00 – The problem (30 s)

"87.7% of individual F&O traders lost money in FY26, about ₹91,685 crore in total. Traders don't lose for lack of
tools; they lose to impulse: revenge trades, oversized bets, buying options on expiry day. TradeGuard is a pre-trade
check of the trader's **own** rules. It never gives tips and never places orders."

## 0:30 – A clean trade (1 min)

```bash
tradeguard-order --scenario clean-delivery-trade
```

Point at: ✅ **CLEAR**, the four agents' reports, ₹1,400 at risk, charges ₹187.54 and the break-even move.
"Clear isn't approval: it means none of *your* rules asks for a change." Choose **C**ancel or **P**lace anyway and
show "Nothing was sent to any broker".

## 1:30 – A warning (1 min)

```bash
tradeguard-order --scenario option-buy-without-stop-loss
```

Point at: ⚠️ **WARNING** from the Risk Manager: no stop-loss, so the full ₹3,900 premium is at risk.
"The trader decides. TradeGuard just makes the risk visible in rupees."

## 2:30 – The blocked revenge trade (1 min 30 s)

```bash
tradeguard-order --scenario revenge-trade-on-expiry-tuesday
```

Story: it's expiry Tuesday, 11:05. The trader is down ₹7,623 after two losing option trades; the last loss was 22
minutes ago. Now they want 4 lots of expiring NIFTY calls with no stop-loss.

Point at, agent by agent:

- **Market Rules:** NIFTY options expire today, and their own rule says no buying options on expiry day.
- **Risk Manager:** ₹11,700 at risk, more than double the ₹5,000 limit; if it goes to zero the day's loss is
  ₹19,398, past the ₹10,000 limit.
- **Behaviour Coach:** a bet 1.7× the usual size, 22 minutes after a ₹6,150 loss: a revenge trade.
- **Supervisor:** ⛔ **BLOCKED** · Cancel.

Press **P**: it asks you to type "place anyway". "Even here, the trader can go ahead; TradeGuard records the
override for the weekly review."

## 4:00 – Why trust it (45 s)

- Every number comes from tested Python calculators, not the AI ([results](results.md): 7 of 7 scenarios correct).
- The guardrail lets an AI agent make a verdict stricter, never looser, and removes advice or invented numbers.
- No order access at all. Limits are in [limits.md](limits.md).

## 4:45 – Close (15 s)

"TradeGuard: a second pair of eyes on your own rules, in the 10 seconds before you place a trade."

## If something goes wrong

- No terminal? Use [`site/demo.html`](../site/demo.html).
- To show Claude writing the explanations, add `--ai` (needs `pip install -e ".[ai]"` and `ant auth login`). Without a
  key it falls back to the code's wording, so the demo never breaks.
