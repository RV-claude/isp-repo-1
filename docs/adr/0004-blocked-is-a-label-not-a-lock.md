# "Blocked" is a verdict label, not a lock

The order check (milestones 3 and 4) gives one of three verdicts: **Clear**, **Warning** or **Blocked**.
"Blocked" means the exchange or broker would reject the order (market closed, outside the price band, F&O ban, not
enough margin, wrong product), or it breaks one of the trader's hard rules badly (risk more than double the limit,
past the daily loss limit, a revenge trade, buying options on expiry day).

TradeGuard still never stops the trader, which keeps [ADR 0002](0002-verdicts-warn-never-block.md): it has no order
access, and the order check screen always offers **Cancel**, **Resize** and **Place anyway**. Choosing *Place anyway*
records an override in the journal; placing the order is up to the trader in their own broker app.

The calculators decide the verdict in code ([ADR 0003](0003-rules-engine-owns-every-number.md)); the guardrail
(`tradeguard/guardrail.py`) lets an agent make it stricter, never looser.
