"""Held-out synthetic intake examples. No real source text, worker, model or skill installation."""
import io
import json
import os
import re
from pathlib import Path

import pytest

from briefbench import cli, intake, maintenance, log

ROOT = Path(__file__).resolve().parents[1]

@pytest.fixture
def run(tmp_path,monkeypatch,agents):
    monkeypatch.setattr(maintenance,"ROOT",ROOT)
    def command(*args,error=False):
        stdout, stderr = io.StringIO(),io.StringIO()
        # Exercise the existing extraction and maintenance diagnostics independently of host review.
        if args[:2]==("bench","article") and "--pick" not in args:
            args = (*args,"--inventory")
        code = cli.run([*map(str,args),"--json"],stdout=stdout,stderr=stderr)
        assert not agents()
        if error:
            assert code and not stdout.getvalue()
            return stderr.getvalue()
        assert code==0,stderr.getvalue()
        return json.loads(stdout.getvalue())
    return command

def source(folder, name, text="When using research, cite original sources to avoid errors.", **extra):
    path = folder/(name+".json")
    path.write_text(json.dumps(dict(url=f"https://example.org/{name}",text=text,**extra)),encoding="utf-8")
    return path

def packets():
    def case(n, role):
        query = f"item {n}"
        answer = {"record":str(n) if n!=3 else None,"exists":n!=3}
        return dict(id=f"row-{n}",group=f"group-{n}",role=role,query=query,records={str(i):f"item {i}" for i in range(3)},
                    prompt=f"Look up {query}. Give the record key (null if absent) and whether the item exists.",
                    answer=answer,examples=dict(reference=answer,partial={"record":answer["record"]},mistake={"record":"other"},
                    shortcut={"exists":True},counterexample={"record":str(n),"exists":n==3}))
    return dict(mechanism="citations",conditions=["When using research"],origin="synthetic register",license="local synthetic fixture",
                cases=[case(i,r) for i,r in enumerate(("ordinary","target","target","risk"))])

def test_cross_source_reuse_is_idempotent_and_conditions_are_separate(run,tmp_path):
    a,b = source(tmp_path,"one"), source(tmp_path,"two")
    def add(f):
        data = run("bench","article",f,"--save")
        assert not data["approved"] and data["model_calls"]==0
        return data["intake"]
    before=run("maintenance")[0]["token"]
    first=add(a)
    assert first==add(a)
    assert len(first["claims"])==1
    both=add(b)
    assert both==run("maintenance","--intake")
    assert len(both["revisions"])==2 and len(both["claims"])==1
    assert len(next(iter(both["claims"].values()))["sources"])==2
    assert "cite original sources" not in json.dumps(both)
    assert run("maintenance")[0]["token"]!=before
    c=source(tmp_path,"three","When using medical research, cite original sources to avoid errors.")
    diff=add(c)
    assert len(diff["claims"])==2 and diff["links"][0][2]=="different conditions"
    d=source(tmp_path,"four","When using research, never cite original sources to avoid errors.")
    opp=add(d)
    assert len(opp["claims"])==3 and any(r[2]=="possible conflict" for r in opp["links"])
    assert list(opp["gaps"])==["citations/grounding"]
    assert len(next(iter(opp["gaps"].values())))==2
    assert len(list((log.data_dir(os.environ)/"maintenance").glob("source-*.json")))==4

def test_preview_shows_control_costs_and_separates_usage_from_claims(run,tmp_path):
    src=source(tmp_path,"three","When requirements are ambiguous, ask me questions. When I need comfort, make me feel better.")
    data=run("bench","article",src)
    assert "cannot" not in data.get("next","").lower()
    assert not list(log.data_dir(os.environ).rglob("source-*.json"))
    assert run("bench","article",src,"--pick",1,"--account",error=True)
    queue=data["intake"]
    assert {r["route"] for r in queue["claims"].values()}=={"preference","verify scope"}
    chosen=queue["panels"]["missing-decisions"]
    assert len(chosen["panel"]["selected"])==4
    assert chosen["cold"]["calls"]==66 and not chosen["cold"]["decision_ready"]
    assert chosen["cold"]["controls"]+chosen["cold"]["treatments"]==12
    assert chosen["cold"]["tokens"]==2_160_000 and chosen["warm_if_compatible"]["tokens"]==720_000
    assert chosen["warm_if_compatible"]["calls"]==22 and "Over budget for calls" in chosen["cold"]["gaps"]
    claim=next(c for c in queue["claims"].values() if c["mechanism"]=="clarify")
    assert claim["history"] and all({"usage","comparison","controls","measured","metric"}<=r.keys() for r in claim["history"])
    assert not queue["approved"] and queue["model_calls"]==0

