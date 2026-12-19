"""A stand-in for the Anthropic client, so the Claude path is tested without a network or a key."""

import json
from types import SimpleNamespace


def text(t):
    return SimpleNamespace(type="text", text=t)


def response(stop_reason, *blocks):
    return SimpleNamespace(stop_reason=stop_reason, content=list(blocks))


class FakeClaude:
    """answer(system, tool_output) -> dict (the agent's final JSON) or a response object.

    Agents with tools get one tool call first; the tool's output is passed to answer()."""

    def __init__(self, answer):
        self.answer = answer
        self.requests = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **request):
        self.requests.append(request)
        last = request["messages"][-1]["content"]
        if request.get("tools") and isinstance(last, str):
            tool = request["tools"][0]["name"]
            return response("tool_use", SimpleNamespace(type="tool_use", id="t1", name=tool, input={}))
        output = json.loads(last[0]["content"]) if isinstance(last, list) else None
        result = self.answer(request["system"], output)
        if isinstance(result, dict):
            return response("end_turn", text("Here is my report.\n" + json.dumps(result, ensure_ascii=False)))
        return result
