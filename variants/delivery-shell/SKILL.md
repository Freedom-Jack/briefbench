---
name: delivery-shell
description: Carry out the user's request in the current session, or deliver a brief when a handoff is required.
disable-model-invocation: true
metadata:
  version: "0.3.0-shell.1"
---

Preserve the user's scope, wording, constraints and authority. Leave implementation choices open where the user left them open.

By default, take the request as written and execute it here. This shell adds no prompting tactic.

If the user explicitly wants prompt-only output, or an adopted recommendation requires a verified host change that cannot take effect here, stop before doing the task. Give a short actionable note, then a single copyable fenced brief. Keep the note outside the fence.
