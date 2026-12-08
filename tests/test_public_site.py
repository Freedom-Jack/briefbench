"""site/: the static screening log published to GitHub Pages by .github/workflows/pages.yml.

The page computes every label from bench/public-evidence.json in the browser, so its classifier must agree with
public_labels in scripts/bench.py. When Node is installed, the parity test runs the page's own JavaScript on all
60 entries; the structural test runs everywhere. Neither adds a dependency: Node is optional and nothing is
installed."""
import ast
import importlib.util
import inspect
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
EVIDENCE = ROOT / "bench/public-evidence.json"
WORKFLOW = ROOT / ".github/workflows/pages.yml"
_spec = importlib.util.spec_from_file_location("bench_script", ROOT / "scripts" / "bench.py")
bench = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bench)

NODE = shutil.which("node")
# Tracked src/ and scripts/ Python lines including both interactive session transports.
CODE_LINE_BUDGET = 20_625
EXPECTED = {"R07": "baseline ceiling", "D01": "baseline ceiling", "F14": "observed gain",
            "F22": "component measured", "H01": "observed gain", "I01": "observed loss",
            "F02": "measured tie", "O04": "uncertain direction", "X01": "uncertain direction",
            "O03": "mixed observations", "F05": "limited probe", "F17": "limited probe",
            "P01": "limited probe", "F24": "limited probe", "I02": "incomplete"}


def site_files():
    return sorted(p for p in SITE.rglob("*") if p.is_file())


def python_labels(data):
    rows = [r for a in data["articles"] for r in a["entries"]]
    entries = {r["id"]: list(bench.public_labels(data["comparisons"][r["comparison_id"]],
                                                 r.get("advice_arm", "treatment"))) for r in rows}
    comparisons = {name: list(bench.public_labels(c)) for name, c in data["comparisons"].items()}
    return entries, comparisons


def variants(data):
    """Each comparison as published, untreated, from the control's side, and with its endpoints reversed."""
    for name, c in data["comparisons"].items():
        yield f"{name}", c, "treatment"
        yield f"{name}/control", c, "control"
        yield f"{name}/untreated", c | {"treatment_ran": False}, "treatment"
        flipped = [e | {"prefer": "lower" if e["prefer"] == "higher" else "higher"} for e in c.get("endpoints", [])]
        yield f"{name}/flipped", c | {"endpoints": flipped}, "treatment"
    stretch = data["comparisons"]["stretch-target"]
    for rate in ([0, 0], [1, 2], None):
        counts = stretch["counts"] | {"stretch_pass": rate}
        yield f"partial-baseline/{rate}", stretch | {"counts": counts}, "treatment"


