# Recorded extensions and optimizer workflows

Checked 24 November 2026 against the relevant original repositories and current
usage guides. This extends the seven-report research catalogue; it does not
replace their dated findings. All **21 recorded agent extensions** were reopened.
Their source revisions, retrieval hashes, conditions, named mechanisms and
evaluation prerequisites are in `external_sources` in
[the command inventory](../../../bench/commands.json). None was installed or run.

Raw-file requests returned transport errors. GitHub HTML succeeded for all 21
after following the moved skill-codex path. A failed raw request did not establish
that a project was absent. Retrieved source snapshots remain private. Current
README descriptions sometimes differ materially from the older research report;
the older evidence has not been rewritten as evidence for today's artifact.

| Original source | Current relevant form | Consequential distinction / next prerequisite |
| --- | --- | --- |
| [Stateful prompt improver](https://github.com/curiositech/some_claude_skills/blob/HEAD/.claude/skills/automatic-stateful-prompt-improver/SKILL.md) | MCP-backed optimization and feedback history | Service integration and held-out transfer; not a standalone rewrite |
| [claude-smart](https://github.com/ReflexioAI/claude-smart) | Cross-host learning, local or managed backend | Count background learning and storage; cloud mode is a separate data/billing decision |
| [claude-reflect](https://github.com/BayramAnnakov/claude-reflect) | Reviewed correction queue, skill discovery, newer immediate mod | Preserve actual human review and distinguish plugin from mod |
| [ECC prompt optimizer](https://github.com/affaan-m/ECC/tree/main/skills/prompt-optimizer) | Advisory rewrite and task-to-component matching | ECC's `/plan`, review and verification chains are not automatically the host built-ins |
| [agent-workshop](https://github.com/ats-kinoshita-iso/agent-workshop/tree/main/plugins/prompt-optimizer) | `/optimize`, project inspection and decomposition advice | Separate rewrite fidelity from the activated multi-stage workflow |
| [Bristol toolkit](https://github.com/TerenceBristol/claude-improve) | `/improve`, `/interview-me`, `/handoff` | Current toolkit scope differs from its earlier description; evaluate each skill under its own condition |
| [severity1 improver](https://github.com/severity1/claude-code-prompt-improver) | Conditional prompt/tool/subagent nudges | Whole-path context and orchestration are a bundle, not isolated wording |
| [Compound Engineering](https://github.com/EveryInc/compound-engineering-plugin) | Brainstorm, plan, work, review, compound | Current `/ce-*` skills use `$` invocation on Codex; preserve human decisions and external-write authority |
| [Claude Diary](https://github.com/rlancemartin/claude-diary) | `/diary`, `/reflect`, optional PreCompact hook | Future-task transfer and harmful/stale memories need evaluation; no user memory edits here |
| [self-learning-skills](https://github.com/Kulaxyz/self-learning-skills) | Capture reusable routes after difficult work | Capture/maintenance cost and future held-out use, not recall alone |
| [Model Advisor](https://github.com/Jaace/claude-model-advisor) | Session-start advice and `/model-check` | User switches settings; older README model/effort assumptions need current resolution |
| [Long effort-router](https://github.com/tommy5dollar/effort-router) | Prompt and subagent routing, `/er` reports | Count assessment calls and actual child settings; author savings claims unverified here |
| [smart-task-router](https://github.com/celiktech24-cell/smart-task-router) | Plan, delegate, verify, escalate | Whole workflow and failed attempts; static component results do not establish its policy effect |
| [ojesusmp router](https://github.com/ojesusmp/claude-model-effort-router) | Capability tiers plus execution/verification discipline | Bundle and escalation costs; no hidden-grader feedback to the router |
| [model-secici](https://github.com/enzoo808/model-effort-router) | Recommendation-only Claude/OpenCode routing | Output-format regression checks are not downstream effectiveness evidence |
| [dcamunas router](https://github.com/dcamunas/model-router) | Risk-based subagent routing and repository learning | Initial table explicitly an assumption; count relaunches and learning transfer |
| [WBLD4A router](https://github.com/WBLD4A/model-router) | Per-prompt routing, model lock and skill overrides | Model picker can differ from actual model; observe provider receipts and cache effects |
| [handpickedlab router](https://github.com/handpickedlab/effort-router) | Heuristic path plus optional keyed classifier | Only a contained subscription-compatible path could run here; keyed path stays unexecuted |
| [jdogresorg router](https://github.com/jdogresorg/claude-model-router) | Tracking and MCP classification | Current classifier requires an API key; no execution under this campaign's billing rules |
| [Claude Code Router](https://github.com/musistudio/claude-code-router) | Multi-provider gateway/control plane | Current provider setup uses keys; no account/routing changes or keyed execution |
| [skill-codex](https://github.com/skills-directory/skill-codex/blob/main/plugins/skill-codex/skills/codex/SKILL.md) | Claude-to-Codex execution and resume | Count parent/delegate work, verify subscription login; source broad-access examples do not grant authority |

## Other optimizer sources in the recorded landscape

The original/current usage sources below were also checked. They are relevant
prior art and eligible research leads, not already supported native user commands.
Their optimization loops require independent training/selection/evaluation
boundaries. Searching against this fixed development bank would not make the
winning candidate a holdout result. No framework was installed or experiment run.

| Primary source | Current mechanism / readiness |
| --- | --- |
| [GEPA](https://github.com/gepa-ai/gepa), [DSPy](https://github.com/stanfordnlp/dspy) | Programmatic optimization with metrics, datasets and a reflection/model adapter. A custom subscription adapter may be possible; none exists in this runner. Do not classify the whole framework as inherently paid-only |
| [Arize prompt-learning](https://github.com/Arize-ai/prompt-learning) | SDK/CLI with natural-language feedback; current quickstart configures provider keys. No keyed execution |
| [Opik optimizer](https://www.comet.com/docs/opik/agent_optimization/overview) | Dataset/metric/trace-driven prompt and agent optimization. Needs a separately frozen integration and complete optimizer/worker accounting |
| [ACE](https://github.com/ace-agent/ace), [LangMem](https://github.com/langchain-ai/langmem) | Adaptation or memory/refinement workflows; quickstarts configure provider keys. Held-out future-task transfer and state maintenance remain separate evaluations |
| [TextGrad](https://github.com/zou-group/textgrad) | Current README demonstrates model engines, textual loss, backward feedback and optimizer steps. Needs a separate subscription adapter and full forward/backward accounting; no result transfers from other optimizers |
| [LangSmith Engine](https://www.langchain.com/blog/introducing-langsmith-engine), [Braintrust Loop](https://www.braintrust.dev/docs/loop) | Work with existing traces, evaluators, datasets and repositories; not equivalents of a host's `/loop`. Connected workspace/data authority and complete calls are prerequisites |
| [promptfoo optimization](https://www.promptfoo.dev/docs/usage/prompt-optimization/) | `promptfoo optimize` searches one prompt/provider pair. Its current guide warns about overfitting without a validation split; configured target and separate suggestions model both need billing/accounting verification. The guessed old configuration URL returned 404; the current usage guide resolved it |
| [Vertex optimizer](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/learn/prompts/prompt-optimizer), [OpenAI optimizer](https://developers.openai.com/api/docs/guides/prompt-optimizer), [Claude Console improver](https://claude.com/blog/prompt-improver) | Developer console/SDK workflows, not subscription-agent command aliases. Current campaign does not authorize developer-platform spending or data upload |
| [Anthropic skill-creator](https://github.com/anthropics/skills/blob/main/skills/skill-creator/SKILL.md) | Current creation/evaluation loop combines realistic tasks, baseline comparison, user feedback and optional blind comparison; trigger-description optimization is a separate outcome. Its loop is not a native `/loop` study or a substitute for briefbench's adoption gates |

The next runnable priority remains I01 and then native command batches. These
catalogue leads stay visible; source inspection neither proves benefit nor
authorizes installation, standing automation, external writes or skill adoption.

## Coverage of the original seven-report catalogue

| Recorded report | Reconciliation in this package |
| --- | --- |
| Prompt optimizer landscape | Original tool/optimizer usage checked above, with versions and unavailable/moved paths distinguished from experimental readiness |
| Prompting technique benchmarks | Benchmark and research-method evidence retained as background; these papers do not establish availability of a current host command or a tested local benefit |
| Value of prompting techniques | All five practitioner cases, Mollick's companion and Rieseberg decomposed in the 59-entry reassessment; original wording, recency and matching task conditions retained |
| Benchmark methodology | Independent checks, shared controls, frozen rules and separate public-result gates retained; no optimizer loop substituted for those gates |
| Settings advice | Current official usage/model guides, P01 presets and all recorded router originals refreshed; fixed settings, selection policies and adaptive workflows remain different comparisons |
| Agent navigation | Project instructions and navigation can be researched in prompt-driven forms under the new policy; existing external navigation evidence does not prove local coding improvement |
| Trick lifecycle | Use-triggered record review implemented separately; memory/refinement extension originals refreshed. Neither a completed maintenance review nor automatic rule capture establishes downstream effectiveness |

The new command report is the eighth report. This coverage describes the
task-relevant original-source review, not a claim that every historical paper was
reproduced, every marketplace was searched, or every documented command is locally
available.
