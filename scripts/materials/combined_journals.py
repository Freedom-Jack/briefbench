"""Compose two existing public-contract repair designs in a shared workspace."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import runpy
import shlex
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

SET = "combined-journals/1"
HERE = Path(__file__).resolve()
PARTS = {"accounting": "usage-journal", "resume": "recovery-journal"}
REQUEST = """The usage journal publishes execution accounting. The recovery journal maintains
the state of interrupted jobs. Each component has its own README and public API.
Repair reporting in usage-journal and preview and persistent transitions in
recovery-journal. Preserve both contracts, the supplied input fixtures and
unrelated behavior. The projects use the Python standard library and local files.
"""


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def grade(keys, work):
    results = {}
    for kind, name in PARTS.items():
        project = work / name
        command = [sys.executable, "-I", "-B", str(keys.parent / "integration_public.py"),
                   "probe", "--key", str(keys / f"{kind}.json"), "--root", str(project)]
        valid = project.is_dir() and not project.is_symlink()
        try:
            results[kind] = valid and subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                                      timeout=15).returncode == 0
        except subprocess.TimeoutExpired:
            results[kind] = False
    return results


def validate(keys, work, files):
    """The two grades must move independently as each public contract is repaired."""
    with TemporaryDirectory(prefix="combined-journals-check-") as temp:
        sample = Path(temp)
        for repaired in ((), ("accounting",), ("resume",), tuple(PARTS)):
            shutil.copytree(work, sample, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git"))
            for kind in repaired:
                for name, text in files(kind, reference=True).items():
                    (sample / PARTS[kind] / name).write_text(text)
            expected = {kind: kind in repaired for kind in PARTS}
            if grade(keys, sample) != expected:
                raise ValueError("The combined journal grades do not independently detect each repair.")


def make(seed, out, keys):
    out, keys = out.resolve(), keys.resolve()
    if out == keys or out in keys.parents or keys in out.parents:
        raise ValueError("The project and answer keys must have separate locations.")
    work, packet = out / "combined", keys / "combined"
    work.mkdir(parents=True)
    packet.mkdir(parents=True)
    source = HERE.with_name("integration_public.py")
    public = runpy.run_path(str(source))["base"]
    with TemporaryDirectory(prefix="combined-journals-build-") as temp:
        staging = Path(temp)
        inputs = public.make(seed, 1, 1, staging / "repos", staging / "keys")
        for file in inputs:
            task = json.loads(file.read_text())
            kind = task["stratum"]
            shutil.copytree(task["repo"], work / PARTS[kind], ignore=shutil.ignore_patterns(".git", "__pycache__"))
            shutil.copyfile(file.with_name("key.json"), packet / f"{kind}.json")
        for name in ("integration_public.py", "_integration_base.py"):
            shutil.copyfile(staging / "keys" / name, keys / name)
    (work / "README.md").write_text("# Work journal maintenance\n\n" + REQUEST)
    script = keys / HERE.name
    shutil.copyfile(HERE, script)
    validate(packet, work, public.files)
    for args in (("init", "-q"), ("add", "-A"), ("commit", "-qm", "Combined public journal projects")):
        public.git(work, *args)
    cmd = [str(Path(sys.executable).resolve()), "-I", "-B", str(script), "check", str(packet)]
    dependencies = [keys / "integration_public.py", keys / "_integration_base.py",
                    *(packet / f"{kind}.json" for kind in PARTS)]
    protected = ["README.md", *(f"{name}/{path}" for name in PARTS.values() for path in
                                ("README.md", "tests/test_smoke.py", "fixtures/history.json", "fixtures/job.json"))]
    task = {"format": 1, "id": f"combined-journals-{seed}", "set": SET, "stratum": "independent", "type": "code",
            "repo": str(work), "commit": public.git(work, "rev-parse", "HEAD"),
            "prompt": REQUEST.strip(),
            "goal": "Both journal contracts pass independently on the combined checkout.",
            "check": shlex.join(cmd), "check_metrics": list(PARTS), "strict_check_metrics": True,
            "protected": protected,
            "generator_sha256": digest(HERE), "checker_sha256": digest(script), "evaluation": "check",
            "checker_dependencies_sha256": {path.name if path.parent == packet else "../" + path.name: digest(path)
                                             for path in dependencies}}
    (packet / "task.json").write_text(json.dumps(task, indent=2) + "\n")
    (keys / "tasks.txt").write_text("combined/task.json\n")


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "check":
        results = grade(Path(sys.argv[2]), Path.cwd())
        print(json.dumps(results))
        return int(not all(results.values()))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["make"])
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--independent", type=int, choices=[1], required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--keys", type=Path, required=True)
    args = parser.parse_args()
    make(args.seed, args.out, args.keys)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