@pytest.mark.skipif(NODE is None, reason="Node is not installed; test_site_classifier_mirrors_bench_rules still runs")
def test_site_labels_match_bench_on_every_entry(tmp_path):
    data = json.loads(EVIDENCE.read_text())
    cases = [{"name": n, "c": c, "arm": arm} for n, c, arm in variants(data)]
    (tmp_path / "cases.json").write_text(json.dumps(cases))
    module = tmp_path / "app.mjs"                       # .mjs, so any Node version loads it as an ES module
    shutil.copy(SITE / "app.js", module)
    script = f"""
import {{ readFileSync }} from "node:fs";
import {{ buildModel, publicLabels, usageText }} from {json.dumps(module.as_uri())};
const data = JSON.parse(readFileSync({json.dumps(str(EVIDENCE))}, "utf8"));
const cases = JSON.parse(readFileSync({json.dumps(str(tmp_path / "cases.json"))}, "utf8"));
const model = buildModel(data);
console.log(JSON.stringify({{
  entries: Object.fromEntries(model.entries.map((e) => [e.id, [e.stage, e.outcome]])),
  groups: Object.fromEntries(model.entries.map((e) => [e.id, model.groups[e.group].label])),
  comparisons: Object.fromEntries(model.comparisons.map((c) => [c.id, [c.stage, c.outcome]])),
  shared: Object.fromEntries(model.comparisons.map((c) => [c.id, c.sources.map((e) => e.id)])),
  usage: Object.fromEntries(model.entries.map((e) => [e.id, usageText(data, e.c.usage_id)])),
  cohorts: model.cohorts.map((g) => g.name),
  counts: model.counts,
  variants: Object.fromEntries(cases.map((v) => [v.name, publicLabels(v.c, v.arm)])),
}}));
"""
    result = subprocess.run([NODE, "--input-type=module", "-e", script], capture_output=True, text=True, timeout=60,
                            cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    site = json.loads(result.stdout)
    entries, comparisons = python_labels(data)
    assert len(site["entries"]) == 60 and site["entries"] == entries
    assert len(site["comparisons"]) == 57 and site["comparisons"] == comparisons
    labels = {o: g["label"] for g in data["screening_groups"].values() for o in g["outcomes"]}
    assert site["groups"] == {entry: labels[outcome] for entry, (_, outcome) in entries.items()}
    assert site["variants"] == {n: list(bench.public_labels(c, arm)) for n, c, arm in variants(data)}
    for id_, outcome in EXPECTED.items():
        assert site["entries"][id_] == ["development_observation", outcome], id_
    assert site["comparisons"]["adviser-lookup"][1] == "observed loss"   # the treatment's side, as bench.py shows
    assert site["shared"]["adviser-lookup"] == ["H01", "I01"]
    assert site["shared"]["project-convention"] == ["F03", "F14"]
    assert site["shared"]["sample-verification"] == ["F01", "F13"]
    assert site["counts"] == {"articles": 15, "entries": 60, "comparisons": 57,
                              "pools": len(data["control_pools"]), "cohorts": len(data["run_groups"])}
    assert set(site["cohorts"]) == data["run_groups"].keys()
    # A missing total is shown as unknown, never as zero; a measured zero stays zero.
    assert site["usage"]["I02"] == site["usage"]["I03"] == site["usage"]["B02"] == site["usage"]["F04"] == "unknown"
    assert site["usage"]["R09"] == "0 tokens" and site["usage"]["F14"] == "290,030 tokens"


def test_site_classifier_mirrors_bench_rules():
    """Without Node: every label, scope and count key public_labels branches on appears in the page's classifier,
    and every outcome label has exactly one filter group."""
    js = (SITE / "app.js").read_text()
    body = js[js.index("export function publicLabels"):js.index("\n}\n", js.index("export function publicLabels"))]
    [function] = ast.parse(inspect.getsource(bench.public_labels)).body
    function.body = function.body[1:]                   # the docstring
    literals = {n.value for n in ast.walk(function) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
    literals -= {"treatment"}                           # the default arm
    assert literals, "public_labels moved; update this test"
    missing = sorted(text for text in literals if f'"{text}"' not in body and f".{text}" not in body)
    assert not missing, f"the page's classifier does not handle {missing}"
    outcomes = {"observed gain", "observed loss", "mixed observations", "measured tie", "no clear difference",
                "component measured", "activation verified", "effect unknown", "incomplete", "limited probe",
                "baseline ceiling", "uncertain direction"}
    assert outcomes <= literals
    data = json.loads(EVIDENCE.read_text())
    groups = data["screening_groups"]
    assert sorted(o for g in groups.values() for o in g["outcomes"]) == sorted(outcomes)
    guide = (ROOT / "docs/METHODOLOGY.md").read_text().split("## 2.")[1].split("## 3.")[0]
    for group in groups.values():
        [row] = [s for s in guide.splitlines() if s.startswith(f'| **{group["label"]}** |')]
        assert all(o in row for o in group["outcomes"])
    entries, comparisons = python_labels(data)
    for id_, outcome in EXPECTED.items():
        assert entries[id_] == ["development_observation", outcome], id_
    assert entries["I03"] == entries["D02"] == ["source_claim", "effect unknown"]
    assert sum(outcome == "baseline ceiling" for _, outcome in comparisons.values()) == 16
    assert sum(stage == "source_claim" for stage, _ in comparisons.values()) == 10
    for name, c, arm in variants(data):
        if name.startswith("partial-baseline/"):
            assert bench.public_labels(c, arm)[1] == "incomplete"


def test_comparisons_identify_the_sample_and_actual_grader():
    data = json.loads(EVIDENCE.read_text())
    rows = {r["id"]: data["comparisons"][r["comparison_id"]] for a in data["articles"] for r in a["entries"]}
    for c in rows.values():
        assert c["grader"] and re.search(r"\b[0-9]+\b", c["task_scope"])
        if bench.public_labels(c)[0] == "source_claim":
            assert c["grader"] == "none" and c["task_scope"].startswith("0 scored")
    for id_ in ("O02", "O03", "O04", "L01", "X01", "R03", "R06", "R11", "R12", "R13", "F12"):
        assert "cross-vendor AI" in rows[id_]["grader"]
    for id_ in ("O03", "O04", "X01", "L01"):
        assert "3 scenarios × 2 repeats per arm" in rows[id_]["task_scope"]
    assert rows["O04"]["counts"]["control_pass"] == [5, 6]
    assert rows["O04"]["counts"]["treatment_pass"] == [3, 6]
    assert rows["F14"]["grader"] == "automated check"
    for id_ in ("P01", "F05", "F17", "F24"):
        c = rows[id_]
        assert c["probe_limit"]
        assert bench.public_labels({k: v for k, v in c.items() if k != "probe_limit"})[1] != "limited probe"


def test_site_is_self_contained_and_private():
    files = site_files()
    assert {p.name for p in files} == {"index.html", "styles.css", "app.js"}
    html = (SITE / "index.html").read_text()
    assert "docs/METHODOLOGY.md" in html and "claims/results/questions-first.md#round-1-worse" in html
    assert re.findall(r'<script[^>]*\bsrc="([^"]+)"', html) == ["app.js"]
    assert re.findall(r'<link[^>]*\bhref="([^"]+)"', html) == ["styles.css"]
    for path in files:
        text = path.read_text()
        assert not re.search(r"""\bimport\b[^;\n]*\bfrom\s*["'](?!\./)""", text), f"{path.name} imports a module"
        assert not re.search(r"@import|url\(\s*['\"]?(https?:)?//", text), f"{path.name} loads a remote stylesheet or font"
        assert not re.search(r"""fetch\(\s*["'`](https?:)?//""", text), f"{path.name} fetches from another site"
        assert not re.search(r"/(Users|private|Volumes|home)/", text), f"{path.name} names a local path"
        assert not re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text), f"{path.name} contains an email address"
    js = (SITE / "app.js").read_text()
    assert '"./public-evidence.json"' in js and '"../bench/public-evidence.json"' in js


def test_pages_workflow_publishes_the_site_with_the_single_evidence_file():
    workflow = WORKFLOW.read_text()
    for action in ("actions/configure-pages@", "actions/upload-pages-artifact@", "actions/deploy-pages@"):
        assert action in workflow
    assert "workflow_dispatch:" in workflow and "branches: [main]" in workflow
    assert '"site/**"' in workflow and '"bench/public-evidence.json"' in workflow
    assert "cp bench/public-evidence.json _site/public-evidence.json" in workflow
    copied = re.search(r"cp (site/\S+(?: site/\S+)*) _site/", workflow).group(1).split()
    assert sorted(copied) == sorted(f"site/{p.name}" for p in site_files())
    granted = set(re.findall(r"^\s+(contents|pages|id-token|actions|checks|statuses|deployments): (\w+)$", workflow, re.M))
    assert granted == {("contents", "read"), ("pages", "write"), ("id-token", "write")}
    assert "pull_request" not in workflow and "secrets." not in workflow
    assert not list(ROOT.glob("site/**/public-evidence.json")), "keep one copy of the evidence in the repository"


def test_code_lines_stay_within_budget():
    files = [p for folder in ("src", "scripts") for p in (ROOT / folder).rglob("*.py") if "__pycache__" not in p.parts]
    lines = sum(len(p.read_text().splitlines()) for p in files)
    assert lines <= CODE_LINE_BUDGET, f"src/ and scripts/ hold {lines} Python lines; the budget is {CODE_LINE_BUDGET}"


def test_readme_links_the_published_leaderboard():
    readme = (ROOT / "README.md").read_text()
    assert "https://freedom-jack.github.io/briefbench/" in readme and "bench/campaign.md" in readme
