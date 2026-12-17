# TradeGuard: instructions for coding agents

TradeGuard is an AI trading copilot that checks a retail trader's planned trade against the trader's own risk rules, before they place it. Read [README.md](README.md) for the product and [docs/compliance.md](docs/compliance.md) for the hard limits.

## Hard rules

- Never add code, prompts or tools that recommend what to buy or sell.
- Never add a tool that places, modifies or cancels orders. Account access is read-only.
- The trader always decides. A verdict only warns; it never blocks.
- All numbers (risk, % of capital, rule checks) are calculated in Python, never by the AI.
- Use only made-up trades in tests and demos. Never commit secrets or real account data.

## Working in this repo

- Python 3.11+. Install with `pip install -e ".[dev]"`, run tests with `pytest`.
- Follow [CONTRIBUTING.md](CONTRIBUTING.md).
- Use the vocabulary in [GLOSSARY.md](GLOSSARY.md) and respect the decisions in [docs/adr/](docs/adr/).

## Agent skills

### Issue tracker

Issues and specs live in GitHub Issues for `ispclaude25-ux/repo-3`. See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-role vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
