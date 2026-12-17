"""Experiments, frozen by `init`, and the settings kept for each repo. Vendor-neutral."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Mapping

from .errors import ConfigError, UsageError
from .log import data_dir, json_object

FORMAT = 1
# Legacy rules without a kind use the two-step boundaries (docs/design.md, Decision rules).
RULE = {"kind": "two-step", "first": 20, "adopt_first": 16, "stop_first": 10, "second": 40, "adopt_second": 27,
        "max_trials": 40}
FIXED_TRIALS = (10, 1000)          # the planned number of trials a fixed rule may have
# Legacy trials default to a blind pick when the checks cannot decide.
SCORINGS = ("pick", "check")
# Development and calibration do not establish a public finding.
STAGES = ("development", "calibration", "test", "replication")

def stage_text(exp: dict) -> str | None:
    """How a report names an experiment's stage, with its plan's commit; None for one frozen before stages."""
    if not (stage := exp.get("stage")):
        return None
    text = {"development": "development, not evidence", "calibration": "a calibration: development, not evidence",
            "test": "a first test", "replication": f"a replication of {exp.get('replicates')}"}[stage]
    return text + (f", plan {exp['plan']['commit'][:12]}" if exp.get("plan") else "")

def fixed_rule(trials: int, alpha: float = 0.05, net_min: float = 0.15) -> dict:
    """One two-sided sign test after N trials including ties, with a minimum net preference."""
    return {"kind": "fixed", "trials": trials, "alpha": alpha, "net_min": net_min}

def rule_kind(rule: dict) -> str:
    return rule.get("kind", "two-step")

# Version 2 freezes a fresh or single-process interview. Earlier one-shot and multi-turn
# treatments remain readable by score, but ab must never silently upgrade a frozen renderer.
RENDER = "skill-interview/2"
# Task files use a confined stand-in answering only from frozen facts.
RENDER_STAND_IN = "skill-interview/2+stand-in/1"
RENDERS_STAND_IN = ("skill-questions/1+stand-in/1", "skill-interview/1+stand-in/1", RENDER_STAND_IN)
TASK_TYPES = ("code", "writing", "research", "analysis", "other")
_NAME = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}")

def check_name(name: str) -> str:
    UsageError.reject_if(not _NAME.fullmatch(name), "an experiment name is 1-64 lower-case letters, digits, dots, dashes or underscores.")
    return name

def save(experiment: dict, environ: Mapping[str, str]) -> Path:
    path = data_dir(environ) / "experiments" / f"{check_name(experiment['name'])}.json"
    UsageError.reject_if(path.exists(), f"Experiment {experiment['name']} is frozen. Pick another name.")
    write_private(path, experiment)
    return path

def load(name: str | None, environ: Mapping[str, str]) -> dict:
    """The named experiment, or the newest one."""
    folder = data_dir(environ) / "experiments"
    if name:
        path = folder / f"{check_name(name)}.json"
        ConfigError.reject_if(not path.exists(), f"there is no experiment called {name}. `briefbench init {name}` makes one.")
    else:
        try:
            path = max(folder.glob("*.json"), key=lambda p: json_object(p.read_bytes())["created"], default=None)
        except (OSError, KeyError, TypeError, ValueError, RecursionError):
            raise ConfigError("Cannot read frozen experiments. Specify a name or inspect the original plans.") from None
        ConfigError.reject_if(not path, "there is no experiment yet. Make one with `briefbench init <name>`.")
    try:
        experiment = json_object(path.read_bytes())
    except (OSError, ValueError, RecursionError) as error:
        raise ConfigError(f"Cannot read frozen experiment {path.stem}.") from error
    if type(experiment.get("format")) is not int or experiment["format"] != FORMAT:
        raise ConfigError(f"{path} is not an experiment this version of briefbench can read.")
    return experiment

def repo_settings(root: Path, environ: Mapping[str, str]) -> dict | None:
    path = data_dir(environ) / "repos.json"
    return (json.loads(path.read_text()) if path.exists() else {}).get(str(root))

def save_repo_settings(root: Path, settings: dict, environ: Mapping[str, str]) -> None:
    path = data_dir(environ) / "repos.json"
    repos = json.loads(path.read_text()) if path.exists() else {}
    repos[str(root)] = settings
    write_private(path, repos)

def write_private(path: Path, value) -> None:
    """JSON readable only by you, written whole: to a new file that then replaces the old one."""
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(value, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(temp, path)