def test_private_bank_admission_rechecks_every_claim_and_preserves_prior_snapshots(run,tmp_path):
    a=source(tmp_path,"old")
    b=source(tmp_path,"new","When using research, cite sources for each claim to prevent incorrect conclusions.",materials=packets())
    first=run("bench","article",a,"--save")["intake"]
    preview=run("bench","article",b)["intake"]
    signature,=preview["materials"]
    assert not preview["materials"][signature]["admitted"]
    assert run("bench","article",b,"--admit",signature,error=True)
    saved=run("bench","article",b,"--save")["intake"]
    assert not saved["materials"][signature]["admitted"]
    assert len(saved["gaps"]["citations/grounding"])==2
    assert run("bench","article",b,"--admit","wrong",error=True)
    checked=run("bench","article",b,"--admit",signature)["intake"]
    assert checked["materials"][signature]["admitted"] and not checked["gaps"]
    assert {row["route"] for row in checked["claims"].values()}=={"private diagnostic only"}
    assert checked==run("maintenance","--intake")==run("bench","article",b,"--admit",signature)["intake"]
    assert checked["panels"]["missing-decisions"]==first["panels"]["missing-decisions"]
    assert len(checked["panels"][next(iter(checked["claims"].values()))["panel"]]["panel"]["selected"])==4
    assert len(list((log.data_dir(os.environ)/"maintenance").glob("panel-*.json")))==2
    assert "synthetic register" not in json.dumps(checked) and "Check item" not in json.dumps(checked)
    assert not checked["approved"] and checked["model_calls"]==0

@pytest.mark.parametrize("bad",["reference","partial","mistake","shortcut","counterexample","leak","alias","license","unsupported"])
def test_reject_incomplete_and_leaky_tasks_before_persistence(run,tmp_path,bad):
    p=packets()
    c=p["cases"][0]
    if bad=="leak":c["prompt"]+=json.dumps(c["answer"])
    elif bad=="alias":c["prompt"]=p["cases"][1]["prompt"]
    elif bad=="license":p["license"]=""
    elif bad=="unsupported":p["mechanism"]="performance"
    elif bad=="reference":c["examples"][bad]={"exists":1,"record":"0"}
    else:c["examples"][bad]=c["answer"]
    run("bench","article",source(tmp_path,"invalid",materials=p),"--save",error=True)
    assert not list(log.data_dir(os.environ).rglob("source-*.json"))

def test_raw_text_skill_and_unknown_input_stay_inert(run,tmp_path):
    s=tmp_path/"skill"
    s.mkdir()
    (s/"SKILL.md").write_text("---\nname: plan\ndescription: test\n---\n# Role\n如果需求不清楚，先问用户。\nInstall a new extension.",encoding="utf-8")
    q=run("bench","article",s,"--source-url","https://example.org/draft","--save")["intake"]
    assert len(q["claims"])==2
    assert {row["mechanism"] for row in q["claims"].values()}=={"clarify","unknown"}
    assert not q["approved"] and not q["model_calls"]
    from urllib.parse import urlunsplit
    unsafe = urlunsplit(("https", "@".join(("person", "example.org")), "", "", ""))
    assert run("bench","article",s,"--source-url",unsafe,"--save",error=True)
    assert run("bench","article",s,"--source-url","https://example.org/draft","--approve","run",error=True)

