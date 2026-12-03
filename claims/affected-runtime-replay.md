---
id: affected-runtime-replay
title: Give the coding agent access to the affected runtime
source: Felix Rieseberg, How to be more ambitious, 13 Oct 2026
url: https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/
retrieved: 2026-11-24
kind: workflow
status: tested
skill_fit: no
experiments: [article-incidents-1-codex.affected-runtime-replay-bd0c7d80]
---

## Claim

Rieseberg gives a coding agent access to crash reports, the commits
that shipped in each release, and affected machines so it can reproduce
and verify incidents. This screen covers one bounded incident at a time.

## Outside evidence

The essay describes the author's workflow without a controlled comparison.
The [incident rehearsals](../docs/status/2026-11-24-article-next.md#r05-operational-reproduction)
used two authored code histories with real local processes. The
[runnable sample](worker-verification.md) and
[numeric draft feedback](independent-draft-feedback.md) measure different
forms of external checking. Neither supplies evidence for this access change.

## Fit with the brief skill

Provisioning tools, accessing affected systems and running checks belong
to the downstream workflow. The brief preserves access and verification
requirements supplied by the requester.

## Proposed comparison

- **Work and control.** Both arms get the same symptom summary, release
  history, contract and checkout. Both can run the ordinary developer
  interpreter, Python 3.14.8. The compatibility failure reproduces on
  the shipped source under Python 3.11.17. The routine failure reproduces
  under both.
- **Treatment.** One request returns the recorded incident, shipped commit
  and an actual run on the affected runtime. A second request runs a
  snapshot of the worker's changes on the reported input. Record delivery,
  the process exits and whether the verified bytes match the final patch.
- **Final grade.** Recheck the reported input and separately exercise valid
  and invalid dates across both runtimes. Check the reported shipped commit
  independently. Preserve the public contract and record scope, time and
  worker usage.

## Status

On 26 November, both treatments and all four controls passed the date-export
checks across the two supported runtimes. Both matched tasks were both-pass
ties. Each treatment received the actual failure on the shipped revision
and a successful retest of the exact final repair on Python 3.11.17.
For each task, the treatment and one of the two controls identified the
shipped commit. On the compatibility case, the other control explicitly
recorded uncertainty about the revision and lacked direct execution on 3.11.
The access provided stronger verification on these cases. The screen recorded
zero functional gains or losses. Usage was 771,123 processed tokens across
six workers. Broader support and ongoing incident ownership require real
incidents on the relevant platforms. The workflow stays downstream of the
daily skill. [Results and cost](../docs/status/2026-11-26-rieseberg-results.md#r05-affected-runtime)

```sh
uv run briefbench bench --bench bench/article-incidents-1-codex.json run affected-runtime-replay --plan
```

[Incident task board](../bench/board-article-incidents-1-codex.md)
