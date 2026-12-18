"""Record native instruction loads and guard prompt submission without emitting task context."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

def digest(data):
    return hashlib.sha256(data).hexdigest()

def rows(path):
    try:
        return [json.loads(line) for line in path.read_bytes().splitlines()]
    except (FileNotFoundError, ValueError):
        return []

def append(path, item):
    from briefbench.log import private_fd
    fd = private_fd(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND)
    with os.fdopen(fd, "ab", buffering=0) as handle:
        handle.write(json.dumps(item).encode() + b"\n")

def sources(events, session):
    return sorted([row["source"], row["sha256"]] for row in events
                  if row["event"] == "load" and row["session"] == session)

def handle(config, item):
    events = Path(config["receipt"])
    session = item.get("session_id")
    if not isinstance(session, str) or not session:
        return False
    event = item.get("hook_event_name")
    base = {"session": session}
    if event == "InstructionsLoaded":
        if item.get("load_reason") == "session_start":
            path = Path(item["file_path"]).resolve()
            expected = config["paths"].get(str(path))
            observed = (digest(path.read_bytes())
                        if expected and item.get("memory_type") == expected[1] else "")
            append(events, base | {"event": "load", "source": expected[0] if expected else "other",
                                  "sha256": observed})
        return True
    if event not in ("SessionStart", "UserPromptSubmit"):
        return False
    # Instruction-load hooks are asynchronous. Hold submission until the observed sources match.
    expected = config["sources"]
    expiry = time.monotonic() + 2
    while time.monotonic() < expiry:
        observed = sources(rows(events), session)
        if observed == expected:
            break
        if any(source not in expected for source in observed):
            return False
        time.sleep(0.05)
    else:
        return False
    if event == "SessionStart":
        append(events, base | {"event": "start"})
        return True
    prompt = item.get("prompt")
    if (not isinstance(prompt, str) or digest(prompt.encode()) != config["prompt_sha256"]
            or (base | {"event": "start"}) not in rows(events)):
        return False
    append(events, base | {"event": "submit", "prompt_sha256": config["prompt_sha256"]})
    return config["permit"] is True


if __name__ == "__main__":
    try:
        accepted = handle(json.loads(Path(sys.argv[1]).read_bytes()), json.load(sys.stdin))
    except (OSError, ValueError, TypeError, KeyError):
        accepted = False
    if not accepted:
        print("The project-rule study blocked this request before inference.", file=sys.stderr)
        sys.exit(2)
