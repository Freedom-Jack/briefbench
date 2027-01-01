"""site/: the static screening log published to GitHub Pages by .github/workflows/pages.yml.

The page computes historical outcomes from bench/public-evidence.json separately from recommendations. Its classifier must agree with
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
from urllib.parse import unquote

import pytest

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
EVIDENCE = ROOT / "bench/public-evidence.json"
WORKFLOW = ROOT / ".github/workflows/pages.yml"
_spec = importlib.util.spec_from_file_location("bench_script", ROOT / "scripts" / "bench.py")
bench = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bench)

NODE = shutil.which("node")
EXPECTED = {
    **dict.fromkeys("F05 F07 F09 F14 F17 F24 R02 R05 R09 B05 D01 H01 P01".split(), "limited probe"),
    **dict.fromkeys("F10 L01 O03 O04 X01".split(), "uncertain direction"),
    "B01": "mixed observations", "R01": "mixed observations", "B03": "observed loss", "B04": "observed gain",
    "I01": "observed loss", "R07": "baseline ceiling", "F22": "component measured", "O02": "activation verified",
    "F02": "measured tie", "F08": "incomplete", "I02": "incomplete",
}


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
    data = json.loads(EVIDENCE.read_bytes())
    cases = [{"name": n, "c": c, "arm": arm} for n, c, arm in variants(data)]
    (tmp_path / "cases.json").write_text(json.dumps(cases))
    module = tmp_path / "app.mjs"                       # .mjs, so any Node version loads it as an ES module
    shutil.copy(SITE / "app.js", module)
    script = f"""
import {{ readFileSync }} from "node:fs";
import {{ buildModel, publicLabels, usageText, searchText, pairedText, filterFindings }} from {json.dumps(module.as_uri())};
const data = JSON.parse(readFileSync({json.dumps(str(EVIDENCE))}, "utf8"));
const cases = JSON.parse(readFileSync({json.dumps(str(tmp_path / "cases.json"))}, "utf8"));
const model = buildModel(data);
const select = (scope, query = "", stage = "") =>
    filterFindings(Object.entries(data.updates.entries), query, scope, stage, {{}}).map(([id]) => id);
