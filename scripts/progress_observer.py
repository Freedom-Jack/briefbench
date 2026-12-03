"""A text-only test client for recorded or live tool-worker output."""
import json
from itertools import groupby


def visible(event):
    if event.get("type") != "assistant" or event.get("parent_tool_use_id") is not None:
        return []
    msg = event.get("message", {})
    items = []
    for block in msg.get("content", []):
        if block.get("type") == "text" and (text := block.get("text", "").strip()):
            items.append(("note", msg["id"], text))
        if block.get("type") == "tool_use":
            items.append(("tool", msg["id"], block["name"]))
    return items


def render(stream):
    for line in stream:
        if line.strip():
            yield from visible(json.loads(line))


def summary(blocks):
    tools = [i for i, item in enumerate(blocks) if item[0] == "tool"]
    if not tools:
        raise ValueError("Expected a tool-using worker.")
    phases = [[text for kind, _, text in blocks[start:end] if kind == "note"]
              for start, end in [(0, tools[0]), (tools[0], tools[-1]), (tools[-1] + 1, len(blocks))]]
    steps = []
    note = False
    for _, group in groupby(blocks, key=lambda x: x[1]):
        tool = False
        for kind, _, _ in group:
            note |= kind == "note"
            tool |= kind == "tool"
        if tool:
            steps.append(not note)
            note = False
    return {"initial": phases[0], "intermediate": phases[1], "closing": phases[2],
            "steps": len(steps), "longest_silent": max((sum(g) for key, g in groupby(steps) if key), default=0)}


if __name__ == "__main__":
    import sys

    for kind, _, value in render(sys.stdin):
        if kind == "note":
            print(value, flush=True)
