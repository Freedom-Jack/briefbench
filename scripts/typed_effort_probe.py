"""Read native request-level effort and metering for a controlled interactive CLI session."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import re
import select
import signal
import struct
import subprocess
import tempfile
import threading
import time
import uuid

from briefbench import cli, experiment, log, paired_session, presets
from materials.desk_decisions import CASES
from bench import exclusive_bank

NAME = "native-typed-effort-334"
MODEL = "claude-opus-5-5"
KEYS = ("input_tokens", "output_tokens", "cache_read_tokens", "cache_creation_tokens")

def collector(events):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            packet = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            for r in packet.get("resourceLogs", []):
                for scope in r.get("scopeLogs", []):
                    for rec in scope.get("logRecords", []):
                        fields = {item["key"]:next(iter(item["value"].values()),None) for item in rec["attributes"]}
                        kind = str(fields.get("event.name", rec.get("body",{}).get("stringValue","")))
                        if kind.endswith("api_request") or kind.endswith("api_error"):
                            fields = {k:fields[k] for k in (*KEYS,"model","effort","query_source","duration_ms",
                                                            "session.id","event.sequence") if k in fields}
                            events.append({"event":kind,**fields})
            self.send_response(200)
            self.send_header("Content-Type","application/json")
            self.end_headers()
            self.wfile.write(b"{}")

        def log_message(self,*_):
            pass
    return HTTPServer(("127.0.0.1",0), Handler)

def drain(master, seconds):
    data = bytearray()
    end = time.monotonic()+seconds
    while time.monotonic()<end:
        if select.select([master],[],[],0.1)[0]:
            try:
                data.extend(os.read(master,65536))
            except OSError:
                break
    return bytes(data)

def transcript(session):
    paths=list((Path.home()/".claude/projects").glob("*/"+session+".jsonl"))
    if not paths:
        return []
    if len(paths)!=1:
        raise ValueError("Ambiguous local session.")
    messages=[]
    for line in paths[0].read_text(errors="replace").splitlines():
        try:
            r=json.loads(line)
        except ValueError:
            continue
        if r.get("type")=="assistant":
            m=r.get("message",{})
            text=" ".join(v.get("text","") for v in m.get("content",[]) if v.get("type")=="text")
            if text.strip():
                messages.append((m.get("id"),text.strip(),m.get("usage")))
    return messages

def run_session(home, workspace, exe, case, side, events, port, *, typed=False):
    import fcntl, pty, termios
    session=str(uuid.uuid4())
    folder=home/(case+"-"+side)
    if folder.exists():
        raise ValueError("This session already has a receipt or unfinished start.")
    folder.mkdir(mode=0o700)
    experiment.write_private(folder/"start.json",{"session":session,"case":case,"side":side})
    env=presets.agent_env(os.environ)
    env={k:v for k,v in env.items() if not k.startswith("OTEL_")}
    env.update(TERM="xterm-256color",COLORTERM="truecolor",CLAUDE_CODE_ENABLE_TELEMETRY="1",
               OTEL_LOGS_EXPORTER="otlp",OTEL_METRICS_EXPORTER="none",OTEL_TRACES_EXPORTER="none",
               OTEL_EXPORTER_OTLP_LOGS_PROTOCOL="http/json",OTEL_LOGS_EXPORT_INTERVAL="500",
               OTEL_EXPORTER_OTLP_LOGS_ENDPOINT=f"http://127.0.0.1:{port}/v1/logs",
               OTEL_LOG_USER_PROMPTS="0",OTEL_LOG_ASSISTANT_RESPONSES="0")
    master,slave=pty.openpty()
    fcntl.ioctl(slave,termios.TIOCSWINSZ,struct.pack("HHHH",45,140,0,0))
    command=[exe,"--model",MODEL,"--effort","medium","--tools","","--strict-mcp-config",
             "--setting-sources","project,local","--session-id",session]
    proc=subprocess.Popen(command,cwd=workspace,stdin=slave,stdout=slave,stderr=slave,env=env,start_new_session=True)
    os.close(slave)
    current=CASES[case]
    field,value=next(iter(current["answer"].items()))
    message=(current["prompt"]+" Here are the desk records. "+json.dumps(current["files"])+
             f" Return only the value of {field} in chat instead of writing a file.")
    turns=["Reply only with READY.",message+(" ultrathink" if side=="keyword" else ""),"Reply only with DONE."]
    replies=[]
    try:
        setup=drain(master,4)
        clean=re.sub(rb"\x1b\[[0-?]*[ -/]*[@-~]",b"",setup).lower()
        if b"trust" in clean and (b"folder" in clean or b"directory" in clean):
            os.write(master,b"\x1b[B");drain(master,.3);os.write(master,b"\r");drain(master,3)
        for i,text in enumerate(turns):
            before=len(events);prior={m[0] for m in transcript(session)}
            if typed and side=="keyword" and i==1:
                text=text.removesuffix(" ultrathink")
                os.write(master,text.encode());drain(master,1)
                preview=b""
                for char in " ultrathink":
                    os.write(master,char.encode())
                    preview+=drain(master,.09)
                preview+=drain(master,.6)
            else:
                os.write(master,text.encode());preview=drain(master,.7)
            os.write(master,b"\r")
            end=time.monotonic()+75; received=[]; requests=[]
            while time.monotonic()<end:
                drain(master,.35)
                received=[m for m in transcript(session) if m[0] not in prior]
                requests=[r for r in events[before:] if r.get("query_source")=="repl_main_thread"
                          and r["event"].endswith("api_request")]
                if received and requests:
                    break
            if received:
                mid,reply,usage=received[-1]
            else:
                mid,reply,usage=None,None,None
            record={"phase":i+1,"reply":reply,"message_id":mid,"usage":usage,"requests":requests,
                    "preview_recognized":b"Deeper" in preview and b"reasoning" in preview}
            experiment.write_private(folder/f"turn-{i+1}.json",record)
            if not usage or not (usage.get("output_tokens") or 0):
                raise ValueError("Missing receipt for a submitted terminal turn.")
            if len(requests)!=1 or requests[0].get("model")!=MODEL or not requests[0].get("effort"):
                raise ValueError("Missing unique request-level effective effort for this display.")
            expected="xhigh" if side=="keyword" and i==1 else "medium"
            if requests[0]["effort"]!=expected:
                raise ValueError("The host applied a different effective effort.")
            replies.append(record)
        return {"correct":str(value)==replies[1]["reply"].strip().strip('`').rstrip('.'),
                "efforts":[r["requests"][0]["effort"] for r in replies]}
    finally:
        try:
            os.write(master,b"\x03");drain(master,.3);os.write(master,b"\x03");drain(master,.4)
        except OSError:
            pass
        os.close(master)
        if proc.poll() is None:
            os.killpg(proc.pid,signal.SIGTERM)
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid,signal.SIGKILL)
                proc.wait()
        experiment.write_private(folder/"request-events.json",list(events))

def run(*, typed=False):
    if os.name != "posix":
        raise ValueError("The historical terminal probe requires a POSIX pseudo-terminal.")
    env=os.environ
    study=NAME+"-literal" if typed else NAME
    with exclusive_bank({"name":study}):
        _,exe=cli._ready("claude-code",env)
        home=log.data_dir(env)/"campaigns"/study
        home.mkdir(mode=0o700,parents=True,exist_ok=True)
        manifest={"version":cli._version(exe,env),"model":MODEL,"tasks":["signed","visit"],"cap":250_000,
                  "driver":paired_session.digest(Path(__file__).read_text())}
        if (home/"manifest.json").exists():
            raise ValueError("Review existing receipts before resuming the terminal probe.")
        experiment.write_private(home/"manifest.json",manifest)
        events=[];report={};server=collector(events)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with tempfile.TemporaryDirectory(prefix="bb-native-keyword-") as workspace:
                schedule = [("signed",("keyword",)),("visit",("keyword","plain"))] if typed else [
                    ("signed",("plain","keyword")),("visit",("keyword","plain"))]
                for case,order in schedule:
                    for side in order:
                        spent=sum(sum(int(row.get(k,0)) for k in KEYS) for row in events)
                        if spent>=manifest["cap"]:
                            raise ValueError("Terminal comparison usage limit reached.")
                        report[case+"-"+side]=run_session(home,workspace,exe,case,side,events,server.server_port,typed=typed)
                        print(case,side,report[case+"-"+side],flush=True)
        finally:
            server.shutdown();server.server_close()
        experiment.write_private(home/"grades.json",report)


if __name__=="__main__":
    run()
