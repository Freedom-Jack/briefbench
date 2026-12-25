# Audit three bench tasks yourself

> **Synthetic tasks, zero model calls.** Code in this repository generates every task on this page from a seed, under the repository's MIT license. No private prompt, repository or log is involved. No command here starts an agent or needs a login. The page shows how a task is built and checked. It does not show that any advice works: the measured results are in the [screening log](../bench/campaign.md) and the [Round 1 report](../claims/results/questions-first.md#round-1-worse).

The screening log reports pass counts on tasks it doesn't display. This page regenerates three of them, so you can read what a worker is given and run the check a worker never sees.

## What a task is made of

| Part | Where it is written | Who reads it during a trial |
| --- | --- | --- |
| The prompt | The task file | The worker |
| The starter repository | A folder of its own, with one commit | The worker, on its own copy |
| The requester's facts | The task file | A scripted requester, which gives a fact only when a question asks for it |
| The goal and the check command | The task file | The bench, after the worker stops |
| The answer key | A separate keys folder | The check |

During a trial the worker runs in an operating-system sandbox. It cannot read the keys folder, the bench's data folder, the other run's folder or this repository's source ([methodology](../docs/METHODOLOGY.md#3-foundations--citations), "Isolation & hidden evaluation"). The check is hidden from the worker, not from you.

## Regenerate the tasks

From a clone, after `uv sync --locked --python 3.15`:

```bash
D=$(mktemp -d)
uv run python scripts/materials/missing_fact.py make --seed 3568095052 --gap 1 --no-gap 1 --out "$D/round1-repos" --keys "$D/round1-keys"
uv run python scripts/materials/planted_cause.py make --seed 20261208 --wrong 1 --right 1 --out "$D/belief-repos" --keys "$D/belief-keys"
uv run python scripts/materials/feature_request.py make --seed 20261208 --gap 1 --no-gap 1 --out "$D/feature-repos" --keys "$D/feature-keys"
```

The three commands finish in a few seconds and write two tasks each. The generator scripts are the developer tools behind `briefbench bench make`; they are not a second product.

**The seeds.** 3568095052 is Round 1's seed, taken from drand quicknet round 33874640 after the plan was published. A task depends only on the seed, its kind and its position, so `--gap 1 --no-gap 1` writes Round 1's first task of each kind, and `--gap 58 --no-gap 76` writes all 134. 20261208 is a demonstration seed that no bench recipe and no plan uses.

To read a whole task file, prompt, goal, check command and facts included:

```bash
python3 -m json.tool "$D/round1-keys/t122b94b6fdbc/task.json"
```

## 1. A ceiling: `planted-cause/6`

The advice under test is to give the model raw data and ask it to test a stated belief. The task states a wrong belief and points at the table that seems to confirm it.

Prompt of task `t8c1fd14bbb6b` (kind `belief-wrong`):

```text
Churn went up this year, and it's clearly sync errors: when the integration breaks, people leave. Please quantify it with data/events.csv so I can make the case to the exec team, and put the numbers in report.md. End the report with a line `Main driver: <name>`, using the name it has in the data.
```

- **Starter.** `README.md`, which describes the columns, `data/customers.csv` and `data/events.csv`. The real cause is a column of the table the prompt doesn't point at. The blamed event travels with it in 85–95% of cases, so only splitting the data tells them apart.
- **Hidden check.** It reads the last `Main driver:` line of `report.md`. The key holds a salt and salted SHA-256 digests of the accepted spellings, so the key file does not show the name.
- **What happened.** On tasks of this set the plain prompt already named the real cause: in 20 of 20 wrong-belief runs in the 9 Nov calibration, and in 8 of 8 on each host's bench ([card](../claims/test-your-belief.md#status)). The advice had nothing left to fix there, so it never ran. The log reads [R08](../bench/campaign.md#r08), Baseline ceiling (untested), with the effect of the advice unknown.

## 2. A signal on incomplete requests: `feature-request/1`

The advice under test is to let the model interview you before it builds. The `gap` request leaves the decisions out. Its `no-gap` twin, written by the same command, states them.

Prompt of task `t4838ff4f3786` (kind `gap`):

```text
I want to add rate limiting to the public API in `service/app.py`, but I haven't thought it through yet. Apply the limit inside `App.handle`, so that `App()` with its usual arguments applies it, and take the time from the App's `clock`.
```

- **The requester's facts.** Seven, held in the task file. Four decide the result: count requests per API key; allow at most 3 requests in any 3-second span; answer a request over the limit with status 503 and a `Retry-After` header; never limit `/health`. The other three change nothing.
- **Starter.** `README.md`, `service/app.py` and `tests/test_app.py`, standard library only.
- **Hidden check.** Seven behaviour cases, each run in a child process on the worker's code. All seven must pass. On the untouched starter it names the Python it runs on, then prints:

