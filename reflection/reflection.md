# Reflection: building TradeGuard with spec-driven development

## Outcome of the Matt Pocock procedure

I used the grill, prototype, spec, tickets, build and retro steps to build TradeGuard, an AI trading copilot for Indian retail F&O traders. The grilling did the most work. Three rounds of questions, each with a recommended answer I could accept with "yes", forced the hard choices early: the agent never gives tips and never places orders, and every number comes from a Python rules engine, never from the AI (ADR 0001). Those choices produced a glossary of shared terms (Planned Trade, Risk Profile, Verdict, Revenge Trading and others), so the spec and tickets used one vocabulary.

The first version works. The rules engine checks a Planned Trade against three Rules (max risk per trade, max trades per day, daily loss limit) and warns about Revenge Trading and Overtrading. A verdict card shows the result, and tip questions get a fixed refusal. 8 tests pass. The work is in [PR 37](https://github.com/ispclaude25-ux/repo-3/pull/37).

The review step caught a real bug. The card footer said "This page is advice", the opposite of what compliance needs. It now says "not advice", and a test guards it.

Limits: the agent is a rules engine plus a card, not yet a chat agent. I wrote the spec, tickets and build by hand because only the grilling skills were visible in the session.

## First version

The three prototype layouts (I used A):

![Three verdict card layouts](verdict-card-layouts.png)

Output for the demo case, using made-up data (a 4th trade after losses):

![Agent output](agent-output.png)

## Features for future sessions

- A chat front end where the AI explains the verdict in plain words, quoting only engine numbers.
- A Risk Profile the Trader sets, plus an Audit Log of every check.
- Expiry Impulse detection (already in the glossary).
- Real tuning of the Revenge Trading and Overtrading thresholds with actual traders.
- A Journal of the Trader's own notes.
- A final choice of card layout (A, B or C).
- An update to `docs/compliance.md` with the advice-line answers.

## Main takeaways from the Roast Room

A full council of five simulated advisors (Hormozi, Graham, Buffett, Bezos, Gary V) answered "Who pays first, and how much?" The verdict was **GO** for option B: sell to traders first at ₹299 a month, hand-run. Scores: brokers 3.6, traders 7.7, free then brokers 2.6, course project only 2.0.

- Free proves reach, not value. Only a rupee ask tests value.
- Brokers earn when traders trade, so they are the wrong first buyer until one shows a dormancy number and a fee not tied to trading volume.
- The pilot is easy to reverse, so run it fast: ask 20 named traders by 2026-12-25, reach 100 by 2027-01-31, and aim for at least 10 payers and 60% still paying at day 60.
- Cash out stays at ₹0, with no refund promise, and all content is checked so nothing reads as advice.
- The biggest risk is that losing traders may not pay up front. Every figure the advisors used is an assumption, and the advisors are simulations, not the real people.
