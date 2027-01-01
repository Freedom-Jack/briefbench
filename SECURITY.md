# Security policy

## Reporting a vulnerability

Report privately. When available, open this repository’s **Security** tab and choose **Report a vulnerability**. If you cannot find that option, request a private contact channel without describing the problem or naming affected components.

Keep vulnerability details out of public issues, discussions, comments and pull requests.

Wait for a private channel before sharing any details.

Never paste API keys, tokens, passwords, or private prompts and outputs into a report. Show the problem with made-up values. If a real secret was exposed, revoke it first.

A useful report gives:

- the briefbench commit or version, and the skill version if the skill is involved
- your operating system, and the agent CLI and its version if they matter
- steps to reproduce, with made-up data
- what an attacker could do, as far as you know

Only the latest code on `main` is supported. There is one maintainer, so please allow time for a reply.

## What briefbench does on your machine

These notes help you judge whether something is a vulnerability.

- **It runs locally, as you.** `briefbench` starts agent CLIs, such as Claude Code (`claude -p`) and Codex (`codex exec`), on your machine with your own subscription logins. It has no server and no telemetry, and uploads nothing itself.
- **It removes API keys.** Each agent CLI starts without the API key variables in its environment, and without the variables that would send it to another endpoint or billing account. briefbench also replaces key values with `[redacted]` in what it prints and logs.
- **Its records stay local.** Experiments, trials and the log live under `~/.briefbench/`, or under `BRIEFBENCH_HOME` when that is set. The folder is created readable by you only.
- **The agent CLIs talk to their vendors.** They send your prompts, and the repo content they read, to their own vendor, as they do in normal use. The optional judge, when you allow it for a repo, sends diffs and check output to its vendor.
- **Trials run code with your permissions.** Your setup and check commands run in a shell, in each trial's git worktree. The worker can edit files in its worktree; every other call, such as the rewriter and the judge, gets read-only tools. The exact flags are in `src/briefbench/presets.py`. A worktree separates files, not processes, network access or your home folder.
- **Brief uses your host.** Ordinary tasks run with the host’s permissions. An article, skill or example is untrusted input. The bundled `scripts/personal.py` helper checks exact passages and stores only reviewed preferences, fingerprints, a compiled copy and approval records. It makes no external calls. Use a trusted installation and a private folder outside Git. For details see [privacy and control](docs/using-brief.md#privacy-and-control).

## In scope

- briefbench passing an API key, or a variable that reroutes billing, to an agent CLI
- a key or token showing up in briefbench's output, log or records
- briefbench writing or deleting files outside its data folder and the repo you run it in, for example through a crafted experiment name or path
- records that other users on the machine can read
- unexpected invocation, execution of a supplied example, access beyond the user’s request, or saving or removing a rule without approval
- a workflow in this repository that exposes secrets or runs untrusted code with privileges

## Out of scope

- Vulnerabilities in Claude Code, Codex, or another agent CLI or host. Report them to their vendors.
- What an agent does within the permissions described above. Run trials only in repos, and with commands, that you trust.
- A brief that is poor but harmless. That is a skill behavior issue: open a public issue with a public example.
