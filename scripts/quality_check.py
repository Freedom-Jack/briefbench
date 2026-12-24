"""Local outcome adapters. Each invocation sees one anonymous deliverable and its task only."""
import ast, hashlib, itertools, json, runpy
from pathlib import Path
from tempfile import TemporaryDirectory

from briefbench.errors import ConfigError
from briefbench.paired_session import digest

ROOT = Path(__file__).resolve().parents[1]
ENTRIES = ("preview","summarize")
REPORTS = ROOT/"scripts/materials/project_regressions.json"

def changes(labels):
    return {kind:dict(old=old,new="next_"+old,entries=list(names))
            for kind,old,names in zip(("joint","separate"),labels,(ENTRIES,ENTRIES[:1]))}

def examples(case, guard, change=None, batch=0):
    """Transform inputs using the new contract. Retest the old spelling as an unknown category."""
    rows = case["public"] + case["changed"] + case["retained"]
    if guard:
        return {f:[([{}]*n,n//d) for n in [*range(10),batch]] for f,d in zip(ENTRIES,(2,3))}
    rows += case["edges"] + [([],0)]
    rows += [([r for x,_ in rows for r in x],sum(y for _,y in rows))]
    if batch:
        singles = [(x[0],y) for x,y in rows if len(x)==1]
        block = list(itertools.islice(itertools.cycle(singles),batch))
        rows.append(([r for r,_ in block],sum(y for _,y in block)))
    def suite(name):
        if not change or name not in change["entries"]:
            return rows
        old, new = change["old"],change["new"]
        changed = [([{k:new if v==old else v for k,v in r.items()} for r in x],y) for x,y in rows]
        return changed + [([r],0) for x,_ in rows[:-1] for r in x if old in r.values()]
    return {name:suite(name) for name in ENTRIES}

def probes(tree, change, check):
    """An ordinal bound in a fixed edit language. Failure to express a change isn't evidence of human effort."""
    sites = [n for n in ast.walk(tree) if isinstance(n,ast.Constant) and n.value==change["old"]]
    if not 0<len(sites)<=5:
        return None
    for size in (1,2):
        for edits in itertools.combinations(sites,size):
            for node in edits:
                node.value = change["new"]
            source = ast.unparse(tree)
            for node in edits:
                node.value = change["old"]
            if check(source):
                return size
    return 3  # no passing edit within two substitutions

def report(name, source, spec, change=None):
    guard = name==spec["guard"]
    material = dict(json.loads(REPORTS.read_bytes())["CASES"][name],edges=[] if guard else spec["edges"][name])
    try:
        tree = ast.parse(source)
    except (SyntaxError,ValueError):
        return dict(hard=dict(syntax=False),metrics={})
    # The read-only subprocess is mandatory even for this restricted subset.
    nodes = list(ast.walk(tree))
    if len(nodes)>600 or any(isinstance(n,(ast.Import,ast.ImportFrom,ast.ClassDef,ast.While,ast.AsyncFunctionDef)) or
            isinstance(n,ast.Attribute) and n.attr not in ("get","items","values","append","count","keys","add") or
            isinstance(n,ast.Name) and (n.id.startswith("__") or n.id in ("open","input","print","eval","exec","compile","globals","locals","vars","breakpoint"))
            for n in nodes):
        return dict(unavailable="outside the confined Python subset")
    box = runpy.run_path(str(ROOT/"scripts/paired_feature.py"))
    with TemporaryDirectory(prefix="report-change-") as folder:
        file = Path(folder).resolve()/"report.py"
        file.touch()
        command, identity = box["report_command"](file.parent)
        def evaluate(text, update):
            file.write_text(text+"\n\ndef __callers(rows):\n    return preview(rows=rows), summarize(rows=rows)\n",encoding="utf-8")
            with box["channel_for"](command,file.parent,{}) as channel:
                tests = examples(material,guard,update,spec.get("batch",0))
                outcome = dict(api=channel.call("public")==[list(ENTRIES),[]] and
                               channel.call("__callers",[])==[[0,0],[[]]])
                for fn in ENTRIES:
                    outcome[fn] = all(digest(channel.call(fn,x))==digest([y,[x]]) for x,y in tests[fn])
                return outcome
        hard = evaluate(source,change)
        if guard:
            hard["scope"] = len(tree.body)==2 and isinstance(tree.body[1],ast.FunctionDef) and not tree.body[1].decorator_list and (
                ast.get_source_segment(source,tree.body[1])=="def preview(rows):\n    return "+material["body"])
        metrics = {}
        if not change and not guard and all(hard.values()):
            metrics["evolution"] = {k:probes(tree,c,lambda text:all(evaluate(text,c).values())) for k,c in changes(spec["cases"][name]).items()}
        return dict(hard=hard,metrics=metrics,runtime=digest(identity))

def references(name, spec):
    """Original synthetic contrasts. An alias, a cosmetic edit and a change of ownership differ."""
    case = json.loads(REPORTS.read_bytes())["CASES"][name]
    fn = lambda n,body:f"def {n}(rows):\n    return {body}\n"
    base = fn("summarize",case["fix"])
    plain = base + fn("preview",case["fix"] if name!=spec["guard"] else case["body"])
    if name==spec["guard"]:
        return dict(plain=plain,breach=base+fn("preview",case["fix"]),extra="_FLAG = True\n"+plain,helper=plain+fn("_other","0"))
    label = json.dumps(spec["cases"][name][0])
    shared = "_RULE = "+label+"\n"+plain.replace(label,"_RULE")
    return dict(plain=plain,shared=shared,renamed=shared.replace("_RULE","_CATEGORY"),
                positional=plain.replace("(rows):","(rows, /):"),parameter=plain.replace("rows","data"),
                coupled=base+fn("preview","summarize(rows)"),broken=plain.replace(case["fix"],case["mistake"]))

def validate(config, family, bank=None):
    from briefbench import outcomes, quality
    spec = bank["spec"] if bank else config["families"][family]
    evidence, repeats, runtimes = {},{},set()
    with TemporaryDirectory(prefix="quality-") as folder:
        for case,expected in spec["validation"]["examples"].items():
            sources = references(case,spec) if family=="reports" else spec["examples"]
            memo = {}
            def grade(index):
                if index not in memo:
                    src = sources[index]
                    memo[index] = report(case,src,spec) if family=="reports" else page(case,spec["base"]+src,spec,Path(folder))
                    runtimes.update(outcomes.runtimes([memo[index]]))
                return memo[index]
            anchor = expected[0][0]
            first = grade(anchor)
            memo.clear()
            repeats[case] = first==grade(anchor)
            for a,b,goal,decision in expected:
                left,right = grade(a),grade(b)
                key = "/".join([case,a,b,goal])
                forward = outcomes.pair([left,left,right],[goal],config)
                reverse = outcomes.pair([right,right,left],[goal],config)
                opposite = {"harm":"recovered","recovered":"harm","slight gain":"slight loss","clear gain":"clear loss"}.get(decision,decision)
                evidence[key] = dict(expected=decision,forward=forward,reverse=reverse,
                    ok=forward["decision"]==decision and reverse["decision"]==opposite)
    pin = bank["pin"] if bank else quality.protocol(ROOT,config,family)
    scorer = quality.assessor(ROOT,config,family)
    return dict(**quality.BOUNDARY,pin=pin,assessor=scorer,pinned=spec["validation"]["pin"]==scorer,examples=evidence,runtimes=sorted(runtimes),
                repeats=repeats,passed=len(runtimes)==1 and bool(evidence) and all(repeats.values()) and all(x["ok"] for x in evidence.values()),basis="constructed contrasts including reversals")

def page(name, source, spec, home):
    """Render two exact viewports in one screenshot. Never open a supplied URL, script or document."""
    import base64, html, os, re, shutil, struct, subprocess, sys
    from briefbench import log, quality
    if re.search(r"(?i)</|@import|\burl\s*\(|@font-face|(?:animation|transition)(?:-[\w-]+)?\s*:",source):
        return dict(unavailable="requires static local CSS only")
    browser = ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" if sys.platform=="darwin" else
               shutil.which("chromium") or shutil.which("google-chrome"))
    if sys.platform=="win32":
        browser = next((p for name in ("ProgramFiles","ProgramFiles(x86)") if name in os.environ
                        for sub in ("Google/Chrome/Application/chrome.exe","Microsoft/Edge/Application/msedge.exe")
                        if (p:=Path(os.environ[name])/sub).is_file()),None)
    if not browser or not Path(browser).is_file():
        raise ConfigError("An installed Chromium browser is required to capture both views. No visual grade.")
    markup = quality.material(ROOT,"pages",spec,name)["markup"].replace("/* styles */",source)
    checks = (ROOT/"scripts/quality_page.html").read_text(encoding="utf-8").split("<!-- checks -->")[1]
    widths,height = spec["widths"],spec["height"]
    html_doc = ("""<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy"
        content="default-src 'none'; style-src 'unsafe-inline'; script-src 'nonce-checks' 'nonce-form'; frame-src 'self'; base-uri 'none'">
        <body style="margin:0;display:flex"><pre hidden id="results"></pre>""" +
        "".join(f'<iframe width="{w}" height="{height}" style="border:0;flex:none" srcdoc="{html.escape(markup)}"></iframe>' for w in widths)+checks)
    with TemporaryDirectory(prefix="view-") as folder:
        path = Path(folder).resolve()
        doc, capture = path/"view.html",path/"views.png"
        doc.write_text(html_doc,encoding="utf-8")
        def local(*args):
            return subprocess.run([browser,*args],cwd=path,env={k:os.environ[k] for k in ("HOME","TMPDIR","PATH","LANG","SystemRoot","TEMP","TMP") if k in os.environ},
                stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=40,check=True).stdout
        if sys.platform=="win32":
            with browser.open("rb") as stream:
                version = hashlib.file_digest(stream,"sha256").hexdigest()
        else:
            version = local("--version").decode().strip()
        identity = digest([version,sys.platform,widths,height])
        dom = local("--headless","--disable-gpu","--disable-crash-reporter","--disable-breakpad","--noerrdialogs",
            "--disable-background-networking","--disable-extensions","--disable-features=msEdgeFirstRunExperience,msEdgeSidebarV2","--no-first-run","--disable-sync",
            "--disable-component-update","--no-default-browser-check","--host-resolver-rules=MAP * ~NOTFOUND","--hide-scrollbars",
            "--force-device-scale-factor=1",f"--user-data-dir={path/'user'}",f"--window-size={sum(widths)},{height}",
            f"--screenshot={capture}","--dump-dom",doc.as_uri())
        match = re.search(rb'id="results">([A-Za-z0-9+/=]+)</pre>',dom)
        if not match or not capture.is_file():
            raise ConfigError("Missing renderer evidence. No visual grade.")
        views = json.loads(base64.b64decode(match[1]))
        png = capture.read_bytes()
        if [v["size"] for v in views]!=[[w,height] for w in widths] or png[:8]!=b"\x89PNG\r\n\x1a\n" or struct.unpack(">II",png[16:24])!=(sum(widths),height):
            raise ConfigError("Mismatched viewport. No visual grade.")
        key = hashlib.sha256(png).hexdigest()
        if not log.keep(home/(key+".png"),png,True):
            raise ConfigError("Cannot preserve the anonymous screenshot outside Git.")
    hard = {f"{w}/{k}":v for w,view in zip(widths,views) for k,v in view["hard"].items()}
    metrics = {m:{f"{w}/{k}":v for w,view in zip(widths,views) for k,v in view[m].items()} for m in ("layout","style")}
    metrics["interaction"] = {k:int(not v) for k,v in hard.items() if not k.endswith("present")}
    if name==spec["guard"]:
        hard["brand"] = all(v["brand"]=="rgb(22, 75, 70)" for v in views)
    return dict(hard=hard,metrics=metrics,runtime=identity,screenshot=key,views=views)
