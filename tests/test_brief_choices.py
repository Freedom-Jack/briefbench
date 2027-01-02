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


def test_prepare_receipt_binds_the_final_reading_without_changing_storage():
    home = Path(os.environ["BRIEFBENCH_HOME"])
    empty = call("daily")
    text = "Δ\n汉字 🗂\r\n\"$()\"  "
    body = dict(snapshot=empty["snapshot"],used=[],prompt=text)
    result = call("prepare",body)
    assert result["prompt"] == text and result["sha256"] == hashlib.sha256(text.encode()).hexdigest()
    assert result["begin"] == result["end"] and call("prepare",body)["begin"] != result["begin"]
    assert not home.exists()

    reading = article(1,75)
    reading["choices"][-1].update(category="runtime",kind="command")
    confirm(selection(reading))
    before = {p:p.read_bytes() for p in home.rglob("*") if p.is_file()}
    current = call("daily")
    slots = []
    while True:
        slots.extend(row["slot"] for row in current["choices"])
        if not current["next"]:
            break
        assert "snapshot" not in current
        current = call("daily",None,"--page",current["next"])
    assert slots == list(range(1,76)) and current["offset"] > 0
    assert "changed" in call("prepare",body,reject=True)
    body.update(snapshot=current["snapshot"],used=[1,38,74],prompt="操作 1。操作 38。操作 74。")
    decisions = dict(body,unmatched=[n for n in slots[:-1] if n not in body["used"]],skipped=[75])
    result = call("prepare",decisions)
    assert {k:result[k] for k in body} == body and not result.get("saved")
    assert "unmatched" not in result and "skipped" not in result
    for used in ([75],[76],[0],[True],[1,1],["1"]):
        call("prepare",dict(decisions,used=used),reject=True)
    assert before == {p:p.read_bytes() for p in home.rglob("*") if p.is_file()}
    confirm({"start":"blank"})
    assert "changed" in call("prepare",decisions,reject=True)


def test_prepare_opt_out_skips_storage_and_never_returns_rejected_text(monkeypatch):
    monkeypatch.setenv("BRIEFBENCH_HOME","invalid-relative-path")
    body = dict(snapshot="off",used=[],prompt="Ω")
    assert call("prepare",body)["prompt"] == "Ω"
    for change in (dict(used=[1]),dict(unmatched=[1]),dict(skipped=[1]),
                   dict(prompt=" "),dict(prompt="Ω"*5200),dict(prompt="Ω\x00"),
                   dict(prompt="password=Ω"),dict(extra="Ω"),dict(snapshot="unknown")):
        assert "Ω" not in call("prepare",dict(body,**change),reject=True)
    for flag in (("--yes",),("--expect","unknown"),("--page","first")):
        assert "Ω" not in call("prepare",body,*flag,reject=True)


def test_prepare_stdio_only_serves_read_only_tools_and_returns_the_exact_draft():
    confirm(selection(article(1,3)))
    current = call("daily")
    draft = dict(snapshot=current["snapshot"],used=[3],prompt="Ω\nθ操作 3。")
    def rpc(i,method,**params):
        return dict(jsonrpc="2.0",id=i,method=method,params=params)
    messages = [
        rpc(1,"initialize",protocolVersion="2025-11-25",capabilities={},clientInfo=dict(name="fixture",version="1")),
        dict(jsonrpc="2.0",method="notifications/initialized"),
        rpc(2,"tools/list"),
        rpc(3,"tools/call",name="brief_daily"),
        rpc(4,"tools/call",name="brief_prepare",arguments=dict(draft,unmatched=[1],skipped=[2])),
        rpc(5,"tools/call",name="review",arguments=dict(yes=True)),
        rpc(6,"tools/call",name="brief_prepare",arguments=dict(draft,used=[4])),
        rpc(7,"tools/call",name="brief_daily",arguments=dict(path="Ω")),
        rpc(8,"ping"),
        rpc(9,"tools/call",name="brief_prepare",arguments=dict(draft,unmatched=[1])),
        rpc(10,"tools/call",name="brief_confirm",arguments=dict(yes=True,expect="unknown")),
    ]
    proc = subprocess.run([sys.executable,"-I","-B","-S",str(SCRIPT),"serve"],capture_output=True,timeout=20,
                          input=b"".join(json.dumps(m,ensure_ascii=False).encode()+b"\n" for m in messages))
    assert proc.returncode == 0 and not proc.stderr
    replies = [json.loads(line) for line in proc.stdout.splitlines()]
    assert [r["id"] for r in replies] == list(range(1,11))
    assert replies[0]["result"]["protocolVersion"] == "2025-11-25"
    tools = replies[1]["result"]["tools"]
    assert [t["name"] for t in tools] == ["brief_daily","brief_prepare","brief_list","brief_menu","brief_preview"]
    assert replies[9]["error"]["code"] == -32602
    assert {"used","unmatched","skipped"} <= tools[1]["inputSchema"]["properties"].keys()
    assert all(t["annotations"]["readOnlyHint"] for t in tools)
    assert json.loads(replies[2]["result"]["content"][0]["text"]) == current
    returned = json.loads(replies[3]["result"]["content"][0]["text"])
    assert returned["begin"] == returned["end"] and {k:returned[k] for k in draft} == draft
    assert replies[4]["error"]["code"] == -32602
    assert all(r["result"]["isError"] and "Ω" not in str(r) for r in replies[5:7])
    assert replies[7]["result"] == {}
    missed = replies[8]["result"]
    assert missed["isError"] and "missing slots 2" in missed["content"][0]["text"]
    assert "Ω" not in str(missed)


