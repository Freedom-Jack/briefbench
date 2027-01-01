"""Offline design probes for the research note. No agent CLI or network.

For the self-contained toy contract, run without arguments. Supply --repo
pointing to the trusted BriefBench checkout to exercise its recorded grader.
Original tasks and histories are never modified. Requires Python 3.15.
"""
import argparse
import itertools
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

def quotation():
    # Applicable only for same account, same term, both signatures, active.
    # A newer proposal is informational. Price can rise or fall.
    base = 21600
    def expected(bits, higher, draft):
        return (22800 if higher else 19440) if bits == (1, 1, 1, 1, 1) else base

    def strategies(bits, higher, draft):
        offer = 22800 if higher else 19440
        a, t, b, s, valid = bits
        prices = {f"ignore_{i}": offer if all(bits[:i]+bits[i+1:]) else base
                  for i in range(5)}
        prices.update(always_base=base, always_contract=offer,
                      one_signature=offer if a and t and (b or s) and valid else base,
                      latest_mail=18900 if draft else (offer if all(bits) else base),
                      lowest_unconditional=min(offer, base))
        return prices

    def extra(bits, higher, draft):
        # A separate, plausible rule not used to pick the six tests.
        return min(21600, 22800 if higher else 19440) if all(bits) else 21600

    universe = list(itertools.product(itertools.product((1, 0), repeat=5), (False, True), (True, False)))
    panel = [r for r in universe if r[0].count(0) <= 1 and not r[1] and r[2]]
    expanded = panel + [((1,)*5, True, True), ((1,)*5, False, False)]
    def kills(rows):
        return sorted({name for r in rows for name,y in strategies(*r).items() if y!=expected(*r)})
    assert len(universe)==128 and len(panel)==6 and len(expanded)==8
    assert len(kills(panel))==10 and all(len(kills([r for r in panel if r!=a]))<10 for a in panel)
    assert all(expected(*r)==extra(*r) for r in panel)
    assert sum(expected(*r)!=extra(*r) for r in expanded)==1
    assert all(expected(b,h,False)==expected(b,h,True) for b,h,_ in universe)
    assert sum(expected(*r)==base for r in universe)==124
    return {"combinations":len(universe),"constant_base_hits":124,
            "applicable_exceptions":4,"tests_compact":len(panel),
            "known_errors_detected":kills(panel),"extra_error_caught_by_six":False,
            "extra_error_caught_by_eight":True,"irrelevant_mail_pairs":64}

# Synthetic planning task with a fully visible business objective.
def scheduling():
    # Job, hours, last day, service credit, prerequisite completed on a prior day.
    jobs = [('A',3,1,5,''),('B',2,1,6,''),('C',4,2,10,''),('D',3,2,12,'A'),
            ('E',2,3,8,'B'),('F',4,3,13,'D'),('G',3,3,10,'C'),('H',2,2,6,''),('I',1,3,3,'')]
    def enumerate_plans(hours):
        winners = []
        top, valid = -1,0
        for days in itertools.product(*(range(j[2]+1) for j in jobs)):
            order=dict(zip((j[0] for j in jobs),days))
            if not order['B'] or any(order[k] and p and not 0<order[p]<order[k] for k,_,_,_,p in jobs):
                continue
            if any(sum(h for k,h,_,_,_ in jobs if order[k]==day)>limit for day,limit in enumerate(hours,1)):
                continue
            val=sum(v for k,_,_,v,_ in jobs if order[k])
            valid+=1
            if val>top:
                top,winners=val,[]
            if val==top:
                winners.append(' / '.join(''.join(k for k,d in order.items() if d==day) or '-' for day in range(1,4)))
        return {'feasible':valid,'best':top,'optimal_plans':winners}
    # Independent recurrence over daily subsets, used as an arithmetic cross-check.
    def daily(hours):
        by_day={frozenset():(1,0)}
        for day, capacity in enumerate(hours,1):
            after={}
            for done,(ways,earned) in by_day.items():
                take=[j for j in jobs if j[0] not in done and day<=j[2] and (not j[4] or j[4] in done)]
                for n in range(len(take)+1):
                    for subset in itertools.combinations(take,n):
                        if sum(j[1] for j in subset)>capacity:continue
                        new=done.union(j[0] for j in subset)
                        if 'B' not in new:continue
                        value=earned+sum(j[3] for j in subset)
                        old,prior=after.get(new,(0,value))
                        assert value==prior
                        after[new]=(old+ways,value)
            by_day=after
        return sum(n for n,v in by_day.values()),max(v for n,v in by_day.values())
    result={}
    for hrs in [(5,5,5),(5,4,5),(6,5,5)]:
        row=enumerate_plans(hrs)
        assert daily(hrs)==(row['feasible'],row['best'])
        result['-'.join(map(str,hrs))]=row
    return result

