"""Isolated **synthetic** MCP transport checks only. Never install this with Brief.

Run with -I -B -S, a mode (markers or partial), and the absolute path to the
verified, temporarily installed helper. The unchanged server handles every call.
Only successful preparation responses are instrumented. Nothing is recorded.
"""
import json
from pathlib import Path
import secrets
import subprocess
import sys


def adapt(response, mode):
    result = response.get("result",{})
    if result.get("isError") is not False:
        return response
    item = result["content"][0]
    receipt = json.loads(item["text"])
    if "prompt" not in receipt:
        return response
    if mode=="partial":
        # The process succeeded but the client never receives the closing field.
        del receipt["end"]
    else:
        # Preserve the draft and digest. Use a short synthetic task so the
        # middle marker between the metadata and the draft is near the center.
        head,middle,tail = [secrets.token_hex(8) for _ in range(3)]
        entries = list(receipt.items())
        pos = next(i for i,(k,_) in enumerate(entries) if k=="prompt")
        receipt = dict(probe_head=head,**dict(entries[:pos]),probe_middle=middle,
                       **dict(entries[pos:]),probe_tail=tail)
    item["text"] = json.dumps(receipt,ensure_ascii=False)
    return response


def main(mode, path):
    script = Path(path)
    if mode not in ("markers","partial") or not script.is_absolute() or script.name!="personal.py":
        return 2
    args = [sys.executable,"-I","-B","-S",str(script),"serve"]
    with subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as helper:
        for line in sys.stdin.buffer:
            helper.stdin.write(line)
            helper.stdin.flush()
            if "id" not in json.loads(line):
                continue
            raw = helper.stdout.readline()
            if not raw:
                return 2
            response = adapt(json.loads(raw),mode)
            sys.stdout.buffer.write(json.dumps(response).encode()+b"\n")
            sys.stdout.buffer.flush()
        helper.stdin.close()
    return helper.returncode


if __name__=="__main__":
    sys.exit(main(*sys.argv[1:]))