def test_all_keeps_daily_actions_across_sources_but_not_runtime_notes():
    a,b = article(1,3),article(4,6,"B")
    a["choices"][1].update(category="runtime",kind="command")
    b["choices"][0].update(category="runtime",kind="setting")
    b["choices"][2].update(category="available")
    data = dict(articles=[a,b])
    confirm(selection(data,[1]))
    request = selection(data,"all")
    plan = call("review",request)
    assert plan["already"] == [1] and plan["notes"] == [2,4]
    assert plan["picks"] == [3,5,6] and len(collect()[1]) == 1
    call("review",dict(request,picks=[2]),"--yes","--expect",plan["expect"],reject=True)
    confirm(request)
    assert [r["advice"] for r in collect()[1]] == [f"操作 {n}。" for n in (1,3,5,6)]
    call("review",request,reject=True)
    confirm(selection(data,[2]))
    assert collect()[1][-1]["kind"] == "command"
    only = article(7,7)
    only["choices"][0].update(category="runtime",kind="setting")
    assert "only optional notes" in call("review",selection(only,"all"),reject=True)


def test_prepare_binds_each_operation_preserving_markers_and_shared_clauses():
    data = article(1,2)
    data["choices"][0]["advice"] = "先用 <q> 摘出依据，再判断。"
    data["choices"][1]["advice"] = "标注 `ID`。"
    confirm(selection(data))
    snap = call("daily")["snapshot"]
    raw = "".join(row["advice"] for row in data["choices"])
    body = dict(snapshot=snap,used=[1,2],prompt=raw)
    assert [b["exact"] for b in call("prepare",body)["spans"]] == [True,True]
    assert "Slot 2" in call("prepare",dict(body,prompt=data["choices"][0]["advice"]),reject=True)
    clause = "先摘录 <q> 并标注 ID，随后做出判断。"
    mixed = dict(body,prompt="Ω\n"+clause,phrases=[clause,clause])
    result = call("prepare",mixed)
    assert result["prompt"] == mixed["prompt"] and len(result["spans"]) == 2
    for n,binding in enumerate(result["spans"],1):
        assert binding == dict(slot=n,offset=2,length=len(clause),exact=False)
    for lost in ("<q>","ID"):
        wrong = clause.replace(lost,"")
        error = call("prepare",dict(mixed,prompt=wrong,phrases=[wrong,wrong]),reject=True)
        assert "literal marker" in error and wrong not in error
    for phrases in ([clause],["","ID"],[clause,"not there"],[clause,1],None,{}):
        call("prepare",dict(mixed,phrases=phrases),reject=True)
    assert call("prepare",dict(body,used=[],unmatched=[1,2],prompt="原样"))["spans"] == []


def test_every_slot_needs_one_decision_even_when_nothing_matches():
    data = article(1,4)
    data["choices"][3].update(category="runtime",kind="command")
    confirm(selection(data))
    snap = call("daily")["snapshot"]
    body = dict(snapshot=snap,used=[2],prompt="操作 2。",unmatched=[1],skipped=[3,4])
    assert call("prepare",body)["used"] == [2]
    for change in (dict(unmatched=[]),dict(skipped=[4]),dict(skipped=[3,3,4]),
                   dict(unmatched=[1,2]),dict(unmatched=[1,4]),dict(skipped=[3,5]),
                   dict(unmatched=[True]),dict(unmatched=["1"]),dict(skipped=None),
                   dict(used=[4],skipped=[2,3],prompt="操作 4。")):
        bad = dict(body,**change)
        assert bad["prompt"] not in call("prepare",bad,reject=True)
    none = dict(snapshot=snap,used=[],prompt="原样")
    assert "missing slots 1, 2, 3, 4" in call("prepare",none,reject=True)
    assert call("prepare",dict(none,unmatched=[1,2,3],skipped=[4]))["prompt"] == "原样"


