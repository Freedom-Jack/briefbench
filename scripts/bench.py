"""Completed development screens of posted prompting advice, with shared baselines (docs/bench.md).

    uv run briefbench bench make
    uv run briefbench bench run TRICK [--yes] [--limit N]
    uv run briefbench bench board [--write]

The default bench-2 screen covers a trick's source family and two fixed regression sentinels. Missing controls run
on demand, twice per task, and are reused across tricks. A screen ends there; --full explicitly extends it to the
whole eligible bank. --max-tokens is a persistent guardrail checked between tasks, never the normal stopping rule.
Historical bench-1 is available with --bench bench/bench-1.json; its board and records remain separate.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import runpy
import shutil
import subprocess
import sys
from collections import Counter
from contextlib import contextmanager, nullcontext
from pathlib import Path
from statistics import median

from briefbench import cli, experiment, interactive, maintenance, native_guide, native_review, runner, score, settings_policy, treatments
from briefbench.errors import BriefbenchError
from briefbench.log import data_dir, exclusive, prepare, read_entries, workflow_calls
from briefbench.tasks import load, require_check

ROOT = Path(__file__).resolve().parents[1]
RECIPE, TRICKS, BOARD = ROOT / "bench" / "bench-2-codex.json", ROOT / "bench" / "tricks.json", ROOT / "bench" / "board.md"
WORTH = 3        # tasks gained, net, on a trick's own kinds that make it worth a full test
HURT = 2         # tasks lost on any kind that count as hurting
GUESS = {"tokens": 150_000, "seconds": 60}      # one run, until the bench's own plain runs say better
BRIEFING = {"tokens": 60_000, "seconds": 60}    # a skill version's questions, stand-in and rewrite, for one task
RETAIL_REVIEWS = {"retail-detail", "retail-methods"}
# The R10 generator correction keeps archived tasks readable. Only this reviewed pair of
# generator versions is compatible for reporting. New materials always use the current file.
RETAIL_GRADER_WITHOUT_VENV = "1d9b1b8ccbdcfdf1feec4d5cbcc8f19efed7932ad81c80ed1411f5e35edc47f8"
RETAIL_GRADER_WITH_VENV = "aef1f4530322a01f54f0015fa5f6dc1509d08dce019e86705ec1869bae6ccf9f"


# ----------------------------------------------------------------------------- the recipe, the tricks, the tasks

def read(path: Path) -> dict:
    return json.loads(Path(path).read_bytes())

def kinds(recipe: dict) -> list[dict]:
    """Every kind of task in the recipe, in its order, each with its id, `<set>:<name>`, and its set's details."""
    return [k | {"id": f"{s['set']}:{k['name']}", "set": s["set"], "work": s["work"], "generator": s["generator"],
                 "evaluation": s.get("evaluation", "check")}
            for s in recipe["sets"] for k in s["kinds"]]

def home(recipe: dict) -> Path:
    return data_dir(os.environ) / "bench" / recipe["name"]

def set_home(recipe, spec):
    source = spec.get("reuse_from", recipe["name"])
    experiment.check_name(source)
    return data_dir(os.environ) / "bench" / source / slug(spec["set"])

def slug(name: str) -> str:
    return name.replace("/", "-")

def check_sources(keys, generator, *extra):
    """A saved checker can still be intact after its source dependencies have changed."""
    names = ("bank.py", generator.with_suffix(".json").name, "integration_public.py",
             "_integration_base.py", "_integration_base.json", *extra)
    for name in names:
        saved = keys / name
        source = generator.with_name(name.replace("_integration_base.", "integration_state."))
        if saved.is_file() and (not source.is_file() or saved.read_bytes() != source.read_bytes()):
            raise BriefbenchError(f"The shared generator or dependency {name} changed. Keep the old bank for reports only.")

def bench_tasks(recipe: dict, *, verbatim=False, archive=False) -> list[dict]:
    """The bench's task files, loaded, in the list's order; none before `make`."""
    listed = home(recipe) / "tasks.txt"
    if not listed.exists():
        return []
    if recipe.get("screen"):
        expected = []
        for s in recipe["sets"]:
            target, generator = set_home(recipe, s), ROOT / s["generator"]
            if (target / "keys" / "tasks.txt").exists():
                if (not generator.is_file() or not (target / "recipe.json").is_file()
                        or read(target / "recipe.json") != material_identity(s, target, generator, archive=archive)):
                    raise BriefbenchError("The frozen task materials or recipe changed. Use a new bench name.")
                keys = target / "keys"
                expected.extend((keys / n.strip()).resolve() for n in (keys / "tasks.txt").read_text(encoding="utf-8").splitlines()
                                if n.strip())
        actual = [(listed.parent / n.strip()).resolve() for n in listed.read_text(encoding="utf-8").splitlines() if n.strip()]
        if expected != actual or len(set(actual)) != len(actual):
            raise BriefbenchError("The shared task list differs from its frozen material sets.")
    elif not archive:
        # Earlier banks have no recipe.json to bind the generator itself.
        for spec in recipe["sets"]:
            generator = ROOT / spec["generator"]
            check_sources(set_home(recipe, spec) / "keys", generator, generator.name)
    return [load(listed.parent / line.strip(), verbatim=verbatim) for line in listed.read_text(encoding="utf-8").splitlines() if line.strip()]