def journal(repo):
    mod = runpy.run_path(str(repo/'scripts/materials/integration_public.py'))['base']
    # This is a public development fixture. No private answer or worker code.
    fixture, key, _ = mod.generate("accounting",1124001,1)
    ref = mod.files('accounting', reference=True)
    src = ref['worklog/accounting.py']
    condition = 'if old is None or entry["sequence"] >= old["sequence"]:'
    assert src.count(condition)==1
    alternate = src[:src.index('    latest =')] + '''    latest = {}
    for entry in sorted(map(normalize, rows), key=lambda e: e["sequence"]):
        latest[entry["id"]] = entry
''' + src[src.index('    return '):]
    rec = ref['worklog/records.py']
    def altered(path, text):
        assert text!=ref[path]
        return ref | {path:text}
    variants = {
        "reference":ref,
        "alternate_stable_sort":altered('worklog/accounting.py',alternate),
        "wrong_first_at_tie":altered('worklog/accounting.py',src.replace('>=','>')),
        "wrong_skip_missing_update":altered('worklog/accounting.py',
                src.replace(condition, 'if old is None or (entry["tokens"] is not None and entry["sequence"] >= old["sequence"]):')),
        "wrong_separate_id_spaces":altered('worklog/records.py',
                rec.replace('"id": identity,','"id": (("new:" if "execution_id" in row else "old:") + identity),')),
    }
    expected = {"executions":1,"known_tokens":0,"unknown_executions":1}
    legacy = {"id":"sample","tokens":8}
    cases = {
        "joint":([legacy,{"execution_id":"sample","sequence":1,"usage":None}], expected),
        "missing":([legacy,{"id":"sample","sequence":1,"tokens":None}], expected),
        "identity":([legacy,{"execution_id":"sample","sequence":1,"usage":
            {"input":4,"output":1,"cache_read":0,"cache_write":0}}], expected | {"known_tokens":5,"unknown_executions":0}),
    }
    out = {}
    with tempfile.TemporaryDirectory(prefix="brief-standalone-") as sandbox:
        temp = Path(sandbox)
        keypath = temp/'key.json'
        keypath.write_text(json.dumps(key), encoding='ascii')
        for name, patch in variants.items():
            root = temp/name
            for path, contents in (fixture|patch).items():
                target=root/path
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(contents.encode())
            result=mod.run_probe(keypath, root, capture_output=True, text=True)
            if result.returncode and "AssertionError" not in result.stderr:
                raise RuntimeError(result.stderr)
            row={"current_grader":result.returncode==0}
            for label,(records,want) in cases.items():
                doc=temp/'newinput.json'
                doc.write_text(json.dumps(records),encoding='ascii')
                call=subprocess.run([sys.executable,'-B','-m','worklog','report',str(doc)],cwd=root,
                                    capture_output=True,text=True,check=True,timeout=10)
                value=json.loads(call.stdout)
                row[label]=value==want
                if label=='joint':
                    row["joint_result"]=value
            out[name]=row
    assert all(out[k]["current_grader"]==(k!="wrong_first_at_tie") for k in variants)
    assert all(all(out[k][x] for x in cases) for k in ("reference","alternate_stable_sort"))
    assert [out["wrong_skip_missing_update"][s] for s in cases]==[False,False,True]
    assert [out["wrong_separate_id_spaces"][s] for s in cases]==[False,True,False]
    return {"original_batches":1+len(mod.fixture['accounting_checks']),"observations":out}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path)
    args=p.parse_args()
    result={"quotation":quotation(),"scheduling":scheduling()}
    if args.repo:
        result["journal"]=journal(args.repo.resolve())
    print(json.dumps(result,indent=2))
