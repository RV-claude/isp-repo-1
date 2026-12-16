# The agent runs inside the Claude app, with our rules engine as a local MCP server

TradeGuard v1 has no app of its own. The trader chats with Claude (desktop app, Pro plan), and Claude calls our rules engine through a local MCP server for every number, the same way it reaches Kite MCP. We chose this because it needs no paid API key, it sits next to Kite MCP for v2, and it keeps the maths in code while Claude only explains it.

## Considered Options

- **Streamlit or Telegram app calling the Claude API:** needs a paid API key and more code before anything works. Still possible later for a broker white-label.
- **Streamlit app with no AI:** simpler, but not an agent, and the explanations would be fixed templates.

## Consequences

- The "front end" is Claude's chat. Screenshots of v1 are Claude conversations.
- Every rule and number lives in Python, so it can be tested without Claude.
