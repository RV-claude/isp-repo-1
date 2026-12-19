"""Calling Claude for an agent: a small manual tool loop over the calculators.

Optional: needs `pip install -e ".[ai]"` and an Anthropic credential. Everything works without it: the
agents then report straight from the code. A manual loop (not the SDK's tool runner) so every tool result
comes from our calculators and every answer goes through the guardrail before anyone sees it.
"""

from __future__ import annotations

import json
from collections.abc import Callable

MODEL = "claude-opus-5-5"
FALLBACK_BETA = "server-side-fallback-2026-07-01"
MAX_TOOL_TURNS = 4

try:
    import anthropic

    API_ERRORS: tuple[type[Exception], ...] = (
        anthropic.AuthenticationError,
        anthropic.RateLimitError,
        anthropic.APIStatusError,
        anthropic.APIConnectionError,
    )
except ImportError:  # the [ai] extra isn't installed
    anthropic = None
    API_ERRORS = ()


class ClaudeUnavailable(RuntimeError):
    """Claude couldn't answer; the caller falls back to the code's own report."""


def make_client():
    if anthropic is None:
        raise ClaudeUnavailable('The Claude SDK isn\'t installed: pip install -e ".[ai]"')
    return anthropic.Anthropic()  # reads ANTHROPIC_API_KEY or an `ant auth login` profile


def last_json_object(text: str) -> dict:
    """The last JSON object in the text (the agents end their answer with one)."""
    for i in range(len(text) - 1, -1, -1):
        if text[i] == "{":
            try:
                value = json.loads(text[i:].strip().removesuffix("```").strip())
            except json.JSONDecodeError:
                continue
            if isinstance(value, dict):
                return value
    raise ClaudeUnavailable("Claude's answer had no JSON object at the end.")


def ask(
    client,
    system: str,
    user: str,
    tools: dict[str, tuple[str, Callable[[], dict]]] | None = None,
    effort: str = "low",
) -> dict:
    """Run one agent. tools maps a tool name to (description, function with no arguments)."""
    tools = tools or {}
    tool_defs = [
        {
            "name": name,
            "description": description,
            "input_schema": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False,
            },
            "strict": True,
        }
        for name, (description, _) in tools.items()
    ]
    messages: list[dict] = [{"role": "user", "content": user}]
    for _ in range(MAX_TOOL_TURNS + 1):
        request = dict(
            model=MODEL,
            max_tokens=16000,
            system=system,
            messages=messages,
            output_config={"effort": effort},
            betas=[FALLBACK_BETA],
            fallbacks="default",  # if a model declines, the API retries on a fallback model
        )
        if tool_defs:
            request["tools"] = tool_defs
        try:
            response = client.beta.messages.create(**request)
        except API_ERRORS as err:
            raise ClaudeUnavailable(f"Claude API error: {type(err).__name__}") from err
        if response.stop_reason == "refusal":
            raise ClaudeUnavailable("Claude declined this request.")
        if response.stop_reason == "max_tokens":
            raise ClaudeUnavailable("Claude's answer was cut off.")
        if response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})
            results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue
                if block.name in tools:
                    content, error = json.dumps(tools[block.name][1](), ensure_ascii=False), False
                else:
                    content, error = f"Unknown tool {block.name}.", True
                results.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": content, "is_error": error}
                )
            messages.append({"role": "user", "content": results})
            continue
        text = "".join(block.text for block in response.content if block.type == "text")
        return last_json_object(text)
    raise ClaudeUnavailable("Too many tool calls.")