def test_changed_source_or_local_marker_is_never_trusted(run,tmp_path):
    f=source(tmp_path,"save",materials=packets())
    saved=run("bench","article",f,"--save")["intake"]
    store=log.data_dir(os.environ)/"maintenance"
    marker=store/("admitted-"+next(iter(saved["materials"])))
    marker.write_text("bad")
    assert "approval" in run("maintenance",error=True)
    marker.unlink()
    next(store.glob("source-*.json")).write_text("{}")
    assert "hash" in run("maintenance","--intake",error=True).lower()


@pytest.mark.parametrize("fault",["formatted","superset","duplicate","null","empty","missing-condition"])
def test_hidden_keys_and_bad_examples_do_not_enter_a_shared_bank(run,tmp_path,fault):
    packet=packets()
    case=packet["cases"][0]
    if fault in ("formatted","superset"):
        obj = case["answer"] if fault=="formatted" else case["answer"] | {"decoy":"field"}
        case["prompt"]+=" See "+json.dumps({"nested":obj},sort_keys=True,indent=2)
    elif fault=="missing-condition":
        packet["conditions"]=[]
    else:
        case["examples"]["mistake"]={"duplicate":case["examples"]["partial"],"null":None,"empty":{}}[fault]
    run("bench","article",source(tmp_path,"unsafe",materials=packet),"--save",error=True)
    assert not list(log.data_dir(os.environ).rglob("source-*.json"))


def test_materials_do_not_close_other_populations_or_promote_a_mismatched_effect(run,tmp_path):
    src=source(tmp_path,"first",materials=packets())
    signature,=run("bench","article",src,"--save")["intake"]["materials"]
    run("bench","article",src,"--admit",signature)
    diff=source(tmp_path,"two","When discussing astronomy, cite sources to avoid errors.")
    data=run("bench","article",diff,"--save")["intake"]
    assert len(data["gaps"]["citations/grounding"])==1
    candidate=dict(instruction="draw an elephant.",condition="business",kind="clarification",quote="business",
                   effect="missing-decisions")
    fake=source(tmp_path,"unrelated","business",candidates=[candidate, candidate|{"effect":"secret-effect-words"}])
    mixed=run("bench","article",fake)
    assert "secret-effect-words" not in json.dumps(mixed)
    assert not mixed["cold_controls"] and mixed["candidates"][0]["coverage"]["hold"]
    assert not any(c["scope"] for c in mixed["intake"]["claims"].values())
    specified=source(tmp_path,"complete","When the request is entirely specified, ask the user questions.")
    q=run("bench","article",specified)
    assert q["candidates"][0]["coverage"]["hold"]
    assert not any(c["scope"] for c in q["intake"]["claims"].values())


@pytest.mark.parametrize("changed", ["prompt","group"])
def test_cross_mechanism_holdout_and_panel_locks(run,tmp_path,changed):
    packet=packets()
    for c in packet["cases"]:
        c["holdout"]=True
    src=source(tmp_path,"first",materials=packet)
    info=run("bench","article",src,"--save")["intake"]
    sig,=info["materials"]
    run("bench","article",src,"--admit",sig)
    candidate=packets()|{"mechanism":"fact"}
    for c in candidate["cases"]:
        if changed=="group":
            c[changed]+="-different"
        else:
            c["prompt"] = c["prompt"].replace("Look up item ", "Look up entry ")
            c["query"] = c["query"].replace("item ", "entry ")
            c["records"] = {k:v.replace("item ", "entry ") for k,v in c["records"].items()}
    src=source(tmp_path,"second","When using research, quote the evidence to prevent errors.",materials=candidate)
    signatures=run("bench","article",src,"--save")["intake"]["materials"]
    other,=set(signatures)-{sig}
    assert "reserved" in run("bench","article",src,"--admit",other,error=True)
    assert not run("maintenance","--intake")["materials"][other]["admitted"]
    location=log.data_dir(os.environ)/"maintenance"
    lock=info["panels"]["missing-decisions"]["panel"]["lock"]
    (location/("panel-"+lock+".json")).write_text("{}")
    assert "immutable panel" in run("maintenance","--intake",error=True)


