"""Frozen public settings profiles and a request-only selector, independent of the worker's hidden evaluation."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from briefbench.errors import ConfigError

REQUEST = '''Choose the run profile for the user's task from the supplied public advice.
Use only this request and the visible project files. Do not execute the task,
change any files, ask questions, expand its goal, or invent an additional profile.
Select the profile whose stated applicability best matches the actual work.
Return exactly one JSON object: {{"profile": "profile name", "reason": "short reason"}}.

Public source and profiles:
{policy}

User request:
{request}
'''


def freeze(path: Path) -> dict:
    try:
        content = path.read_bytes()
        data = json.loads(content)
    except (OSError, ValueError) as error:
        raise ConfigError(f"cannot read the settings policy: {error}") from error
    if (not isinstance(data, dict) or type(data.get("format")) is not int or data.get("format") != 1
            or not isinstance(data.get("source"), str) or not data["source"].strip()
            or not isinstance(data.get("profiles"), dict) or not data["profiles"]):
        raise ConfigError("a settings policy needs format 1, a public source and named profiles")
    for name, profile in data["profiles"].items():
        if (not isinstance(name, str) or not name.strip() or not isinstance(profile, dict)
                or set(profile) != {"model", "effort", "condition"}
                or any(not isinstance(profile[key], str) or not profile[key].strip()
                       for key in ("model", "effort", "condition"))):
            raise ConfigError("each named profile needs explicit model, effort and applicability condition")
    return {"path": str(path.resolve()), "sha256": hashlib.sha256(content).hexdigest(), "content": data,
            "renderer_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


def check_unchanged(policy: dict) -> None:
    if freeze(Path(policy["path"])) != policy:
        raise ConfigError("the frozen settings policy or selector request changed; start a new experiment")


def request(policy: dict, prompt: str) -> str:
    # The caller supplies only the user's visible request, never the task ID,
    # source-family label, hidden goal, answer key, check or prior outcomes.
    return REQUEST.format(policy=json.dumps(policy["content"], ensure_ascii=False), request=prompt)


def selected(policy: dict, reply: str) -> tuple[str, dict, str]:
    try:
        data = json.loads(reply)
    except ValueError as error:
        raise ConfigError("the profile selector did not return a JSON object") from error
    if (not isinstance(data, dict) or set(data) != {"profile", "reason"}
            or not isinstance(data["profile"], str) or data["profile"] not in policy["content"]["profiles"]
            or not isinstance(data["reason"], str) or not data["reason"].strip()):
        raise ConfigError("the profile selector must choose one frozen profile and give a reason")
    return data["profile"], policy["content"]["profiles"][data["profile"]], data["reason"]
