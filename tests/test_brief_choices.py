"""Offline Brief-only checks with generated inputs. No article reading judgments or agent calls."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest


SKILL = Path(__file__).resolve().parents[1] / "skills" / "brief"
SCRIPT = SKILL / "scripts" / "personal.py"
RELEASE_1 = "979150205cfd8d55ffd7f49ad38884012f7b21cf3395225db4f56a22d7110296"


def call(action, body=None, *flags, script=SCRIPT, reject=False):
    proc = subprocess.run([sys.executable, "-I", "-B", "-S", str(script), action, *flags],
                          input=json.dumps(body, ensure_ascii=False).encode(), capture_output=True, timeout=20)
    assert proc.returncode == (2 if reject else 0), proc.stderr.decode()
    if reject:
        assert not proc.stdout and b"Traceback" not in proc.stderr
        return proc.stderr.decode()
    return json.loads(proc.stdout)


def confirm(body, script=SCRIPT):
    plan = call("review", body, script=script)
    assert not plan["saved"]
    result = call("review", body, "--yes", "--expect", plan["expect"], script=script)
    assert result == dict(plan, saved=True)
    return result


def article(first, last, label="A"):
    # Generated data tests transport and capacity, never semantic recall.
    rows = [dict(pick=n, quote=f"第 {n} 项对应操作 {n}。", origin="taught", category="method",
                 when=f"Category {n}", skip=f"Exception {n}", advice=f"操作 {n}。")
            for n in range(first, last+1)]
    return dict(scope="scan", source=label+"\n"+"\n".join(r["quote"] for r in rows), choices=rows)


def selection(reading, picks=None):
    shown = call("menu", reading)
    assert not shown["saved"]
    return dict(reading, menu=shown["menu"],
                picks=picks if picks is not None else [r["pick"] for r in shown["choices"]])


def collect(action="daily"):
    seen, page = [], call(action, None, "--page", "first")
    total, start = page["total"], page["start"]
    while True:
        assert (page["offset"], page["total"], page["start"]) == (len(seen), total, start)
        seen.extend(page["choices"])
        if not page["next"]:
            assert len(seen) == total
            return start, seen
        assert page["choices"] and len(seen) < total
        page = call(action, None, "--page", page["next"])


@pytest.mark.parametrize("blank", [False, True])
def test_capacity_independent_of_start_and_source_count(blank):
    home = Path(os.environ["BRIEFBENCH_HOME"])
    if blank:
        confirm({"start":"blank"})
    prior, expected = 0, []
    for count in (0, 1, 32, 33, 34, 50, 100):
        if count:
            reading = article(prior+1, count, f"source-{count}")
            expected.extend(r["advice"] for r in reading["choices"])
            saved = confirm(selection(reading))
            assert saved["total"] == saved["distinct"] == count
        start, actual = collect()
        assert start == ("blank" if blank else "public")
        assert [r["advice"] for r in actual] == expected
        assert [r["skip"] for r in actual] == [f"Exception {i}" for i in range(1,count+1)]
        prior = count
    assert not (home/"brief").exists()
    raw = (home/"brief-kept.json").read_bytes()
    record = json.loads(raw)
    assert record["format"] == 2 and record["start"] == start and len(record["rules"]) == 100
    assert record["base"]["SKILL.md"] == (SKILL/"SKILL.md").read_text(encoding="utf8")
    assert "source-100" not in str(record["rules"])
    choices = collect("list")[1]
    assert choices == call("list")["choices"]
    assert len({item["id"] for item in choices}) == 100
    old_page = call("daily")["next"]
    assert old_page
    confirm({"undo":choices[49]["id"]})
    assert "page" in call("daily", None, "--page", old_page, reject=True)
    assert collect("list")[1] == choices[:49]+choices[50:]


def test_cross_article_all_is_atomic_and_rejects_stale_approval():
    home = Path(os.environ["BRIEFBENCH_HOME"])
    data = dict(articles=[article(1,32), article(33,66,"B"), article(67,100,"C")])
    body = selection(data)
    preview = call("review", body)
    assert preview["total"] == 100 and not home.exists()
    for action,request in (("menu",data),("review",body)):
        part = call(action,request,"--page","first")
        assert part["next"] and part["offset"] == 0 and part["count"] == 100
        seen = []
        while part["next"]:
            assert "expect" not in part
            seen.extend(part["choices"])
            part = call(action,request,"--page",part["next"])
            assert part["offset"] == len(seen)
        assert seen+part["choices"] == call(action,request)["choices"]
        if action == "review":
            assert part["expect"] == preview["expect"]
    assert not home.exists()
    bad = dict(body, articles=[*data["articles"][:2], article(67,100,"D")])
    call("review", bad, "--yes", "--expect", preview["expect"], reject=True)
    call("review", data, reject=True)
    call("menu", dict(articles=[article(1,2), article(2,3)]), reject=True)
    assert not home.exists()
    confirm({"start":"blank"})
    call("review", body, "--yes", "--expect", preview["expect"], reject=True)
    assert collect() == ("blank", [])
    saved = confirm(body)
    assert len(collect()[1]) == saved["distinct"] == 100
    assert [item["when"] for item in collect()[1]] == [f"Category {i}" for i in range(1,101)]
    call("review", body, reject=True)
    assert len(collect("list")[1]) == 100


def test_one_action_preserves_each_source_and_its_undo():
    left, right = article(1,1,"first"), article(1,1,"second")
    left["label"],right["label"] = "Guide A","Guide B"
    right["choices"][0]["pick"] = 2
    both = dict(articles=[left,right])
    preview = call("review",selection(both,[2]))
    assert preview["total"] == 1 and not preview["linked"]
    saved = confirm(selection(both))
    assert saved["linked"] == [2] and saved["total"] == 2 and saved["distinct"] == 1
    first, second = collect("list")[1]
    assert (first["label"],second["label"]) == ("Guide A","Guide B")
    assert first["id"] != second["id"] and first["source"] != second["source"]
    before = collect()
    assert "Guide A" not in str(before) and "Guide B" not in str(before)
    assert len(before[1]) == 1
    assert confirm({"undo":first["id"]})["remaining_sources"] == 1
    assert collect() == before and collect("list")[1] == [second]
    confirm({"undo":second["id"]})
    assert collect() == ("public", [])


def test_linking_a_paraphrase_needs_an_explicit_match_and_keeps_exceptions():
    original = confirm(selection(article(1,1)))
    target = original["choices"][0]["id"]
    other = article(1,1,"B")
    row = other["choices"][0]
    row.update(advice="执行操作一。",same_as=target)
    for changed in (dict(skip="Another exception"), dict(when="Other trigger"),
                    dict(category="expression"), dict(same_as="missing")):
        call("menu", dict(other,choices=[dict(row,**changed)]), reject=True)
    link = selection(other)
    plan = call("review", link)
    assert plan["linked"] == [1] and plan["distinct"] == 1 and len(collect("list")[1]) == 1
    confirm(link)
    confirm({"undo":target})
    assert collect()[1][0]["advice"] == "操作 1。"
    row.pop("same_as")
    row["skip"] = "Narrower exception"
    confirm(selection(other))
    assert {r["skip"] for r in collect()[1]} == {"Exception 1","Narrower exception"}


def test_upgrade_from_released_package_preserves_original_and_rejects_old_writer():
    folder = os.getenv("BRIEF_V1_FOLDER")
    if not folder:
        pytest.skip("Set BRIEF_V1_FOLDER to the verified unpacked release for the migration check.")
    base = Path(folder)
    names = ("LICENSE","SKILL.md","agents/openai.yaml","scripts/personal.py")
    payload = b"".join(name.encode()+b"\0"+(base/name).read_bytes()+b"\0" for name in names)
    assert hashlib.sha256(payload).hexdigest() == RELEASE_1
    previous = base/"scripts/personal.py"
    record = Path(os.environ["BRIEFBENCH_HOME"])/"brief-kept.json"
    confirm({"start":"blank"},previous)
    old = article(1,32)
    chosen = dict(old,menu=call("menu",old,script=previous)["menu"],picks=list(range(1,33)))
    confirm(chosen,previous)
    prior = record.read_bytes()
    before = collect()
    assert before[0] == "blank" and len(before[1]) == 32
    req = {"upgrade":True}
    assert call("review",req)["upgrade"] and record.read_bytes() == prior
    assert not list(record.parent.glob("brief-backup-*"))
    confirm(req)
    assert (record.parent/f"brief-backup-{hashlib.sha256(prior).hexdigest()}.json").read_bytes() == prior
    assert collect() == before
    confirm(selection(article(33,100)))
    after = record.read_bytes()
    call("review",{"start":"public"},script=previous,reject=True)
    assert record.read_bytes() == after and len(collect()[1]) == 100


@pytest.mark.parametrize("field", ["start","kind","source","candidate"])
def test_changed_choice_data_cannot_be_applied_or_overwritten(field):
    confirm(selection(article(1,1)))
    path = Path(os.environ["BRIEFBENCH_HOME"])/"brief-kept.json"
    data = json.loads(path.read_bytes())
    if field == "kind":
        data["rules"][0]["kind"] = "command"
    elif field == "source":
        data["rules"][0]["provenance"]["source"] = "0"*64
    else:
        data[field] = "blank" if field=="start" else "0"*64
    path.write_text(json.dumps(data),encoding="utf8")
    before = path.read_bytes()
    call("daily",reject=True)
    call("review",{"start":"blank"},reject=True)
    assert path.read_bytes() == before