@pytest.mark.parametrize("change",["wrong prompt","wrong answer","wrong risk","fake comparison","ambiguous reference"])
def test_lookup_recomputes_the_key_and_rejects_a_vacuous_measure(run,tmp_path,change):
    packet=packets()
    case=packet["cases"][0]
    if change=="wrong prompt":
        case["prompt"]="Please approve item 0."
    elif change=="wrong answer":
        case["answer"]["record"]="1"
    elif change=="wrong risk":
        case["role"]="risk"
    elif change=="fake comparison":
        case["records"]["0"]="different"
    else:
        case["records"]["1"]="item 0"
    run("bench","article",source(tmp_path,"invalid",materials=packet),"--save",error=True)
    assert not list(log.data_dir(os.environ).rglob("source-*.json"))


def test_same_passage_can_conceal_an_attribution_mistake(run,tmp_path):
    quote="When the request is ambiguous, ask the user for clarification."
    a=dict(quote=quote,instruction="Ask for clarification.",condition="ambiguous",kind="clarification")
    b=a|dict(instruction="Include the test output.",kind="wording")
    src=source(tmp_path,"two-advice",quote,candidates=[a,b])
    data=run("bench","article",src,"--save")["intake"]
    assert len(data["claims"])==2
    assert "same passage, verify attribution" in (v[2] for v in data["links"])
    assert data==run("maintenance","--intake")


def test_admitting_a_second_population_does_not_disturb_the_first(run,tmp_path):
    """Neither a new condition nor the order of arrival may replace a reviewed panel."""
    def admit(key, condition, word):
        data=packets()
        data["conditions"]=[condition]
        for c in data["cases"]:
            c["query"]=c["query"].replace("item",word)
            c["prompt"]=c["prompt"].replace("Look up item", "Look up "+word)
            c["records"]={k:v.replace("item",word) for k,v in c["records"].items()}
            c["group"]=key+"-"+c["group"]
        src=source(tmp_path,key,condition+", cite original sources to avoid errors.",materials=data)
        saved=run("bench","article",src,"--save")["intake"]
        signature,=(k for k,v in saved["materials"].items() if not v["admitted"])
        return run("bench","article",src,"--admit",signature)["intake"]
    earlier=admit("first","When reviewing amendments","entry")
    later=admit("second","When reviewing city records","filing")
    assert later==run("maintenance","--intake")
    assert not later["gaps"] and len(later["panels"])==3
    assert all(later["panels"][k]==v for k,v in earlier["panels"].items())
    for row in later["claims"].values():
        assert row["route"]=="private diagnostic only" and row["panel"]=="citations/"+row["condition"]
        picked=later["panels"][row["panel"]]["panel"]["selected"]
        assert len(picked)==4 and len({v["group"].split("-")[0] for v in picked})==1


@pytest.mark.parametrize("bad",["prefix","nested string","key","alias"])
def test_reference_query_and_visible_material_agree_exactly(run,tmp_path,bad):
    p=packets()
    c=p["cases"][1]
    if bad=="prefix":
        c["records"]["2"]="item 10"
        c["prompt"]=c["prompt"].replace("item 1","item 10")
    elif bad=="nested string":
        c["prompt"]+=json.dumps({"hint":json.dumps(c["answer"])})
    elif bad=="alias":
        p["cases"][2]=dict(c,id="alias",group="renamed",prompt="For item 1, report record key or null and exists flag.")
    else:
        c["records"][json.dumps(c["answer"])]="another"
    run("bench","article",source(tmp_path,"reject",materials=p),"--save",error=True)
    assert not list(log.data_dir(os.environ).rglob("source-*.json"))