console.log(JSON.stringify({{
  advice: ["", "practice", "try", "avoid", "ordinary", "batch", "earlier"].map(s => select(s).length),
  filtered: [select("try", "F03，N16，N28", "comparison").sort(), select("ordinary","N16"),
             select("practice", "shareable output"), select("try", "N16", "control")],
  entries: Object.fromEntries(model.entries.map((e) => [e.id, [e.stage, e.outcome]])),
  groups: Object.fromEntries(model.entries.map((e) => [e.id, model.groups[e.group].label])),
  comparisons: Object.fromEntries(model.comparisons.map((c) => [c.id, [c.stage, c.outcome]])),
  shared: Object.fromEntries(model.comparisons.map((c) => [c.id, c.sources.map((e) => e.id)])),
  sharedRuns: model.sharedRuns,
  usage: Object.fromEntries(model.entries.map((e) => [e.id, usageText(data, e.c.usage_id)])),
  rows: Object.fromEntries(model.entries.map((e) =>
    [e.id, [e.adoption, searchText(e, model.groups[e.group]), pairedText(e.c)]])),
  cohorts: model.cohorts.map((g) => g.name),
  counts: model.counts,
  variants: Object.fromEntries(cases.map((v) => [v.name, publicLabels(v.c, v.arm)])),
}}));
"""
    result = subprocess.run([NODE, "--input-type=module", "-e", script], capture_output=True, encoding="utf-8", timeout=60,
                            cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    site = json.loads(result.stdout)
    entries, comparisons = python_labels(data)
    assert site["advice"] == [122, 40, 21, 6, 13, 17, 105]
    assert site["filtered"] == [["F03", "N16"], [], ["N16"], []]
    assert len(site["entries"]) == 60 and site["entries"] == entries
    assert len(site["comparisons"]) == 58 and site["comparisons"] == comparisons
    labels = {o: g["label"] for g in data["screening_groups"].values() for o in g["outcomes"]}
    assert site["groups"] == {entry: labels[outcome] for entry, (_, outcome) in entries.items()}
    assert site["variants"] == {n: list(bench.public_labels(c, arm)) for n, c, arm in variants(data)}
    for id_, outcome in EXPECTED.items():
        assert site["entries"][id_] == ["development_observation", outcome], id_
    assert site["comparisons"]["adviser-lookup"][1] == "observed loss"   # the treatment's side, as bench.py shows
    assert site["shared"]["adviser-lookup"] == ["H01", "I01"]
    assert site["shared"]["project-convention"] == ["F14"]
    assert site["shared"]["instruction-removal"] == ["F03"]
    assert site["shared"]["sample-verification"] == ["F01", "F13"]
    assert site["counts"] == {"articles": 15, "entries": 60, "comparisons": 58,
                              "pools": len(data["control_pools"]), "cohorts": len(data["run_groups"])}
    reuse = {(g["kind"], g["name"]): set(g["comparisons"]) for g in site["sharedRuns"]}
    for pool, names in {"opus-model": {"held-out-model-choice", "smaller-worker"},
                        "feed-target": {"repair-loop", "producer-context"},
                        "cohort-reports": {"challenge-premise", "external-feedback"},
                        "decision-memos": {"action-reframe", "cross-field-check"}}.items():
        assert reuse["Control pool", pool] == names
    assert reuse["Run group", "smaller-mechanical-lookup"] == {
        "held-out-model-choice", "smaller-worker", "adviser-lookup"}
    assert reuse["Run group", "regression-new"] == {"model-regression", "project-convention"}
    assert set(site["cohorts"]) == data["run_groups"].keys()
    # A missing total is shown as unknown, never as zero; a measured zero stays zero.
    assert site["usage"]["I02"] == site["usage"]["I03"] == site["usage"]["B02"] == site["usage"]["F04"] == "unknown"
    assert site["usage"]["R09"] == "0 tokens" and site["usage"]["F14"] == "290,030 tokens"
    assert {r[0] for r in site["rows"].values()} == {"Not adopted"}
    assert all(phrase in site["rows"]["R07"][1] for phrase in ("baseline ceiling", "latency", "operational", "codex"))
    assert "both passed 5, both failed 5" in site["rows"]["F02"][2]
    assert "No treatment pairs" in site["rows"]["F08"][2]
    for article in data["articles"]:
        for entry in article["entries"]:
            assert all(entry.get(key) for key in ("condition","intervention","bench_boundary","brief_fit"))
            assert entry["intervention"].lower() in site["rows"][entry["id"]][1]
            assert all(url.startswith("https://") for url in article["sources"])


def test_site_classifier_mirrors_bench_rules():
    """Without Node: every label, scope and count key public_labels branches on appears in the page's classifier,
    and every outcome label has exactly one filter group."""
    js = (SITE / "app.js").read_text(encoding="utf-8")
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
    data = json.loads(EVIDENCE.read_bytes())
    groups = data["screening_groups"]
    assert sorted(o for g in groups.values() for o in g["outcomes"]) == sorted(outcomes)
    guide = (ROOT / "docs/METHODOLOGY.md").read_text(encoding="utf-8").split("## 2.")[1].split("## 3.")[0]
    for group in groups.values():
        [row] = [s for s in guide.splitlines() if s.startswith(f'| **{group["label"]}** |')]
        assert all(o in row for o in group["outcomes"])
    entries, comparisons = python_labels(data)
    for id_, outcome in EXPECTED.items():
        assert entries[id_] == ["development_observation", outcome], id_
    assert entries["F03"] == entries["I03"] == entries["D02"] == ["source_claim", "effect unknown"]
    methodology = (ROOT / "docs/METHODOLOGY.md").read_text(encoding="utf-8")
    ran = sum(c["treatment_ran"] for c in data["comparisons"].values())
    ceilings = sum(outcome == "baseline ceiling" for _, outcome in comparisons.values())
    claims = sum(stage == "source_claim" for stage, _ in comparisons.values())
    partial = len(comparisons) - ran - ceilings - claims
    assert (ran, ceilings, partial, claims) == (32, 14, 1, 11)
    for phrase in (f"{len(comparisons)} distinct comparison records", f"{ran} records** ran",
                   f"{ceilings} records** stopped", f"{partial} controls-only record", f"{claims} source claims"):
        assert phrase in methodology
    for name, c, arm in variants(data):
        if name.startswith("partial-baseline/"):
            assert bench.public_labels(c, arm)[1] == "incomplete"


def test_comparisons_identify_the_sample_and_actual_grader():
    data = json.loads(EVIDENCE.read_bytes())
    rows = {r["id"]: data["comparisons"][r["comparison_id"]] for a in data["articles"] for r in a["entries"]}
    for c in rows.values():
        assert c["grader"] and re.search(r"\b[0-9]+\b", c["task_scope"])
        fields = [c[k] for k in ("host", "model", "effort", "run_date")]
        assert all(v is None or isinstance(v, (str, dict)) for v in fields)
        if any(fields):
            assert c["runtime_sources"] and all((ROOT / path).is_file() for path in c["runtime_sources"])
        if bench.public_labels(c)[0] == "source_claim":
            assert c["grader"] == "none" and c["task_scope"].startswith("0 scored")
            assert fields == [None] * 4
    assert rows["D01"]["counts"] == {"fixed_medium": [20, 20], "fixed_xhigh": [10, 10],
                                     "median_time_change_pct": 88.1, "median_token_change_pct": 33.4}
    assert rows["D01"]["model"] == "gpt-6.1-sol" and rows["D01"]["run_date"] == "2026-11-24"
    assert rows["D01"]["effort"] == {"Control": "medium", "Treatment": "xhigh"}
    assert data["usage"][rows["D01"]["usage_id"]]["tokens"] == 2_464_908
    assert rows["F08"]["counts"]["original_full_grade"] == [1, 6]
    assert rows["F08"]["counts"]["claude_feed_full_grade"] == [0, 2]
    assert not rows["F08"]["treatment_ran"]
    assert rows["R01"]["counts"]["interview_started"] == [10, 10]
    for id_ in ("O02", "O03", "O04", "L01", "X01", "R03", "R06", "R11", "R12", "R13", "F12"):
        assert "cross-vendor AI" in rows[id_]["grader"]
    for id_ in ("O03", "O04", "X01", "L01"):
        assert "3 scenarios × 2 repeats per arm" in rows[id_]["task_scope"]
        assert (rows[id_]["host"], rows[id_]["model"], rows[id_]["effort"]) == (
            "Claude Code", "claude-opus-5-5", "medium")
    assert rows["O04"]["counts"]["control_pass"] == [5, 6]
    assert rows["O04"]["counts"]["treatment_pass"] == [3, 6]
    assert rows["F14"]["grader"] == "automated check"
    for id_ in ("P01", "F05", "F17", "F24"):
        c = rows[id_]
        assert c["probe_limit"]
        assert bench.public_labels({k: v for k, v in c.items() if k != "probe_limit"})[1] != "limited probe"


def test_site_is_self_contained_and_private():
    files = site_files()
    assert {p.name for p in files} == {"index.html", "styles.css", "app.js", "techniques.json"}
    html = (SITE / "index.html").read_text(encoding="utf-8")
    assert "docs/METHODOLOGY.md" in html and "claims/results/questions-first.md#round-1-worse" in html
    assert re.findall(r'<script[^>]*\bsrc="([^"]+)"', html) == ["app.js"]
    icon, css = re.findall(r'<link[^>]*\bhref="([^"]+)"', html)
    assert css == "styles.css" and icon.startswith("data:image/svg+xml,")
    assert re.fullmatch(r'<svg [^>]+><rect [^>]+/><path [^>]+/></svg>', unquote(icon.split(",",1)[1]))
    assert not re.search(r"(?i)(?:href=|url\(|\son\w+=)",unquote(icon))
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"""\bimport\b[^;\n]*\bfrom\s*["'](?!\./)""", text), f"{path.name} imports a module"
        assert not re.search(r"@import|url\(\s*['\"]?(https?:)?//", text), f"{path.name} loads a remote stylesheet or font"
        assert not re.search(r"""fetch\(\s*["'`](https?:)?//""", text), f"{path.name} fetches from another site"
        assert not re.search(r"/(Users|private|Volumes|home)/", text), f"{path.name} names a local path"
        assert not re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text), f"{path.name} contains an email address"
    js = (SITE / "app.js").read_text(encoding="utf-8")
    assert '"./public-evidence.json"' in js and '"../bench/public-evidence.json"' in js
    assert 'id="evidence-link" href="../bench/public-evidence.json"' in html
    assert 'document.getElementById("evidence-link").href = url' in js
    assert "/blob/main/" not in html + js
    assert "The published copy" not in html
    for page in (html, js):
        assert "http.server 8000 --bind 127.0.0.1" in page
        assert "http://127.0.0.1:8000/site/" in page
    assert re.search(r"const RECORDS = .*?/blob/[0-9a-f]{40}`", js)
    local_documents = re.findall(r'<a data-document href="([^"]+)"', html)
    assert len(local_documents) == 3
    for link in local_documents:
        path, _, anchor = link.partition("#")
        doc = (SITE / path).resolve()
        assert doc.is_relative_to(ROOT) and doc.is_file()
        if anchor:
            assert anchor == "round-1-worse" and "## Round 1: worse" in doc.read_text(encoding="utf-8")


def test_updates_count_shared_work_once_and_keep_the_original_snapshot():
    data = json.loads(EVIDENCE.read_bytes())
    rows, panels = (data["updates"][k] for k in ("entries", "panels"))
    prior = {e["id"] for a in data["articles"] for e in a["entries"]}
    assert data["date"] == "2026-12-09" and len(prior) == 60
    assert set(rows) == prior | {f"{p}{i:02}" for p,n in [("N",42),("E",4),("Q",16)] for i in range(1,n+1)}
    assert all(r["source"].startswith("https://") and len(r["topic"]) == len(r["note"]) == 2 for r in rows.values())
    assert {r["run"] for r in rows.values() if "run" in r} == panels.keys()
    current = [r for r in rows.values() if r.get("batch") in ("A","B","C")]
    assert len(current) == 17 and sum(r["stage"] == "hold" for r in current) == 9
    assert all(("run" not in r) == (r["stage"]=="hold") for r in current)
    assert rows["Q02"]["run"] == rows["Q16"]["run"] == "coding"
    assert rows["N15"]["run"] == rows["N16"]["run"] == "reports"
    used = {r["run"] for r in current if "run" in r}
    assert used == {k for k,v in panels.items() if not v.get("earlier")}
    assert [sum(panels[k][f] for k in used) for f in ("turns","tokens","failed")] == [36,535367,2]
    assert not re.search(r"/(?:Users|private|Volumes|home)/|[\w.+-]+@[\w-]+\.", json.dumps(data["updates"]))


