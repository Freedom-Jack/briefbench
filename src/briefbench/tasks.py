"""Validate and freeze task files for ab --task."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

from . import feedback, handoff as handoff_observer, operational_replay
from .errors import UsageError, require
from .log import json_object
from .experiment import TASK_TYPES

FORMAT = 1
_TEXT = ("id", "repo", "prompt", "type", "goal", "check")      # required, non-empty
_OPTIONAL = ("set", "commit", "setup", "stratum", "generator_sha256", "checker_sha256")    # text, may be empty

def load(path: Path, *, verbatim=False) -> dict:
    """Resolve the repo relative to its task file and retain the exact file hash."""
    path = Path(path)
    try:
        data = path.read_bytes()
        task = json_object(data)
    except (OSError, ValueError, RecursionError) as e:
        raise UsageError(f"can't read the task file {path}: {e}") from None
    def check(ok, reason):
        require(ok, f"the task file {path} {reason}")
    require(type(task.get("format")) is int and task["format"] == FORMAT, f"{path} is not a task file this briefbench reads (format {FORMAT}).")
    missing = [key for key in _TEXT if not isinstance(task.get(key), str) or not task[key].strip()]
    wrong = [key for key in _OPTIONAL if not isinstance(task.get(key, ""), str)]
    for key in ("protected", "facts"):            # facts: what the stand-in requester knows (added 2026-11-10)
        given = task.get(key, [])
        if not isinstance(given, list) or not all(isinstance(p, str) and (p.strip() or key == "protected")
                                                  for p in given):
            wrong.append(key)
    if missing or wrong:
        raise UsageError(f"the task file {path} has " + "; ".join(
            ([f"no {', '.join(missing)}"] if missing else []) + ([f"a bad {', '.join(wrong)}"] if wrong else [])) + ".")
    check(task["type"] in TASK_TYPES, f"has type {task['type']!r}. Use one of {', '.join(TASK_TYPES)}.")
    evaluation = task.get("evaluation", "check")
    if "brief_case" in task:
        check(task["brief_case"] in ("match","unrelated","ambiguous"), "has an invalid Brief applicability group.")
    check(evaluation in ("check", "human"), "has an invalid evaluation. Use check or human.")
    rubric = task.get("rubric")
    check(rubric is None or isinstance(rubric, str), "has an invalid rubric path.")
    repo = (path.parent / task["repo"]).resolve()
    check(repo.is_dir(), f"names a repo that isn't there: {repo}")
    if evaluation == "human":
        check(rubric and (path.parent / rubric).is_file(), "needs an existing private rubric for human review.")
        check(not (path.parent / rubric).resolve().is_relative_to(repo), "must keep its human rubric outside the worker repo.")
    metrics = task.get("check_metrics", [])
    check(isinstance(metrics, list) and all(isinstance(k, str) and k.isidentifier() for k in metrics)
          and len(set(metrics)) == len(metrics), "has invalid check metric names.")
    strict = task.get("strict_check_metrics", False)
    check(type(strict) is bool and (not strict or metrics), "needs named metrics for a strict final check.")
    handoff = task.get("handoff")
    if handoff is not None and (not isinstance(handoff, dict) or set(handoff) != {"submission", "receipt", "before"}
            or not all(isinstance(n, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", n) for n in handoff.values())
            or len(set(handoff.values())) != 3):
        raise UsageError(f"the task file {path} has an invalid handoff contract.")
    dependencies = task.get("checker_dependencies_sha256", {})
    check(isinstance(dependencies, dict), "has invalid checker dependencies.")
    for name, expected in dependencies.items():
        dependency = (path.parent / name).resolve() if isinstance(name, str) else path
        if (not isinstance(expected, str) or len(expected) != 64 or not dependency.is_file()
                or dependency.is_relative_to(repo)
                or hashlib.sha256(dependency.read_bytes()).hexdigest() != expected):
            raise UsageError(f"the task file {path} has a missing, changed or exposed checker dependency.")
    observed = {}
    for kind, observer in (("feedback", feedback), ("replay", operational_replay)):
        receipt = task.get(kind)
        if receipt is None:
            continue
        private = (path.parent / receipt).resolve() if isinstance(receipt, str) else None
        if (handoff or observed or not private or private.parent != path.resolve().parent
                or not any((path.parent / name).resolve() == private for name in dependencies)
                or task.get(f"{kind}_observer_sha256") != observer.fingerprint()):
            raise UsageError(f"the task file {path} has unpinned or conflicting {kind} materials.")
        observed[kind] = observer.contract(private)
    return {"id": task["id"], "set": task.get("set") or None, "stratum": task.get("stratum") or None, "repo": str(repo),
            "commit": task.get("commit") or None, "prompt": task["prompt"] if verbatim else task["prompt"].strip(), "type": task["type"],
            "goal": task["goal"].strip(), "check": task["check"].strip(), "setup": task.get("setup", "").strip(),
            "protected": task.get("protected", []), "facts": [f.strip() for f in task.get("facts", [])],
            "file": str(path.resolve()), "sha256": hashlib.sha256(data).hexdigest(),
            **{key: task.get(key) or None for key in ("generator_sha256", "checker_sha256")},
            "evaluation": evaluation, "rubric": str((path.parent / rubric).resolve()) if rubric else None,
            **({"brief_case":task["brief_case"]} if "brief_case" in task else {}),
            **({"check_metrics": metrics} if metrics else {}),
            **({"strict_check_metrics": True} if strict else {}),
            **({"handoff": handoff, "handoff_observer_sha256": handoff_observer.fingerprint()} if handoff else {}),
            **observed,
            **({"checker_dependencies_sha256": dependencies} if dependencies else {})}

def require_check(found):
    """Reject human-evaluated materials before CLI discovery or any check-only execution."""
    if any(t.get("evaluation", "check") != "check" for t in found):
        raise UsageError("Human review required. Plan a separate blind human review for human-evaluated tasks.")

def read_list(path):
    """Load and check every task before planning or running the first pair."""
    try:
        names = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    except OSError as e:
        raise UsageError(f"can't read the task list {path}: {e}") from None
    found = [load(path.parent / name) for name in names]
    require_check(found)
    return found

def freeze(list_path: Path, kinds=None, *, inventory=None) -> dict:
    """Freeze unique files and dependencies in order, reserves included."""
    path = Path(list_path)
    found = read_list(path)
    sets, makers, checkers = ({t[key] for t in found} for key in ("set", "generator_sha256", "checker_sha256"))
    if not found or None in sets | makers or len(sets) != 1 or len(makers) != 1 or len(checkers) != 1:
        raise UsageError(f"Task list {path} must use one set, one generator and one checker.")
    hashes = [t["sha256"] for t in found]
    require(len(set(hashes)) == len(hashes), f"the task list {path} names a task file twice.")
    if kinds and (odd := [t["id"] for t in found if t["stratum"] not in kinds]):
        raise UsageError(f"the task list {path} has tasks of no kind the experiment tests: {', '.join(odd[:3])}.")
    dependencies = [t.get("checker_dependencies_sha256", {}) for t in found]
    require(all(d == dependencies[0] for d in dependencies), f"the task list {path} mixes checker dependency versions.")
    if inventory is not None:
        inventory.extend(found)
    return {"set": sets.pop(), "generator_sha256": makers.pop(), "checker_sha256": checkers.pop(),
            "tasks_sha256": hashlib.sha256("\n".join(hashes).encode()).hexdigest(), "tasks": hashes,
            **({"handoff_observer_sha256": handoff_observer.fingerprint()} if any(t.get("handoff") for t in found) else {}),
            **({"checker_dependencies_sha256": dependencies[0]} if dependencies[0] else {})}
