# TradeGuard inside a broker app

`web/` is a **prototype** (React + TypeScript, throwaway, clearly marked) that answers one question: where should TradeGuard sit in a broker app so it is there whenever a trader picks a stock to buy or sell? Open it at `/broker/`, or add `?variant=a|b|c`.

Source is in `web/src`. `cd web && npm install && npm run build` type-checks it and writes every page (home, demo, console, broker prototype, hero pages) to `site/` (committed, so GitHub Pages and the Render service serve it without a build step). `npm run dev` starts a dev server; add `?api=http://localhost:8080` to talk to a local `tradeguard-web`. Each page's title and entry are listed in `web/pages.ts`; the build generates its HTML, so there is no hand-written HTML in the source.

| Variant | Where TradeGuard sits | Fits |
|---|---|---|
| A | A dock beside the order ticket | web terminal |
| B | A bottom sheet over the ticket, collapsed to one line | phone app |
| C | A strip inside the ticket, above the order button | small widgets, embedded tickets |

## What a broker has to do (two calls)

1. **As the trader edits the ticket**, call `POST /api/check` with `{"order": {...}, "preview": true}` and the trader's `Authorization: Bearer <token>`. `preview` means: engine wording only, nothing is written to the check log, so it is cheap enough to call on every change (debounce about 350 ms). Show `team.action`, `level`, `risk`, `margin_required`, `charges.total` and `safe_qty`; the rest (`team.agents`, `checks`) goes behind "Why?".
2. **When the trader presses the broker's own order button**, call `POST /api/check` again without `preview` (this one is logged, with the agent team), then let the **broker** place the order. Afterwards `POST /api/trades` notes it in the trader's journal.

## Rules the integration keeps

- TradeGuard only warns and explains. It never blocks the order button (the prototype turns it amber and says "Place anyway") and never places, changes or cancels an order.
- It never says what to buy or sell. The one size it names is the largest quantity within the trader's *own* rules, calculated by the rules engine.
- Prices come from the broker's ticket. TradeGuard has only end-of-day reference closes.

## Not covered by the prototype

Futures and options tickets (the API supports them; the mock only shows shares), live quotes, and a real broker login.