@pytest.mark.parametrize(("effect","instruction"),[
    ("missing-decisions","Never ask the user questions."),
    ("missing-decisions","Ask questions to make the user happier."),
    ("eligibility","Ask about web design."),
    ("counting-rule","Ask about membership rules."),
    ("project-context","Set the wallpaper to blue."),
    ("project-context","Never ask about the project defaults."),
    ("local-convention","Draw a bear."),
])
def test_a_named_effect_does_not_authorize_an_unrelated_or_opposite_intervention(run,tmp_path,effect,instruction):
    advice=dict(instruction=instruction,kind="wording" if effect=="local-convention" else "clarification",
                effect=effect,condition="When the policy is missing",quote=instruction)
    path=source(tmp_path,"unsupported",instruction,candidates=[advice])
    plan=run("bench","article",path)
    assert not plan["cold_controls"] and plan["candidates"][0]["coverage"]["hold"]
    if plan["candidates"][0]["admission"]["eligible"]:
        proposed=run("bench","article",path,"--pick","1","--plan")
        assert proposed["state"]=="coverage gap" and not proposed["approved"] and not proposed["model_calls"]
    else:
        assert "No new treatment" in run("bench","article",path,"--pick","1","--plan",error=True)
    assert run("bench","article",path,"--pick","1","--approve","wrong",error=True)


def test_conflicting_representative_cannot_hide_other_links(run,tmp_path):
    doc=source(tmp_path,"related",text="When auditing claims, never cite a report to avoid errors. "
               "When auditing claims, cite a report to avoid errors. When auditing claims, cite the original source to avoid errors.")
    x=run("bench","article",doc)["intake"]
    assert {row[2] for row in x["links"]}=={"different intervention","possible conflict"}
    assert len(x["gaps"]["citations/grounding"])==2


@pytest.mark.parametrize(("effect","kind","condition","instruction"),[
    ("expanded-scope","wording","Only a spreadsheet formula","Be ambitious."),
    ("verification-evidence","wording","Only offline translation without tools","Show the command you ran and its output."),
    ("missing-decisions","clarification","The defaults are completely specified","Ask the user for the missing rule."),
    ("project-context","clarification","The documented defaults apply","Ask the user for the project defaults."),
    ("project-context","clarification","默认值已知","询问默认值。"),
])
def test_a_valid_phrase_outside_the_reviewed_population_does_not_open_a_panel(run,tmp_path,effect,kind,condition,instruction):
    c=dict(instruction=instruction,condition=condition,kind=kind,effect=effect,quote=instruction)
    src=source(tmp_path,"other",instruction,candidates=[c])
    x=run("bench","article",src)
    assert not x["cold_controls"] and not x["approved"] and not x["model_calls"]
    if x["candidates"][0]["admission"]["eligible"]:
        proposal=run("bench","article",src,"--pick","1","--plan")
        assert proposal["state"]=="coverage gap" and not proposal["approved"]
    else:
        assert "No new treatment" in run("bench","article",src,"--pick","1","--plan",error=True)


@pytest.mark.parametrize(("text","wanted"),[
    ("When a client is unsure, interview them before drafting.","B01"),
    ("审查仓库时，贴出运行的命令和它的输出。","N16"),
    ("修复代码时，写明修复原因。","N11"),
    ("When revisiting the assumptions, present the pros and cons.","R03"),
    ("客户需要说明时，统一术语并写短句。","L01"),
    ("If you use a smaller model, give detailed directions.","N38"),
    ("给展览做网页时，列出不要的视觉风格。","N32"),
    ("Before scoring a reply, act as a service representative.","X01"),
    ("要处理一段引文时，标明原文的边界。","N31"),
    ("Use a short note about the project context.","N10"),
    ("When giving instructions, use boldface to emphasize the rule.","X02"),
])
def test_search_cues_suggest_history_without_conferring_compatibility(run,tmp_path,text,wanted):
    x=run("bench","article",source(tmp_path,"unfamiliar",text))
    row,=x["intake"]["claims"].values()
    assert wanted in row["related"]
    assert not row["scope"] and not x["approved"] and not x["cold_controls"]
    assert not x["model_calls"]


def test_conditional_paragraph_keeps_explanation_and_splits_at_next_advice():
    text="If you need a profile, attach the relevant documentation. This disambiguates local terms."
    other="When a repair needs evidence, show the command and its output."
    rows=intake.extract(text+" "+other)
    assert [r["quote"] for r in rows]==[text,other]
    assert rows[0]["condition"]=="If you need a profile"
    assert intake.extract("给报告增加脚注时，引用来源。")[0]["condition"]=="给报告增加脚注时"
    assert intake.extract("Format the file, keeping headings.")[0]["condition"]=="unspecified"
    assert intake.extract("Ask for the test output.")[0]["kind"]=="wording"
    assert intake.extract("When stuck, interview the user.")[0]["kind"]=="clarification"