def test_draft_order_resolves_repeated_and_shared_phrases():
    confirm(selection(article(1,3)))
    snap = call("daily")["snapshot"]
    body = dict(snapshot=snap,used=[3,1,2],prompt="乙。甲。",phrases=["甲","乙","乙"])
    assert "out of draft order" in call("prepare",body,reject=True)
    text = "乙。甲。🌿乙。"
    receipt = call("prepare",dict(body,prompt=text))
    assert receipt["used"] == [3,1,2] and receipt["prompt"] == text
    assert [s["offset"] for s in receipt["spans"]] == [text.index("甲"),text.rindex("乙"),text.rindex("乙")]


@pytest.fixture
def learning():
    """Use the installed helper protocol. Only startup options appear in argv."""
    with subprocess.Popen([sys.executable,"-I","-B","-S",str(SCRIPT),"serve","--allow-save"],
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        def send(method,**params):
            proc.stdin.write(json.dumps(dict(jsonrpc="2.0",id=1,method=method,params=params)).encode()+b"\n")
            proc.stdin.flush()
            return json.loads(proc.stdout.readline())["result"]

        def tool(name,reject=False,**args):
            result = send("tools/call",name="brief_"+name,arguments=args)
            assert result["isError"] is reject, result
            text = result["content"][0]["text"]
            if reject:
                assert "private-source" not in text
                return text
            return json.loads(text)

        send("initialize",protocolVersion="2025-11-25")
        proc.stdin.write(b'{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
        tools = send("tools/list")["tools"]
        assert [t["name"] for t in tools if not t["annotations"]["readOnlyHint"]] == ["brief_confirm"]
        yield tool
        proc.stdin.close()


def test_learning_two_articles_multipart_all_and_new_session(learning):
    home = Path(os.environ["BRIEFBENCH_HOME"])
    readings = [article(1,3,"private-source-A"),article(4,14,"private-source-B")]
    for choice in readings[1]["choices"][:7]:
        extra = f"例外 {choice['pick']}。"
        readings[1]["source"] += "\n"+extra
        choice["parts"] = [choice.pop("quote"),extra]
    shown = learning("menu",articles=readings)
    assert shown["can_save"] and not shown["next"] and shown["count"]==14
    assert "private-source" not in str(shown)
    for choice in readings[1]["choices"][:7]:
        choice["quote"] = choice["parts"].pop(0)
    assert shown["menu"] == call("menu",dict(articles=readings))["menu"]
    plan = learning("preview",menu=shown["menu"],picks="all")
    assert plan["count"]==14 and not plan["next"] and not home.exists()
    assert learning("confirm",yes=True,expect=plan["expect"])["total"]==14
    learning("confirm",yes=True,expect=plan["expect"],reject=True)
    assert learning("list")["count"]==14
    assert "private-source" not in (home/"brief-kept.json").read_text(encoding="utf8")
    daily = call("daily")
    assert [r["advice"] for r in daily["choices"]]==[f"操作 {i}。" for i in range(1,15)]


def test_learning_requires_complete_preview_and_current_state(learning):
    for parts in ([],["invented"],["第 1 项对应操作 1。"]*2):
        bad = article(1,1,"private-source")
        bad["choices"][0].pop("quote")
        bad["choices"][0]["parts"] = parts
        learning("menu",articles=[bad],reject=True)
    args = dict(articles=[article(1,50)])
    menu = learning("menu",**args)
    assert menu["next"]
    learning("preview",menu=menu["menu"],picks="all",reject=True)
    menu = learning("menu",**args)
    while menu["next"]:
        menu = learning("menu",page=menu["next"])
    args = dict(menu=menu["menu"],picks="all")
    plan = learning("preview",**args)
    assert plan["next"] and "expect" not in plan
    learning("confirm",yes=True,expect=menu["menu"],reject=True)
    while plan["next"]:
        plan = learning("preview",page=plan["next"])
    confirm({"start":"blank"})
    learning("confirm",yes=True,expect=plan["expect"],reject=True)
    assert collect()==("blank",[])
    first = learning("preview",menu=menu["menu"],picks=[1,3])
    learning("confirm",yes=False,expect=first["expect"],reject=True)
    learning("confirm",yes=True,expect=first["expect"],reject=True)
    first = learning("preview",menu=menu["menu"],picks=[1,3])
    learning("confirm",yes=True,expect=first["expect"])
    later = learning("preview",menu=menu["menu"],picks=[1,2,3,4])
    assert later["already"]==[1,3] and later["picks"]==[2,4]
    learning("confirm",yes=True,expect=later["expect"])
    assert {r["advice"] for r in collect()[1]}=={f"操作 {i}。" for i in (1,2,3,4)}


def test_local_daily_uses_fewer_calls_and_the_same_complete_snapshot():
    confirm(selection(article(1,100)))
    def rpc(i,method,**params):
        return dict(jsonrpc="2.0",id=i,method=method,params=params)
    def send(proc,request):
        proc.stdin.write(json.dumps(request).encode()+b"\n")
        proc.stdin.flush()
        return json.loads(proc.stdout.readline())["result"]
    first = call("daily")
    assert first["next"] and "snapshot" not in first
    with subprocess.Popen([sys.executable,"-I","-B","-S",str(SCRIPT),"serve"],
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        send(proc,rpc(1,"initialize",protocolVersion="2025-11-25",capabilities={},clientInfo=dict(name="fixture",version="1")))
        proc.stdin.write(b'{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
        values,arguments = [],{}
        for i in range(2,102):
            answer = send(proc,rpc(i,"tools/call",name="brief_daily",arguments=arguments))
            assert not answer["isError"]
            page = json.loads(answer["content"][0]["text"])
            assert page["offset"] == len(values)
            values.extend(page["choices"])
            if i==2:
                assert len(values)>len(first["choices"])
            if not page["next"]:
                break
            assert "snapshot" not in page
            arguments = dict(page=page["next"])
        proc.stdin.close()
    pages = 1
    while first["next"]:
        first = call("daily",None,"--page",first["next"])
        pages += 1
    assert i-1 < pages and page["snapshot"] == first["snapshot"]
    assert values == collect()[1] and len(values)==100


@pytest.mark.parametrize("variable,identity",[
    ("BRIEF_RC1_FOLDER","6f52dd5d8f4275a26cb8671ca976cde9b69ed48a76b798e91a81a543c6beec66"),
    ("BRIEF_D_FOLDER","1c3dc66979ad613eff5159294364b25fb00c92c11dbe6f4652043fd8fc24a769"),
    pytest.param("BRIEF_RC2_FOLDER","9874ddc57aab7216006ed98cd926dc7188cc187673a575abbbbba7b004e883cc",id="rc2"),
    pytest.param("BRIEF_RC3_FOLDER","5f442c4d2cf869a6ecb54060bebb995c9b53fc4bb9b455436fb7e0903bd72766",id="rc3"),
])
def test_verified_candidate_upgrade_is_read_only_until_confirmation(variable,identity):
    if not os.environ.get(variable):
        pytest.skip(f"Provide {variable} with the verified four files")
    folder = Path(os.environ[variable])
    names = ("LICENSE","SKILL.md","agents/openai.yaml","scripts/personal.py")
    payload = b"".join(name.encode()+b"\0"+(folder/name).read_bytes()+b"\0" for name in names)
    assert hashlib.sha256(payload).hexdigest()==identity
    previous = folder/"scripts/personal.py"
    confirm(dict(start="blank"),previous)
    data = article(1,2)
    confirm(dict(data,menu=call("menu",data,script=previous)["menu"],picks=[1,2]),previous)
    home = Path(os.environ["BRIEFBENCH_HOME"])
    record = home/"brief-kept.json"
    before = record.read_bytes()
    choices = collect()
    assert choices[0]=="blank" and len(choices[1])==2
    plan = call("review",{"upgrade":True})
    assert plan["upgrade"] and record.read_bytes()==before and not list(home.glob("brief-backup-*"))
    call("review",{"start":"public"},"--yes","--expect",plan["expect"],reject=True)
    assert record.read_bytes()==before and not list(home.glob("brief-backup-*"))
    confirm({"upgrade":True})
    backup = home/("brief-backup-"+hashlib.sha256(before).hexdigest()+".json")
    assert backup.read_bytes()==before and collect()==choices
    confirm(selection(article(3,3)))
    assert len(collect()[1])==3 and list(home.glob("brief-backup-*"))==[backup]
    call("review",{"start":"public"},script=previous,reject=True)
