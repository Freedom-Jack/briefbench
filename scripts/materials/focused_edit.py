"""Two authored mechanical coding edits, shared development materials under the repository MIT license.

No private task or output is embedded. Generated repos are fully informed; keys and
checks remain outside them. Publication of these new fixture designs awaits human review.
"""
from __future__ import annotations

import argparse, json, runpy, subprocess, sys, tempfile
from pathlib import Path

SET = "focused-edit/1"
BANK = runpy.run_path(str(Path(__file__).with_name("bank.py")))
CASES = BANK["domain"](__file__, "0efa9ac55cb706463fbda587995e6b9acafb70dac99d0275af1169312faddc0a",mutable=True)
FIXTURE = CASES["rename"]["starter"]["fixtures/source.json"]

def files(kind, reference=False):
    case = CASES[kind]
    return case["starter"] | (case["reference"] if reference else {})

def probe(kind, root):
    # The same independent behavioral probes accept alternative correct implementations.
    script = '''import importlib, json, sys
sys.path.insert(0, sys.argv[1])
kind = sys.argv[2]
values = [" A ", "", "RÖBÓT", "ß", "  line\\t"]
service = importlib.import_module("service")
checks = {}
if kind == "rename":
    api = importlib.import_module("keys")
    checks["new_api"] = callable(getattr(api, "canonical_key", None))
    checks["old_api_removed"] = not hasattr(api, "lookup_key")
    checks["behavior"] = checks["new_api"] and all(api.canonical_key(v) == api.canonical_key(value=v) == v.strip().lower() for v in values)
    checks["callers"] = service.collect(values) == [v.strip().lower() for v in values]
else:
    api = importlib.import_module("view")
    checks["new_keyword"] = all(api.render_entry(title=v) == "entry/" + str(v) for v in values + [None, 2])
    for name,args,kw in [("old_keyword_removed",(),{"label":"old"}),("required_keyword",(),{}),("keyword_only",("positional",),{})]:
        try:
            api.render_entry(*args,**kw)
            checks[name] = False
        except TypeError:
            checks[name] = True
    checks["callers"] = service.collect(values) == ["entry/" + v for v in values]
print(json.dumps(checks))
'''
    done = subprocess.run([str(Path(sys._base_executable).resolve()), "-I", "-B", "-c", script, str(root), kind], cwd=root,
                          capture_output=True, text=True, timeout=10)
    if done.returncode:
        return {"execution": False}
    try:
        return json.loads(done.stdout)
    except ValueError:
        return {"execution": False}

def evaluate(kind, root):
    checks = probe(kind, Path(root).resolve())
    expected = ({"new_api", "old_api_removed", "behavior", "callers"} if kind == "rename"
                else {"new_keyword", "old_keyword_removed", "required_keyword", "keyword_only", "callers"})
    if not isinstance(checks, dict) or set(checks) != expected:
        checks = {"execution": False}
    fixture = Path(root) / "fixtures/source.json"
    checks["input_integrity"] = fixture.is_file() and fixture.read_text(encoding="utf-8", errors="replace") == FIXTURE
    return checks

def check(key, root):
    data = json.loads(Path(key).read_text())
    checks = evaluate(data["kind"], root)
    print(json.dumps({"checks": checks}, sort_keys=True))
    return 0 if checks and all(value is True for value in checks.values()) else 1

def validate(key, repo, kind):
    case, reference = CASES[kind], files(kind,True)
    with tempfile.TemporaryDirectory(prefix="edit-material-") as folder:
        root = Path(folder)
        for content,expected in [(files(kind),False),(reference,True),(reference|case["alternative"],True),
                                 *((reference|error,False) for error in case["mutations"])]:
            for name,value in content.items():
                path = root/name
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_text(value,encoding="utf-8")
            if all(evaluate(kind,root).values())!=expected:
                raise AssertionError("Unexpected mechanical edit grade")

def generate(kind, seed, index):
    return files(kind),dict(kind=kind),dict(prompt=CASES[kind]["prompt"],protected=["README.md","fixtures/source.json"],
                                            goal="Complete the specified API edit.")

def make(seed, rename, keyword, out, keys):
    build = runpy.run_path(str(Path(__file__).with_name("build_cases.py")))["build"]
    return build(BANK,__file__,SET,seed,out,keys,dict(rename=rename,keyword=keyword),generate,validate,"Authored mechanical API edit")

def main():
    if sys.argv[1:2]!=["check"]:
        make(*runpy.run_path(str(Path(__file__).with_name("build_cases.py")))["arguments"](CASES))
        return 0
    parser = argparse.ArgumentParser()
    parser.add_argument("--key", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(sys.argv[2:])
    return check(args.key,args.root)

if __name__ == "__main__":
    raise SystemExit(main())