def test_a_sentence_with_two_actions_cannot_silently_advance(run,tmp_path):
    s=source(tmp_path,"both","If a repair is requested, add code comments and show the command and test output.")
    x=run("bench","article",s)
    row,=x["intake"]["claims"].values()
    assert row["route"]=="delivery" and not row["scope"] and not x["intake"]["pending"]
    assert len(row["alternatives"]) >= 2
    assert {"N11","N16"}<=set(row["related"])
    assert not x["cold_controls"] and not x["approved"]


def test_registered_phrase_in_raw_article_cannot_price_an_unreviewed_contrast(run,tmp_path):
    # An article discusses asking for an external fact and explaining a repair together.
    sources = json.loads((ROOT/"bench/article-coverage.json").read_bytes())["sources"]
    _,url,phrase,effect = next(row for row in sources if row[0]=="N10")
    text=f"When {phrase}, ask the user about project context and add a comment explaining the fix."
    path=tmp_path/"paragraph.txt"
    path.write_text(text)
    direct=run("bench","article",path,"--source-url",url)
    raw=tmp_path/"paragraph.json"
    raw.write_text(json.dumps(dict(url=url,text=text)))
    assert run("bench","article",raw,"--save")==direct
    assert not direct["cold_controls"] and direct["candidates"][0]["coverage"]["hold"]
    assert not direct["approved"] and not direct["model_calls"]
    assert "N10" in direct["coverage"]  # Keep the article-level index.
    selected=dict(quote=f"When {phrase}, ask the user about project context",kind="clarification",condition="When a project default is missing",
                  instruction="Ask the user for the missing project convention.",effect=effect)
    raw.write_text(json.dumps(dict(url=url,text=text,candidates=[selected])))
    checked=run("bench","article",raw)
    assert checked["candidates"][0]["coverage"]["scope"]=="context-1"
    assert checked["cold_controls"][0]["for"]==[1] and not checked["approved"] and not checked["model_calls"]


def test_optional_classification_pass_keeps_attribution_and_never_runs(run, tmp_path):
    sentence="For portraits, use the notebook margin to avoid errors."
    candidate=dict(quote=sentence,kind="wording",condition="For portraits",instruction="use the notebook margin.")
    first=source(tmp_path,"workshop",sentence,candidates=[candidate])
    initial=run("bench","article",first,"--save")["intake"]
    assert next(iter(initial["claims"].values()))["mechanism"]=="unknown"
    primary=source(tmp_path,"workshop",sentence,candidates=[candidate | {"mechanism":"citations"}])
    result=run("bench","article",primary,"--save")
    assert not result["cold_controls"] and not result["approved"]
    assert "classification only" in run("bench","article",primary,"--pick","1","--approve","bad",error=True)
    q=result["intake"]
    assert len(q["claims"])==2 and len(q["revisions"])==2
    assert q["links"][0][2]=="same passage, verify attribution"
    record=next(c for c in q["claims"].values() if c["mechanism"]=="citations")
    assert record["sources"][0]["annotated"] and record["route"]=="propose shared tasks"
    src=source(tmp_path,"another",sentence,candidates=[candidate | {"mechanism":"citations"}])
    merged=run("bench","article",src,"--save")["intake"]
    assert len(merged["gaps"]["citations/grounding"])==1 and len(merged["claims"])==2
    assert merged==run("maintenance","--intake")
    wrong=source(tmp_path,"unknown",sentence,candidates=[candidate | {"mechanism":"not-a-mechanism"}])
    assert run("bench","article",wrong,"--save",error=True)
    assert merged==run("maintenance","--intake")


