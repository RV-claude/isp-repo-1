# Deploying TradeGuard on Vercel

TradeGuard runs as one Flask WSGI application on Vercel. The same deployment serves the website in `site/` and the Python JSON API at `/api/...`. Supabase provides Google authentication and persistent, per-user journal storage.

## Vercel setup

The repository is connected to the Vercel project. Add these environment variables to **Production, Preview and Development**:

| Variable | Value |
|---|---|
| `SUPABASE_URL` | Project URL from the dedicated TradeGuard Supabase project |
| `SUPABASE_ANON_KEY` | Supabase legacy anon/public key (or compatible publishable key) |
| `TRADEGUARD_STORE` | `supabase` |
| `TRADEGUARD_DATA_DIR` | `/tmp/tradeguard` |
| `ANTHROPIC_API_KEY` | Optional; enables AI wording only |

Never put Supabase service-role keys or other secrets in browser code. The app uses each signed-in trader's access token with Supabase Row Level Security; it does not need a service-role key.

The `tg_rules`, `tg_trades` and `tg_audit` tables must exist in the TradeGuard Supabase project with RLS enabled. The current project already has these three tables and RLS enabled.

## Supabase Google OAuth

In Supabase **Authentication → URL Configuration**:

- Set the Site URL to the production Vercel URL.
- Add the production Vercel URL and any preview URLs you intend to test to Redirect URLs.
- Keep Google's OAuth redirect/callback URI set to the Supabase callback shown in **Authentication → Providers → Google**. Google redirects to Supabase first; Supabase then redirects to the Vercel app.

The frontend starts Google OAuth through Supabase and returns to the same Vercel page. Password sign-in and refresh also call Supabase directly.

## Data and runtime notes

- Rules, trades and audit records are stored in Supabase, protected by the user's JWT and RLS.
- The bundled NSE snapshot is read-only fallback data. Vercel functions are stateless; `/tmp` is only scratch space and must not be used for durable records.
- NSE refresh is not a persistent background process in a serverless function. The app can still use its bundled snapshot; a scheduled refresh can be added separately if needed.
- The API is same-origin with the website, so no separate Render host or cross-origin allowlist is needed.
- Set `ANTHROPIC_API_KEY` only if AI wording is wanted. The rules engine remains responsible for every calculation and verdict.

## Deploy

Push changes to `main`; the linked Vercel project automatically builds and deploys. Check the deployment's build logs, then test:

1. Open the production Vercel URL.
2. Confirm `/api/health` returns status `ok` and `login_required: true`.
3. Sign in with Google.
4. Save a rule, refresh the page, and confirm the value persists.
5. Create a test journal entry and verify it remains after refresh.

There is no Render service or Docker host in this deployment.
