# Contributing to TradeGuard

How our group works in this repository. Keep it simple and follow these steps every time.

## Before you start

1. Pick an open issue from the [milestones](https://github.com/ispclaude25-ux/repo-3/milestones), starting with the earliest one.
2. Assign it to yourself so two people don't do the same work.
3. If what you want to do has no issue yet, open one with the bug or feature template first.

## Making a change

1. Update `main`: `git checkout main && git pull`
2. Make a branch named after the issue, e.g. `issue-6-risk-rules` or `fix/issue-12-max-loss`
3. Make small commits with clear messages, e.g. `Add daily loss limit rule`
4. Push your branch and open a pull request into `main`
5. Write `Closes #<issue number>` in the PR description so the issue closes when it's merged
6. Ask at least one other group member to review it. Don't merge your own PR without a review.

## Rules everyone follows

These come from [docs/compliance.md](docs/compliance.md) and are not optional.

- **No buy/sell tips.** No code, prompt or message may recommend what to buy or sell.
- **No order placement.** The agent only ever gets read-only account access.
- **The trader decides.** Every verdict is a warning; the trader always makes the final call.
- **Code does the maths.** Max loss, % of capital and rule checks are calculated in the rules engine, never by the AI.
- **No secrets in the repo.** This repository is public. API keys, Zerodha logins and tokens go only in `.env`, which is ignored by git.
- **No real trading data.** Use only made-up sample trades. Never commit anyone's real positions, P&L or account details.

## Code style

- Python 3.11+
- Lint and format with `ruff` (`ruff check .` and `ruff format .`); the settings are in `pyproject.toml`
- Every new risk rule gets a test in `tests/` for each level it can produce (OK, and Warning and/or Breaks a rule)

## Writing docs

- Use plain, simple English
- Every figure or claim about SEBI, brokers or the market needs a source from [docs/research.md](docs/research.md)