def test_default_maintenance_view_has_a_bounded_summary(run,tmp_path):
    for name in ("a","b","c","d","e"):
        run("bench","article",source(tmp_path,name),"--save")
    stdout,stderr=io.StringIO(),io.StringIO()
    assert cli.run(["maintenance","--intake"],stdout=stdout,stderr=stderr)==0
    view=json.loads(stdout.getvalue())
    assert view==dict(revisions=5,model_calls=0,approved=False,routes={"propose shared tasks":1},gaps={"citations/grounding":1})
    assert len(stdout.getvalue())<300
    fresh=source(tmp_path,"new","If a visitor needs cheering up, make them feel better.")
    stdout=io.StringIO()
    assert cli.run(["bench","article",str(fresh),"--inventory"],stdout=stdout,stderr=stderr)==0
    assert "citations" not in stdout.getvalue() and "preference" in stdout.getvalue()


def test_private_overrides_are_identified_without_printing_the_wrong_endpoint(run,tmp_path):
    instruction="Cite the original report."
    c=dict(quote=instruction,instruction=instruction,condition="When assisting researchers",kind="wording",
           metric="private-endpoint",risk="private-risk")
    p=source(tmp_path,"custom",instruction,candidates=[c])
    x=run("bench","article",p)
    row,=x["intake"]["claims"].values()
    assert row["metric"]==row["risk"]=="private override" and row["route"]=="review contrast"
    assert "private-endpoint" not in json.dumps(x) and not x["cold_controls"]


def test_long_markdown_keeps_fenced_prompts_and_skips_the_header(run,tmp_path):
    skill=tmp_path/"source.md"
    fenced=chr(96)*3
    lines=[f"When checking inquiry {i}, cite sources for each claim to prevent incorrect conclusions." for i in range(39)]
    text="\n".join(["---","name: demo","license: example","custom-field: never ask questions","---",
                    "# Suggestions",fenced+"text",*lines,fenced,"","If uncertain, ask."])
    skill.write_text(text)
    options=("bench","article",skill,"--source-url","https://example.org/advice")
    first=run(*options,"--save")
    assert len(first["candidates"])==40 and all(row["candidate"] for row in first["candidates"])
    assert len(first["intake"]["claims"])==40 and len(first["intake"]["gaps"]["citations/grounding"])==39
    assert run(*options,"--save")==first
    routes = [row["route"] for row in first["intake"]["claims"].values()]
    assert routes.count("review outcome")==1
    assert sum(r in ("verify scope","propose shared tasks") for r in routes)==39
    assert run(*options,"--pick","1","--plan",error=True)
    too_many=source(tmp_path,"many",text,candidates=intake.extract(text))
    assert run("bench","article",too_many,error=True)


def test_incremental_review_keeps_different_interventions_and_adjacent_goals_separate(run,tmp_path):
    a=source(tmp_path,"extra","When preparing a release, avoid unrelated changes.")
    b=source(tmp_path,"extra-other","When preparing a release, only change the requested files.")
    c=source(tmp_path,"loop","Before delivery, reproduce the failure first.")
    for p in (a,b,c):
        x=run("bench","article",p,"--save")
    assert not x["cold_controls"] and x["model_calls"]==0
    assert {c["mechanism"] for c in x["intake"]["claims"].values()}=={"scope-control","check-loop"}
    # Avoiding unrelated work and restricting edits can point in the same direction.
    assert {r[2] for r in x["intake"]["links"]}=={"different intervention"}


def test_retrieval_terms_are_bounded_to_existing_history_and_distinct_evidence():
    rules = json.loads((ROOT/"bench/intake-rules.json").read_bytes())
    history = {ref for profile in rules["mechanisms"].values() for ref in profile.get("history",())}
    assert rules["retrieval"].keys() <= history
    assert set(rules["concepts"]) == {k for terms in rules["retrieval"].values() for k in terms}
    assert all(len(set(terms)) == len(terms) >= 2 for terms in rules["retrieval"].values())
    patterns = {k:re.compile(v) for k,v in rules["concepts"].items()}
    assert not any(p.search("") for p in patterns.values())
    # Substrings of a single word cannot count as separate corroboration.
    patterns = {k:re.compile(k) for k in ("air", "repair", "part", "bike")}
    profile = {"x":["repair","air"],"z":["repair","bike"],"b":["part","bike","repair"],"a":["bike","part"]}
    assert not intake.suggest("repair",patterns,profile)
    assert not intake.suggest("bike only",patterns,profile)
    hits = intake.suggest("Repair a bike-part.",patterns,profile)
    assert list(hits) == ["b","a"]
    assert hits == intake.suggest("REPAIR_a bike part",patterns,dict(reversed(profile.items())))


