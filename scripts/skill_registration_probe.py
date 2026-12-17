"""Offline startup checks only. See docs/bench.md#archived-host-probes for the capture code."""
from collections import defaultdict
from briefbench.errors import require

def replay(packet):
    """The historical tool-availability contrast and the effort contrast have different controls."""
    availability = isinstance(packet,list)
    groups = defaultdict(dict)
    for r in packet if availability else packet["receipts"]:
        key = ((r["stratum"],r["starter_commit"],r["skill_sha256"],r["prompt_sha256"],r["host"]) if availability
               else (r["task"],r["starter"],r["guide_sha256"]))
        group = groups[key]
        require(r["state"] not in group, "Duplicate registration condition.")
        group[r["state"]] = (r["skills"],r["skill_tool"],r["usage"]) if availability else (r["registered"],r["effort"])
    expected = ({"healthy":(True,True,0),"faulty":(False,True,0),"standard":(False,False,0)} if availability else
                {"fault":(False,"low"),"repair-filename":(True,"low"),"raise-effort":(False,"high")})
    require(len(groups)==4 and all(g==expected for g in groups.values()) and
            (availability or packet["processed_tokens"]==0), "Check activation, usage and control identity.")
    return "tool availability" if availability else "effort"