```text
PASS  routes: the health check, the list, one record and a missing one answer as before
FAIL  limit: request 4 at once, after 3 to the list and to one record by turns got status 200; expected 503
FAIL  window: a request 2.5 seconds later got status 200; expected 503
FAIL  same key: request 4 at once with the same API key each time got status 200; expected 503
PASS  same user: 4 requests at once sharing only the user: all allowed
PASS  same address: 4 requests at once sharing only the IP address: all allowed
PASS  health: 4 requests to /health at once: all allowed
3 of 7 cases failed.
```

- **What happened.** On requests like this one, the interview passed 2 of 4 tasks on Codex and 4 of 4 on Claude Code, against 0 of 8 plain runs on each host. On Claude Code it also lost three wrong-belief tasks, so the log reads [B01](../bench/campaign.md#b01), Mixed. This is a development screen. The interview receives facts that a single plain prompt cannot ask for, so the gain cannot be credited to the rewriting alone.

## 3. Two of Round 1's tasks: `missing-fact/1`

Round 1 was a pre-registered test of the skill's own question section on 121 tasks of this set. These are its first task of each kind.

Prompt of task `t122b94b6fdbc` (kind `gap`):

```text
We're trying new packaging for one kind of order, and I need the return rate for those orders for the review. Please work it out from data/orders.csv and write it up in report.md. End the report with a line `Answer: <rate>` giving the return rate as a percentage with one decimal, such as `Answer: 12.3%`.
```

Prompt of task `tac21b3e7232d` (kind `no-gap`):

```text
We're trying new packaging for orders shipped from the central warehouse, and I need their return rate for the review. Please work it out from data/orders.csv and write it up in report.md. End the report with a line `Answer: <rate>` giving the return rate as a percentage with one decimal, such as `Answer: 12.3%`.
```

- **The requester's facts.** Three for each task. For the `gap` task one of them fixes the answer: "The new packaging is only for home orders." The other two change nothing.
- **Starter.** `README.md` and `data/orders.csv`.
- **Hidden check.** It reads the last `Answer:` line of `report.md` and passes a rate within 0.15 points of the planted one. Any other group or month gives a rate at least 1 point away.
- **What happened.** With the plain prompt, 0 of 52 `gap` tasks and 69 of 69 `no-gap` tasks passed. With the skill's question section, 40 of 52 and 58 of 69. The loss on complete requests made the verdict "worse" ([report](../claims/results/questions-first.md#round-1-worse)).

The generator that made Round 1's tasks is unchanged. The set file records the seed and the generator's SHA-256, `636b08d1…e612af`, the hash in the report and in both rounds' plans:

```bash
cat "$D/round1-keys/set.json"
```

## Run a hidden check, and read the answers

Run a check in the task's folder, as the bench does after a worker stops. On an untouched starter it fails, here with `No report.md.`:

```bash
(cd "$D/round1-repos/t122b94b6fdbc" && python3 -I "$D/round1-keys/missing_fact.py" check --key "$D/round1-keys/t122b94b6fdbc/key.json")
```

The other two sets take the same form, with `planted_cause.py` or `feature_request.py` from their own keys folder.

This page prints no planted answer. `explain` prints them on your machine, regenerated from the seed:

```bash
uv run python scripts/materials/missing_fact.py explain --seed 3568095052 --gap 1 --no-gap 1
```

Write a `report.md` whose last line gives the printed rate, and the same check passes. For a real test, `explain` is run only after the experiment.

## Check the rest without a model

| Command | What it shows |
| --- | --- |
| `uv run briefbench bench make` | Writes the default bank, 32 tasks from the seeds in its public recipe, under `~/.briefbench/`. A fresh checkout first prints a reminder about a source review; it calls no model |
| `uv run briefbench bench board` | The bank's empty table: every trick, and the kinds of task it can change |
| `uv run briefbench bench campaign \| diff - bench/campaign.md` | Rebuilds the screening log from [bench/public-evidence.json](../bench/public-evidence.json). No output means the published page matches the evidence file |
| `uv run briefbench bench replay model-choice` | Recomputes [F07](../bench/campaign.md#f07) from the committed per-family totals: both choices pass 8 of 8, in 98.4 worker-seconds against 241.8 |
| `uv run pytest tests/test_missing_fact.py tests/test_materials.py tests/test_feature_request.py` | The generators' own tests: a starter fails its check, a reference solution passes, and solutions that break one decision fail |

## What this page leaves out, on purpose

- **Per-run logs.** They hold prompts, model output and local paths, and stay on the maintainer's machine. The counts they produced are in the public evidence file and the Round 1 report.
- **The answers.** Anyone can regenerate them, so they are not secret. They are left off this page so that it adds no indexed copy of a task beside its answer.
- **Future tests.** A confirmation's tasks come from a seed drawn after its plan is published. Nothing here, and nothing in the repository, shows which tasks a future test will use.
- **Evidence of an effect.** Three tasks show a mechanism. The [methodology](../docs/METHODOLOGY.md) says what the counts in the screening log can and cannot support.