def test_offline_campaign_embeds_only_public_data_and_checkout_plan(tmp_path, monkeypatch):
    from briefbench import cli
    monkeypatch.setattr(cli, "_ready", lambda *a: pytest.fail("offline export looked for a worker"))
    target = tmp_path/"BriefBench.html"
    command = ["bench","campaign","--offline",str(target)]
    assert cli.run(command, cwd=tmp_path) == 0
    content = target.read_text(encoding="utf-8")
    assert 'src="app.js"' not in content and 'href="styles.css"' not in content and str(tmp_path) not in content
    assert (SITE/"app.js").read_text(encoding="utf-8") in content
    bundle = json.loads(re.search(r'id="offline-snapshot">(.+?)</script>', content)[1])
    assert set(bundle) == {"public","brief","techniques"} and bundle["public"] == json.loads(EVIDENCE.read_bytes())
    assert bundle["techniques"] == json.loads((SITE / "techniques.json").read_bytes())
    assert bundle["brief"]["format"] == "brief-plan/1" and bundle["brief"]["model_calls"] == 0
    assert bundle["brief"]["version"] == "1.1.0-rc.1.d1"
    assert bundle["public"]["brief_version"] == "0.2.1"
    target.write_bytes(b"previous")
    assert cli.run(command, cwd=tmp_path) == 2 and target.read_bytes() == b"previous"
    for flag in ("--estimates","--write"):
        assert cli.run(command[:-1]+[str(tmp_path/"bad.html"),flag], cwd=tmp_path) == 2
        assert not (tmp_path/"bad.html").exists()


def test_january_catalog_keeps_source_evidence_and_comparisons_separate():
    from collections import Counter
    from urllib.parse import urlsplit

    data = json.loads((SITE / "techniques.json").read_bytes())
    sources, items, runs = (data[key] for key in ("sources", "items", "runs"))
    assert data["revision"] == "c9cd95714ed3ab6d685a2d2db297afc206156392"
    assert len(sources) == 60 and len(items) == 347
    assert {k for k, s in sources.items() if s.get("archived")} == {"S013", "S025"}
    assert sources["S019"]["includes"] == "S018"
    for source in sources.values():
        url = urlsplit(source["url"])
        assert url.scheme == "https" and url.hostname and not url.username and not url.password
    for key, item in items.items():
        assert re.fullmatch(r"N\d{5}[A-Z]?", key)
        assert item["source"] and item["source"].keys() <= sources.keys()
        assert all(len(item[field]) == 2 and all(item[field]) for field in ("title", "advice"))
    assert sum(bool(row.get("recheck")) for row in items.values()) == 120
    assert Counter(row.get("run") for row in items.values()) == Counter({**dict.fromkeys(runs, 1), None: 325})
    assert "run" not in items["N10273"]  # Removing pressure was part of T03, never its own arm.
    assert {k for k, r in runs.items() if "cases" not in r} == {"P11", "P51"}
    assert all(runs[k]["ordinary"] == 4 and "rank" not in runs[k] for k in ("P11", "P51"))
    assert {k for k, r in runs.items() if r["status"] == "try"} == {"T06", "T10"}
    pairs = [r["cases"] for r in runs.values() if "cases" in r]
    assert len(pairs) == 20 and all(len(row) == 3 for row in pairs)
    assert Counter(v for row in pairs for v in row) == {
        "only-tip": 3, "only-base": 3, "neither": 1, "tip": 20, "base": 8, "tie": 22, "same": 3}
    assert runs["T01"]["cases"] == ["tip", "base", "tip"]
    assert runs["T03"]["cases"] == ["same"] * 3 and runs["T03"]["rank"] == "none"
    assert runs["T14"]["status"] == "limited" and runs["T14"]["rank"] == "none"
    assert runs["A6"]["rank"] == "tip" and runs["A6"]["status"] == "mixed"


def test_pages_workflow_publishes_the_site_with_both_snapshots():
    workflow = WORKFLOW.read_text(encoding="utf-8")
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


def test_readme_links_the_local_log_and_names_the_pages_target():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "https://freedom-qx.github.io/briefbench/" in readme and "bench/campaign.md" in readme
    assert "docs/paired-screen.md#browse-the-public-evidence" in readme
    assert "57 source entries and 3 maintainer proposals" in (ROOT/"docs/bench-preview.md").read_text(encoding="utf-8")
    assert "skills/brief" in readme and "docs/using-brief.md" in readme and "$brief" in readme


