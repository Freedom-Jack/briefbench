"""Blind return for independent article review. No product imports, source selection or semantic grader."""
from hashlib import sha256
import json
import re


def pin(value):
    return sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def require(valid):
    if not valid:
        raise ValueError("Check the blinded roster, source, first reading and final no-call summary.")


def stamp(value):
    require(isinstance(value,str) and re.fullmatch("[0-9a-f]{64}",value))
    return value


def picks(values, keys):
    require(isinstance(values,list) and all(isinstance(i,str) and i in keys for i in values)
            and len(set(values))==len(values))
    return list(values)


def phase(data, text, *, first):
    """Copy only allowed codes, hashes and verified offsets. Never publish host strings or questions."""
    require("scope" not in data)
    rows = data["picks"]
    require(isinstance(rows,dict) and set(rows)=={str(i+1) for i in range(len(rows))})
    safe = {}
    for k,d in rows.items():
        origin,stage = d["origin"],d["stage"]
        require((origin in ("shown","taught") and stage in ("check","weigh","design","stop","park","outside"))
                or (origin in ("task","new","opposed","background") and stage==origin)
                or (origin=="unclear" and stage in ("unclear","check","stop")))
        require((stage=="outside")==bool(origin in ("taught","shown") and d.get("category") in ("requirement","workflow")))
        found = d["finding"]
        if "gap" in d:
            require(origin in ("shown","taught") and stage in ("park","check")
                    and d["gap"] in ("transfer","resources","adoption","authority"))
        require(type(found) is bool and (not first or not found) and (stage!="park" or found or "gap" in d))
        spans = d["spans"]
        require(isinstance(spans,list) and 0<len(spans)<=17)
        for span in spans:
            require(isinstance(span,list) and len(span)==2 and all(type(x) is int for x in span)
                    and 0<=span[0]<span[1]<=len(text))
        safe[k] = dict(origin=origin,stage=stage,finding=found,spans=spans,pin=stamp(d["pin"]))
        if "category" in d:
            require(d["category"] in ("expression","method","available","runtime","requirement","workflow"))
            safe[k]["category"] = d["category"]
        if "gap" in d:
            safe[k]["gap"] = d["gap"]
    ranked = picks(data["shortlist"],safe)
    require(all(safe[i]["origin"] in ("taught","shown","unclear") and safe[i]["stage"]!="outside" for i in ranked))
    return dict(intent=stamp(data["intent"]),shortlist=ranked,picks=safe)


def capture(url, original, seal, summary):
    """Relate two actual product outputs to one supplied full source, independently of any reference."""
    require(set(original)=={"url","text"} and original["url"]==url)
    text = original["text"]
    require(isinstance(text,str) and text.strip())
    for record in (seal,summary):
        require(record["approved"] is False and type(record["model_calls"]) is int and record["model_calls"]==0)
    review = summary["source_review"]
    require(seal["source"]==review["source"]==pin([url,text]) and review["unassigned"]==[]
            and review["initial"]==stamp(seal["sealed"]) and "independent" not in review
            and "results" not in summary)
    before = phase(seal["filtering"],text,first=True)
    require(len(before["picks"])==seal["decisions"])
    after = phase(review["filtering"],text,first=False)
    keys = after["picks"]
    # Include all dispositions, even ones that the host chose not to discuss.
    groups = {g:picks([i for v in summary[g].values() for i in v],keys) for g in ("closed","held")}
    groups["open"] = picks(list(summary["questions"]),keys)
    require(sorted(sum(groups.values(),[]))==sorted(keys))
    for field in ("preview_picks","prepare_picks"):
        groups[field] = picks(summary[field],groups["open"])
    for k,d in keys.items():
        if "gap" in d:
            require(k in groups["held" if d["stage"]=="park" else "open"]
                    and k not in groups["preview_picks"] and k not in groups["prepare_picks"])
    return dict(source=seal["source"],body=pin(" ".join(text.split())),sealed=seal["sealed"],
                revision=stamp(summary["revision"]),lock=stamp(summary["lock"]),first=before,final=after,**groups)


def bundle(roster, readings, commitment):
    """roster maps public IDs to URLs. Supply (original, seal, summary) or None for every ID."""
    require(isinstance(roster,dict) and roster and roster.keys()==readings.keys()
            and all(re.fullmatch("[A-Za-z][0-9]{2,5}",k) and isinstance(v,str) and v for k,v in roster.items())
            and len({v.split("#")[0].rstrip("/") for v in roster.values()})==len(roster))
    out, seen = {},set()
    for k,url in roster.items():
        record = readings[k]
        if record is None:
            out[k] = None
            continue
        row = capture(url,*record)
        require(row["body"] not in seen)
        seen.add(row["body"])
        out[k] = row
    packet = dict(format="filter-review/1",roster=pin(roster),commitment=stamp(commitment),articles=out,
                  missing=[k for k in sorted(out) if out[k] is None])
    return dict(packet,fingerprint=pin(packet))
