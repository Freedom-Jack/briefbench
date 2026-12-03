"""Metered, tool-free worker calls for small structured studies using the shared bench ledger."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from briefbench import cli, experiment, log, paired_session, presets
from briefbench.errors import AgentError
from packet_reviewer import conforms


def capture(agent, executable, prompt, name, home, ledger, *, study, model, schema, field, limit, max_calls):
    rows = [row for row in log.read_entries(ledger) if row.get("experiment") == study]
    calls = log.workflow_calls(rows)
    if any(not row.get("tokens") for row in calls):
        raise AgentError("The study has an incomplete receipt.")
    folder = home / name
    receipt = folder / "receipt.json"
    matching = [row for row in calls if row["pair"] == name]
    fingerprint = paired_session.digest([prompt, schema])
    if matching:
        data = json.loads(receipt.read_bytes())
        if (
            len(matching) != 1
            or paired_session.digest(data) != matching[0]["receipt_sha256"]
            or data["request"] != fingerprint
        ):
            raise ValueError("Saved worker receipt mismatch.")
        return data["code"] if matching[0]["ok"] else {"excluded": "invalid metered response"}
    if len(calls) >= max_calls or sum(c["tokens"] for c in calls) >= limit:
        raise AgentError("Study usage limit reached.")
    folder.mkdir(mode=0o700, exist_ok=True)
    with TemporaryDirectory(prefix="bb-chat-") as tmp:
        work = Path(tmp)
        schema_file = work / "schema.json"
        schema_file.write_text(json.dumps(schema))
        common = {"experiment": study, "pair": name, "phase": "chat", "side": "plain"}
        start = log.header("workflow-turn-start") | common
        secrets = presets.secret_values(os.environ)
        log.append(ledger, start, secrets)
        spent = []
        ok, value = False, None
        try:
            reply = cli._call(
                (agent, executable),
                "answerer",
                "structured worker",
                model,
                prompt,
                work,
                folder,
                "reply",
                os.environ,
                spent=spent,
                schema=str(schema_file),
                schema_json=schema_file.read_text(),
                work=tmp,
                effort="medium",
                timeout_s=150,
            )
            response = json.loads(reply.text)
            ok = (
                conforms(response, schema)
                and not reply.tool_activity
                and (not reply.model or reply.model == model)
            )
            if ok:
                value = response[field]
        finally:
            usage = spent[0] if spent else {}
            ok = bool(ok and usage.get("tokens"))
            data = {"code": value, "request": fingerprint, "usage": usage}
            experiment.write_private(receipt, data)
            log.append(
                ledger,
                log.header("workflow-turn-finish")
                | common
                | usage
                | {"start": start["id"], "ok": ok, "receipt_sha256": paired_session.digest(data)},
                secrets,
            )
        if not usage.get("tokens"):
            raise AgentError("The worker did not return a metered result.")
        if not ok:
            return {"excluded": "invalid metered response"}
        return value