@pytest.mark.skipif(NODE is None, reason="Node is optional")
def test_leaderboard_separates_returned_observations_from_public_evidence(tmp_path):
    import csv
    from io import StringIO

    def rows(*data):
        out = StringIO()
        csv.writer(out).writerows(data)
        return out.getvalue()

    coverage = rows(["id", "slot", "advice_brief", "source_group", "kind", "disposition", "canonical_comparison"],
                    ["N01", 1, 'A "quoted", multiline\nclaim', "group", "setting", "gain", "first"],
                    ["N02", 2, "<b>text</b>", "group", "command", "gain", "first"],
                    ["N03", 3, "three", "group", "other", "outside scope", "-"],
                    ["RP01", "-", "same", "group", "other", "duplicate", "first"])
    counts = json.dumps({"wins": 0, "losses": 0, "ties": 4})
    comparisons = rows(["comparison", "slots", "protocol", "revision", "counts", "cost_tokens", "outcome",
                        "evidence_level", "limits", "fingerprint"],
                       ["first", "N01 N02", "p", "old", '{"wins":', "unknown", "gain", "development", "", ""],
                       ["one", "N01", "p", "new", counts, "500", "confirmed", "development (confirmation)", "", ""],
                       ["two", "N02", "p", "new", counts, "700", "not confirmed", "development (confirmation)", "", ""])
    shutil.copy(SITE / "app.js", tmp_path / "app.mjs")
    relations = json.loads((ROOT / "claims/lifecycle.json").read_bytes())["relations"]
    (tmp_path / "cases.json").write_text(json.dumps([coverage, comparisons, json.loads(EVIDENCE.read_bytes()), relations]))
    script = r"""
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import { createHash, webcrypto } from "node:crypto";
import { reviewSnapshot, publicSnapshot, checkedSnapshot, countOrigin, sharesRuns, comparisonNote, groupBySource, evidenceLinks,
  buildModel, failureCount, techniqueLinks, visibleCoverage, evidenceStatus,
  verifiedMeasure, measureText, briefFooter, resultLabel } from "./app.mjs";
globalThis.crypto ??= webcrypto;
const [a, b, data, relations] = JSON.parse(readFileSync("cases.json"));
const model = buildModel(data);
const snapshot = reviewSnapshot(a, b);
assert.equal(snapshot.entries.length, 3);
assert.equal(snapshot.other, 1);
assert.deepEqual(snapshot.invalid, ["N01 N02"]);
const [one, two] = snapshot.entries;
assert.deepEqual([one.label, two.label], ["Repeated signal", "Did not repeat"]);
assert.equal(one.runs[0], two.runs[0]);
assert.deepEqual(one.screens, [one.runs[0]]);
assert.deepEqual(one.checks, [one.primary]);
const missing = reviewSnapshot(a.replaceAll("first","absent"), b).entries[0];
// The specific failure of interest can be absent even when the full contract has misses.
const scoped = reviewSnapshot(a.replace("gain","ceiling"), b.replace('{""wins"":', '{""control_pass"":[6,8]}')).entries[0];
assert.equal(scoped.label,"Ceiling");
assert.deepEqual(scoped.screens[0].values.control_pass,[6,8]);
assert.equal(resultLabel(scoped.label, en => en),"No eligible miss");
assert.equal(resultLabel(scoped.label, (_,zh) => zh),"未见相关失误");
assert.equal(missing.label, "Inconclusive");
assert.equal(missing.screens.length, 0);
assert.equal(missing.checks.length, 1);
assert.equal(reviewSnapshot(a.replaceAll("first","one"), b).entries[0].label, "Inconclusive");
assert.equal(one.primary.values.ties, 4);
assert.equal(two.advice, "<b>text</b>");
const published = publicSnapshot(model).entries;
assert.equal(published.length, 60);
// Practical advice can be positive even when a direct test is missing. Never infer adoption or
// incremental value from a historical label, editorial decision, overlap or matching private ID.
const techniques = published.filter(e => e.guide);
assert.equal(techniques.length, 35);
assert.ok(published.every(e => Boolean(e.guide) === (e.scope !== "context")));
assert.ok(snapshot.entries.every(e => !e.guide && !e.evidenceStatus));
assert.equal(reviewSnapshot(a.replaceAll("N01", "R03"), b.replaceAll("N01", "R03")).entries[0].guide, undefined);
const states = ["Improved", "No observed gain", "Mixed", "Insufficient evidence"];
assert.deepEqual(new Set(published.map(e => e.evidenceStatus)), new Set(states));
for (const e of techniques) {
  assert.equal(e.adoption, "Not adopted");
  assert.equal(e.increment, "Insufficient evidence");
  assert.ok(e.guide.decisions.length);
  for (const d of e.guide.decisions) {
    assert.ok(["Recommended", "Not Recommended"].includes(d.recommendation));
    for (const field of [e.guide.title, d.when, d.reason, d.risk])
      assert.ok(field.length === 2 && field.every(s => s.trim()));
  }
}
const advice = id => published.find(e => e.id === id);
assert.equal(advice("F01").guide.decisions[0].recommendation, "Recommended");
assert.equal(advice("F01").evidenceStatus, "Insufficient evidence");
assert.equal(advice("F02").overlap, "Already present");
assert.equal(advice("F02").evidenceStatus, "No observed gain");
assert.equal(advice("R03").evidenceStatus, "Mixed");
assert.deepEqual(advice("R03").guide.decisions.map(d => d.recommendation), ["Recommended", "Not Recommended"]);
assert.match(advice("R03").guide.decisions[0].when[0], /decision memo/);
assert.match(advice("R03").guide.decisions[1].when[0], /routine report/);
assert.equal(advice("R07").primary.outcome, "baseline ceiling");
assert.equal(advice("R07").evidenceStatus, "Insufficient evidence");
for (const e of model.entries) {
  if (!e.c.treatment_ran || e.c.research_scope === "interrupted comparison" || e.outcome === "uncertain direction")
    assert.equal(advice(e.id).evidenceStatus, "Insufficient evidence", e.id);
  assert.equal(evidenceStatus({...e, c:{...e.c,treatment_ran:false}}), "Insufficient evidence");
}
assert.equal(evidenceStatus({c:{treatment_ran:true,counts:{pairs:1}},outcome:"observed gain"}), "Insufficient evidence");
assert.equal(advice("B04").evidenceStatus, "Improved");
assert.equal(advice("B04").guide, undefined); // measured model switch
assert.deepEqual(["prompt", "mixed", "context"].map(s => published.filter(e => e.scope === s).length), [18, 17, 25]);
assert.deepEqual(["F02", "F08", "B04"].map(id => published.find(e => e.id === id).scope), ["prompt", "mixed", "context"]);
assert.equal(published.filter(e => e.label === "Screen gain")[0].kind, "settings comparison");
assert.equal(model.comparisons.filter(c => c.group === "ceiling").length, 14);
assert.equal(model.comparisons.filter(c => c.c.treatment_ran).length, 32);
assert.ok(published.every(e => e.intervention && e.grader === data.comparisons[e.key].grader));
assert.ok(snapshot.entries.every(e => !e.scope && !e.grader && !e.intervention));
// Entry filters must also scope the evidence summary. Shared runs do not merge distinct comparisons.
const view = entries => {
  const c = visibleCoverage(model, entries);
  return [c.comparisons, c.ran, c.ceilings, c.gains.map(e => e.id), c.mixed.map(e => e.id)];
};
const ids = (...names) => published.filter(e => names.includes(e.id));
assert.deepEqual(view(published), [58, 32, 14, ["B04"], ["R01", "R03", "B01"]]);
assert.deepEqual(view(published.filter(e => e.scope === "prompt")), [18, 12, 4, [], ["R01", "R03", "B01"]]);
assert.deepEqual(view(ids("B04")), [1, 1, 0, ["B04"], []]);
assert.deepEqual(view(ids("R07")), [1, 0, 1, [], []]);
assert.deepEqual(view([]), [0, 0, 0, [], []]);
assert.equal(view(ids("F01", "F13"))[0], 1);
assert.ok(ids("F02")[0].shared.has("B01"));
assert.deepEqual(view(ids("F02", "B01")), [2, 2, 0, [], ["B01"]]);
const groups = groupBySource(published);
assert.deepEqual(groups.map(g => [g.source, g.links, g.total, g.hits.map(e => e.id)]),
  data.articles.map(a => [a.title, a.sources, a.entries.length, a.entries.map(e => e.id)]));
assert.deepEqual(groupBySource(published, e => e.label === "Screen gain").flatMap(g => g.hits.map(e => e.id)), ["B04"]);
assert.deepEqual(groupBySource(published, () => false), []);
// Non-contiguous local rows keep the source's original position. Imported names never become links.
const local = reviewSnapshot(a.replace("source_group", "source").replaceAll("group", "__proto__")
  .replace("__proto__,command", "<b>text</b>,command"), b).entries;
assert.deepEqual(groupBySource(local, e => e !== local[0]).map(g => [g.source, g.links, g.total, g.hits[0].id]),
  [["__proto__", [], 2, "N03"], ["<b>text</b>", [], 1, "N02"]]);
assert.deepEqual(evidenceLinks(local[0], local).comparison, [local[1]]);
const sharedCheck = reviewSnapshot(a,b.replace("N01 N02", "N01").replace("one,N01", "one,N01 N02")).entries;
assert.deepEqual(evidenceLinks(sharedCheck[0], sharedCheck).comparison, [sharedCheck[1]]);
assert.deepEqual(techniqueLinks({id:"F01"}, published).related, []);
assert.throws(() => reviewSnapshot(a.replace("source_group", "unknown"), b));
const separate = reviewSnapshot(a,b.replace("N01 N02", "N01").replace("one,N01", "first,N02")).entries;
assert.deepEqual(evidenceLinks(separate[0], separate).comparison, []);
assert.ok(!sharesRuns(separate.slice(0,2)));
// Check each unordered pair against the raw control and observed groups, independently of buildModel.
const cohorts = new Map(data.articles.flatMap(article => article.entries.map(row => {
  const record = data.comparisons[row.comparison_id];
  return [row.id, new Set([...(data.control_pools[record.control_pool_id] || []), ...(record.observed_groups || [])])];
})));
for (const [i, left] of published.entries()) {
  assert.ok(!left.shared?.has(left.id));
  const links = evidenceLinks(left, published);
  for (const [kind, rows] of Object.entries(techniqueLinks(left, published))) {
    const expected = published.filter(right => relations.some(r => r.relation === kind &&
      ((r.from === left.id && r.to === right.id) || (r.to === left.id && r.from === right.id))));
    assert.deepEqual(rows.map(r => r.id), expected.map(r => r.id), left.id + " " + kind);
  }
  for (const right of published.slice(i + 1)) {
    const overlap = [...cohorts.get(left.id)].some(name => cohorts.get(right.id).has(name));
    const pair = left.id + "/" + right.id;
    const usage = data.comparisons[left.key].usage_id;
    assert.equal(links.comparison.includes(right), left.key === right.key, pair);
    assert.equal(links.runs.includes(right), left.key !== right.key && overlap, pair);
    assert.equal(links.usage.includes(right),
      !overlap && left.key !== right.key && !!usage && usage === data.comparisons[right.key].usage_id, pair);
    assert.equal(!!left.shared?.has(right.id), overlap, pair);
    assert.equal(!!right.shared?.has(left.id), overlap, pair);
    assert.equal(sharesRuns([left, right]), overlap || left.key === right.key, pair);
  }
}
const selected = (...ids) => published.filter(e => ids.includes(e.id));
assert.match(comparisonNote(selected("F02", "B01"), en => en), /Count each run once/);
assert.match(comparisonNote(selected("F09", "F19"), en => en), /^Count a shared usage group once/);
assert.match(comparisonNote(selected("F07", "B03", "B04"), (_, zh) => zh), /运行记录.*用量组/);
assert.throws(() => reviewSnapshot(a.replace("N02", "N01"), b));
assert.throws(() => reviewSnapshot(a, b.replaceAll("N01", "X05")));
assert.throws(() => reviewSnapshot(a, b + '"bad'));
const digest = text => createHash("sha256").update(text.replace(/^\uFEFF/, "").replace(/\r\n?/g,"\n")).digest("hex");
const review = {format:1, source:"independent note", coverage_sha256:digest(a), comparisons_sha256:digest(b),
  notes:{N01:{title:"example", reading:"<em>text</em>",metric:"time",label:"adopted"}},
  groups:[{title:"Check",ids:["N01","N03"]}],shared:[["N01","N03"]],
  usage:{gross:120,duplicated:40,off_row:5,measured:80,estimated:5,upper:90,scope:"this order"}};
const annotated = await checkedSnapshot("\uFEFF" + a.replaceAll("\r\n","\n"), b, review, data);
assert.equal(annotated.entries[0].label,"Repeated signal");
assert.equal(annotated.entries[0].review.reading,"<em>text</em>");
assert.equal(annotated.entries[0].review.label,undefined);
assert.ok(sharesRuns(annotated.entries.slice(0,2)));
assert.ok(sharesRuns([annotated.entries[0],annotated.entries[2]]));
assert.deepEqual(evidenceLinks(annotated.entries[0], annotated.entries).runs, [annotated.entries[2]]);
assert.ok(!sharesRuns([one,snapshot.entries[2]]));
const fromPool = key => ({public:true, primary:{reuse:"pool"}, runs:[{comparison:key}]});
assert.ok(sharesRuns([fromPool("a"),fromPool("b")]));
assert.deepEqual(annotated.unreadable,["N01 N02"]);
await assert.rejects(checkedSnapshot(a.replace("three","four"), b, review, data));
await assert.rejects(checkedSnapshot(a, b.replace("700","701"), review, data));
for (const bad of [{groups:[{title:"Bad",ids:["N01","N99"]}]}, {shared:[["N01","N01"]]},
    {usage:{...review.usage,estimated:4}}, {notes:{N01:{title:"missing reading"}}}, {format:2}])
  await assert.rejects(checkedSnapshot(a,b,{...review,...bad},data));
{
  const tGuide = (topic, decisions) => ({source:"synthetic writer", topic, intervention:"step", measured:"time",
    cost:"low", gap:"none noted", overlap:"partial", reference:"synthetic ref", next:"repeat", evidence:"Comparison",
    url:"https://example.invalid/post", score:9, adopted:true, incremental_value:"high", decisions});
  const tReview = {...review, date:"2026-12-01", history_date:"2026-11-15", brief_version:"1.4.0",
    notes:{N01:{title:"<em>guide one</em>", reading:"<em>inert</em>", metric:"time", effect:"faster", label:"adopted",
      score:7, guide:tGuide("setting", [{recommendation:"Conditional", when:"if slow", reason:"<em>r1</em>", risk:"minor", score:3},
        {recommendation:"Conditional", when:"if large", reason:"r2", risk:"cost", adopted:true}])},
      N02:{title:"guide two", reading:"plain", metric:"time", effect:"smaller",
        guide:tGuide("command", [{recommendation:"Avoid", when:"always", reason:"r3", risk:"none"}])}},
    groups:[{title:"Both",ids:["N01","N02"]},{title:"Wider",ids:["N01","N03"]}]};
  const tPlain = reviewSnapshot(a, b), tOut = await checkedSnapshot(a, b, tReview, data), tSet = tOut.techniques;
  const tId = (list, id) => list.find(e => e.id === id);
  assert.deepEqual([tSet.date, tSet.history_date, tSet.brief_version], ["2026-12-01", "2026-11-15", "1.4.0"]);
  assert.deepEqual(tSet.entries.map(e => e.id), ["N01", "N02"]);
  const [tFirst, tSecond] = tSet.entries;
  assert.deepEqual([tFirst.source, tFirst.evidenceStatus, tFirst.kind], ["synthetic writer", "Comparison", "setting"]);
  assert.deepEqual(tFirst.guide.decisions.map(d => d.recommendation), ["Conditional", "Conditional"]);
  assert.deepEqual(tFirst.guide.decisions[0].reason, ["<em>r1</em>", "<em>r1</em>"]);
  assert.deepEqual(tFirst.guide.title, ["<em>guide one</em>", "<em>guide one</em>"]);
  assert.equal(tFirst.review.reading, "<em>inert</em>");
  assert.equal(tFirst.details.url, "https://example.invalid/post");
  assert.equal(tFirst.archive, tId(tOut.entries, "N01"));
  assert.equal(tOut.entries.length, tPlain.entries.length);
  assert.equal(tId(tOut.entries, "N01").label, tId(tPlain.entries, "N01").label);
  assert.deepEqual(tId(tOut.entries, "N01").runs.map(r => r.values), tId(tPlain.entries, "N01").runs.map(r => r.values));
  assert.ok(tOut.entries.every(e => e.guide === undefined && e.review === undefined && e.score === undefined));
  assert.deepEqual(tOut.review.groups.map(g => g.title), ["Both", "Wider"]);
  assert.deepEqual(tSet.review.groups, [{title:"Both", ids:["N01", "N02"]}]);
  assert.equal(sharesRuns([tFirst, tSecond]), sharesRuns([tId(tOut.entries, "N01"), tId(tOut.entries, "N02")]));
  assert.ok(sharesRuns([tFirst, tId(tOut.entries, "N03")]));
  for (const e of tSet.entries)
    for (const obj of [e, e.review, e.details, e.guide, ...e.guide.decisions])
      for (const k of ["score", "label", "adopted", "incremental_value"]) assert.equal(Object.hasOwn(obj, k), false);
  const tOld = await checkedSnapshot(a, b, review, data);
  assert.equal(tOld.techniques, undefined);
  assert.equal(tId(tOld.entries, "N01").review.reading, "<em>text</em>");
  const tUrls = groups => groups.flatMap(g => g.links.map(l => l.url ?? l));
  assert.deepEqual(tUrls(groupBySource(tSet.entries)), ["https://example.invalid/post"]);
  const tOther = {...tSecond, details: {...tSecond.details, url: "https://example.invalid/other"}};
  assert.deepEqual(tUrls(groupBySource([tOther, tFirst], e => e === tFirst)), ["https://example.invalid/post"]);
  const tLinks = [{title:"Report A", url:"https://example.invalid/a"}, {title:"Report B", url:"https://example.invalid/b"}];
  const tExt = links => { const r = structuredClone(tReview);
    Object.assign(r.notes.N02.guide, {evidence:"External report", links}); return r; };
  const tExtNote = tId((await checkedSnapshot(a, b, tExt(tLinks), data)).techniques.entries, "N02");
  assert.equal(tExtNote.evidenceStatus, "External report");
  assert.deepEqual(tExtNote.details.links, tLinks);
  for (const links of [[{title:"", url:"https://example.invalid/a"}, tLinks[1]],
      [tLinks[0], {title:"Script", url:"javascript:alert(1)"}],
      [{title:"Data", url:"data:text/html,x"}, tLinks[1]],
      Array.from({length:6}, (_, i) => ({title:`R${i}`, url:`https://example.invalid/${i}`}))])
    await assert.rejects(checkedSnapshot(a, b, tExt(links), data));
  const tBad = [r => { r.date = "2026-02-30"; }, r => { r.history_date = "2026-13-01"; },
    r => { r.history_date = "2026-12-02"; }, r => { delete r.date; }, r => { r.brief_version = "1.4"; },
    r => { r.notes.N01.guide.decisions = []; }, r => { delete r.notes.N01.guide.decisions; },
    r => { r.notes.N01.guide.decisions[0].recommendation = "Adopt"; },
    r => { delete r.notes.N01.guide.decisions[1].risk; }, r => { r.notes.N01.guide.decisions[0].risk = " "; },
    r => { r.notes.N01.guide.url = "http://example.invalid/post"; },
    r => { r.notes.N01.guide.url = "https://%20@example.invalid/post"; },
    r => { r.notes.N01.guide.evidence = "Anecdote"; }, r => { delete r.notes.N01.guide.topic; },
    r => { delete r.notes.N02.effect; }];
  for (const tBreak of tBad) {
    const tCopy = structuredClone(tReview); tBreak(tCopy);
    await assert.rejects(checkedSnapshot(a, b, tCopy, data));
  }
  await assert.rejects(checkedSnapshot(a.replace("three", "four"), b, tReview, data));
  await assert.rejects(checkedSnapshot(a, b.replace("700", "701"), tReview, data));
}
const fingerprint = "public record sha256:" + digest('{"counts":{"ties":5}}').slice(0,16);
const restored = b.replace('development,,', 'development,,'+fingerprint);
const records = {comparisons:{first:{counts:{ties:5}}}};
const checked = await checkedSnapshot(a,restored,undefined,records);
assert.deepEqual(checked.recovered,["N01 N02"]);
assert.equal(checked.entries[0].runs[0].values,null);
assert.equal(checked.entries[0].runs[0].recovered.ties,5);
const english = en => en;
assert.equal(countOrigin(checked.entries[0], english), "Earlier counts from public record");
assert.equal(countOrigin({...checked.entries[0], primary:checked.entries[0].runs[0]}, english),
  "Counts from matching public record");
assert.equal(countOrigin(checked.entries[2], english), "");
assert.equal(countOrigin(publicSnapshot(model).entries[0], english), "");
records.comparisons.first.counts.ties = 6;
const changed = await checkedSnapshot(a,restored,undefined,records);
assert.deepEqual(changed.recovered,[]);
assert.equal(countOrigin(changed.entries[0], english), "");
assert.equal((await checkedSnapshot(a,b)).entries[0].review, undefined);
assert.equal(publicSnapshot(model).entries.some(e => e.review), false);
// Only integers and explicit empty lists are failure counts.
assert.deepEqual([0, 3, [], ["x"], [0], -1, 1.5, "0", null, undefined, {}].map(failureCount),
  [0, 3, 0, null, null, null, null, null, null, null, null]);
// A repeated direction never borrows a measure from notes, IDs, counts or labels.
const chinese = (en, zh) => zh, unspecified = /^Measure unspecified\. .*cannot establish quality/;
assert.match(measureText(annotated.entries[0], english), unspecified);
assert.match(measureText(annotated.entries[0], chinese), /^指标未注明。.*不能证明质量/);
assert.equal(verifiedMeasure(annotated.entries[0]), undefined);
assert.equal(annotated.entries[0].review.metric, "time");
assert.equal(measureText({...annotated.entries[2], review:{metric:"time"}}, english), "Reviewed metric · time");
assert.equal(measureText({id:"N9", key:"repeated wins", label:"Inconclusive", kind:"setting"}, english), "setting");
const pub = publicSnapshot(model).entries[0];
assert.equal(measureText(pub, english), pub.metric);
const verified = {comparisons:{one:{primary_metric:"hidden-check pass", counts:{ties:4}}}};
const signed = b.replace('confirmed,development (confirmation),,', 'confirmed,development (confirmation),,public record sha256:'
  + digest('{"counts":{"ties":4},"primary_metric":"hidden-check pass"}').slice(0,16));
const measured = await checkedSnapshot(a, signed, undefined, verified);
assert.equal(measured.entries[0].label, "Repeated signal");
assert.equal(measureText(measured.entries[0], english), "hidden-check pass");
assert.equal(measured.entries[0].primary.recovered, undefined);
verified.comparisons.one.primary_metric = "time";
assert.match(measureText((await checkedSnapshot(a, signed, undefined, verified)).entries[0], english), unspecified);
// Exported reports: the producer computes the statistics; the page checks consistency only.
assert.match(briefFooter(true, english), /^Statistical values are reported by the file's producer\. This page checks their consistency only\. /);
assert.match(briefFooter(true, chinese), /^统计值由生成文件的程序报告，本页只核对一致性/);
assert.doesNotMatch(briefFooter(false, english), /producer/);
"""
    subprocess.run([NODE, "--input-type=module", "-e", script], cwd=tmp_path, check=True)


