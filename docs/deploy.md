# Deploying the live TradeGuard service

One Python process serves the website (`site/`) and the JSON API (`/api/...`). Any host that runs a Docker image works (Render, Fly.io, Railway, a VPS).

```bash
docker build -t tradeguard .
docker run -p 8080:8080 -v tradeguard-data:/data \
  -e SUPABASE_JWT_SECRET=... -e ANTHROPIC_API_KEY=... tradeguard
```

Set secrets in the host's own settings panel. Never commit them, and never put them in `site/`.

| Variable | What it does |
|---|---|
| `SUPABASE_JWT_SECRET` | Turns on login. Requests need `Authorization: Bearer <Supabase access token>`; each user gets their own rules and journal. **Without it the service is single-user and open: do not expose that publicly.** |
| `ANTHROPIC_API_KEY` | Lets the agents word their findings with AI. Optional. Without it they use the engine's wording. |
| `TRADEGUARD_MODEL` | Model for the agents (default `claude-haiku-5-5`). |
| `TRADEGUARD_DATA_DIR` | Where the SQLite journal and the refreshed NSE data live. Mount a volume here. |
| `TRADEGUARD_ALLOWED_ORIGINS` | Comma-separated origins allowed to call the API from another site, e.g. the GitHub Pages URL. |
| `TRADEGUARD_ALLOW_CLIENT_STATE` | `1` lets a request carry its own rules, trades and clock. For tests and demos only. |
| `TRADEGUARD_RATE_PER_MINUTE` | Requests per minute per IP (default 60). |
| `PORT`, `HOST` | Listen address (default `0.0.0.0:8080`). |

If the site stays on GitHub Pages, open `app.html?api=https://your-host` and add the Pages origin to `TRADEGUARD_ALLOWED_ORIGINS`.

## What is real and what is not

- **Real:** the rules engine, NSE lot sizes, price bands, F&O ban list, expiries and charges, the agent team, the journal, login.
- **Data:** NSE end-of-day files, refreshed every 6 hours from `nsearchives.nseindia.com` (a bundled snapshot is the fallback). There is **no live quote feed**; the trader types the price. A live feed needs a broker or data-vendor licence.
- **AI:** only rewrites wording. Every number and every verdict level is computed in Python, and AI text containing a number the engine did not produce, or sounding like advice, is dropped (ADR 0003).
- **Read-only:** no route places, changes or cancels an order. "Log as placed" is a note the trader makes after using their own broker.

## Before launch

- Add the NSE trading holidays for the year to `HOLIDAYS` in `tradeguard/market.py` (only 25 Dec is in).
- Confirm the SENSEX lot size in `BSE_INDEX` against the BSE circular.
- Decide the "Resize to N" wording with the compliance open question in `docs/compliance.md`.
- Test the AI path once with a real key (it is only tested against a fake transport).
