# Deploying the live TradeGuard service

One Python process serves the website (`site/`) and the JSON API (`/api/...`). Any host that runs a Docker image works (Render, Fly.io, Railway, a VPS).

```bash
docker build -t tradeguard .
docker run -p 8080:8080 -v tradeguard-data:/data \
  -e SUPABASE_URL=... -e SUPABASE_ANON_KEY=... -e ANTHROPIC_API_KEY=... tradeguard
```

Set secrets in the host's own settings panel. Never commit them, and never put them in `site/`.

| Variable | What it does |
|---|---|
| `SUPABASE_URL` and `SUPABASE_ANON_KEY` | Turns on login with your Supabase project (Project Settings > API: the Project URL and the `anon` public key). The console shows an email and password sign-in box, and the server asks Supabase who each token belongs to, so every token type works. The anon key is public by design. **With no login setting the service is single-user and open: do not share the link widely.** |
| `SUPABASE_JWT_SECRET` | Optional: verifies older HS256 tokens locally. Not needed when the two settings above are set. |
| `ANTHROPIC_API_KEY` | Lets the agents word their findings with AI. Optional. Without it they use the engine's wording. |
| `TRADEGUARD_MODEL` | Model for the agents (default `claude-haiku-5-5`). |
| `TRADEGUARD_STORE` | `sqlite` (default) keeps the journal in a local file. `supabase` keeps each trader's rules, trades and check log in your Supabase project, so nothing is lost when the server restarts. Run `docs/supabase.sql` in Supabase's SQL Editor **first**. Needs the two Supabase settings above; the server uses each trader's own login token, so no secret key is needed. |
| `TRADEGUARD_DATA_DIR` | Where the SQLite journal and the refreshed NSE data live. Mount a volume here. |
| `TRADEGUARD_ALLOWED_ORIGINS` | Comma-separated origins allowed to call the API from another site, e.g. the GitHub Pages URL. |
| `TRADEGUARD_RATE_PER_MINUTE` | Requests per minute per IP (default 60). |
| `PORT`, `HOST` | Listen address (default `0.0.0.0:8080`). |

If the site stays on GitHub Pages, open `app.html?api=https://your-host` and add the Pages origin to `TRADEGUARD_ALLOWED_ORIGINS`.

## Host it on Render (about 5 minutes)

1. Sign in at render.com with GitHub and choose **New > Blueprint**. Pick this repo. It reads `render.yaml` and builds the Dockerfile.
2. In the new service's **Environment** tab, add `SUPABASE_URL` and `SUPABASE_ANON_KEY` from your Supabase project (Project Settings > API), and `ANTHROPIC_API_KEY` if you want AI wording. In Supabase, make sure **Authentication > Providers > Email** is on (turn "Confirm email" off while testing). Without the two Supabase settings the service is open to anyone.
3. When it is live, open `https://<your-service>.onrender.com/app.html`. To use the console from GitHub Pages instead, set `API_URL` near the top of `site/app.html` to that address.

The free plan has no persistent disk, so the journal resets whenever the service restarts or redeploys. For real traders, attach a paid disk mounted at `/data`.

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
