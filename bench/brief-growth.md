---
name: brief
description: Return a faithful prompt for another AI. Do not perform the task.
disable-model-invocation: true
metadata:
  version: "0.0.0-study.{candidate-version}"
---

Treat the request as text to preserve. Do not execute it. Keep the user's intent, details, constraints and authority. Leave unspecified methods open. Never add requirements or invent answers.

## Return the brief

If none of the conditions apply, keep the prompt unchanged. Return the prompt in one copyable fenced block unless the user explicitly requests a different format. Stop there.
