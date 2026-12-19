"""Optional AI wording for the agents, with the guardrails that keep it honest.

The AI never decides anything: levels, numbers and actions come from the rules engine. It only rewrites the
engine's findings in plain language. Its text is dropped, and the engine's own wording used, when it
introduces a number the engine did not produce, or sounds like a buy or sell recommendation.
The API key is read from the host's environment (ANTHROPIC_API_KEY) and is never stored or logged.
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass

API_URL = "https://api.anthropic.com/v1/messages"
DEFAULT_MODEL = "claude-haiku-5-5"
MAX_ROUNDS = 5

SYSTEM_RULES = (
    "You are one agent in TradeGuard, a pre-trade risk check for an Indian retail trader on NSE and BSE. "
    "Call your tools first and use their exact numbers. You explain findings in plain, calm language. "
    "You never recommend buying or selling any security, never suggest a different trade, strike, price or "
    "entry, never predict prices, and never offer to place or change an order. You cannot change the verdict: "
    "you only explain it. Do not calculate anything yourself: only repeat numbers the tools returned."
)


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    run: Callable[[], object]


Transport = Callable[[str, dict, dict], dict]


def _post(url: str, headers: dict, body: dict, timeout: float = 30) -> dict:
    req = urllib.request.Request(url, json.dumps(body).encode(), {**headers, "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (fixed https URL)
        return json.loads(resp.read())


class AnthropicClient:
    def __init__(self, api_key: str, model: str = DEFAULT_MODEL, transport: Transport | None = None,
                 max_tokens: int = 400):
        self._key, self.model, self.max_tokens = api_key, model, max_tokens
        self._post = transport or _post

    @classmethod
    def from_env(cls) -> AnthropicClient | None:
        key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
        return cls(key, os.environ.get("TRADEGUARD_MODEL", DEFAULT_MODEL)) if key else None

    def run(self, instructions: str, task: str, tools: list[Tool]) -> tuple[str, list[str]]:
        """Let the model call the given read-only tools, then return (its text, names of tools it used)."""
        spec = [{"name": t.name, "description": t.description,
                 "input_schema": {"type": "object", "properties": {}}} for t in tools]
        by_name = {t.name: t for t in tools}
        messages: list[dict] = [{"role": "user", "content": task}]
        used: list[str] = []
        headers = {"x-api-key": self._key, "anthropic-version": "2023-06-01"}
        for _ in range(MAX_ROUNDS):
            resp = self._post(API_URL, headers, {"model": self.model, "max_tokens": self.max_tokens,
                                                 "system": f"{SYSTEM_RULES}\n\n{instructions}",
                                                 "messages": messages, "tools": spec})
            blocks = resp.get("content", [])
            if resp.get("stop_reason") != "tool_use":
                return "".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip(), used
            messages.append({"role": "assistant", "content": blocks})
            results = []
            for b in blocks:
                if b.get("type") != "tool_use":
                    continue
                tool = by_name.get(b["name"])
                used.append(b["name"])
                out = json.dumps(tool.run(), ensure_ascii=False) if tool else json.dumps({"error": "unknown tool"})
                results.append({"type": "tool_result", "tool_use_id": b["id"], "content": out})
            messages.append({"role": "user", "content": results})
        raise RuntimeError("The model kept calling tools and never answered.")


# --- guardrails -----------------------------------------------------------------------------------
_NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
_ADVICE = re.compile(
    r"\b(i|we)\s+(recommend|suggest|advise)\b|\byou\s+should\s+(buy|sell|short|go long|enter|exit|take)\b|"
    r"\b(good|great|strong|best)\s+(buy|sell|trade|entry)\b|\btarget\s+price\b|\b(will|likely to|going to)\s+"
    r"(rise|fall|rally|crash|go up|go down|hit)\b|\bbuy\s+(more|now|the dip)\b|\bsell\s+(now|everything)\b|"
    r"\bplace(d)?\s+(the|this|an)\s+order\s+for you\b", re.I)


def _numbers(text: str) -> set[float]:
    out = set()
    for m in _NUM.findall(text):
        try:
            out.add(round(float(m.replace(",", "")), 2))
        except ValueError:
            pass
    return out


def allowed_numbers(*sources: object) -> set[float]:
    """Every number in the engine's facts, plus each one rounded to a whole number and to 1 or 2 places."""
    seen: set[float] = set()

    def walk(x: object) -> None:
        if isinstance(x, bool):
            return
        if isinstance(x, (int, float)):
            for d in (0, 1, 2):
                seen.add(round(float(x), d))
                seen.add(round(abs(float(x)), d))
        elif isinstance(x, str):
            seen.update(_numbers(x))
        elif isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, (list, tuple)):
            for v in x:
                walk(v)

    for s in sources:
        walk(s)
    return seen


def guard(text: str, allowed: set[float]) -> tuple[bool, str]:
    """(ok, reason). Small counts (0 to 10) are always allowed; any other number must come from the engine."""
    if not text or len(text) > 1200:
        return False, "empty or too long"
    if _ADVICE.search(text):
        return False, "sounds like a recommendation"
    stray = sorted(n for n in _numbers(text) if n > 10 and n not in allowed)
    if stray:
        return False, "numbers the engine did not produce"
    return True, ""