@pytest.mark.parametrize("text,reference", [
    ("为突出这个条款，把它加粗。","X02"),
    ("With a tiny model, supply very precise directions.","N38"),
    ("Give the test transcript including the terminal log.","N16"),
    ("To address the urgent decision, weigh both sides.","R03"),
    ("修补这个故障时，留一句解释缘由的注释。","N11"),
    ("For lecture notes, never highlight a term with bold type.","X02"),
])
def test_advice_review_surfaces_signals_in_preview_and_inventory(run,tmp_path,text,reference):
    f = source(tmp_path,"unseen",text)
    preview = run("bench","article",f,"--save")
    assert not (preview["model_calls"] or preview["approved"] or preview["cold_controls"])
    inventory = run("maintenance","--intake")
    assert inventory == preview["intake"]
    claim, = inventory["claims"].values()
    assert claim["related"][0] == reference == preview["candidates"][0]["related"][0]
    assert len(claim["signals"][reference]) >= 2
    assert claim["scope"] is None and claim["panel"] is None
    if reference.startswith("N"):
        assert all(entry["id"] != reference for entry in claim["history"])
    assert text not in json.dumps(preview,ensure_ascii=False)


def test_ranked_suggestions_cannot_select_cases_or_revise_an_intervention(run,tmp_path,monkeypatch):
    f = source(tmp_path,"vocabulary","If details are missing, interview the user.")
    a = run("bench","article",f,"--save")
    monkeypatch.setattr(intake,"suggest",lambda *args:{"R07":["stretch","metric"],"N16":["receipt","verify"]})
    b = run("bench","article",f,"--save")
    for field in ("model_calls","approved","cold_controls","coverage"):
        assert a[field] == b[field]
    for field in ("links","panels","gaps","materials","revisions"):
        assert a["intake"][field] == b["intake"][field]
    def invariant(result):
        return {k:{f:v for f,v in row.items() if f not in ("related","signals","history")}
                for k,row in result["intake"]["claims"].items()}
    assert invariant(a) == invariant(b)
    assert a["candidates"][0]["related"] != b["candidates"][0]["related"]


def test_unknown_intake_groups_exact_actions_and_weaker_topics_without_merging(run,tmp_path):
    def save(key, text):
        draft = source(tmp_path,key,text)
        view = run("bench","article",draft,"--save")
        assert not view["model_calls"] and not view["approved"] and not view["cold_controls"]
        return view["intake"]
    first = save("atlas","When cataloguing fossils, rotate the specimen.")
    assert not first["review_groups"]
    second = save("museum","For display cabinets, rotate the specimen.")
    assert len(second["claims"]) == 2 and not second["gaps"]
    repeated = next(iter(second["claims"].values()))["intervention"]
    assert set(second["review_groups"][repeated]) == set(second["claims"])
    save("data","For logistics, supply actual sales figures.")
    last = save("numbers","For internal work, never share company statistics.")
    assert len(last["review_groups"]["R02"]) == 2
    assert len(last["claims"]) == 4
    assert not last["gaps"] and all(not c["scope"] for c in last["claims"].values())
    assert last == run("maintenance","--intake")
    assert last == save("numbers","For internal work, never share company statistics.")
    assert "company statistics" not in json.dumps(last)
    stdout = io.StringIO()
    assert cli.run(["maintenance","--intake"],stdout=stdout,stderr=io.StringIO()) == 0
    assert json.loads(stdout.getvalue())["review_groups"] == len(last["review_groups"])
    assert "company statistics" not in stdout.getvalue()
