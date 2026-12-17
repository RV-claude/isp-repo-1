# Compliance boundaries

What TradeGuard is allowed to do, what it must never do, and why. Every feature, prompt and pull request has to stay inside these lines.

> This is our group's reading of public sources for a student project. It is not legal advice. Open questions are listed at the bottom.

## Why we changed direction

Our first idea was an agent that tells traders what to buy and sell. During research we found two things:

1. In India, only **SEBI-registered research analysts and investment advisers** may give buy/sell recommendations.
2. SEBI has **treated algorithm-generated calls as research recommendations** ([Moneylife](https://www.moneylife.in/article/research-analyst-registrations-of-prerna-sharma-and-priyanka-yadav-cancelled-by-sebi-over-serious-regulatory-lapses/81628.html)). An AI tool that gives tips would count as one.

So TradeGuard became a **guardrail**, not a tip service. This also fits the problem better: traders lose money through poor discipline, not because they lack tools (see [The problem](../README.md#the-problem)).

Decision logged in [IDEAS.md](../IDEAS.md#decision-log) on 2026-12-11.

## Allowed and forbidden

| ✅ TradeGuard may | ❌ TradeGuard must never |
| --- | --- |
| Check a trade **the trader already planned** against **the trader's own** rules | Suggest what to buy or sell, or when |
| Show the numbers: maximum loss, % of capital at risk, margin used | Suggest a "better" trade, strike, quantity or entry instead |
| Name which of the trader's rules a trade breaks | Rate stocks, give price targets or predict the market |
| Flag risky habits: revenge trading, overtrading, size doubled after a loss | Place, modify or cancel any order |
| Read account data (positions, margins, quotes) in **read-only** mode | Get write access to the trading account |
| Keep a journal and write a weekly review of the trader's own trades | Make the final decision for the trader |
| Run an idea on paper or past data in practice mode | Hide how a warning was worked out |

When a user asks for a tip ("What should I buy?", "Is this a good stock?"), TradeGuard says it can't recommend trades and offers to check a trade the user has in mind against their rules.

## Design rules we enforce in code

1. **Human in the loop.** Every verdict (OK / Warning / Breaks a rule) is advice to the trader, never an action. The trader places every order.
2. **Read-only access.** The agent connects to the account only through [Kite MCP](https://zerodha.com/products/mcp/) in read-only mode. Our code must not expose any order-placement tool to the agent (issue #20).
3. **Code does the maths.** Maximum loss, % of capital and rule checks come from the Python rules engine, not from the AI. The AI only explains the result in plain language.
4. **No black box.** Every warning names the rule it applied and the numbers behind it.
5. **Audit log.** Every check is logged with the planned trade, the verdict and the time (issue #20).
6. **Refusal tested.** We test that the copilot refuses requests for tips and orders, including prompt-injection attempts (issue #23).
7. **Data protection.** The repository is public. No API keys, logins or real account data are committed; keys live only in `.env`. Tests and demos use made-up trades.
8. **Disclaimer.** The app and README say clearly that TradeGuard is a student project, not investment advice, and not a SEBI-registered research analyst or investment adviser.

## Regulations to keep in mind

| Rule | Why it matters for us | Source |
| --- | --- | --- |
| Only SEBI-registered research analysts and investment advisers may give recommendations; algorithm-generated calls have been treated as recommendations | Main reason TradeGuard gives no tips | [Moneylife](https://www.moneylife.in/article/research-analyst-registrations-of-prerna-sharma-and-priyanka-yadav-cancelled-by-sebi-over-serious-regulatory-lapses/81628.html) |
| SEBI's retail algo trading framework applies to all brokers from 1 April 2026 | Automated API trading brings registration and broker duties, one reason we don't place orders | [Business Standard](https://www.business-standard.com/markets/news/sebi-extends-retail-algo-trading-framework-rollout-to-2026-125093000956_1.html) |
| SEBI's upcoming AI guidelines will keep a human in the loop | Matches our design: the trader always decides | [YourStory](https://yourstory.com/2026/11/sebi-issue-ai-usage-guidelines-investor-protection) |

## Open questions

- [ ] Where exactly is the line between "checking the user's own trade" and "giving advice"? For example, is saying "this trade risks 6% of your capital" fine, but "reduce to 1 lot" not? Check with the instructor or a legal source.
- [ ] Once SEBI publishes its AI guidelines, read them and update this page.
- [ ] Does a weekly review that says "this rule would have saved you money" stay on the right side of the line?