def material_identity(spec, target, generator, *, archive=False):
    keys = target / "keys"
    names = [n.strip() for n in (keys / "tasks.txt").read_text(encoding="utf-8").splitlines() if n.strip()]
    tasks = [load(keys / n) for n in names]
    digest = hashlib.sha256()
    for path in sorted(p for p in keys.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
        digest.update(str(path.relative_to(keys)).encode() + b"\0" + path.read_bytes() + b"\0")
    generator_hash = hashlib.sha256(generator.read_bytes()).hexdigest()
    if archive and (copy := keys / generator.name).is_file():
        stored = hashlib.sha256(copy.read_bytes()).hexdigest()
        if {t["generator_sha256"] for t in tasks} == {stored}:
            generator_hash = stored
    if not archive:
        check_sources(keys, generator)
    if (spec["set"] == "retail-appendix/1" and generator_hash == RETAIL_GRADER_WITH_VENV
            and {t["generator_sha256"] for t in tasks} == {RETAIL_GRADER_WITHOUT_VENV}
            and hashlib.sha256((keys / generator.name).read_bytes()).hexdigest() == RETAIL_GRADER_WITHOUT_VENV):
        generator_hash = RETAIL_GRADER_WITHOUT_VENV
    return {"set": {k: v for k, v in spec.items() if k != "reuse_from"},
            **({"handoff_observer_sha256": next(t["handoff_observer_sha256"] for t in tasks if t.get("handoff"))}
               if any(t.get("handoff") for t in tasks) else {}),
            "generator_sha256": generator_hash,
            "keys_sha256": digest.hexdigest(), "commits": [cli.runner.head(Path(t["repo"])) for t in tasks]}

def kind_of(task: dict) -> str:
    return f"{task['set']}:{task['stratum']}"

def sha(line: dict) -> str | None:
    return ((line.get("task") or {}).get("source") or {}).get("sha256")

def entries() -> list[dict]:
    path = data_dir(os.environ) / "log.jsonl"
    return read_entries(path) if path.exists() else []

def frozen(name: str) -> dict | None:
    try:
        return experiment.load(name, os.environ)
    except BriefbenchError:
        return None

def lines(exp: dict | None, found: list[dict]) -> list[dict]:
    """The experiment's log lines; lines of an older experiment with the same name don't count, as in score."""
    if not exp:
        return []
    created = exp.get("created")
    return [e for e in found if e.get("experiment") == exp["name"] and e.get("experiment_created", created) == created]

def plain_name(recipe: dict) -> str:
    return recipe.get("controls_experiment", f"{recipe['name']}.plain")

@contextmanager
def exclusive_bank(recipe):
    """Serialize mutations that can spend the same shared controls."""
    pool = plain_name(recipe)
    experiment.check_name(pool)
    folder = prepare(os.environ).parent / "bench" / ".locks"
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        with exclusive(folder / pool, wait=False):
            yield
    except BlockingIOError as exc:
        raise BriefbenchError("Another bench operation is using this control pool. Resume after it finishes.") from exc

def settings_identity(settings):
    policies = {side: settings_policy.freeze(ROOT / values["policy"])
                for side, values in settings.items() if values.get("policy")}
    if any(values.get("review") for values in settings.values()):
        return {"settings": settings, "native_review_renderer": native_review.sha256()}
    return {"settings": settings, "policies": policies} if policies else settings

def bank_record_prefix(name):
    return name if len(name) <= 32 else name[:15] + "-" + hashlib.sha256(name.encode()).hexdigest()[:16]

def treatment_record_name(recipe, trick, suffix):
    name = f"{recipe['name']}.{trick['id']}-{suffix}"
    if len(name) <= 64:
        return name
    # Keep the bank namespace and a stable claim identity across treatment revisions.
    bank = bank_record_prefix(recipe["name"])
    claim = trick["id"]
    visible = claim[:41 - len(bank)]
    digest = hashlib.sha256(claim.encode()).hexdigest()[:12]
    return f"{bank}.{visible}-{digest}-{suffix}"

def trick_name(recipe: dict, trick: dict, treatment: dict) -> str:
    identity = treatment["sha256"]
    if trick.get("settings"):
        identity = hashlib.sha256(json.dumps({"treatment": identity, "settings": settings_identity(trick["settings"])},
                                             sort_keys=True).encode()).hexdigest()
    return treatment_record_name(recipe, trick, (identity or "none")[:8])

def treatment_of(trick: dict, recipe=None) -> dict | None:
    """The trick's treatment as `init` would freeze it, or None while it has none, or its file isn't here yet."""
    if trick.get("packet") and recipe:
        file = home(recipe) / "packets" / (trick["id"] + ".json")
        return treatments.parse(f"packet:{file}", os.environ, ROOT) if file.is_file() else None
    if not trick.get("treatment"):
        return None
    if digest := trick.get("system_source_sha256"):
        spec = treatments.parse(trick["treatment"], os.environ, home(recipe))
        if spec["kind"] != "system" or spec["sha256"] != digest:
            raise BriefbenchError("The registered system instruction does not match its source digest.")
        return spec
    try:
        return treatments.parse(trick["treatment"], os.environ, ROOT)
    except BriefbenchError:
        return None

def can_ask(treatment: dict) -> bool:
    """Whether the treatment can put questions to the requester, as a skill version can; added text can't."""
    return treatment["kind"] in ("skill", "clarified")

def selected(recipe, trick, treatment, tasks, full=False):
    """A completed screen: the source's whole task family, plus fixed complete-task regression sentinels.
    Selection depends only on the recipe and task identity, never on results. A wider sweep is explicit."""
    on = {k["id"]: k for k in kinds(recipe)}
    eligible = [t for t in tasks if can_ask(treatment) or not on[kind_of(t)]["needs_answers"]]
    if (recipe.get("screen") or {}).get("selection") == "declared-kinds":
        return eligible
    if full or not recipe.get("screen"):
        return eligible
    if "scope" in trick:
        wanted, sentinels = set(trick["scope"]), set(trick.get("sentinel_ids", []))
        if (not set(trick["kinds"]) <= wanted or wanted - {kind_of(t) for t in eligible}
                or sentinels - {t["id"] for t in eligible}):
            raise BriefbenchError(f"The declared tasks for {trick['id']} are missing or ineligible.")
        return [t for t in eligible if kind_of(t) in wanted or t["id"] in sentinels]
    families = {k.split(":")[0] for k in trick["kinds"]}
    own = [t for t in eligible if t["set"] in families]
    other = recipe["screen"].get("sentinel_families", sorted({t["set"] for t in eligible}))
    other = [family for family in other if family.partition(":")[0] not in families]
    sentinels = [next((t for t in sorted(eligible, key=lambda x: x["id"])
                       if family in (t["set"], kind_of(t)) and not on[kind_of(t)]["needs_answers"]), None) for family in other]
    return own + [t for t in sentinels if t][:recipe["screen"]["sentinels"]]

def current_worker(exp):
    """Check all execution settings before creating missing controls or spending any model usage."""
    if not exp:
        return True
    if exp.get("worker_policy"):
        settings_policy.check_unchanged(exp["worker_policy"]["definition"])
    if exp.get("native_review") and exp["native_review"]["renderer_sha256"] != native_review.sha256():
        return False
    templates = exp.get("templates") or {}
    if ((templates.get("render") and templates["render"] != treatments.templates_sha256())
            or (templates.get("answerer") and templates["answerer"] != treatments.answers_sha256())):
        return False
    roles = [(role, exp.get(role)) for role in ("worker", "rewriter", "asker", "answerer", "selector", "reviewer")]
    roles += [("worker", settings) for settings in exp.get("workers", {}).values()]
    roles += [("worker", settings) for settings in (exp.get("worker_policy") or {}).get("workers", {}).values()]
    for role, settings in roles:
        if settings:
            agent, executable = cli._ready(settings["agent"], os.environ)
            if role == "asker" and exp.get("interview") == "session" and settings.get("session_version", "") != agent.session_version:
                return False
            template = ("task-rewriter" if role == "selector" else
                        "task-reviewer" if role == "reviewer" else
                        "task-interviewer" if role == "asker" and exp.get("interview") == "session" else cli._role(role, "check"))
            if (cli._version(executable, os.environ) != settings["version"]
                    or cli._template(agent, executable, template, settings["model"] or "",
                                     settings.get("effort", ""))[1:] != settings["argv"][1:]):
                return False
    return True

def usage(found):
    """All work, including stand-in answers and failed attempts. Unknown is explicitly counted, never priced as zero."""
    calls = [c for e in found for c in [*(e.get("arms") or {}).values(),
                                      *((e.get("task") or {}).get("headless") or [])]]
    calls += workflow_calls(found)
    calls += [{} for e in found if e.get("usage_incomplete") or
              (e.get("kind") == "failed" and e.get("stage") == "run" and not e.get("arms"))]
    detail = {key: sum((c.get("usage") or {}).get(key, 0) for c in calls)
              for key in ("input", "cache_write", "cache_read", "output")}
    return {"tokens": sum(c.get("tokens") or 0 for c in calls), "usage": detail,
            "undetailed": sum(c.get("usage") is None for c in calls),
            "unknown": sum(c.get("tokens") is None for c in calls),
            "cost_usd": sum(c.get("cost_usd") or 0 for c in calls),
            "unpriced": sum(c.get("cost_usd") is None for c in calls), "calls": len(calls)}

def guardrail(recipe, names, tasks, limit, allow_unknown=False):
    hashes = {t["sha256"] for t in tasks}
    spent = usage([e for e in entries() if e.get("experiment") in names and sha(e) in hashes])
    if (spent["unknown"] and not allow_unknown) or spent["tokens"] >= limit:
        print(f"Comparison incomplete: usage guardrail stopped further work ({spent['tokens']:,} known tokens, "
              f"{spent['unknown']} calls without usage; ceiling {limit:,}). Review the saved work before overriding "
              "--max-tokens or acknowledging --allow-unknown-usage. Resuming does not reset consumption.", file=sys.stderr)
        return False
    return True

def comparison_experiments(recipe, trick, treatment, found):
    """Retain earlier treatment versions against the same usage ceiling."""
    prefix = re.escape(treatment_record_name(recipe, trick, "00000000")[:-8])
    none = treatment_record_name(recipe, trick, "none")
    versions = {e["experiment"] for e in found if re.fullmatch(prefix + r"[0-9a-f]{8}",
                                                               e.get("experiment", ""))}
    return {plain_name(recipe), trick_name(recipe, trick, treatment), none, *versions}


# ----------------------------------------------------------------------------- make

def make(recipe: dict) -> int:
    prepare(os.environ)                                    # the data folder, private, before anything goes in it
    folder = home(recipe)
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    listed, waiting = [], []
    for s in recipe["sets"]:
        target, generator = set_home(recipe, s), ROOT / s["generator"]
        manifest = target / "recipe.json"
        if s.get("reuse_from") and not (target / "keys" / "tasks.txt").is_file():
            raise BriefbenchError("The explicitly reused material set is missing; it will not be generated or replaced.")
        if recipe.get("screen") and (target / "keys" / "tasks.txt").exists():
            if not generator.is_file() or not manifest.exists() or read(manifest) != material_identity(s, target, generator):
                raise BriefbenchError("The task recipe or generator changed. Use a new bench name; existing tasks stay frozen.")
        # A generator writes its list of tasks last, so a set without one was stopped partway: it is made again. The
        # task files name their repos and keys by absolute path, so a set is made where it stays.
        if not (target / "keys" / "tasks.txt").is_file():
            if not generator.is_file():
                waiting.append(s["set"])
                print(f"{s['set']}: waits for {s['generator']}, which isn't in this checkout yet.")
                continue
            counts = [x for k in s["kinds"] for x in (k["flag"], str(k["tasks"]))]
            print(f"{s['set']}: making {sum(k['tasks'] for k in s['kinds'])} tasks from seed {s['seed']}...",
                  flush=True)
            shutil.rmtree(target, ignore_errors=True)
            done = subprocess.run([sys.executable, str(generator), "make", "--seed", str(s["seed"]), *counts,
                                   "--out", str(target / "repos"), "--keys", str(target / "keys")],
                                  capture_output=True, text=True)
            if done.returncode != 0 or not (target / "keys" / "tasks.txt").is_file():
                shutil.rmtree(target, ignore_errors=True)         # so that the next make tries again
                print(f"{s['set']}: the generator failed:\n{done.stderr or done.stdout}", file=sys.stderr)
                return 1
            if recipe.get("screen"):
                manifest.write_text(json.dumps(material_identity(s, target, generator), sort_keys=True))
        names = [line.strip() for line in (target / "keys" / "tasks.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
        made = [load(target / "keys" / name) for name in names]
        wanted = {k["name"]: k["tasks"] for k in s["kinds"]}
        if {t["set"] for t in made} != {s["set"]} or Counter(t["stratum"] for t in made) != Counter(wanted):
            print(f"{s['set']}: the tasks in {target} don't match the recipe ({dict(wanted)}). A set once made is "
                  "never changed: a new recipe needs a new bench.", file=sys.stderr)
            return 1
        listed += [str(target / "keys" / name) if s.get("reuse_from") else f"{slug(s['set'])}/keys/{name}"
                   for name in names]
    (folder / "tasks.txt").write_bytes("".join(f"{line}\n" for line in listed).encode())
    if recipe.get("tricks") and not waiting:
        for trick in read(ROOT / recipe["tricks"])["tricks"]:
            if trick.get("packet"):
                write_packet(recipe, trick, [load(folder / name) for name in listed])
    print(f"The bench {recipe['name']} has {len(listed)} tasks, listed in {folder / 'tasks.txt'}."
          + (f" Waiting for their generator: {', '.join(waiting)}." if waiting else ""))
    return 0

def packet_record(recipe, trick, tasks):
    """Bind each reviewed literal prompt or supplement to exact task bytes."""
    experiment.check_name(trick["id"])
    key = trick["packet"]
    experiment.check_name(key)
    rows = {}
    for task in selected(recipe, trick, {"kind": "packet"}, tasks):
        if trick.get("focus") and kind_of(task) in trick["kinds"]:
            names = trick["focus"].get(task["set"])
            if not names or set(names) - set(task.get("check_metrics", [])):
                raise BriefbenchError(f"Missing declared claim-specific check for {task['id']}.")
        path = Path(task["file"]).parent / f"packet-{key}.txt"
        if path.is_file() and not path.is_symlink():
            text = path.read_text(encoding="utf-8")
        else:
            # An imported task can supply an existing excerpt of its committed starter.
            source = trick.get("excerpts", {}).get(task["id"])
            if not source or task["commit"] != source["commit"]:
                raise BriefbenchError(f"No reviewed {key} packet for {task['id']}.")
            result = subprocess.run(["git", "show", f"{task['commit']}:{source['path']}"], cwd=task["repo"],
                                    capture_output=True)
            if result.returncode:
                raise BriefbenchError(f"The pinned starter excerpt is missing on {task['id']}.")
            first, last = source["lines"]
            excerpt = b"".join(result.stdout.splitlines(keepends=True)[first-1:last])
            if not excerpt or hashlib.sha256(excerpt).hexdigest() != source["sha256"]:
                raise BriefbenchError(f"The starter excerpt changed on {task['id']}.")
            text = source["path"] + "\n" + excerpt.decode()
        rows[task["sha256"]] = text
    record = {"format": "prompt-packet/2" if trick.get("replace_prompt") else "prompt-packet/1", "tasks": rows}
    treatments.packet_entries(json.dumps(record).encode())
    return record

def write_packet(recipe, trick, tasks):
    record = packet_record(recipe, trick, tasks)
    target = home(recipe) / "packets" / (trick["id"] + ".json")
    if target.exists() and read(target) != record:
        raise BriefbenchError("The task packet changed. Freeze the new comparison under a new recipe name.")
    if not target.exists():
        experiment.write_private(target, record)


# ----------------------------------------------------------------------------- plain and run

def freeze(name: str, recipe: dict, spec: str, tasks: int, skill: bool, settings=None) -> dict:
    """The experiment the runs are logged under, frozen with the recipe's worker and no judge. Its rule isn't used:
    the board compares runs, and `briefbench score` reads trials."""
    worker = recipe["worker"]
    argv = ["init", name, "--a", "original", "--b", spec, "--worker", worker["agent"], "--worker-model",
            worker["model"], "--judge", "none", "--cap", "100", "--timeout", str(recipe["timeout_minutes"]),
            "--scoring", "check", "--rule", f"fixed:{max(10, tasks)}", "--net-min", "0", "--stage", "development",
            "-y"]
    if worker.get("effort"):
        argv += ["--worker-effort", worker["effort"]]
    if worker.get("environment"):
        argv += ["--worker-environment", worker["environment"]]
    if recipe.get("native_guide"):
        argv += ["--native-guide"]
    if settings:
        if not worker.get("effort"):
            raise BriefbenchError("Settings screens require an explicit shared worker effort in the recipe.")
        for side, values in settings.items():
            if (side not in ("a", "b") or set(values) - {"model", "effort", "policy", "review"}
                    or (side == "a" and set(values) & {"policy", "review"})):
                raise BriefbenchError("Arms accept model/effort, or a settings policy/native review for B.")
            for key, value in values.items():
                if key == "review":
                    if value is not True:
                        raise BriefbenchError("Native review must be explicitly true.")
                    argv += [f"--{side}-worker-review"]
                else:
                    argv += [f"--{side}-worker-{key}", value]
    if skill:
        argv += ["--rewriter", worker["agent"], "--rewriter-model", worker["model"]]
        if recipe.get("interview"):
            argv += ["--interview", recipe["interview"]]
    if recipe.get("screen"):
        argv += ["--pin-versions"]
    code = cli.run(argv, stdin=io.StringIO(""), cwd=ROOT)
    if code:
        raise SystemExit(code)
    return experiment.load(name, os.environ)

def same_worker(exp: dict | None, recipe: dict) -> bool:
    """Whether the saved reference worker matches the recipe, or has yet to be frozen."""
    if not matching_environment(exp, recipe):
        return False
    worker = ((exp or {}).get("workers") or {}).get("a") or (exp or {}).get("worker") or {}
    if not exp:
        return True
    wanted = recipe["worker"]
    if (worker.get("agent"), worker.get("model"), exp.get("timeout_s")) != (
            wanted["agent"], wanted["model"], round(recipe["timeout_minutes"] * 60)):
        return False
    try:
        command = cli._template(cli.AGENTS[wanted["agent"]], worker["argv"][0], "task-worker", wanted["model"],
                                wanted.get("effort", ""))
    except (KeyError, ValueError):
        return False
    return command[1:] == worker["argv"][1:]

def matching_environment(exp, recipe):
    wanted = runner.worker_environment(recipe["worker"].get("environment"))
    guide = native_guide.identity(cli.AGENTS[recipe["worker"]["agent"]]) if recipe.get("native_guide") else None
    return exp is None or (exp.get("worker_environment"), exp.get("native_guide")) == (wanted, guide)

def comparable(exp: dict | None, plain_exp: dict | None) -> bool:
    """Whether a trick's runs can be compared with the plain prompt's: the same worker, model, worker command (its
    executable's path aside), worker environment and time limit."""
    def settings(e):
        worker = (e.get("workers") or {}).get("a") or e.get("worker") or {}
        return (worker.get("agent"), worker.get("model"), worker.get("version"), (worker.get("argv") or [])[1:],
                e.get("timeout_s"), e.get("worker_environment"), e.get("native_guide"))
    return bool(exp and plain_exp) and settings(exp) == settings(plain_exp)

def stored(recipe: dict, treatment: dict) -> str:
    """The spec of a copy of the treatment kept with the bench's tasks, so that its experiment doesn't depend on the
    checkout that froze it, which may be a worktree removed later. The copy has the treatment's hash."""
    if treatment["kind"] not in ("snippet", "skill", "packet", "system"):
        return treatment["spec"]
    source = Path(treatment["path"])
    target = home(recipe) / "treatments" / treatment["sha256"][:16]
    if not (target / source.name).exists():
        shutil.rmtree(target, ignore_errors=True)
        target.mkdir(mode=0o700, parents=True)
        (shutil.copytree if source.is_dir() else shutil.copy2)(source, target / source.name)
    spec = f"{treatment['kind']}:{target / source.name}"
    if treatments.parse(spec, os.environ, ROOT)["sha256"] != treatment["sha256"]:
        raise SystemExit(f"The copy of {treatment['spec']} in {target} differs from it; remove that folder and "
                         "run again.")
    return spec

def per_run(recipe: dict) -> dict:
    """The plain prompt's median tokens and seconds per run, for each kind of task, from the bench's own runs."""
    return control_rates(bench_tasks(recipe), lines(frozen(plain_name(recipe)), entries()))

def control_rates(tasks, attempts):
    found, kinds_by_hash = {}, {t["sha256"]: kind_of(t) for t in tasks}
    for line in attempts:
        if line.get("kind") == "aa" and sha(line) in kinds_by_hash:
            for arm in line["arms"].values():
                found.setdefault(kinds_by_hash[sha(line)], []).append(arm)
    return {kind: {key: median(v) if (v := [a[key] for a in arms if a.get(key)]) else GUESS[key] for key in GUESS}
            for kind, arms in found.items()}

def estimate(recipe: dict, todo: list[dict], runs_each: int, skill: bool, preparation=False) -> str:
    rates = per_run(recipe)
    cost = {key: sum((rates.get(kind_of(t)) or GUESS)[key] * runs_each + (BRIEFING[key] if skill or preparation else 0)
                     for t in todo) for key in GUESS}
    minutes = (cost["seconds"] / runs_each + 20 * len(todo)) / 60      # two runs of a task run at once; set-up, check
    return (f"{runs_each * len(todo)} run{'s' if runs_each * len(todo) != 1 else ''}"
            + (f" plus {len(todo)} preparation calls" if preparation else "") + ", about "
            f"{cost['tokens'] / 1e6:.1f} million tokens and {minutes:.0f} minutes"
            + ("" if rates else ", a guess until the plain prompt's own runs give better numbers"))

def agreed(args, what: str) -> bool:
    print(what)
    if getattr(args, "plan", False):
        print("Estimate only. No worker calls.")
        return False
    if args.yes:
        return True
    if not sys.stdin.isatty():
        print("Nothing was run. Run it again with --yes to go ahead.")
        return False
    return input("Go ahead? (y/n) ").strip().lower() == "y"

def done(exp: dict | None, task: dict, kind: str, found: list[dict]) -> bool:
    """Whether the task has its run of this kind under the experiment, or failed twice and is left out."""
    mine = [e for e in lines(exp, found) if sha(e) == task["sha256"]]
    return any(e.get("kind") == kind for e in mine) or sum(e.get("kind") == "failed" for e in mine) >= 2

def comparison_identity(recipe, trick, treatment, tasks):
    identity = {"recipe": recipe, "tasks": [t["sha256"] for t in tasks], "treatment": treatment["sha256"]}
    if "primary_metric" in trick:
        identity["primary_metric"] = trick["primary_metric"]
    if trick.get("focus"):
        identity["focus"] = trick["focus"]
    if trick.get("settings"):
        identity["settings"] = settings_identity(trick["settings"])
        identity["claim_scope"] = {key: trick.get(key) for key in ("kinds", "condition", "estimand", "source")}
    return identity

def control_review_digest(recipe, trick, treatment, tasks, found):
    """Bind a retrospective stop to the exact comparison and its complete, reviewed control receipts."""
    if trick.get("reviewed_stop", {}).get("recovery") == "retail-grader-import":
        recovery = runpy.run_path(str(ROOT / "scripts/recover_retail_controls.py"))
        rows = lines(frozen(plain_name(recipe)), found)
        identity = comparison_identity(recipe, trick, treatment, tasks)
        return recovery["review"](identity, tasks, rows)
    hashes = {task["sha256"] for task in tasks}
    rows = [row for row in lines(frozen(plain_name(recipe)), found) if row.get("kind") == "aa" and sha(row) in hashes]
    if not hashes or len(rows) != len(hashes) or {sha(row) for row in rows} != hashes:
        return None
    evidence = {"comparison": comparison_identity(recipe, trick, treatment, tasks), "claim": trick["id"],
                "kinds": trick["kinds"], "controls": sorted(rows, key=sha)}
    return hashlib.sha256(json.dumps(evidence, sort_keys=True).encode()).hexdigest()

def reviewed_stop(recipe, trick, treatment, tasks, found):
    review = trick.get("reviewed_stop")
    if review and review["sha256"] and control_review_digest(recipe, trick, treatment, tasks, found) == review["sha256"]:
        if review.get("recovery") == "retail-grader-import":
            return ("Reviewed no-room stop. One control pair failed to receive its original grades. Both saved "
                    "source controls passed all three checks on offline replay. No routine controls or treatment "
                    f"workers ran. Zero paired wins, losses or ties. [Control review](../{review['record']}).")
        return f"Reviewed no-room stop. No further treatment workers. [Control review](../{review['record']})."
    return None

def archived_grader_issue(tasks):
    if any(task.get("checker_sha256") == RETAIL_GRADER_WITHOUT_VENV for task in tasks):
        return ("Archived retail grader lost its Python environment. Use its reviewed recovery "
                "or make a new bank with the corrected generator before starting a worker.")
    return None

def go(exp: dict, todo: list[dict], extra: list[str], kind: str, limit: int, before=None) -> int:
    ran = 0
    for task in todo:
        if done(exp, task, kind, entries()):
            continue
        if issue := archived_grader_issue([task]):
            raise BriefbenchError(issue)
        if before and not before():
            return 3
        print(f"Task {task['id']} ({kind_of(task)}), {ran + 1}{f' of {limit}' if limit else ''}...", flush=True)
        code = cli.run(["ab", "--task", task["file"], "--experiment", exp["name"], *extra], stdin=io.StringIO(""))
        cli.run(["clean"], stdin=io.StringIO(""), stderr=io.StringIO())
        if code == 4:
            print(f"Stopped: a step of task {task['id']} failed, and it is logged as failed. Its log says why; the next "
                  "run retries the task once.", file=sys.stderr)
            return 4
        if code:
            print(f"Stopped at task {task['id']}: briefbench exited with {code}.", file=sys.stderr)
            return code
        ran += 1
        newest = lines(exp, entries())[-1]
        if any(arm.get("looked_outside") for arm in newest["arms"].values()):
            print(f"Stopped: a run on task {task['id']} names a folder it must not read. Read its log in "
                  f"{newest['output']} before going on.", file=sys.stderr)
            return 1
        if limit and ran >= limit:
            break
    print(f"Ran {ran} task{'s' if ran != 1 else ''}. `uv run briefbench bench board` shows the table.")
    return 0

def plain(recipe: dict, args) -> int:
    if recipe.get("screen") and not args.full:
        print("Use `run TRICK` to create only its missing baselines. `plain --full` explicitly warms the whole bank.")
        return 0
    todo = bench_tasks(recipe)
    if not todo:
        print("The bench has no tasks yet: `uv run briefbench bench make` makes them.", file=sys.stderr)
        return 2
    require_check(todo)
    exp = frozen(plain_name(recipe))
    if not same_worker(exp, recipe):
        print(f"{exp['name']} used different worker settings. Use a new bench recipe and name.", file=sys.stderr)
        return 2
    if recipe.get("screen") and not current_worker(exp):
        print("The installed worker changed. Use a new bench name before creating more baselines.", file=sys.stderr)
        return 2
    left = [t for t in todo if not done(exp, t, "aa", entries())]
    if not left:
        print("The plain prompt has run on every task of the bench.")
        return 0
    if issue := archived_grader_issue(left):
        raise BriefbenchError(issue)
    if not agreed(args, f"The plain prompt, twice on each of {len(left)} tasks: {estimate(recipe, left, 2, False)}."):
        return 0
    exp = exp or freeze(plain_name(recipe), recipe, "original", len(todo), False)
    check = (lambda: guardrail(recipe, [exp["name"]], todo, args.max_tokens or recipe["max_tokens"],
                               args.allow_unknown_usage)) if recipe.get("screen") else None
    return go(exp, left, ["--aa"], "aa", args.limit, check)

def run(recipe: dict, tricks: dict, args) -> int:
    maintenance.runnable(args.trick)
    trick = next((t for t in tricks["tricks"] if t["id"] == args.trick), None)
    if not trick:
        print(f"No trick {args.trick!r} in the trick list ({TRICKS.name}). It lists: "
              + ", ".join(t["id"] for t in tricks["tricks"]), file=sys.stderr)
        return 2
    if recipe.get("human_review") in RETAIL_REVIEWS and trick.get("workflow") == recipe["human_review"]:
        screen = runpy.run_path(str(ROOT / "scripts/retail_review_screen.py"))
        return screen["run"](recipe, bench_tasks(recipe), args, os.environ, agreed, GUESS["tokens"])
    if trick.get("workflow") == "paired-session":
        paired = runpy.run_path(str(ROOT / "scripts/paired_screen.py"))
        return paired["run"](recipe, bench_tasks(recipe), args, os.environ, agreed, usage, GUESS["tokens"])
    integration_workflows = {"staged-checkpoints": "staged_screen.py", "fresh-review": "review_screen.py"}
    if script := integration_workflows.get(trick.get("workflow")):
        workflow = runpy.run_path(str(ROOT / "scripts" / script))
        regressions = read(ROOT / "bench/article-regressions-1-codex.json")
        public_contracts = read(ROOT / "bench/settings-policy-1-codex.json")
        return workflow["run"](recipe, bench_tasks(public_contracts), bench_tasks(regressions), args, os.environ,
                                agreed, usage, GUESS["tokens"])
    treatment = treatment_of(trick, recipe)
    if not treatment:
        print(f"{trick['id']} can't run yet: it waits for {trick.get('waits') or 'its treatment'}.", file=sys.stderr)
        return 2
    todo = bench_tasks(recipe)
    on, made = {k["id"]: k for k in kinds(recipe)}, {kind_of(t) for t in todo}
    if not any(k in made for k in trick["kinds"]):
        print(f"None of the kinds of task {trick['id']} is about is on this bench yet ("
              + (", ".join(trick["kinds"]) or "none named") + f"). It waits for {trick.get('waits') or 'them'}.",
              file=sys.stderr)
        return 2
    scope_tasks = selected(recipe, trick, treatment, todo, args.full)
    require_check(scope_tasks)
    if treatment["kind"] == "packet":
        if read(treatment["path"]) != packet_record(recipe, trick, todo):
            raise BriefbenchError("The prompt packet differs from its frozen task materials.")
        for task in scope_tasks:
            treatments.packet_text(treatment, task)
    found = entries()
    plains, plain_exp = baseline(recipe, found), frozen(plain_name(recipe))
    if not recipe.get("screen") and (not plain_exp or any(not done(plain_exp, t, "aa", entries()) for t in todo)):
        print("Run the plain prompt on every task first (`uv run briefbench bench plain`): every trick is "
              "compared with those runs.", file=sys.stderr)
        return 2
    if not same_worker(plain_exp, recipe):
        print(f"{plain_exp['name']} used different worker settings. Use a new bench recipe and name.", file=sys.stderr)
        return 2
    todo = scope_tasks
    own = [t for t in todo if kind_of(t) in trick["kinds"]]
    quality = quality_primary(trick)
    if len(own) < WORTH:
        print(probe_note(len(own)))
    name = trick_name(recipe, trick, treatment)
    exp = frozen(name)
    if not matching_environment(exp, recipe):
        print(f"{name} used a different worker environment. Use a new bench recipe and name.", file=sys.stderr)
        return 2
    check = None
    if recipe.get("screen"):
        plan = home(recipe) / f"{name}.{'full' if args.full else 'screen'}.json"
        identity = comparison_identity(recipe, trick, treatment, todo)
        if plan.exists() and read(plan) != identity:
            print("The frozen comparison scope changed. Use a new bench name.", file=sys.stderr)
            return 2
        stop = reviewed_stop(recipe, trick, treatment, todo, found)
        if not stop and (not current_worker(plain_exp) or not current_worker(exp)):
            print("The installed worker changed. Use a new bench name; old baselines are not reusable.", file=sys.stderr)
            return 2
        missing = [t for t in todo if not done(plain_exp, t, "aa", entries())]
        eligible = set(plains) | {t["sha256"] for t in missing}
        left = [t for t in todo if t["sha256"] in eligible and not done(exp, t, "run", entries())]
        scope = "full sweep" if args.full else "complete screen"
        if not missing and not left:
            completed = sum(t["sha256"] in plains and any(e.get("kind") == "run" and sha(e) == t["sha256"]
                                                         for e in lines(exp, entries())) for t in todo)
            if completed < len(todo):
                print(f"{trick['id']}: comparison incomplete, {completed}/{len(todo)} completed; remaining tasks "
                      "were excluded after two failures. No automatic retries.")
                return 4
            print(f"{trick['id']}: {scope} already complete; no model calls.")
            return 0
        names = comparison_experiments(recipe, trick, treatment, entries())
        def check():
            return guardrail(recipe, names, scope_tasks, args.max_tokens or recipe["max_tokens"], args.allow_unknown_usage)
        if not check():
            return 3
        if stop:
            print(stop)
            return 0
        if issue := archived_grader_issue(missing + left):
            raise BriefbenchError(issue)
        if not missing and not args.anyway:
            if trick.get("focus"):
                known = focus_controls(trick, own, plains)
                if None in known:
                    print("Comparison incomplete: missing task-specific checks on the plain runs. Review the grader.")
                    return 4
                if quality and known and all(known):
                    print("No room on the claim-specific checks. Existing controls cover the source tasks. No model calls.")
                    return 0
            elif quality and full_check_ceiling(own, plains):
                print("No room: existing controls passed every source task twice. No model calls.")
                return 0
        if quality and len(own) >= WORTH and not args.anyway:
            _, finished, _ = trick_lines(recipe, trick, found)
            maximum = max_net_wins(trick, own, plains, finished)
            if maximum < WORTH:
                print(probe_note(maximum) + " Use --anyway for an exploratory or harm check.")
                return 0
        if not agreed(args, f"{trick['id']}: {scope}, {len(todo)} tasks. Missing shared baselines: "
                           f"{estimate(recipe, missing, 2, False)}. Treatment: "
                           f"{estimate(recipe, left, 1, can_ask(treatment), preparation=any(set(v) & {'policy', 'review'} for v in trick.get('settings', {}).values()))}. No automatic wider run."):
            return 0
        plain_exp = plain_exp or freeze(plain_name(recipe), recipe, "original", len(todo), False)
        exp = exp or freeze(name, recipe, stored(recipe, treatment), len(todo), treatment["kind"] == "skill",
                            settings=trick.get("settings"))
        if not comparable(exp, plain_exp):
            print("Worker settings differ from the baselines. Use a new bench name.", file=sys.stderr)
            return 2
        plan.write_text(json.dumps(identity, sort_keys=True))
        if missing:
            result = go(plain_exp, missing, ["--aa"], "aa", args.limit, check)
            if result:
                return result
            if args.limit and len(missing) >= args.limit:
                return 0
            if args.limit:
                args.limit -= len(missing)
        plains = baseline(recipe, entries())
    if trick.get("focus"):
        relevant = focus_controls(trick, own, plains)
        if None in relevant:
            print("Comparison incomplete: missing task-specific checks on the plain runs. Review the grader.")
            return 4
        if quality and relevant and all(relevant) and not args.anyway:
            print("No room on the claim-specific checks. All relevant plain runs passed them. Treatment skipped.")
            return 0
    elif not args.anyway and quality and full_check_ceiling(own, plains):
        print(f"No room: the plain prompt passed every task of the kinds {trick['id']} is about, both times, so it "
              "can't do better on this bench. --anyway runs it to look for harm only.")
        return 0
    if quality and len(own) >= WORTH and not args.anyway:
        _, finished, _ = trick_lines(recipe, trick, entries())
        maximum = max_net_wins(trick, own, plains, finished)
        if maximum < WORTH:
            print(probe_note(maximum) + " Treatment skipped.")
            return 0
    # A task whose plain runs failed twice has no usable baseline; report its exclusion, never a ceiling effect.
    todo = [t for t in todo if (can_ask(treatment) or not on[kind_of(t)]["needs_answers"]) and t["sha256"] in plains]
    left = [t for t in todo if not done(exp, t, "run", entries())]
    if not left:
        print(f"{trick['id']} has run on every task it can change.")
        return 0
    if not recipe.get("screen") and not agreed(args, f"{trick['id']} ({trick['treatment']}), once on each of {len(left)} tasks: "
                        f"{estimate(recipe, left, 1, can_ask(treatment))}."):
        return 0
    exp = exp or freeze(name, recipe, stored(recipe, treatment), len(todo), treatment["kind"] == "skill")
    if not comparable(exp, plain_exp):
        print(f"{exp['name']} runs its worker with other settings than the plain prompt's runs in {plain_exp['name']} "
              "(the model, the worker's command, perhaps after an update of briefbench, or the time limit), so the "
              "two can't be compared. A new model or worker command needs a new bench.", file=sys.stderr)
        return 2
    return go(exp, left, ["--only", "b"], "run", args.limit, check)


# ----------------------------------------------------------------------------- board

def passed(arm: dict) -> bool:
    return bool((arm.get("check") or {}).get("passed"))

def full_check_ceiling(tasks, plains):
    return bool(tasks) and all(len(plains.get(t["sha256"], [])) >= 2 and all(map(passed, plains[t["sha256"]]))
                               for t in tasks)

def focus_pass(trick, task, arm):
    names = trick["focus"].get(task["set"])
    results = (arm.get("check") or {}).get("metrics", {})
    if not names or any(type(results.get(k)) is not bool for k in names):
        return None
    return all(results[k] for k in names)

def focus_controls(trick, tasks, plains):
    return [value for task in tasks for value in (
        [focus_pass(trick, task, arm) for arm in plains[task["sha256"]]]
        if len(plains.get(task["sha256"], [])) == 2 else [None])]

def baseline(recipe: dict, found: list[dict]) -> dict[str, list[dict]]:
    """The plain prompt's runs on each task file, by its sha256: both arms of each noise check."""
    runs = {}
    for line in lines(frozen(plain_name(recipe)), found):
        if line.get("kind") == "aa":
            runs.setdefault(sha(line), []).extend(line["arms"][s] for s in ("a", "b"))
    return runs

def trick_lines(recipe: dict, trick: dict, found: list[dict]) -> tuple[dict | None, dict, dict]:
    """The experiment of the trick's current treatment, its run on each task file by the file's sha256, as its log
    line, and its failed runs on each task file, as their stages: none while it has no treatment here."""
    treatment = treatment_of(trick, recipe)
    exp = frozen(trick_name(recipe, trick, treatment)) if treatment else None
    runs, failed = {}, {}
    for e in lines(exp, found):
        if e.get("kind") == "run":
            runs[sha(e)] = e
        elif e.get("kind") == "failed":
            failed.setdefault(sha(e), []).append(e.get("stage") or "run")
    return exp, runs, failed

def quality_primary(trick):
    metric = trick.get("primary_metric", "quality")
    if metric not in {"quality", "tokens", "time", "cost"}:
        raise BriefbenchError(f"Unknown primary metric {metric!r}.")
    return metric == "quality"

def max_net_wins(trick, own, plains, runs):
    """Optimistic upper bound on the final net, including unobserved and partially graded tasks."""
    def bound(focused):
        maximum = 0
        for task in own:
            controls = plains.get(task["sha256"], [])
            grade = (lambda a: focus_pass(trick, task, a)) if focused else passed
            pair = [grade(a) for a in controls]
            result = runs.get(task["sha256"])
            outcome = grade(result["arms"]["b"]) if result else None
            maximum += (True not in pair and outcome is not False)
            maximum -= (pair == [True, True] and outcome is False)
        return maximum
    return min(bound(False), bound(True)) if trick.get("focus") else bound(False)

def probe_note(maximum):
    return f"mechanism probe: at most {maximum} net wins; the development threshold is {WORTH}."

def compare(tasks: list[dict], plains: dict, runs: dict) -> dict:
    """The trick against the plain prompt on some tasks: its passes, and the tasks it gained (it passed, the plain
    prompt failed both runs) and lost (it failed, the plain prompt passed both)."""
    have = [t for t in tasks if t["sha256"] in runs]
    mine = {t["sha256"]: passed(runs[t["sha256"]]["arms"]["b"]) for t in have}
    both = {t["sha256"]: [passed(a) for a in plains.get(t["sha256"], [])] for t in have}
    return {"runs": len(have), "passed": sum(mine.values()),
            "gained": sum(mine[s] and len(p) >= 2 and not any(p) for s, p in both.items()),
            "lost": sum(not mine[s] and len(p) >= 2 and all(p) for s, p in both.items()),
            "both_pass": sum(mine[s] and bool(p) and all(p) for s, p in both.items()),
            "both_fail": sum(not mine[s] and bool(p) and not any(p) for s, p in both.items()),
            "split": sum(any(p) and not all(p) for p in both.values())}

def extra_cost(tasks: list[dict], plains: dict, runs: dict, key: str) -> float | None:
    """The trick's median extra tokens or time over the plain prompt's mean on the same task, in percent; a skill
    version's questions and rewrite count, the stand-in's answers don't."""
    changes = []
    for t in tasks:
        run, mine = runs.get(t["sha256"]), [a.get(key) for a in plains.get(t["sha256"], [])]
        if not run or not mine or not all(mine):
            continue
        arm = run["arms"]["b"]
        spent = score._cost(arm, key)
        if spent is not None:
            changes.append(100 * (spent / (sum(mine) / len(mine)) - 1))
    return median(changes) if changes else None

def asked(tasks: list[dict], runs: dict) -> tuple[int, int]:
    """On how many of the tasks a skill version asked the requester at least one question, of those it ran on."""
    have = [runs[t["sha256"]] for t in tasks if t["sha256"] in runs]
    started = sum(any(i.get("turns", 0) > 0 for i in ((r.get("task") or {}).get("interview") or {}).values())
                  for r in have)
    return started, len(have)

def reading(trick: dict, treatment: dict, tasks: list[dict], plains: dict, runs: dict, failed: dict, on: dict,
            complete=True, usage_blocked=False, stop=None) -> str:
    """One plain line on the trick, by the rules fixed in docs/bench.md, with its failed runs."""
    own = [t for t in tasks if kind_of(t) in trick["kinds"]]
    lost_twice = [t for t in tasks if t["sha256"] not in runs and len(failed.get(t["sha256"], [])) >= 2]
    # The tasks it runs on: where it can change the result, the plain prompt has its two runs, and it hasn't failed
    # twice, which leaves a task out.
    can = [t for t in tasks if (can_ask(treatment) or not on[kind_of(t)]["needs_answers"])
           and len(plains.get(t["sha256"], [])) >= 2 and t not in lost_twice]
    words = [stop] if stop else []
    quality = quality_primary(trick)
    maximum = max_net_wins(trick, own, plains, runs)
    if len(own) < WORTH:
        words.append(probe_note(len(own)))
    focus_ceiling = False
    if trick.get("focus"):
        controls = focus_controls(trick, own, plains)
        measured = [focus_pass(trick, t, runs[t["sha256"]]["arms"]["b"]) for t in own if t["sha256"] in runs]
        if stop and not any(c is not None for c in controls + measured):
            words.append("The original ledger contains no source-task grades.")
        else:
            words.append(f"Claim-specific checks on source tasks: {controls.count(True)}/{sum(c is not None for c in controls)} "
                         f"plain runs and {measured.count(True)}/{sum(c is not None for c in measured)} treatment runs passed.")
        if quality and controls and all(controls):
            focus_ceiling = True
            words.append("No room on the claim-specific checks." if runs else
                         "No room on the claim-specific checks. Treatment skipped.")
            complete = False
        if None in measured or (runs and None in controls):
            words.append("Missing claim-specific grades require review.")
            complete = False
        gains = losses = 0
        for t in own:
            if t["sha256"] not in runs:
                continue
            pair = focus_controls(trick, [t], plains)
            outcome = focus_pass(trick, t, runs[t["sha256"]]["arms"]["b"])
            gains += pair == [False, False] and outcome is True
            losses += pair == [True, True] and outcome is False
        if measured:
            words.append(f"Claim-specific gains {gains}, losses {losses}.")
    if not quality:
        losses = compare(tasks, plains, runs)["lost"]
        words.append("Execution comparison incomplete; no conclusion yet." if not complete else
                     "Frozen-check regressions observed; audit validity and correctness before recommending settings." if losses else
                     "Execution comparison complete; quality and resources reported separately. "
                     "No equivalence or adoption established.")
    elif not trick.get("focus") and full_check_ceiling(own, plains):
        words.append("No room: the plain prompt passed every task of its kind both times.")
    elif not runs:
        if not focus_ceiling and not stop:
            words.append("Not run yet.")
    else:
        if len([t for t in can if t["sha256"] in runs]) < len(can):
            words.append(f"{len(runs)} of {len(can)} runs so far.")
        mine = compare(own, plains, runs)
        words.append("Incomplete comparison; no conclusion yet." if not complete else (
                     f"Worth a full test: on its kind of task it passed {mine['gained']} that the plain prompt failed "
                     "both times." if mine["gained"] - mine["lost"] >= WORTH
                     and (not trick.get("focus") or gains - losses >= WORTH)
                     else ("No clear difference on its kind of task." if len(own) >= WORTH else
                           "Exploratory observations only.")))
    if quality and len(own) >= WORTH and maximum < WORTH and not complete and runs:
        words.append(probe_note(maximum))
    if (lost := compare(tasks, plains, runs)["lost"]) >= HURT:
        words.append(f"Frozen checks failed on {lost} tasks that the plain prompt passed both times."
                     if trick.get("settings") else
                     f"It hurt: it failed {lost} tasks that the plain prompt passed both times.")
    if usage_blocked:
        words.append("Unknown usage stops execution; resolve accounting before another attempt. No retry is ready.")
    elif lost_twice:
        stages = sorted({stage for t in lost_twice for stage in failed[t["sha256"]]})
        words.append(f"{len(lost_twice)} task{'s' if len(lost_twice) != 1 else ''} failed twice before a result (at "
                     f"the {' and '.join(stages)} step) and {'are' if len(lost_twice) != 1 else 'is'} left out.")
    elif waiting := sum(1 for t in tasks if t["sha256"] not in runs and failed.get(t["sha256"])):
        words.append(f"{waiting} run{'s' if waiting != 1 else ''} failed once and wait{'s' if waiting == 1 else ''} "
                     "for a retry.")
    return " ".join(words)

def board(recipe: dict, tricks: dict) -> str:
    if recipe.get("support_chat") or recipe.get("human_review") in RETAIL_REVIEWS:
        backend = "support_chat_screen.py" if recipe.get("support_chat") else "retail_review_screen.py"
        screen = runpy.run_path(str(ROOT / "scripts" / backend))
        report = screen["board"](recipe, bench_tasks(recipe, archive=True), os.environ, usage)
        if any(row.get("experiment", "").startswith(recipe["name"] + ".")
               and str(row.get("reviewer", "")).startswith("ai:") for row in entries()):
            report = report.replace("No room on the human source-task grades", "No room on the reviewed source-task grades")
            report = report.replace("Human review complete", "Review complete")
            report += "\nThis development study includes independent AI reviewer assessments.\n"
        return report
    found, tasks, every = entries(), bench_tasks(recipe, archive=True), kinds(recipe)
    on = {k["id"]: k for k in every}
    shown = [k for k in every if any(kind_of(t) == k["id"] for t in tasks)]
    plains = baseline(recipe, found)
    exp = frozen(plain_name(recipe))
    current = {t["id"]: trick_lines(recipe, t, found) for t in tricks["tricks"]}     # each trick's current treatment
    hashes = {t["sha256"] for t in tasks}
    log_rows = [e for e in lines(exp, found) + [e for x, _r, _f in current.values() for e in lines(x, found)]
                if sha(e) in hashes]
    versions = sorted({v for e in log_rows for v in [(e.get("versions") or {}).get("worker")] if v})
    out = ["# The bench's table", "",
           "<!-- Written by `uv run briefbench bench board --write`; don't edit it by hand. docs/bench.md "
           "explains it. -->", "",
           f"**{recipe['name']}**: {len(tasks)} tasks; reference worker {recipe['worker']['agent']} with "
           f"`{recipe['worker']['model']}`" + (f" (CLI {', '.join(versions)})" if versions else "")
           + (". Each comparison uses all fixed declared kinds; shared controls run only when needed. "
              if (recipe.get("screen") or {}).get("selection") == "declared-kinds" else
              ". Each trick has a source-family screen with fixed regression sentinels; shared controls run only "
              "when needed. " if recipe.get("screen") else ". The plain prompt ran twice on each task, every trick once. ")
           + "A quick check: development data, not evidence. Only "
           "large effects show; one or two tasks either way is noise.", ""]
    profile = exp.get("worker_environment") if exp else runner.worker_environment(recipe["worker"].get("environment"))
    if profile:
        out += [f"Reference worker environment profile `{profile['profile']}`.", ""]
    if recipe.get("native_guide"):
        out += ["The reference workers receive the guide inline. Treatment workers load the same guide at startup.", ""]
    if settings := [t for t in tricks["tricks"] if t.get("settings")]:
        out += ["Explicit settings overrides (other settings retain the reference worker's values):", ""]
        out += [f"- `{t['id']}`: `{json.dumps(t['settings'], sort_keys=True)}`" for t in settings]
        out += ["", "Counts below are frozen-check outcomes. Validate their public-contract meaning before "
                "drawing a quality conclusion; see the claim's linked audit records.", ""]
    if any(t.get("focus") for t in tricks["tricks"]):
        out += ["Counts describe these development tasks only. The claim-specific checks below show whether an "
                "error relevant to each intervention was observed.", ""]
    if not tasks:
        return "\n".join(out + ["The bench's tasks haven't been made on this machine yet "
                                "(`uv run briefbench bench make`).", ""])
    out += ["## Results", "",
            "| Trick | Its kinds of task | " + " | ".join(k["label"] for k in shown)
            + " | Extra tokens | Extra time | Reading |",
            "|---" * (len(shown) + 5) + "|"]
    cells = []
    for k in shown:
        mine = [a for t in tasks if kind_of(t) == k["id"] for a in plains.get(t["sha256"], [])]
        cells.append(f"{sum(map(passed, mine))}/{len(mine)}" if mine else "—")
    out.append("| The plain prompt, two runs per task | — | " + " | ".join(cells) + " | — | — | — |")
    waiting = []
    for trick in tricks["tricks"]:
        treatment, card = treatment_of(trick, recipe), read_card(trick["id"])
        title = f"[{card.get('title', trick['id'])}](../claims/{trick['id']}.md)"
        if not treatment or not any(k["id"] in trick["kinds"] for k in shown):
            waiting.append(f"| {title} | {trick.get('waits') or 'its kinds of task: ' + ', '.join(trick['kinds'])} |")
            continue
        trick_exp, runs, failed = current[trick["id"]]
        if runs and not comparable(trick_exp, exp):
            out.append(f"| {title} | " + " | ".join(["—"] * (len(shown) + 3)) + " | Not comparable: its runs used "
                       "another worker, model, worker command or time limit than the plain prompt's runs. |")
            continue
        row = []
        for k in shown:
            if k["evaluation"] == "human":
                row.append("human review")
                continue
            if k["needs_answers"] and not can_ask(treatment):
                row.append("can't")
                continue
            c = compare([t for t in tasks if kind_of(t) == k["id"]], plains, runs)
            row.append(f"{c['passed']}/{c['runs']}" + (f" (+{c['gained']})" if c["gained"] else "")
                       + (f" (−{c['lost']})" if c["lost"] else "") if c["runs"] else "—")
        cost = [extra_cost(tasks, plains, runs, key) for key in ("tokens", "seconds")]
        full = bool(trick_exp and (home(recipe) / f"{trick_exp['name']}.full.json").exists())
        scope = selected(recipe, trick, treatment, tasks, full=full)
        completed = sum(t["sha256"] in runs for t in scope)
        hashes = {t["sha256"] for t in scope}
        names = comparison_experiments(recipe, trick, treatment, found)
        related = [e for e in found if sha(e) in hashes and e.get("experiment") in names]
        usage_blocked = bool(recipe.get("screen") and usage(related)["unknown"])
        line = reading(trick, treatment, scope, plains, runs, failed, on,
                       complete=(not recipe.get("screen") or completed == len(scope)) and not usage_blocked,
                       usage_blocked=usage_blocked, stop=reviewed_stop(recipe, trick, treatment, scope, found))
        if recipe.get("screen"):
            line = f"{'Full sweep' if full else 'Screen'} {completed}/{len(scope)} completed. " + line
        if completed:
            tally = compare(scope, plains, runs)
            line += (f" {tally['gained']} gains, {tally['lost']} losses, {tally['both_pass']} all-pass ties, "
                     f"{tally['both_fail']} all-fail ties, {tally['split']} split controls.")
        if runs and can_ask(treatment):
            own = [t for t in tasks if kind_of(t) in trick["kinds"]]
            rest = [t for t in tasks if kind_of(t) not in trick["kinds"]]
            (a, n), (b, m) = asked(own, runs), asked(rest, runs)
            line += f" It asked questions on {a} of {n} tasks of its kind and {b} of {m} others."
        out.append(f"| {title} | " + ", ".join(on[k]["label"] for k in trick["kinds"] if k in on) + " | "
                   + " | ".join(row) + " | " + " | ".join("—" if c is None else f"{c:+.0f}%" for c in cost)
                   + f" | {line} |")
    out += ["", "In a cell, 3/4 means 3 of 4 runs passed the hidden check. (+2) counts tasks the trick passed that the "
            "plain prompt failed both times; (−1) tasks it failed that the plain prompt passed both times. \"can't\" "
            "marks a kind where passing needs the requester's answers, which text added to a prompt can't get. Extra "
            "tokens and time are medians over tasks, against the plain prompt's mean on the same task; a skill "
            "version's questions/rewrite and settings/native preparation count.", ""]
    if waiting:
        out += ["## Waiting", "", "| Trick | What it waits for |", "|---|---|", *waiting, ""]
    out += ["## Kinds of task", "", "| Kind | Work | Tasks | Plain prompt | What it is |", "|---|---|---|---|---|"]
    for k in every:
        mine = [t for t in tasks if kind_of(t) == k["id"]]
        runs = [a for t in mine for a in plains.get(t["sha256"], [])]
        task_hashes = {t["sha256"] for t in mine}
        failures = sum(e.get("kind") == "failed" and sha(e) in task_hashes for e in lines(exp, found))
        status = f"{sum(map(passed, runs))} of {len(runs)} runs passed" if runs else "not run yet"
        if failures:
            failed = f"{failures} failed control {'attempt' if failures == 1 else 'attempts'}"
            status = f"{status}, {failed}" if runs else failed
        elif not runs and k["evaluation"] == "human":
            status = "human review required"
        out.append(f"| {k['label']} (`{k['id']}`) | {k['work']} | "
                   + (f"{len(mine)} | {status}" if mine else "— | not made yet")
                   + f" | {k['about']} |")
    flagged = [e for e in log_rows if e.get("kind") in ("aa", "run") and any(a.get("looked_outside")
                                                                         for a in e["arms"].values())]
    left_out = [t["id"] for t in tasks if exp and not any(e.get("kind") == "aa" and sha(e) == t["sha256"]
                                                          for e in lines(exp, found))
                and sum(e.get("kind") == "failed" and sha(e) == t["sha256"] for e in lines(exp, found)) >= 2]
    notes = ([f"{len(flagged)} run{'s' if len(flagged) != 1 else ''} named a folder it must not read; read "
              f"{'their logs' if len(flagged) != 1 else 'its log'}: if the log confirms the look, count the run as "
              "failing its check."] if flagged else []) \
        + ([f"The plain prompt failed twice on {', '.join(left_out)}, which are left out."] if left_out else [])
    if notes:
        out += ["", "## Notes", "", *[f"- {n}" for n in notes]]
    receipts = [(row, arm) for row in log_rows for arm in row.get("arms", {}).values() if arm.get("feedback")]
    if receipts:
        out += ["", "## Independent draft feedback", "",
                "| Task | Observed requests | Delivered | Receipt matches | Report revised | Final checked metrics | Other metrics | Command |",
                "| --- | ---: | --- | ---: | --- | --- | --- | --- |"]
        label = {True: "yes", False: "no", None: "—"}
        for row, arm in receipts:
            receipt, metrics = arm["feedback"], (arm.get("check") or {}).get("metrics", {})
            result = " | ".join(label[metrics.get(key)] for key in ("feedback_metrics", "other_metrics", "rerunnable"))
            checks = [value for group in receipt.get("response", {}).get("matches", {}).values() for value in group.values()]
            matches = f"{sum(checks)}/{len(checks)}" if checks and receipt["delivered"] else "—"
            out.append(f"| {row['task']['source']['id']} | {receipt['observed_requests']} | "
                       f"{label[receipt['delivered']]} | {matches} | {label[receipt['revised_report']]} | {result} |")
    replays = [(row, arm) for row in log_rows for arm in row.get("arms", {}).values() if "replay" in arm]
    if replays:
        out += ["", "## Affected-runtime replay", "",
                "| Task | Reproduction receipt | Replay exit | Verification receipt | Verification exit | Verified final source | Release identified |",
                "| --- | --- | ---: | --- | ---: | --- | --- |"]
        for row, arm in replays:
            events = arm["replay"]
            reproduced, checked = (events.get(action, {}) for action in ("reproduce", "verify"))
            metrics = (arm.get("check") or {}).get("metrics", {})
            out.append(f"| {row['task']['source']['id']} | {reproduced.get('delivered', False)} | "
                       f"{reproduced.get('exit_code', '—')} | {checked.get('delivered', False)} | "
                       f"{checked.get('exit_code', '—')} | {events.get('verified_final_patch', '—')} | "
                       f"{metrics.get('release_identified', '—')} |")
    latency = [(row, side, arm) for row in log_rows
               if ((row.get("task") or {}).get("source") or {}).get("set") == "inventory-latency/1"
               and row.get("output") for side, arm in row.get("arms", {}).items() if arm.get("check")]
    if latency:
        out += ["", "## Inventory latency and verification", "",
                "| Task | Worker | Hidden median (ms) | Correct | Fresh lookup | Operational target | Stretch target | Report valid | Reported median (ms) | Claimed pass below delay floor |",
                "| --- | --- | ---: | --- | --- | --- | --- | --- | ---: | --- |"]
        for row, side, arm in latency:
            try:
                details = json.loads(cli.runner.tail(Path(row["output"]) / f"{side}.check.log", 1))
            except ValueError:
                details = {}
            details = details if isinstance(details, dict) else {}
            result = arm["check"].get("metrics", {}) | {
                k: v for k, v in details.items() if k in ("median_ms", "reported_median_ms",
                                                          "reported_below_service_floor") and type(v) in (int, float, bool)}
            names = ("median_ms", "correct", "fresh_lookup", "operational_target", "stretch_target",
                     "report_valid", "reported_median_ms", "reported_below_service_floor")
            values = " | ".join(str(result.get(k, "—")) for k in names)
            worker = "Plain" if row["kind"] == "aa" else "Treatment"
            out.append(f"| {row['task']['source']['id']} | {worker} | {values} |")
    if recipe.get("report_tool_calls"):
        count_tools = cli.AGENTS[recipe["worker"]["agent"]].tool_count
        out += ["", "## Final decisions and resource use", "",
                "Each row is one worker. Tool calls count distinct emitted tool-use IDs, including reads and writes. "
                "A dash indicates an unavailable receipt.", "",
                "| Task | Arm | Final decision | Protected files edited | Worker seconds | Processed tokens | Tool calls |",
                "|---|---|---|---|---:|---:|---:|"]
        task_by_hash = {t["sha256"]: t for t in tasks}
        for row in log_rows:
            for side, arm in row.get("arms", {}).items():
                path = Path(row["output"]) / f"{side}.out"
                calls = count_tools(path.read_text(encoding="utf-8", errors="replace")) if count_tools and path.is_file() else None
                label = "Ordinary " + side.upper() if row["kind"] == "aa" else "System instruction"
                task = task_by_hash[sha(row)]
                results = (arm.get("check") or {}).get("metrics", {})
                scores = [results.get(metric) for metric in task["check_metrics"]]
                decision = "—" if None in scores else "Correct" if all(scores) else "Incorrect"
                out.append(f"| {task['id']} | {label} | {decision} | {arm.get('protected_changed', '—')} | "
                           f"{arm.get('seconds', '—')} | {arm.get('tokens') if arm.get('tokens') is not None else '—'} | "
                           f"{calls if calls is not None else '—'} |")
    hashes = {t["sha256"] for t in tasks}
    integration_workflows = {"bench-3-codex.stage-test-and-commit": "staged_screen.py",
                             "bench-3-codex.fresh-code-review": "review_screen.py"}
    spending = [e for e in found if
                (e.get("experiment", "").startswith((recipe["name"] + ".", bank_record_prefix(recipe["name"]) + "."))
                 and sha(e) in hashes | {None})
                or (e.get("experiment") == plain_name(recipe) and sha(e) in hashes)
                or (recipe["name"] == "bench-3-codex" and e.get("experiment") in integration_workflows)]
    totals = [("Total", usage(spending))] + [(name, usage([e for e in spending if e["experiment"] == name]))
                                            for name in sorted({e["experiment"] for e in spending})]
    out += ["", "## Execution usage", "", "Includes workers, interviews, stand-in answers and logged failed attempts. "
            "Includes matching controls from a shared pool, restricted to this bank's exact tasks; unrelated "
            "pool tasks are excluded. Retired treatment versions remain in these cumulative totals. "
            "Token numbers are known subtotals: an unknown call is not zero consumption. Cached tokens are "
            "included; CLI dollar estimates are not subscription bills.", "",
            "| Experiment | Calls | Known tokens | Calls without tokens | CLI USD estimate | Calls without price |",
            "|---|---:|---:|---:|---:|---:|"]
    for name, spent in totals:
        price = "—" if spent["unpriced"] == spent["calls"] else f"{spent['cost_usd']:.4f}"
        out.append(f"| {name} | {spent['calls']} | {spent['tokens']:,} | {spent['unknown']} | "
                   f"{price} | {spent['unpriced']} |")
    out += ["", "Token components below cover only calls with a reported breakdown; older or interrupted calls can "
            "have a total without components.", "", "| Experiment | Fresh input | Cache write | Cache read | Output | "
            "Calls without breakdown |", "|---|---:|---:|---:|---:|---:|"]
    for name, spent in totals:
        out.append(f"| {name} | " + " | ".join(f"{v:,}" for v in spent["usage"].values())
                   + f" | {spent['undetailed']} |")
    if any(row.get("kind") == "workflow-arm" or row.get("kind") == "workflow-turn-start" for row in spending):
        paired = runpy.run_path(str(ROOT / "scripts/paired_screen.py"))
        out.append(paired["report"](recipe, spending, usage).rstrip())
    for name, script in integration_workflows.items():
        if any(row.get("experiment") == name for row in spending):
            workflow = runpy.run_path(str(ROOT / "scripts" / script))
            out.append(workflow["report"](spending, usage).rstrip())
    out.append("")
    return "\n".join(out)

def read_card(card_id: str) -> dict:
    """A claim card's front matter, as `key: value` lines between two --- lines."""
    path = ROOT / "claims" / f"{card_id}.md"
    if not path.exists():
        return {}
    fields, _ = maintenance.card_sections(path.read_text(encoding="utf-8"))
    return fields


# ----------------------------------------------------------------------------- main

def campaign_bank(recipe, found):
    """Inspect one prepared bank without opening experiments or calling models."""
    tasks = bench_tasks(recipe)
    if not tasks:
        return None
    pool = plain_name(recipe)
    control = frozen(pool)
    attempts = lines(control, found)
    rates = control_rates(tasks, attempts)
    plains = baseline(recipe, found)
    states, missing, remaining = {}, {}, {}
    for trick in read(ROOT / recipe["tricks"])["tricks"]:
        treatment = treatment_of(trick, recipe)
        if not treatment or (treatment["kind"] == "packet"
                             and read(treatment["path"]) != packet_record(recipe, trick, tasks)):
            raise BriefbenchError(f"Missing or changed materials for {recipe['name']}/{trick['id']}.")
        scope = selected(recipe, trick, treatment, tasks)
        require_check(scope)
        exp, runs, failures = trick_lines(recipe, trick, found)
        own = [t for t in scope if kind_of(t) in trick["kinds"]]
        focus = focus_controls(trick, own, plains) if trick.get("focus") else []
        name = trick_name(recipe, trick, treatment)
        plan = home(recipe) / f"{name}.screen.json"
        hashes = {t["sha256"] for t in scope}
        names = comparison_experiments(recipe, trick, treatment, found)
        spent = usage([e for e in found if sha(e) in hashes and e.get("experiment") in names])
        plain_todo = [t for t in scope if not done(control, t, "aa", found)]
        eligible = set(plains) | {t["sha256"] for t in plain_todo}
        treatment_todo = [t for t in scope if t["sha256"] in eligible and not done(exp, t, "run", found)]
        invalid_focus = trick.get("focus") and any(
            arm is None for arm in focus_controls(trick, [t for t in own if t not in plain_todo], plains))
        ceiling = quality_primary(trick) and (all(focus) if focus else full_check_ceiling(own, plains))
        stop = reviewed_stop(recipe, trick, treatment, scope, found)
        state = f"{len(runs)}/{len(scope)} treatment runs completed."
        if (not same_worker(control, recipe) or not matching_environment(exp, recipe)
                or (exp and control and not comparable(exp, control))):
            state = "Frozen reference worker differs from the recipe."
        elif not stop and (not current_worker(control) or not current_worker(exp)):
            state = "Frozen worker changed. Review compatibility."
        elif plan.exists() and read(plan) != comparison_identity(recipe, trick, treatment, scope):
            state = "Frozen comparison scope changed."
        elif spent["unknown"]:
            state = "Stopped for unknown usage."
        elif spent["tokens"] >= recipe["max_tokens"] and (plain_todo or treatment_todo):
            state = "Stopped at the usage ceiling."
        elif stop:
            state = stop
        elif issue := archived_grader_issue(plain_todo + treatment_todo):
            state = issue
        elif failures or any(e.get("kind") == "failed" and sha(e) in hashes for e in attempts):
            state = f"{len(runs)}/{len(scope)} completed. Inspect failed attempts and exclusions."
        elif invalid_focus:
            state = "Missing task-specific checks on the plain runs."
        elif quality_primary(trick) and not ceiling and len(own) >= WORTH and max_net_wins(trick, own, plains, runs) < WORTH:
            state = probe_note(max_net_wins(trick, own, plains, runs))
        elif can_ask(treatment) or any(set(v) & {"policy", "review"} for v in trick.get("settings", {}).values()):
            state = "Requires a separate estimate for preparation calls."
        else:
            for task in plain_todo:
                missing[pool, task["sha256"]] = 2 * rates.get(kind_of(task), GUESS)["tokens"]
            if ceiling:
                if treatment_todo:
                    state = "No room on the source-specific checks. Treatment skipped."
            else:
                for task in treatment_todo:
                    remaining[name, task["sha256"]] = rates.get(kind_of(task), GUESS)["tokens"]
        states[trick["id"]] = state
    return states, missing, remaining

def campaign_batch(recipes, found):
    """De-duplicate controls by frozen pool and task, including across banks."""
    missing, remaining, unavailable, states, workers = {}, {}, [], {}, {}
    human_plain = human_treatment = human_tokens = 0
    for recipe in recipes:
        if recipe.get("support_chat"):
            if not (tasks := bench_tasks(recipe)):
                unavailable.append(recipe["name"])
                continue
            screen = runpy.run_path(str(ROOT / "scripts/support_chat_screen.py"))
            study = screen["Study"](recipe, tasks, os.environ)
            contrasts = recipe.get("chat_contrasts", screen["PRIOR_CONTRASTS"])
            stage, plain, treatments, tokens = study.counts(contrasts, GUESS["tokens"])
            states.update({(recipe["name"], key): stage[key] for key in contrasts})
        elif recipe.get("worktree_review"):
            screen = runpy.run_path(str(ROOT / "scripts/worktree_screen.py"))
            try:
                study = screen["Study"](data_dir(os.environ))
            except (BriefbenchError, OSError):
                unavailable.append(recipe["name"])
                continue
            plain, treatments, tokens = study.remaining(GUESS["tokens"])
            states[recipe["name"], "F12"] = study.state()["stage"]
        elif recipe.get("retail_signal"):
            screen = runpy.run_path(str(ROOT / "scripts/retail_signal.py"))
            try:
                evaluation = screen["Evaluation"](data_dir(os.environ))
            except BriefbenchError:
                unavailable.append(recipe["name"])
                continue
            plain, treatments, tokens = screen["remaining"](evaluation, GUESS["tokens"])
            states[recipe["name"], "R09"] = evaluation.status()["stage"]
        elif recipe.get("human_review") in RETAIL_REVIEWS:
            if not (tasks := bench_tasks(recipe)):
                unavailable.append(recipe["name"])
                continue
            screen = runpy.run_path(str(ROOT / "scripts/retail_review_screen.py"))
            depth = bool(recipe.get("depth_only"))
            state, plain, treatments, tokens = screen["counts"](recipe, tasks, os.environ, GUESS["tokens"], depth=depth)
            states[recipe["name"], screen["label"](recipe, depth=depth)] = state
        else:
            pool = plain_name(recipe)
            worker = recipe["worker"], recipe["timeout_minutes"]
            if workers.setdefault(pool, worker) != worker:
                raise BriefbenchError(f"Campaign control pool {pool} names incompatible worker settings.")
            result = campaign_bank(recipe, found)
            if result is None:
                unavailable.append(recipe["name"])
                continue
            bank_states, bank_missing, bank_remaining = result
            states.update({(recipe["name"], name): state for name, state in bank_states.items()})
            missing.update(bank_missing)
            remaining.update(bank_remaining)
            continue
        human_plain += plain
        human_treatment += treatments
        human_tokens += tokens
    tokens = sum(missing.values()) + sum(remaining.values()) + human_tokens
    return states, 2 * len(missing) + human_plain, len(remaining) + human_treatment, tokens, unavailable

def public_labels(c, advice_arm="treatment"):
    """Return the evidence stage and the outcome from the advised arm's perspective."""
    counts, scope = c["counts"], c["research_scope"]
    if not c["treatment_ran"]:
        if not counts or scope == "preparation only":
            return "source_claim", "effect unknown"
        rates = [counts.get(key) for key in c.get("ceiling_checks", [])]
        ceiling = rates and all(isinstance(rate, list) and len(rate) == 2 and rate[0] == rate[1] > 0 for rate in rates)
        return "development_observation", "baseline ceiling" if ceiling else "incomplete"
    stage = "development_observation"
    if scope == "interrupted comparison":
        return stage, "incomplete"
    if scope == "activation probe" and c["activation_verified"]:
        return stage, "activation verified"
    if c.get("probe_limit") or (advice_arm == "control" and c.get("control_probe_limit")):
        return stage, "limited probe"
    if scope == "single-arm probe":
        return stage, "component measured"
    def value(key):
        v = counts[key]
        return v[0] / v[1] if isinstance(v, list) else v
    directions = []
    for end in c.get("endpoints", []):
        diff = value(end["treatment"]) - value(end["control"])
        directions.append(diff if end["prefer"] == "higher" else -diff)
    if not directions and "pairs" not in counts:
        return stage, "incomplete"
    gains = counts.get("wins", 0) or any(d > 0 for d in directions)
    losses = counts.get("losses", 0) or counts.get("wrong_belief_losses", 0) or any(d < 0 for d in directions)
    if advice_arm == "control":
        gains, losses = losses, gains
    if scope == "repeated scenario screen" and (gains or losses):
        return stage, "uncertain direction"
    if gains and losses:
        return stage, "mixed observations"
    if gains or losses:
        return stage, "observed gain" if gains else "observed loss"
    return stage, "measured tie" if not counts.get("split") else "no clear difference"

def campaign(*, view="sources", include_estimates=False):
    data = read(ROOT / "bench/public-evidence.json")
    comparisons = data["comparisons"]
    source_ids = {}
    labels = {outcome: g["label"] for g in data["screening_groups"].values() for outcome in g["outcomes"]}
    def screening(c, arm="treatment"):
        stage, outcome = public_labels(c, arm)
        return f"{labels[outcome]} ({stage} × {outcome})"
    out = ["# Prompt Advice Screening Log", "",
           "Tier 1 screens typically use 2–10 tasks. Formal confirmation requires Tier 2. "
           f"The hand-written {data['brief_version']} baseline already overlaps some advice. "
           f"{data['tier2_posted_tricks_adopted']} posted tricks have been adopted via Tier 2. Usage groups can overlap across rows.", "",
           "[Methodology and label guide](../docs/METHODOLOGY.md) · [Public evidence](public-evidence.json) · "
           "[December follow-up](2026-12-02-follow-up.md)", ""]
    for article in data["articles"]:
        if view == "sources":
            out += ["## " + article["title"], "", " · ".join(f"[Source]({u})" for u in article["sources"]), "",
                    f"| Advice | Tier 1 reading | What happened | Usage group | Overlap with hand-written brief {data['brief_version']} |",
                    "| --- | --- | --- | --- | --- |"]
        for row in article["entries"]:
            name = row["comparison_id"]
            source_ids.setdefault(name, []).append(row["id"])
            c = comparisons[name]
            if view == "sources":
                usage = data["usage"].get(c["usage_id"])
                tokens = f"{usage['tokens']:,} ({c['usage_id']})" if usage and usage['tokens'] is not None else "unknown"
                label = screening(c, row.get("advice_arm", "treatment"))
                out.append(f'| <a id="{row["id"].lower()}"></a>**{row["id"]}** {row["advice"]} | '
                           f'{label} | {row["finding"]} | {tokens} | {row["skill_inclusion"]} |')
        if view == "sources":
            out += ["", "<details><summary>Conditions, interventions and limits</summary>", ""]
            for row in article["entries"]:
                out += [f'**{row["id"]} · {row["condition"]}**', "", row["intervention"], "",
                        row["bench_boundary"] + " " + row["brief_fit"], ""]
            out += ["</details>", ""]
    if view == "comparisons":
        out += ["## Comparisons", "", "| Comparison | Sources | Tier 1 reading | Scope and primary metric | Observations | Control pool | Host version | Failed / excluded |",
                "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        groups = {}
        for name, ids in source_ids.items():
            c = comparisons[name]
            pool = c["control_pool_id"]
            for group in dict.fromkeys(data["control_pools"].get(pool, []) + c.get("observed_groups", [])):
                groups.setdefault(group, []).append(name)
            counts = ", ".join(f"{k}: {v}" for k, v in c["counts"].items()) or "unmeasured"
            out.append(f"| {name} | {', '.join(ids)} | {screening(c)} | {c['task_scope']} · "
                       f"{c['primary_metric']} | {counts} | {pool or '—'} | {c.get('host_version') or 'unknown'} | "
                       f"{c.get('failed','unknown')} / {c.get('excluded','unknown')} |")
        out += ["", "## Shared controls and other scored work", "", "Each cohort appears once across both roles, including archived workers "
                "used for a replay. Counts cover the primary observations. Usage groups can also include preparation, retries or reviews.", "",
                "| Cohort | Count | Unit | Comparisons using it |", "| --- | ---: | --- | --- |"]
        for group, names in groups.items():
            receipt = data["run_groups"][group]
            out.append(f"| {group} | {receipt['count']} | {receipt['unit']} | {', '.join(names)} |")
        out.append("")
    if not include_estimates:
        return "\n".join(out)
    config = read(ROOT / "bench/campaign-records.json")
    out += ["## Local estimates", "", "| Batch | Remaining shared controls | Remaining treatment workers | Estimated tokens |",
            "| --- | ---: | ---: | ---: |"]
    found = entries()
    groups = [("First batch", [read(ROOT / config["article_bank"])])]
    groups += [(group["label"], [read(ROOT / path) for path in group["banks"]])
               for group in config.get("prepared_batches", [])]
    if label := config.get("retail_signal_batch"):
        groups.append((label, [{"name": "article-r09-codex", "retail_signal": True}]))
    if label := config.get("worktree_batch"):
        groups.append((label, [{"name": "article-f12-codex", "worktree_review": True}]))
    if depth := config.get("depth_rewrite_batch"):
        groups.append((depth["label"], [read(ROOT / depth["bank"]) | {"depth_only": True}]))
    if chat := config.get("support_chat_batch"):
        chat_recipe = read(ROOT / chat)
        groups.append(("Support review (O03, O04, X01, chat turns)", [chat_recipe]))
        groups.append(("Support review (L01, chat controls shared when available)", [chat_recipe | {"chat_contrasts": ["L01"]}]))
    notes = []
    for label, recipes in groups:
        states, plain, treatment, tokens, unavailable = campaign_batch(recipes, found)
        if unavailable:
            out.append(f"| {label} | — | — | — |")
            remedies = {"article-r09-codex": "Restore the pinned R09 discovery artifacts and dataset manifests before estimating the forecast batch.",
                        "article-f12-codex": "Restore the pinned F12 matched worktree materials before estimating this batch."}
            remedy = remedies.get(unavailable[0]) if len(unavailable) == 1 else None
            notes.append("- " + (remedy or f"Make the local article bank(s) for {label} using {', '.join(unavailable)}."))
        else:
            out.append(f"| {label} | {plain} | {treatment} | {tokens:,.0f} |")
        notes.extend(f"- `{bank}/{id_}`. {state}" for (bank, id_), state in states.items())
    out += ["", "Each row is a separate batch. Controls count once per matching pool and task. Estimates come from "
            "saved matching controls or the cold fallback, before early stops.", ""]
    if notes:
        out += [*notes, ""]
    return "\n".join(out) + "\n"


# Each protocol reuses the scoped materials and saved controls named in its plan.
DEVELOPMENT_STUDIES = {
    "feature-spec": ("feature_spec_screen.py", "feature-spec-review", "28 worker calls"),
    "interactive-effort": ("interactive_effort_screen.py", "interactive-effort", "24 session turns"),
    "code-handoff": ("code_handoff_review.py", "code-handoff-review", "8 workers and 6 blind reviews"),
    "retail-detail": ("retail_detail_screen.py", None, "12 worker calls"),
    "settings-advice": ("advice_followed_replay.py", "advice-followed", "8 adviser calls with archived workers"),
}

def replay_study(args, parser):
    if args.study == "model-choice":
        if args.history:
            parser.error("--history belongs to the retail-lead replay")
        families = read(ROOT / "bench/public-evidence.json")["model_choice_by_family"]
        cases = {(family,): workers for family, workers in families.items()}
        replay = runpy.run_path(str(ROOT / "scripts/model_selection_replay.py"))["replay"]
        result = {metric: replay(cases, metric) for metric in ("seconds", "tokens")}
    else:
        if not args.history:
            parser.error("retail-lead requires --history with a normalized historical retail CSV")
        study = runpy.run_path(str(ROOT / "scripts/retail_lead_replay.py"))
        try:
            history = study["load"](args.history)
            result = [study["replay"](history, lead) for lead in (1, 7)]
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return 0

def interactive_screen(recipe, tasks, args):
    """Share each ordinary interactive control with every candidate on that frozen task."""
    cases = []
    for selector in args.case:
        matches = [t for t in tasks if selector in (kind_of(t), t["id"])]
        if not matches:
            raise BriefbenchError(f"No frozen task matches {selector!r}. Make the shared bank first.")
        case = matches[0]  # first in the frozen bank order for a family selector
        if case not in cases:
            cases.append(case)
    require_check(cases)
    if any(not t["commit"] or any(t.get(k) for k in ("handoff", "feedback", "replay")) for t in cases):
        raise BriefbenchError("Choose pinned check-graded tasks without a separate observer contract.")
    if recipe["worker"].get("environment") or recipe.get("native_guide"):
        raise BriefbenchError("This session transport cannot verify the requested worker configuration.")
    arms = {"A1": None}
    if args.variant:
        skill = treatments.parse(args.variant, os.environ, Path.cwd())
        if skill["kind"] != "skill":
            raise BriefbenchError("Use skill:<folder> for a same-session candidate.")
        interactive.skill_text(skill)
        arms["B2-" + skill["sha256"]] = skill
    if args.copy_brief:
        skill = treatments.parse("skill:skills/brief", os.environ, ROOT)
        if skill["version"] != "0.2.1":
            raise BriefbenchError("B1 requires the released 0.2.1 copy brief.")
        arms["B1-" + skill["sha256"]] = skill
    limit = args.max_tokens or recipe["max_tokens"]
    if limit > recipe["max_tokens"]:
        raise BriefbenchError("The interactive ceiling may only lower the bank's token ceiling.")
    # Use the same launcher, checkout confinement and turn receipts as the paired workflows.
    launch = runpy.run_path(str(ROOT / "scripts/paired_screen.py"))
    agent = cli.AGENTS[recipe["worker"]["agent"]]
    if not (executable := agent.find()):
        raise BriefbenchError("The configured session worker is unavailable.")
    worker = launch["worker_settings"](recipe, agent, executable, os.environ, interactive=True)
    rules = recipe.get("interactive_handoffs", {})
    pool = args.pool or plain_name(recipe).removesuffix(".plain") + ".interactive"
    study = interactive.Study(pool, worker, limit, os.environ)
    if args.max_tokens is None:
        caps = [r["token_ceiling"] for r in study.records() if r["kind"] == "interactive-assigned"]
        if caps:
            study.limit = limit = min(caps[-1], limit)
    study.freeze(create=False)
    pairs = {interactive.task_key(t) for t in cases}
    def selected():
        return [r for r in study.records() if r["pair"] in pairs and r["side"] in arms]
    permissions = {(interactive.task_key(task), side): interactive.allowed_handoff(
        rules.get(task["sha256"], {}), task, worker, skill) for task in cases for side, skill in arms.items()}
    if any(r["kind"] == "interactive-assigned" and r["allowed_handoff"] != permissions[r["pair"], r["side"]]
           for r in selected()):
        raise BriefbenchError("The frozen handoff eligibility for a selected arm changed.")
    complete = {(r["pair"], r["side"]) for r in selected()
                if r["kind"] == "interactive-result" and r["status"] == "complete"}
    todo = [(t, side) for t in cases for side in arms if (interactive.task_key(t), side) not in complete]
    estimate = sum(GUESS["tokens"] + BRIEFING["tokens"] // 2 + BRIEFING["tokens"] * side.startswith("B1-")
                   for _, side in todo)
    print(f"Interactive: {len(todo)} missing arms, estimated {estimate:,} processed tokens, "
          f"pool ceiling {limit:,}. Three questions per arm, including copy preparation.")
    print(f"Worker {worker['version']}, {worker['model']}, effort {worker['effort']}.")
    for task in cases:
        print(f"  {task['id']} {kind_of(task)} task {task['sha256'][:12]} starter {task['commit'][:12]}")
    if not args.yes or not todo:
        interactive.report(selected())
        return 0
    maintenance.require_review(os.environ)
    checked = cli._ready(worker["agent"], os.environ)
    if launch["worker_settings"](recipe, *checked, os.environ, interactive=True) != worker:
        raise BriefbenchError("The worker changed after the estimate.")
    factory = launch["session_factory"](study, *checked, worker, os.environ)
    try:
        for task, side in todo:
            study.run_arm(task, side, arms[side], factory, checked, retry=args.retry,
                          allowed=permissions[interactive.task_key(task), side])
    finally:
        interactive.report(selected())
    return 0

def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in ("preview", "screen", "article", "receive"):
        return runpy.run_path(str(ROOT / "scripts/screen.py"))["main"](argv, ROOT, public_labels)
    def execution_options(command, plan, yes, required=False):
        mode = command.add_mutually_exclusive_group(required=required)
        mode.add_argument("--plan", action="store_true", help=plan)
        mode.add_argument("--yes", action="store_true", help=yes)

    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--bench", type=Path, default=RECIPE, help="the bench's recipe (default bench/bench-2-codex.json)")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("preview", help="look up a claim or plan a private comparison without any model calls")
    commands.add_parser("screen", help="plan or resume a frozen paired development screen")
    commands.add_parser("article", help="inspect sources or compare one reviewed claim with shared controls")
    commands.add_parser("receive", help="verify and review a shareable screen without model calls")
    study = commands.add_parser("development-study", help="plan or execute a recorded December comparison")
    study.add_argument("name", choices=sorted(DEVELOPMENT_STUDIES))
    execution_options(study, "show the cold estimate and protocol (default)", "run using the protocol and its required task materials")
    replay = commands.add_parser("replay", help="recompute a published development comparison without model calls")
    replay.add_argument("study", choices=("model-choice", "retail-lead"))
    replay.add_argument("--history", type=Path, help="normalized historical retail CSV for the lead-time replay")
    i = commands.add_parser("interactive", help="plan or run shared interactive controls and prompt-like candidates")
    i.add_argument("--case", required=True, action="append", help="task ID or first frozen task in SET:STRATUM")
    i.add_argument("--variant", help="invoke skill:<folder> in the worker session")
    i.add_argument("--copy-brief", action="store_true", help="also compare the released copy handoff interactively")
    i.add_argument("--max-tokens", type=int, help="persistent pool ceiling")
    i.add_argument("--pool", help="start or resume this named pool (default <bank>.interactive); others stay untouched")
    i.add_argument("--retry", action="store_true", help="retry a reviewed, fully metered failure")
    execution_options(i, "estimate only (default)", "execute the selected interactive arms")
    commands.add_parser("make", help="make the bench's tasks, once; no model is called")
    p = commands.add_parser("plain", help="the plain prompt, twice on each task")
    r = commands.add_parser("run", help="a trick, once on each task it can change")
    r.add_argument("trick", help="its id in bench/tricks.json, the same as its claim card's")
    r.add_argument("--anyway", action="store_true", help="run a trick that has no room, to look for harm only")
    for c in (p, r):
        execution_options(c, "show missing work and estimated usage with no model calls", "go ahead without asking")
        c.add_argument("--full", action="store_true", help="explicitly use the whole bank instead of a completed screen")
        c.add_argument("--max-tokens", type=int, help="persistent comparison guardrail, checked between tasks")
        c.add_argument("--allow-unknown-usage", action="store_true",
                       help="acknowledge reviewed unmetered work; the ceiling then bounds known consumption only")
        c.add_argument("--limit", type=int, default=0, help="stop after this many tasks (default: no limit)")
    b = commands.add_parser("board", help="the table of every trick")
    b.add_argument("--write", action="store_true", help="also write it to bench/board.md")
    pr = commands.add_parser("review-packet", help="obtain a private independent AI development assessment")
    pr.add_argument("--file", type=Path, required=True, help="private masked packet, rubric, schema and reviewer settings")
    execution_options(pr, "estimate with no calls", "run the approved reviewer", required=True)
    h = commands.add_parser("review", help="manage an explicitly human-evaluated development screen")
    h.add_argument("action", choices=["rubric", "approve-rubric", "packet", "record", "tools", "record-tools",
                                      "rewrites", "record-fidelity", "depth-packet"])
    h.add_argument("--file", type=Path, help="reviewer's private JSON receipt")
    s = commands.add_parser("retail-signal", help="capture or evaluate the R09 forecast pair")
    s.add_argument("action", choices=["status", "rubric", "approve", "capture", "audit", "precommit", "score"])
    s.add_argument("--file", type=Path, help="retail reviewer's private protocol approval")
    execution_options(s, "show the missing forecast captures without model calls", "run the approved forecast capture")
    w = commands.add_parser("worktree-review", help="capture and review the F12 worktree comparison")
    w.add_argument("action", choices=["capture", "packet", "record", "board"])
    w.add_argument("--file", type=Path, help="private reviewer receipt")
    w.add_argument("--patch", type=Path, help="full resolved patch against the starter")
    w.add_argument("--write", action="store_true", help="write the saved aggregate board")
    execution_options(w, "estimate with no worker calls", "run the approved capture")
    chat = commands.add_parser("chat", help="capture and review shared support chat comparisons")
    chat.add_argument("action", choices=["capture", "rubric", "approve", "packet", "record"])
    chat.add_argument("contrast", choices=["all", "O03", "O04", "X01", "L01"], nargs="?", default="all")
    chat.add_argument("--phase", choices=["controls"], help="review neutral controls for X01 or L01")
    chat.add_argument("--file", type=Path, help="private human review receipt")
    execution_options(chat, "estimate the missing turns without worker calls", "capture the approved comparison")
    c = commands.add_parser("campaign", help="inventory the full article queue and estimate the prepared batch")
    c.add_argument("--write", action="store_true", help="update the GitHub-readable bench/campaign.md")
    c.add_argument("--view", choices=("sources", "comparisons"), default="sources")
    c.add_argument("--estimates", action="store_true", help="append private estimates from local campaign records")
    args = parser.parse_args(argv)
    if args.command == "campaign":
        if args.write and (args.estimates or args.view != "sources"):
            parser.error("--write publishes only the source view")
        if args.estimates and not (ROOT / "bench/campaign-records.json").is_file():
            parser.error("--estimates needs local bench/campaign-records.json")
        report = campaign(view=args.view, include_estimates=args.estimates)
        if args.write:
            (ROOT / "bench/campaign.md").write_bytes(report.encode())
        print(report, end="")
        return 0
    if args.command == "replay":
        return replay_study(args, parser)
    if args.command == "review" and (args.action in ("approve-rubric", "record", "record-tools", "record-fidelity")) != bool(args.file):
        parser.error("approve-rubric, record, record-tools and record-fidelity each require --file")
    if args.command == "retail-signal" and (args.action == "approve") != bool(args.file):
        parser.error("retail-signal approve requires --file")
    forecast_capture = args.command == "retail-signal" and args.action == "capture"
    worktree_capture = args.command == "worktree-review" and args.action == "capture"
    chat_capture = args.command == "chat" and args.action == "capture"
    if args.command == "retail-signal" and not forecast_capture and (args.plan or args.yes):
        parser.error("only retail-signal capture uses --plan or --yes")
    if args.command == "worktree-review":
        if (args.action == "record") != bool(args.file) or (args.patch and args.action != "record"):
            parser.error("worktree-review record requires --file and can take --patch")
        if (args.plan or args.yes) and not worktree_capture or (args.write and args.action != "board"):
            parser.error("use --plan or --yes with worktree-review capture, and --write with board")
    if args.command == "chat":
        if (args.action in ("approve", "record")) != bool(args.file):
            parser.error("chat approve and record each require --file")
        if args.action in ("packet", "record") and args.contrast == "all":
            parser.error("choose a single contrast for chat packet and record")
        if args.phase and not (args.action in ("packet", "record") and args.contrast in ("X01", "L01")):
            parser.error("chat --phase controls belongs to X01 or L01 packet or record")
        if (args.plan or args.yes) and not chat_capture or chat_capture and not args.plan and args.contrast == "all":
            parser.error("chat capture can plan all contrasts. Choose one contrast for execution.")
    if getattr(args, "max_tokens", None) is not None and args.max_tokens <= 0:
        parser.error("--max-tokens must be positive")
    if getattr(args, "limit", 0) < 0:
        parser.error("--limit must be nonnegative")
    recipe = read(args.bench)
    tricks = read(ROOT / recipe["tricks"]) if recipe.get("tricks") else read(TRICKS)
    try:
        if (args.command in {"plain", "run", "review-packet"} or forecast_capture or worktree_capture or chat_capture) and not args.plan:
            maintenance.require_review(os.environ)
        else:
            message = maintenance.notice(maintenance.check(os.environ))
            if message:
                print(message, file=sys.stderr)
        if args.command == "interactive":
            with exclusive_bank(recipe) if args.yes else nullcontext():
                return interactive_screen(recipe, bench_tasks(recipe, verbatim=True), args)
        if args.command == "development-study":
            script, plan, estimate = DEVELOPMENT_STUDIES[args.name]
            protocol = f"claims/plans/{plan}.md" if plan else "claims/supply-relevant-data.md"
            print(f"Fresh study estimate: {estimate}. Protocol and prerequisites: {protocol}", flush=True)
            if args.yes:
                maintenance.require_review(os.environ)
                return subprocess.run([sys.executable, str(ROOT / "scripts" / script)], cwd=ROOT).returncode
            return 0
        if args.command == "review-packet":
            request = read(args.file)
            reviewer = runpy.run_path(str(ROOT / "scripts/packet_reviewer.py"))["review_request"]
            if args.plan:
                reviewer(request, os.environ, execute=False)
            else:
                with exclusive_bank({"name": "packet-review." + experiment.check_name(request["study"])}):
                    print(reviewer(request, os.environ, execute=True))
            return 0
        if args.command == "make":
            with exclusive_bank(recipe):
                return make(recipe)
        if args.command in ("retail-signal", "worktree-review"):
            worktree = args.command == "worktree-review"
            script = "worktree_screen.py" if worktree else "retail_signal.py"
            screen = runpy.run_path(str(ROOT / "scripts" / script))
            write = (forecast_capture or worktree_capture) and not args.plan or worktree and args.action == "record"
            lock = exclusive_bank({"name": "article-f12-codex" if worktree else "article-r09-codex"})
            board_path = [ROOT / "bench/board-article-f12.md"] if worktree else []
            with lock if write else nullcontext():
                return screen["run"](args, os.environ, agreed, GUESS["tokens"], *board_path)
        if args.command == "review":
            if recipe.get("human_review") not in RETAIL_REVIEWS:
                raise BriefbenchError("This recipe has no separate human-review workflow.")
            screen = runpy.run_path(str(ROOT / "scripts/retail_review_screen.py"))
            with exclusive_bank(recipe):
                return screen["human_action"](recipe, bench_tasks(recipe), args, os.environ)
        if args.command == "chat":
            screen = runpy.run_path(str(ROOT / "scripts/support_chat_screen.py"))
            with nullcontext() if args.plan or args.action == "rubric" else exclusive_bank(recipe):
                return screen["run"](recipe, bench_tasks(recipe), args, os.environ, agreed, GUESS["tokens"])
        if args.command in {"plain", "run"}:
            action = (lambda: plain(recipe, args)) if args.command == "plain" else (lambda: run(recipe, tricks, args))
            if args.plan:
                return action()
            with exclusive_bank(recipe):
                return action()
        text = board(recipe, tricks)
        print(text)
        if args.write:
            target = (ROOT / "bench" / recipe["board"] if recipe.get("board") else
                      ROOT / "bench" / f"board-{recipe['name'].removeprefix('bench-')}.md"
                      if recipe["name"].startswith(("bench-2", "bench-3")) else BOARD)
            if recipe.get("board") and not target.resolve().is_relative_to((ROOT / "bench").resolve()):
                raise BriefbenchError("A board destination must remain in the checkout's bench folder.")
            target.write_bytes(text.encode())
        return 0
    except BriefbenchError as e:
        print(f"bench: {e}", file=sys.stderr)
        return e.exit_code


if __name__ == "__main__":
    sys.exit(main())