@pytest.mark.skipif(NODE is None, reason="Node is not installed")
def test_brief_view_reads_the_real_plan_and_aggregates_but_never_adopts(tmp_path):
    import io
    from briefbench import cli, experiment, score

    out = io.StringIO()
    assert cli.run(["init", "example", "--preview", "--b", "skill:skills/brief"], cwd=ROOT, stdout=out) == 0
    plan = json.loads(out.getvalue())
    study = dict(name="fx", stage="test", a={"spec":"original", "kind":"original"},
                 b=dict(spec="brief", kind="skill", sha256=plan["candidate"], version=plan["version"]),
                 cap_percent=50, scoring="check", plan={"commit":"a"*40}, rule=experiment.fixed_rule(10))
    arm = {"seconds":10, "tokens":50, "model":"test", "diff":{"bytes":1}, "check":{"passed":False}}
    winner = arm | {"check":{"passed":True}}
    trials = [dict(id=str(i), experiment="fx", kind="trial", arms={"a":arm, "b":winner},
                   decision={"winner":"b", "by":"check"}, fidelity={"b":dict(added=False,dropped=False,changed=False)})
              for i in range(10)]
    def export(exp, rows):
        return score.brief_report(score.summary(exp,rows),None,rows)
    interim = export(study, trials[:3])
    first = export(study, trials)
    assert first["rounds"][0]["brief"]["next"] == "independent replication"
    limited = export(study, [trials[0] | {"arms":{"a":arm,"b":winner | {"tokens":None}}}, *trials[1:]])
    stopped = export(study | {"rule":study["rule"] | {"futility_at":5}},
                     [row | {"decision":{"winner":"tie","by":"check","check_tie":"both_failed"},
                             "arms":{"a":arm,"b":arm}} for row in trials[:5]])
    assert stopped["rounds"][0]["interval_note"] and limited["rounds"][0]["resource_pairs"]["tokens"]["unavailable"] == 1
    sources = [dict(case_sha256=f"case-{i}",sha256=f"file-{i}",stratum="gap" if i<6 or i==10 else "clear")
               for i in range(11)]
    linked = study | dict(growth=dict(candidate=plan["candidate"],incumbent="original"),
        strata=dict(help="gap",harm="clear",margin=0.6),
        materials=dict(seed_source="fixture",cases=[s["case_sha256"] for s in sources],
                       tasks=[s["sha256"] for s in sources],case_strata=[s["stratum"] for s in sources]))
    failed = dict(experiment="fx",kind="failed",stage="run",task={"source":sources[0]})
    missing = export(linked, [failed | {"id":"one"}, failed | {"id":"two"},
        *(row | dict(task={"source":src}) for row,src in zip(trials,sources[1:]))])
    sampled = study | dict(render=experiment.RENDER_STAND_IN, fidelity_policy=dict(sample=1, max_unfaithful=1))
    partial = export(sampled, [r | dict(fidelity={"b":dict(added=True,dropped=None,changed=False)}) for r in trials])
    assert partial["rounds"][0]["fidelity_review"]["partial_failures"] == 1
    (tmp_path/"reports.json").write_bytes(json.dumps([plan,first,partial,interim,limited,stopped,missing]).encode())
    from briefbench import maintenance, stats
    scenarios = [[w,l,t,n,stats.sign_test(w,l),(w-l)/(w+l+t),stats.tango_interval(0,0,n)[0]]
                 for w,l,t,n in [(3,0,0,3),(6,0,0,35),(5,1,0,34),(0,0,10,20),(8,2,7,80),(460,500,20,20)]]
    (tmp_path/"scenarios.json").write_bytes(json.dumps(scenarios).encode())
    route = first["rounds"][0]["brief"]
    receipt = dict(format=1, report=first, studies=[dict(stage="test", plan="a"*40, frozen="b"*64, records="c"*64)],
                   rollback=route["baseline"], **route)
    index = tmp_path / ("brief-evidence-" + maintenance.digest(receipt) + ".json")
    index.write_bytes(json.dumps(receipt, sort_keys=True).encode())
    for key in ("SKILL.md","agents/openai.yaml","LICENSE","scripts/personal.py"):
        target = tmp_path / key
        target.parent.mkdir(exist_ok=True)
        shutil.copy(ROOT/"skills/brief"/key,target)
    shutil.copy(SITE/"app.js", tmp_path/"app.mjs")
    script = """
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash, webcrypto } from "node:crypto";
import { example, learningRequest, rewritePrefix, pageLanguage, briefScenario, briefEffect, briefDiff, readBriefEvidence, readBriefFolder, literalChanges, rewriteChanges, readBriefStudy as read } from "./app.mjs";
if (!globalThis.crypto) globalThis.crypto = webcrypto;
for (const [w,l,t,n,p,d,bound] of JSON.parse(readFileSync("scenarios.json"))) {
  const example = briefScenario(w,l,t,n);
  assert.ok(Math.abs(example.p-p)<1e-12 && example.difference === d && Math.abs(example.lower-bound)<1e-12);
}
for (const counts of [[1,0,0,0],[0,0,0,1],[999,0,0,2],[3,1.1,0,2],[-1,3,0,2]]) assert.equal(briefScenario(...counts),null);
assert.deepEqual(literalChanges("保留 10% 和 src/old.py", "保留 110% 和 src/new.py"),
  {missing:["10%","src/old.py"],added:["110%","src/new.py"]});
assert.deepEqual(literalChanges("Read sample.csv. Save “汇总.XLSX”。", "Read sample.xlsx. Save 汇总.xls。"),
  {missing:["sample.csv","汇总.XLSX"],added:["sample.xlsx","汇总.xls"]});
assert.deepEqual(literalChanges("数据/报告.csv 和 C:\\\\原文\\\\资料.md", "数据/报告.csv 和 C:\\\\新稿\\\\资料.md"),
  {missing:["C:\\\\原文\\\\资料.md"],added:["C:\\\\新稿\\\\资料.md"]});
assert.deepEqual(literalChanges("Read src/old.py at https://example.com/src/new.py", "See example.com"),
  {missing:["src/old.py","https://example.com/src/new.py"],added:[]});
assert.deepEqual(literalChanges("file.csv.example.com me@reports.csv", ""), {missing:[],added:[]});
assert.deepEqual(literalChanges("use a paired t-test", "use a t-test", ["paired t-test"]),
  {missing:["paired t-test"],added:[]});
for (const [draft, rewrite] of [["先做 A，再做 B。","先做 B，再做 A。"], ["One. Two. One.", "One. Two."],
    ["👩🏽‍💻不要发布", "👩🏽‍💻发布"], ["<x> original","<img> rewrite"], ["", "extra"], ["line\\n", ""]]) {
  let exact = rewrite;
  const changes = rewriteChanges(draft,rewrite);
  for (const {from,at,before,after} of changes.reverse()) {
    assert.equal(draft.slice(from,from+before.length),before);
    assert.equal(rewrite.slice(at,at+after.length),after);
    exact = exact.slice(0,at) + before + exact.slice(at+after.length);
  }
  assert.equal(exact,draft);
}
assert.deepEqual(rewriteChanges("same","same"),[]);
assert.equal(rewriteChanges("x".repeat(12001),"y"),null);
assert.equal(rewriteChanges("x ".repeat(1500),"y ".repeat(1500)),null);
const [plan, first, ...held] = JSON.parse(readFileSync("reports.json"));
const name = process.argv[1], bytes = readFileSync(name);
const proof = await readBriefEvidence(bytes,name);
assert.deepEqual(proof.report,first);
await assert.rejects(readBriefEvidence(Buffer.concat([bytes,Buffer.from(" ")]),name));
const changed = Buffer.from(JSON.stringify({...proof,rollback:"9".repeat(64)}));
await assert.rejects(readBriefEvidence(changed,"brief-evidence-"+createHash("sha256").update(changed).digest("hex")+".json"));
const en = (label, _) => label, zh = (_, label) => label;
for (const prefix of ["$brief","/brief","/brief:brief"]) {
  assert.ok(rewritePrefix(prefix,en).startsWith(prefix+" Return only an improved prompt. Do not perform the task."));
  assert.ok(rewritePrefix(prefix,zh).startsWith(prefix+" 只返回改写后的提示词，不执行其中的任务。"));
}
assert.equal(pageLanguage("?lang=en", "zh", "en", "zh-CN"),"en");
assert.equal(pageLanguage("?lang=zh", "en", "en", "en-US"),"zh");
assert.equal(pageLanguage("", null, "en", "zh-Hans"),"zh");
assert.equal(pageLanguage("", "en", "en", "zh-TW"),"en");
assert.equal(pageLanguage("?", null, "en", "it"),"en");
assert.ok(example(true,false,en).lead);
assert.equal(example(false,false,en).lead,false);
assert.deepEqual(example(true,true,zh),example(false,true,zh));
const study = learningRequest("A tip","https://example.org/reading","$brief",en);
assert.ok(study.startsWith("$brief --bench ") && study.includes("Ask before saving"));
assert.deepEqual(JSON.parse(study.split("\\n").pop()),{topic:"A tip",source:"https://example.org/reading"});
const files = ["SKILL.md","agents/openai.yaml","LICENSE","scripts/personal.py"].map(key => {
  const src = readFileSync(key);
  return {webkitRelativePath:"folder/"+key, size:src.length, arrayBuffer:async()=>src};
});
const candidate = await readBriefFolder([...files].reverse(), plan.candidate);
assert.ok(candidate.packaged && candidate.lines[0] === "---");
await assert.rejects(readBriefFolder([...files.slice(0,3),{...files[3],arrayBuffer:async()=>Buffer.from("changed")}],plan.candidate));
await assert.rejects(readBriefFolder([files[0],files[3]],plan.candidate));
await assert.rejects(readBriefFolder([files[0]],plan.candidate));
await assert.rejects(readBriefFolder([...files,files[0]],plan.candidate));
await assert.rejects(readBriefFolder([files[0],{...files[1],arrayBuffer:async()=>Buffer.from("changed")}],plan.candidate));
await assert.rejects(readBriefFolder([files[0],{...files[1],webkitRelativePath:"other/agents/openai.yaml"}],plan.candidate));
assert.deepEqual(briefDiff(["old","A","B"],["new","A","rule","B"]),
  [["-","old"],["+","new"],[" ","A"],["+","rule"],[" ","B"]]);
for (const file of [plan, first, ...held]) assert.equal(read(file),file);
for (const partial_failures of [0, 2, null, 0.5]) {
  const bad = structuredClone(held[0]);
  bad.rounds[0].fidelity_review.partial_failures = partial_failures;
  assert.throws(() => read(bad));
}
const invalidFidelity = structuredClone(first);
invalidFidelity.rounds[0].fidelity.b.changed = 1;
assert.throws(() => read(invalidFidelity));
const lost = held.at(-1).rounds[0].failed;
assert.equal(lost.sensitivity.incomplete,true);
for (const changes of [{missing_cases:{gap:2}}, {sensitivity:{...lost.sensitivity,incomplete:false}},
    {sensitivity:null}, {missing_cases:{other:1}}]) {
  const invalid = structuredClone(held.at(-1));
  Object.assign(invalid.rounds[0].failed, changes);
  assert.throws(() => read(invalid));
}
assert.throws(() => read({...plan,model_calls:1}));
assert.throws(() => read({...plan,subscription_share:0}));
const [r] = first.rounds;
assert.match(briefEffect(r,r,en), /^[+]100 pp · 95% CI .+ pp … .+ pp · p = /);
assert.match(briefEffect(r,r,zh), /^[+]100 个百分点 · 95% 置信区间 .+ 个百分点 … .+ 个百分点 · p = /);
assert.ok(briefEffect({...r,scoring:"pick"},r,en).startsWith("+100% · 95% CI "));
assert.equal(briefEffect({...r,interim:true},r,en),"");
assert.ok(!briefEffect({...r,interval_note:"descriptive"},r,en).includes("p ="));
const fresh = {...r, stage:"replication", brief:{...r.brief,next:"maintainer review"}};
const file = (...rounds) => ({...first, rounds});
read(file(r,fresh));
assert.throws(() => read(file(fresh)));
for (const changes of [{wins_b:9},{ties:1},{interim:true},{subscription_share:.02},
    {resource_pairs:held[1].rounds[0].resource_pairs},{net_preference:0},{sign_test_p:.44},
    ...[{adopted:true},{candidate:"9".repeat(64)},{action:"hold"},{blocked_by:["missing"]}]
       .map(change=>({brief:{...fresh.brief,...change}}))]) {
  assert.throws(() => read(file(r,{...fresh,...changes})));
}
"""
    subprocess.run([NODE, "--input-type=module", "-e", script, index.name], cwd=tmp_path, check=True)


def test_reconciliation_distinguishes_control_partial_and_actual_comparisons():
    from collections import Counter
    updates = json.loads(EVIDENCE.read_bytes())["updates"]
    entries = updates["entries"]
    assert updates["date"] < updates["reconciled"]
    assert {n for r in entries.values() for n in r.get("comparison_lines", [])} == set(range(2, 128))
    assert sum("comparison_lines" in r for r in entries.values()) == 97
    assert all(entries[k]["stage"] == "comparison" for k in "B02 N18 N23 N25 N26 N28 N29 N12".split())
    assert all(entries[k]["stage"] == "partial" for k in "M01 Q02 Q16".split())
    assert entries["F03"]["comparison_lines"] == [4, 5, 111]
    assert all(n in str(entries["F03"]["note"]) for n in ["12%", "15%"])
    tips = [e["practice"] for e in entries.values() if "practice" in e]
    assert Counter(t["action"] for t in tips) == {"try":21, "avoid":6, "ordinary":13}
    assert all(len(t["text"]) == 2 and all(t["text"]) for t in tips)


def test_usage_groups_may_overlap_and_partial_metering_stays_unknown():
    data = json.loads(EVIDENCE.read_bytes())
    cmp = {e["id"]: data["comparisons"][e["comparison_id"]] for a in data["articles"] for e in a["entries"]}
    def pool(key):
        return set(data["control_pools"][cmp[key]["control_pool_id"]])
    def cost(key):
        return data["usage"][cmp[key]["usage_id"]]

    assert cmp["H01"] is cmp["I01"] and cost("I01")["tokens"] == 91652
    assert cost("F07") is cost("B04") and cost("B04")["tokens"] == 1401633
    assert pool("F01") == pool("F13") < pool("F24") == pool("F05")
    assert len({cmp[k]["usage_id"] for k in ["F01","F13","F05","F24"]}) == 3
    assert [cost(k)["tokens"] for k in ("F01","F05","F24")] == [521089,790651,786286]
    assert pool("F21") <= pool("F08") and cost("F21") is cost("F23")
    assert [cost(k)["tokens"] for k in ("F08","F21")] == [370219,247980]
    assert pool("B02") < pool("O02") and cost("B02")["tokens"] is None
    assert cost("B02")["known_control_tokens"] == 238579 and cost("O02")["tokens"] == 100363
    assert pool("R03") == pool("R06") == pool("R11")
    assert sum(cost(k)["tokens"] for k in ("R03","R06","R11")) == 1757845
    panels = data["updates"]["panels"]
    assert panels["reports"]["tokens"] == 134208 + 145391
    assert panels["coding"]["tokens"] == 172423 and panels["coding"]["failed"] == 2
    assert sum(p["tokens"] for p in panels.values() if "review_tokens" in p) == 167181
    assert sum(p.get("review_tokens",0) for p in panels.values()) == 186947
