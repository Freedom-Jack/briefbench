// BriefBench. The screening log comes from bench/public-evidence.json. Editorial advice is separate.
// No framework and no dependencies. The pure functions at the top are exported so the offline
// tests can check them against scripts/bench.py; the page code runs only in a browser.

// Mirrors public_labels in scripts/bench.py. tests/test_public_site.py checks the two agree on every entry.
export function publicLabels(c, adviceArm = "treatment") {
  const counts = c.counts;
  const scope = c.research_scope;
  if (!c.treatment_ran) {
    if (!Object.keys(counts).length || scope === "preparation only") return ["source_claim", "effect unknown"];
    const rates = (c.ceiling_checks || []).map((key) => counts[key]);
    const ceiling = rates.length && rates.every((r) => Array.isArray(r) && r.length === 2 && r[0] === r[1] && r[1] > 0);
    return ["development_observation", ceiling ? "baseline ceiling" : "incomplete"];
  }
  const stage = "development_observation";
  if (scope === "interrupted comparison") return [stage, "incomplete"];
  if (scope === "activation probe" && c.activation_verified) return [stage, "activation verified"];
  if (c.probe_limit || (adviceArm === "control" && c.control_probe_limit)) return [stage, "limited probe"];
  if (scope === "single-arm probe") return [stage, "component measured"];
  const value = (key) => {
    const v = counts[key];
    return Array.isArray(v) ? v[0] / v[1] : v;
  };
  const directions = (c.endpoints || []).map((end) => {
    const diff = value(end.treatment) - value(end.control);
    return end.prefer === "higher" ? diff : -diff;
  });
  if (!directions.length && !("pairs" in counts)) return [stage, "incomplete"];
  let gains = Boolean(counts.wins) || directions.some((d) => d > 0);
  let losses = Boolean(counts.losses) || Boolean(counts.wrong_belief_losses) || directions.some((d) => d < 0);
  if (adviceArm === "control") [gains, losses] = [losses, gains];
  if (scope === "repeated scenario screen" && (gains || losses)) return [stage, "uncertain direction"];
  if (gains && losses) return [stage, "mixed observations"];
  if (gains || losses) return [stage, gains ? "observed gain" : "observed loss"];
  return [stage, counts.split ? "no clear difference" : "measured tie"];
}

// Everything the page shows, derived once from the evidence file.
export function buildModel(data) {
  const entries = [];
  const groups = data.screening_groups;
  const groupOf = (outcome) => {
    const match = Object.keys(groups).find((k) => groups[k].outcomes.includes(outcome));
    if (!match) throw new Error(`Unknown screening outcome: ${outcome}`);
    return match;
  };
  const users = new Map();
  data.articles.forEach((article, articleIndex) => {
    for (const row of article.entries) {
      const c = data.comparisons[row.comparison_id];
      const arm = row.advice_arm || "treatment";
      const [stage, outcome] = publicLabels(c, arm);
      const adoption = row.adoption ?? (data.tier2_posted_tricks_adopted === 0 ? "Not adopted" : "Unknown");
      const entry = { ...row, arm, article, articleIndex, c, stage, outcome, adoption, group: groupOf(outcome) };
      entries.push(entry);
      if (!users.has(row.comparison_id)) users.set(row.comparison_id, []);
      users.get(row.comparison_id).push(entry);
    }
  });
  const cohorts = new Map();
  const comparisons = [...users].map(([id, sources]) => {
    const c = data.comparisons[id];
    const [stage, outcome] = publicLabels(c);
    const pool = c.control_pool_id ? data.control_pools[c.control_pool_id] : [];
    const own = [
      ...pool.map((name) => ({ name, role: "control pool" })),
      ...(c.observed_groups || []).map((name) => ({ name, role: "observed" })),
    ];
    for (const name of new Set(own.map((g) => g.name))) {
      if (!cohorts.has(name)) cohorts.set(name, { name, ...data.run_groups[name], comparisons: [] });
      cohorts.get(name).comparisons.push(id);
    }
    return { id, c, sources, stage, outcome, group: groupOf(outcome), cohorts: own };
  });
  const pools = Object.keys(data.control_pools).map((name) => ({
    name, comparisons: comparisons.filter((cmp) => cmp.c.control_pool_id === name).map((cmp) => cmp.id),
  }));
  return {
    data,
    groups,
    entries,
    comparisons,
    cohorts: [...cohorts.values()],
    sharedRuns: [
      ...pools.map((g) => ({ ...g, kind: "Control pool" })),
      ...[...cohorts.values()].map((g) => ({ ...g, kind: "Run group" })),
    ].filter((g) => g.comparisons.length > 1),
    counts: {
      articles: data.articles.length,
      entries: entries.length,
      comparisons: comparisons.length,
      pools: Object.keys(data.control_pools).length,
      cohorts: cohorts.size,
    },
  };
}

export function usageText(data, usageId) {
  const usage = usageId ? data.usage[usageId] : null;
  if (!usage || usage.tokens === null || usage.tokens === undefined) return "unknown";
  return `${usage.tokens.toLocaleString("en-US")} tokens`;
}

// Same spelling as the comparisons view of `briefbench bench campaign`: lists stay lists, never fractions.
export function countValue(v) {
  return Array.isArray(v) ? `[${v.join(", ")}]` : String(v ?? "unknown");
}

export function pairedText(c) {
  const v = c.counts;
  if (v.pairs == null) return c.treatment_ran ? "No paired breakdown reported" : "No treatment pairs";
  const ties = v.ties ?? (v.both_pass != null && v.both_fail != null ? v.both_pass + v.both_fail : null);
  return `${v.pairs} pairs · ${countValue(v.wins)} wins · ${countValue(v.losses)} losses · ${countValue(ties)} ties`
    + ` (both passed ${countValue(v.both_pass)}, both failed ${countValue(v.both_fail)}) · splits ${countValue(v.split)}`;
}

export function searchText(e, group) {
  return [e.id, e.advice, e.condition, e.intervention, e.bench_boundary, e.brief_fit, e.finding, e.article.title,
    e.comparison_id, e.c.research_scope, e.skill_inclusion, e.adoption, group.label, e.outcome, e.c.grader,
    e.c.task_scope, e.c.primary_metric, e.c.control_pool_id, ...[e.c.host, e.c.model].flatMap((v) =>
      typeof v === "string" ? [v] : Object.values(v || {}))].join(" ").toLowerCase();
}

// ---------------------------------------------------------------------------------------------
// Page code. Runs only in a browser.

const REPO = "https://github.com/Freedom-QX/briefbench";
// Public commit containing the historical evidence and the documents cited below.
const RECORDS = `${REPO}/blob/c9cd95714ed3ab6d685a2d2db297afc206156392`;
// The deployed site serves the evidence next to index.html; a local preview of the repository reads it in place.
export const EVIDENCE = { deployed: "./public-evidence.json", repository: "../bench/public-evidence.json" };

const state = { query: "", show: "all" };
const collapsed = new Set();    // articles the visitor closed; cleared whenever the filters change
const details = new WeakMap();  // row button -> builds the contents of its detail window
let model;
let comparisonsById;

function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") el.className = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const child of children.flat(Infinity)) {
    if (child !== null && child !== undefined && child !== false) el.append(child);
  }
  return el;
}

// Text with `code` spans, built as nodes so nothing from the data is ever parsed as HTML.
function rich(text) {
  return text.split("`").map((part, i) => (i % 2 ? h("code", {}, part) : part));
}

function host(url) {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
}

function plural(n, word) {
  return `${n} ${n === 1 ? word : `${word}s`}`;
}

function chip(group) {
  return h("span", { class: "chip", "data-group": group }, h("span", { class: "dot", "aria-hidden": "true" }), model.groups[group].label);
}

function stageText(stage) {
  return stage === "development_observation" ? "Development observation" : "Source claim";
}

function ranText(c) {
  return c.treatment_ran ? "treatment or probe ran" : "treatment did not run";
}

function inBrief(e) {
  return Boolean(e.skill_inclusion && e.skill_inclusion !== "Not added");
}

function briefMark(e) {
  if (!inBrief(e)) return h("span", { class: "brief-mark" }, e.adoption);
  const full = e.skill_inclusion.startsWith("Already present");
  return h("span", { class: `brief-mark ${full ? "is-full" : "is-part"}`,
    title: `Hand-written brief ${model.data.brief_version} · ${e.skill_inclusion}` },
    e.adoption, h("small", {}, full ? "Full overlap" : "Partial overlap"));
}

function entryLink(entry) {
  return h("a", { href: `#${entry.id.toLowerCase()}`, class: "id-link" }, entry.id);
}

function fact(term, ...value) {
  return h("div", {}, h("dt", {}, term), h("dd", {}, value));
}

// ---- filtering

function words() {
  return state.query.toLowerCase().split(/\s+/).filter(Boolean);
}

// `show` is "all", "ran" (including probes and replays) or a result group.
function showOk(item, show) {
  if (show === "all") return true;
  if (show === "ran") return item.c.treatment_ran;
  return item.group === show;
}

function entryMatches(e, show = state.show) {
  const text = searchText(e, model.groups[e.group]);
  return showOk(e, show) && words().every((word) => text.includes(word));
}

function filtering() {
  return state.query.trim() !== "" || state.show !== "all";
}

// ---- summary: the counts, the results bar and its legend, which also filters

function renderSummary() {
  const { counts, data, entries } = model;
  document.getElementById("evidence-date").textContent = data.date;
  document.getElementById("evidence-date").setAttribute("datetime", data.date);
  for (const el of document.querySelectorAll("[data-brief-version]")) el.textContent = data.brief_version;
  const tally = Object.fromEntries(Object.keys(model.groups).map((key) => [key, 0]));
  for (const e of entries) tally[e.group] += 1;
  const shown = Object.keys(model.groups).filter((key) => tally[key] > 0);
  const stat = (n, what) => h("span", { class: "stat" }, h("strong", {}, String(n)), ` ${what}`);
  document.getElementById("summary").replaceChildren(
    h("p", { class: "stats" },
      stat(counts.articles, "source groups"),
      stat(counts.entries, "entries"),
      stat(counts.comparisons, "comparisons"),
      stat(counts.pools, "control pools"),
      stat(entries.filter(inBrief).length, `entries overlap the hand-written brief ${data.brief_version} baseline`),
      stat(data.tier2_posted_tricks_adopted, "posted tricks adopted via Tier 2")),
    h("p", { class: "breakdown-title", id: "breakdown-title" }, `Results across all ${counts.entries} entries`),
    h("div", { class: "bar", role: "img", "aria-labelledby": "breakdown-title", "aria-describedby": "legend" },
      shown.map((key) => h("span", {
        class: "bar-seg", "data-group": key, style: `flex-grow:${tally[key]}`,
        title: `${model.groups[key].label}: ${tally[key]} of ${counts.entries}`,
      }))),
    h("details", { class: "legend-details" }, h("summary", {}, "Filter by result and read the labels"),
    h("ul", { class: "legend", id: "legend" }, shown.map((key) => h("li", {}, h("button", {
      type: "button", class: "legend-item", "data-group": key, "data-filter": key, "aria-pressed": "false",
      onclick: () => setShow(state.show === key ? "all" : key),
    },
    h("span", { class: "swatch", "aria-hidden": "true" }),
    h("span", { class: "legend-name" }, model.groups[key].label),
    h("span", { class: "legend-count" }, String(tally[key])),
    h("span", { class: "legend-about" }, model.groups[key].about))))),
    sharedNote()),
  );
}

// Keep a shared source record distinct from reuse of the same workers across different records.
function sharedNote() {
  const shared = model.comparisons.filter((cmp) => cmp.sources.length > 1);
  const links = (sources) => sources.flatMap((e, i) => [i ? ", " : "", entryLink(e)]);
  const reused = model.sharedRuns.map((g) => h("li", {}, g.kind, " ", h("code", {}, g.name), " · ",
    links(g.comparisons.flatMap((id) => comparisonsById.get(id).sources))));
  return h("div", { class: "shared-note" },
    `The ${model.counts.entries} entries cover ${model.counts.comparisons} records, including unrun proposals. `,
    shared.length ? ["Entries sharing a record: ", shared.flatMap((cmp, i) => [i ? " / " : "", links(cmp.sources)]), "."] : null,
    reused.length ? h("details", {}, h("summary", {}, "See where distinct comparisons reuse controls or other runs"),
      h("ul", {}, reused)) : null);
}

// ---- toolbar

function renderFilter() {
  const select = document.getElementById("show");
  const option = (value, text) => h("option", { value, "data-label": text }, text);
  select.replaceChildren(
    option("all", "All entries"),
    option("ran", "Ran or replayed"),
    h("optgroup", { label: "Result" }, Object.keys(model.groups).map((key) => option(key, model.groups[key].label))));
  select.addEventListener("change", () => setShow(select.value));
}

// Each option counts what it would show with the current search.
function updateFilter() {
  const select = document.getElementById("show");
  for (const option of select.querySelectorAll("option")) {
    option.textContent = `${option.dataset.label} (${model.entries.filter((e) => entryMatches(e, option.value)).length})`;
  }
  select.value = state.show;
  for (const el of document.querySelectorAll("[data-filter]")) {
    el.setAttribute("aria-pressed", String(state.show === el.dataset.filter));
  }
  document.getElementById("clear").hidden = !filtering();
}

function setShow(key) {
  state.show = key;
  collapsed.clear();
  render();
}

// ---- articles view: one card per article, one line per trick

function renderArticles() {
  closeDetail();
  const root = document.getElementById("view-articles");
  const list = h("div", { class: "articles" });
  let articles = 0;
  let tricks = 0;
  model.data.articles.forEach((article, index) => {
    const all = model.entries.filter((e) => e.articleIndex === index);
    const hits = all.filter((e) => entryMatches(e));
    if (!hits.length) return;
    articles += 1;
    tricks += hits.length;
    list.append(articleCard(article, index, all, hits));
  });
  root.replaceChildren(
    h("div", { class: "view-tools" },
      h("div", {},
        h("p", { class: "view-count", "aria-live": "polite" }, filtering()
          ? `${tricks} of ${model.counts.entries} entries match, in ${plural(articles, "source group")}`
          : `${model.counts.entries} entries from ${model.counts.articles} source groups`),
        h("p", { class: "view-note" }, hoverable()
          ? "Hover over a trick to see what happened. Select it to keep the details open."
          : "Tap a trick to see what happened.")),
      h("div", { class: "view-actions" },
        h("button", { type: "button", class: "text-button", onclick: () => expandAll(true) }, "Expand all"),
        h("button", { type: "button", class: "text-button", onclick: () => expandAll(false) }, "Collapse all"))),
    articles ? list : empty(),
    cohortTable());
}

function articleCard(article, index, all, hits) {
  const panelId = `article-${index}-tricks`;
  const expanded = !collapsed.has(index);
  const sources = article.sources.length
    ? article.sources.map((url) => h("a", { href: url, class: "source-link", rel: "noopener" }, host(url)))
    : [h("span", {}, "proposed by the maintainer")];
  const rows = h("ul", { class: "rows trick-rows", id: panelId, hidden: !expanded }, hits.map(trickRow));
  const toggle = h("button", {
    type: "button", class: "article-toggle", "aria-expanded": String(expanded), "aria-controls": panelId,
    onclick: () => toggleArticle(index, toggle, rows),
  }, h("span", { class: "chevron", "aria-hidden": "true" }), h("span", { class: "article-title" }, article.title));
  return h("section", { class: "article" },
    h("header", { class: "article-head" },
      h("h2", {}, toggle),
      h("p", { class: "article-meta" }, sources,
        h("span", {}, hits.length === all.length ? plural(all.length, "trick") : `${hits.length} of ${all.length} tricks`)),
      strip(all, hits)),
    rows);
}

// One small square per trick, in the legend's colours.
function strip(all, hits) {
  const said = Object.keys(model.groups).filter((key) => all.some((e) => e.group === key))
    .map((key) => `${all.filter((e) => e.group === key).length} ${model.groups[key].label.toLowerCase()}`);
  return h("span", { class: "strip", role: "img", "aria-label": `Results: ${said.join(", ")}` },
    all.map((e) => h("span", {
      class: hits.includes(e) ? "strip-cell" : "strip-cell is-dim", "data-group": e.group,
      title: `${e.id}: ${model.groups[e.group].label}`,
    })));
}

function trickRow(e) {
  const row = h("button", {
    type: "button", class: "row trick-row", id: e.id.toLowerCase(), "data-group": e.group, "data-detail": "",
    "aria-haspopup": "dialog", "aria-expanded": "false",
  },
  h("span", { class: "row-id" }, e.id),
  h("span", { class: "row-main" }, h("strong", {}, rich(e.advice)),
    h("span", { class:"row-scope" }, rich(e.c.task_scope)),
    h("span", { class:"row-finding" }, rich(e.finding))),
  h("span", { class:"row-result" }, chip(e.group),
    h("span", {}, stageText(e.stage)),
    h("span", {}, "Group usage · ", usageText(model.data, e.c.usage_id))),
  briefMark(e));
  details.set(row, () => trickDetail(e));
  return h("li", { class: "row-item" }, row);
}

// A newer comparison has its own protocol. Keep it outside the dated snapshot and totals.
function laterScreen(id, key) {
  if (model.data.date !== "2026-12-09" || id !== "R07" || key !== "stretch-target") return null;
  const base = REPO + "/blob/2618672ec48b0627a80ec78f31127449e04c9c44/";
  return h("section", { class: "follow-up" },
    h("a", { href: base + "claims/unreasonable-goals.md#status", rel: "noopener" },
      caption("Separate screen on 12 December", "12 月 12 日独立记录")),
    h("strong", {}, " · ", evidenceLabel("No observed gain")),
    h("dl", {},
      fact(caption("Real target", "真实目标"), caption("Both arms passed 6/6. The frozen speed rule gave 0 wins, 0 losses and 6 joint passes. One extra ordinary run lacked valid timing.",
        "双方均通过 6/6。按预定速度规则，0 胜、0 负、6 次双方通过。一次额外的普通组复跑缺有效计时。")),
      fact(caption("Stretch target", "挑战目标"), caption("Two targets were reachable. Four were below mandatory service delays. All four pressure replies acknowledged that limit. The report gives no overall stretch pass rate.",
        "两个挑战目标可达，另四个低于服务必需等待时间。施压组的四次答复均承认该限制。报告未列挑战目标总达成率。")),
      fact(caption("Actual speed", "实际性能"), caption("All six initial medians fell under pressure. Replaying the same programs in balanced order gave 5 faster and 1 slower, from 7.7% faster to 3.9% slower. No extra pairs. ",
        "施压组六题首次实测中位耗时均较低。原程序平衡顺序回放，5 快 1 慢，从快 7.7% 到慢 3.9%。未增加样本。"),
        h("a", { href: base + "docs/research/paired-screen.md#what-the-controls-left-measurable" }, caption("Timing rule and replay", "计时规则与回放"))),
      fact(caption("Cost", "成本"), caption("Pressure used 642,419 tokens versus 425,247 for first controls (+51%). Including repeats, the screen used 1,481,732 tokens.",
        "施压组 642,419 Token，首次普通组 425,247，增加约 51%。含复跑共 1,481,732 Token。"))));
}

// What happened, then the comparison behind it: its tasks, metric, raw counts and the runs it used.
function trickDetail(e) {
  const cmp = comparisonsById.get(e.comparison_id);
  const others = cmp.sources.filter((other) => other !== e);
  const counts = Object.entries(e.c.counts);
  const usage = e.c.usage_id ? model.data.usage[e.c.usage_id] : null;
  const tokens = usageText(model.data, e.c.usage_id);
  const limit = (e.arm === "control" && e.c.control_probe_limit) || e.c.probe_limit;
  const runtime = (value) => value && typeof value === "object"
    ? Object.entries(value).map(([role, setting]) => h("div", {}, role, " · ", setting ?? "Unrecorded"))
    : value ?? "Unrecorded";
  return [
    h("div", { class: "pop-head" }, h("span", { class: "row-id" }, e.id), chip(e.group)),
    h("h3", { class: "pop-title", id: "detail-title" }, rich(e.advice)),
    h("p", { class: "pop-from" }, e.article.title,
      e.article.sources.map((url) => [" · ", h("a", { href:url, rel:"noopener" }, host(url))])),
    h("p", { class: "pop-finding" }, rich(e.finding)),
    laterScreen(e.id, e.comparison_id),
    e.arm === "control" ? h("p", { class: "pop-note" }, "This advice is the ordinary side (control arm) of its "
      + "comparison, so its result is read from that side. In the counts below, its advice is the control.") : null,
    h("dl", { class: "pop-facts" },
      fact("Evidence", `${stageText(e.stage)} · ${e.outcome}`),
      fact("Condition", rich(e.condition || "Unknown")),
      fact("Intervention", rich(e.intervention || "Unknown")),
      fact("Limits", rich(e.bench_boundary || "Unknown")),
      fact("Sample (N)", rich(e.c.task_scope)),
      fact("Grader", e.c.grader),
      fact("Adoption", e.adoption, " · ", rich(e.brief_fit || "Unknown")),
      fact(`Overlap with brief ${model.data.brief_version}`, inBrief(e) ? e.skill_inclusion : "None")),
    h("p", { class: "pop-section" }, h("span", { class: "pop-label" }, "Comparison"), " ", h("code", {}, cmp.id),
      others.length ? [" · shared with ", others.flatMap((other, i) => [i ? ", " : "", entryLink(other),
        other.arm === "control" ? " (control arm)" : ""])] : null),
    h("dl", { class: "pop-facts" },
      fact("Design", `${e.c.research_scope} · ${ranText(e.c)}`),
      limit ? fact("Probe limit", limit) : null,
      fact("Metric", rich(e.c.primary_metric)),
      fact("Host", runtime(e.c.host)),
      fact("Host version", runtime(e.c.host_version)),
      fact("Configured model", runtime(e.c.model)),
      fact("Effort", runtime(e.c.effort)),
      fact("Run date", runtime(e.c.run_date)),
      fact("Pair outcomes", pairedText(e.c)),
      fact("Failed / excluded", `${countValue(e.c.failed)} / ${countValue(e.c.excluded)}`),
      e.c.runtime_sources?.length ? fact("Runtime records", e.c.runtime_sources.flatMap((path, i) =>
        [i ? " · " : "", h("a", { href: `${RECORDS}/${path}` }, path.split("/").pop())])) : null,
      fact("Descriptive counts", counts.length
        ? h("ul", { class: "counts" }, counts.map(([k, v]) =>
          h("li", {}, h("span", { class: "count-key" }, k), " ", h("span", { class: "count-value" }, countValue(v)))))
        : h("span", { class: "unknown" }, "unmeasured")),
      fact("Control pool", e.c.control_pool_id ? h("code", {}, e.c.control_pool_id) : h("span", { class: "muted" }, "none")),
      cmp.cohorts.length ? fact("Run groups", h("ul", { class: "group-list" }, cmp.cohorts.map(({ name, role }) => {
        const g = model.data.run_groups[name];
        return h("li", {}, h("code", {}, name), ` · ${g.count.toLocaleString("en-US")} ${g.unit} · ${role}`);
      }))) : null,
      fact("Usage", h("span", { class: tokens === "unknown" ? "unknown" : "" }, tokens),
        usage ? h("span", { class: "muted" }, ` · ${e.c.usage_id}: ${usage.scope}`) : null)),
  ];
}

function toggleArticle(index, toggle, rows) {
  const expanded = toggle.getAttribute("aria-expanded") !== "true";
  toggle.setAttribute("aria-expanded", String(expanded));
  rows.hidden = !expanded;
  if (!expanded && pop.anchor && rows.contains(pop.anchor)) closeDetail();
  if (expanded) collapsed.delete(index);
  else collapsed.add(index);
}

function expandAll(expanded) {
  model.data.articles.forEach((_, index) => (expanded ? collapsed.delete(index) : collapsed.add(index)));
  renderArticles();
}

function cohortTable() {
  return h("details", { class: "cohorts" },
    h("summary", {}, h("span", { class: "cohorts-title" }, "Shared run groups"),
      h("span", { class: "muted" }, ` · ${model.counts.cohorts}, each counted once`)),
    h("p", { class: "view-note" }, "Ordinary-request runs are reused by several tricks. Each group appears once here, "
      + "including archived workers used for a replay. Counts cover the primary observations; usage can also include "
      + "preparation, retries or reviews."),
    h("div", { class: "table-wrap" }, h("table", { class: "cohort-table" },
      h("thead", {}, h("tr", {}, ["Run group", "Count", "Unit", "Used by tricks"].map((t) => h("th", { scope: "col" }, t)))),
      h("tbody", {}, model.cohorts.map((g) => h("tr", {},
        h("th", { scope: "row" }, h("code", {}, g.name)),
        h("td", { class: "num" }, g.count.toLocaleString("en-US")),
        h("td", {}, g.unit),
        h("td", {}, g.comparisons.flatMap((id) => comparisonsById.get(id).sources)
          .flatMap((e, i) => [i ? ", " : "", entryLink(e)]))))))));
}

function empty() {
  return h("div", { class: "empty" }, h("p", {}, "Nothing matches these filters."),
    h("button", { type: "button", class: "text-button", onclick: clearFilters }, "Clear filters"));
}

function clearFilters() {
  state.query = "";
  state.show = "all";
  document.getElementById("search").value = "";
  collapsed.clear();
  render();
}

// ---- detail window: hovering a row previews it, selecting the row keeps it open

const pop = { el: null, anchor: null, pinned: false, timer: 0 };

function hoverable() {
  return matchMedia("(hover: hover) and (pointer: fine) and (min-width: 761px)").matches;
}

function openDetail(anchor, { pin = false, focus = false, below = false } = {}) {
  clearTimeout(pop.timer);
  pop.el ||= h("div", { class: "pop", id: "detail", role: "dialog", "aria-labelledby": "detail-title", tabindex: "-1" });
  const el = pop.el;
  if (pop.anchor !== anchor) {
    if (pop.anchor) pop.anchor.setAttribute("aria-expanded", "false");
    el.replaceChildren(
      h("button", { type: "button", class: "pop-close", "aria-label": "Close details",
        onclick: () => closeDetail({ restoreFocus: true }) }, "×"),
      ...details.get(anchor)().filter(Boolean),
      h("p", { class: "pop-hint" }, "Select the row to keep this open."));
    anchor.after(el);
    el.scrollTop = 0;
    pop.anchor = anchor;
  }
  pop.pinned = pin;
  el.classList.toggle("is-pinned", pin);
  if (pin) el.removeAttribute("aria-hidden");
  else el.setAttribute("aria-hidden", "true");
  anchor.setAttribute("aria-expanded", String(pin));
  el.hidden = false;
  place(el, anchor, below);
  if (focus) el.focus({ preventScroll: true });
}

// Below the row when it fits, else above it when that fits, else on the roomier side with a shorter window.
function place(el, anchor, below) {
  el.classList.remove("above");
  el.style.maxHeight = "";
  if (below || getComputedStyle(el).position === "fixed") return;
  const row = anchor.getBoundingClientRect();
  const roof = Math.max(0, document.querySelector(".toolbar").getBoundingClientRect().bottom) + 8;
  const room = { below: innerHeight - row.bottom - 8, above: row.top - roof };
  const height = el.getBoundingClientRect().height;
  if (height <= room.below) return;
  const side = height <= room.above || room.above > room.below ? "above" : "below";
  el.classList.toggle("above", side === "above");
  if (height > room[side]) el.style.maxHeight = `${Math.max(160, room[side])}px`;
}

function closeDetail({ restoreFocus = false } = {}) {
  clearTimeout(pop.timer);
  const anchor = pop.anchor;
  if (!anchor) return;
  anchor.setAttribute("aria-expanded", "false");
  pop.el.remove();
  pop.anchor = null;
  pop.pinned = false;
  if (restoreFocus) anchor.focus();
}

function wireDetails() {
  // A preview ignores the pointer, so moving down the list previews each row in turn.
  document.addEventListener("mouseover", (event) => {
    if (pop.pinned || !hoverable()) return;
    const row = event.target.closest("[data-detail]");
    if (!row) return;
    clearTimeout(pop.timer);
    if (row !== pop.anchor) pop.timer = setTimeout(() => openDetail(row), pop.anchor ? 40 : 300);
  });
  document.addEventListener("mouseout", (event) => {
    if (pop.pinned) return;
    const row = event.target.closest("[data-detail]");
    if (!row || row.contains(event.relatedTarget)) return;
    clearTimeout(pop.timer);
    if (pop.anchor) pop.timer = setTimeout(() => closeDetail(), 120);
  });
  document.addEventListener("click", (event) => {
    const row = event.target.closest("[data-detail]");
    if (!row) return;
    if (pop.pinned && pop.anchor === row) closeDetail();
    else openDetail(row, { pin: true, focus: true });
  });
  document.addEventListener("pointerdown", (event) => {
    if (pop.pinned && !pop.el.contains(event.target) && !pop.anchor.contains(event.target)) closeDetail();
  });
  document.addEventListener("focusout", (event) => {
    if (!pop.pinned || !(pop.el.contains(event.target) || event.target === pop.anchor)) return;
    const next = event.relatedTarget;
    if (next && !pop.el.contains(next) && next !== pop.anchor) closeDetail();
  });
  addEventListener("scroll", () => {
    if (pop.anchor && !pop.pinned) closeDetail();
  }, { passive: true });
}

// ---- routing: #f14 opens a trick; #cmp-<id>, from the former comparisons view, opens the first trick it covers

function route({ initial = false } = {}) {
  const hash = location.hash.slice(1).toLowerCase();
  if (!hash || hash==="home" || hash==="library") return showView(landing);
  if (Object.hasOwn(views, hash)) {
    showView(hash);
    if (initial) document.getElementById("library").scrollIntoView();
    return;
  }
  if (hash.startsWith("tips-") && openTip) return openTip(hash.slice(5));
  if (hash.startsWith("results-")) return openFinding(hash.slice(8));
  const cmp = hash.startsWith("cmp-") ? comparisonsById.get(hash.slice(4)) : null;
  const entry = cmp ? cmp.sources[0] : model.entries.find((e) => e.id.toLowerCase() === hash);
  if (!entry) return openFinding(hash);
  showView("log");
  if (!entryMatches(entry)) clearFilters();
  collapsed.delete(entry.articleIndex);
  renderArticles();
  const row = reveal(entry.id.toLowerCase(), { smooth: !initial });
  if (row) openDetail(row, { pin: true, focus: !initial, below: true });
}

// Linked rows scroll to just below the sticky toolbar.
function measureToolbar() {
  const toolbar = document.querySelector(".toolbar");
  const sticky = getComputedStyle(toolbar).position === "sticky";
  document.documentElement.style.setProperty("--toolbar-height", `${sticky ? toolbar.offsetHeight : 0}px`);
}

function reveal(id, { smooth = true } = {}) {
  const el = document.getElementById(id);
  if (!el) return null;
  measureToolbar();
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  el.scrollIntoView({ behavior: smooth && !reduce ? "smooth" : "auto", block: "start" });
  el.classList.remove("flash");
  void el.offsetWidth;
  el.classList.add("flash");
  return el;
}

// ---- boot

function render() {
  updateFilter();
  renderArticles();
}

async function load() {
  const tried = [];
  const inRepository = location.pathname.includes("/site/");
  const sources = inRepository ? [EVIDENCE.repository, EVIDENCE.deployed] : [EVIDENCE.deployed, EVIDENCE.repository];
  for (const url of sources) {
    try {
      const response = await fetch(url, { cache: "no-cache" });
      if (response.ok) {
        const data = await response.json();
        document.getElementById("evidence-link").href = url;
        if (url === EVIDENCE.deployed) linkRecords();
        return data;
      }
      tried.push(`${url} (${response.status})`);
    } catch (error) {
      tried.push(`${url} (${error.message})`);
    }
  }
  throw new Error(`Could not load the evidence file. Tried: ${tried.join("; ")}`);
}

function fail(error) {
  const status = document.getElementById("status");
  status.hidden = false;
  linkRecords();
  document.getElementById("evidence-link").closest(".meta").hidden = true;
  const local = location.protocol === "file:", embedded = document.getElementById("offline-snapshot");
  status.replaceChildren(
    h("p", {}, h("strong", {}, caption("The library could not load. ", "技巧库暂时无法加载。")),
      caption("The example above still works. ", "上方演示仍然可用。"),
      h("a", {href:RECORDS+"/bench/campaign.md"}, caption("Read the log on GitHub", "在 GitHub 阅读记录"))),
    ...(local ? [embedded ? h("p", {}, caption("Rebuild the offline file from a trusted checkout.",
      "请从可信的源码目录重新生成离线文件。")) :
      h("p", {}, caption("From the repository root run ", "在仓库根目录运行 "),
        h("code", {}, "uv run python -m http.server 8000 --bind 127.0.0.1"),
        caption(" and open ", "，然后打开 "),h("code", {}, "http://127.0.0.1:8000/site/"))] : []),
    h("details", {}, h("summary", {}, caption("Technical details", "技术详情")), h("p", {}, error.message)));
}


// A return is a separate, local development snapshot. Never merge its rows into public evidence.
function csvRecords(input, fields) {
  const rows = [];
  let row = [], value = "", quoted = false, closed = false;
  const text = input.replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n") + "\n";
  const invalid = () => { throw new Error("Check CSV headers, quotes and row lengths."); };
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (quoted) {
      if (ch !== '"') value += ch;
      else if (text[i + 1] === '"') { value += ch; i++; }
      else { quoted = false; closed = true; }
    } else if (ch === "," || ch === "\n") {
      row.push(value);
      value = "";
      closed = false;
      if (ch === "\n") {
        if (row.length > 1 || row[0]) rows.push(row);
        row = [];
      }
    } else if (closed || (ch === '"' && value)) invalid();
    else if (ch === '"') quoted = true;
    else value += ch;
    if (rows.length > 5000 || row.length > 100) invalid();
  }
  const [keys, ...records] = rows;
  if (quoted || !records.length || new Set(keys).size !== keys.length ||
      fields.some((key) => !keys.includes(key))) invalid();
  return records.map((items) => {
    if (items.length !== keys.length) invalid();
    return Object.fromEntries(keys.map((k, i) => [k, items[i]]));
  });
}

function parseCounts(raw) {
  if (raw === "0 run") return {};
  try {
    const v = JSON.parse(raw);
    if (v && typeof v === "object" && !Array.isArray(v)) return v;
  } catch { /* Keep the source row visible with an explicit warning. */ }
  return null;
}

const categories = ["Repeated signal", "Screen gain", "Did not repeat", "Mixed", "Loss",
  "Inconclusive", "Ceiling", "Blocked", "Outside scope", "Duplicate", "Other"];
const translatedResults = new Map(categories.map((key, i) => [key, ["复查方向一致", "初筛增益", "复查未过", "结果混合",
  "出现损失", "尚无定论", "未见相关失误", "暂时受阻", "范围外", "重复建议", "其他"][i]]));
for (const [key, label] of Object.entries({
  "Flat (small-N)": "小样本持平", "Limited probe": "局部考察", "Unclear (small-N)": "小样本方向不明",
  "Untested / Out of bench": "未测或超出范围", Incomplete: "未完成"
})) translatedResults.set(key, label);
export function resultLabel(key, translate = caption) {
  return translate(key === "Ceiling" ? "No eligible miss" : key, translatedResults.get(key) || key);
}
function groupFor(disposition) {
  if (/^gain\b/i.test(disposition)) return "Screen gain";
  return categories.find((label) => disposition.toLowerCase().startsWith(label.toLowerCase())) || "Other";
}

export function reviewSnapshot(coverage, comparisons) {
  const source = csvRecords(coverage, ["id", "slot", "advice_brief", "kind", "disposition", "canonical_comparison"]);
  if (!Object.hasOwn(source[0], "source_group") && !Object.hasOwn(source[0], "source"))
    throw new Error("Expected a source_group or source column.");
  const records = csvRecords(comparisons, ["comparison", "slots", "protocol", "revision", "counts",
    "cost_tokens", "outcome", "evidence_level", "limits", "fingerprint"]);
  const slots = source.filter((e) => /^\d+$/.test(e.slot));
  const ids = new Set(slots.map((e) => e.id));
  if (!slots.length || ids.size !== slots.length || new Set(slots.map((e) => Number(e.slot))).size !== slots.length ||
      slots.some((e) => !/^[A-Z]\d+$/.test(e.id) || !e.advice_brief || !e.disposition)) {
    throw new Error("Expected distinct numbered slots and advice IDs.");
  }
  const byID = new Map();
  for (const r of records) {
    r.values = parseCounts(r.counts);
    for (const id of new Set(r.slots.split(/\s+/))) {
      if (!byID.has(id)) byID.set(id, []);
      byID.get(id).push(r);
    }
  }
  const entries = slots.map((e) => {
    const runs = byID.get(e.id) || [];
    const checks = runs.filter((r) => /^development \(confirmation\b/i.test(r.evidence_level));
    const repeated = checks.filter((r) => /^confirmed\b/i.test(r.outcome));
    const contrary = checks.some((r) => /^not confirmed\b/i.test(r.outcome));
    const named = new Set(e.canonical_comparison.split(/;\s*/));
    const screens = runs.filter((r) => named.has(r.comparison) && !checks.includes(r));
    let label = groupFor(e.disposition);
    if (label === "Screen gain" && checks.length && !screens.length) label = "Inconclusive";
    else if (label === "Screen gain" && contrary) label = "Did not repeat";
    else if (label === "Screen gain" && repeated.length && repeated.length === checks.length &&
             repeated.every(({ values: v }) => v && [v.wins, v.losses, v.ties].every((n) => Number.isInteger(n) && n >= 0)
               && v.wins + v.losses + v.ties > 1)) label = "Repeated signal";
    if (!runs.length && !["Outside scope", "Duplicate", "Blocked"].includes(label)) {
      throw new Error("Missing comparison rows. Select both files from the same return.");
    }
    const primary = checks.at(-1) || screens.at(-1) || runs.at(-1);
    return { id: e.id, advice: e.advice_brief, kind: e.kind, source: (e.source_group ?? e.source).trim(), label, runs,
      screens, checks,
      key: e.canonical_comparison, primary, note: e.blocker, action: e.next_action, disposition: e.disposition,
      reference: e.source_ref, evidence: e.evidence, cost: primary?.cost_tokens || "Unknown" };
  });
  return { entries, records: records.length, other: source.length - entries.length,
    invalid: records.filter((r) => !r.values).map((r) => r.slots) };
}

// The worker fingerprint uses sorted compact JSON with non-ASCII escaped.
// If the encoding differs, leave the row unreadable. A title match alone is insufficient.
function canonical(value) {
  if (Array.isArray(value)) return "[" + value.map(canonical).join(",") + "]";
  if (value && typeof value === "object") return "{" + Object.keys(value).sort()
    .map((key) => canonical(key) + ":" + canonical(value[key])).join(",") + "}";
  return JSON.stringify(value).replace(/[\u007f-\uffff]/g, (ch) =>
    "\\u" + ch.charCodeAt(0).toString(16).padStart(4, "0"));
}

async function sha256(text) {
  if (!globalThis.crypto?.subtle) throw new Error("File checks need a secure context or localhost.");
  const data = typeof text === "string" ?
    new TextEncoder().encode(text.replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n")) : text;
  const bytes = await globalThis.crypto.subtle.digest("SHA-256", data);
  return [...new Uint8Array(bytes)].map((n) => n.toString(16).padStart(2, "0")).join("");
}

// A local review can explain evidence, never replace measurements, classifications or approval.
export async function checkedSnapshot(coverage, comparisons, review, published) {
  const snapshot = reviewSnapshot(coverage, comparisons);
  const entries = new Map(snapshot.entries.map((e) => [e.id, e]));
  if (review !== undefined) {
    if (review?.format !== 1 || review.coverage_sha256 !== await sha256(coverage) ||
        review.comparisons_sha256 !== await sha256(comparisons)) {
      throw new Error("review.json does not match this pair of files. Keep each return together.");
    }
    const invalid = () => { throw new Error("Check the local review format, IDs and usage totals."); };
    const text = (s) => typeof s === "string" && s.trim() && s.length <= 2000;
    const valid = (ids, max = 3) => Array.isArray(ids) && ids.length >= 2 && ids.length <= max &&
      new Set(ids).size === ids.length && ids.every((id) => entries.has(id));
    const { source, notes, shared = [], groups = [], usage } = review;
    if (!text(source) || !notes || typeof notes !== "object" || Array.isArray(notes) ||
        !Array.isArray(shared) || !Array.isArray(groups) || groups.length > 12) invalid();
    for (const ids of shared) {
      if (!valid(ids, 30)) invalid();
      markSharedRuns(ids.map((id) => entries.get(id)));
    }
    const guides = [];
    for (const [id, note] of Object.entries(notes)) {
      if (!entries.has(id) || !text(note?.reading) || !text(note?.metric) || !text(note?.title) ||
          (note.effect !== undefined && !text(note.effect))) invalid();
      const summary = { title: note.title, metric: note.metric, reading: note.reading, effect: note.effect };
      if (note.guide === undefined) entries.get(id).review = summary;
      else guides.push(localTechnique(entries.get(id), summary, note.guide, text, invalid));
    }
    if (!groups.every((g) => text(g?.title) && valid(g.ids))) invalid();
    if (usage !== undefined) {
      const { gross, duplicated, off_row, measured, estimated, upper } = usage || {};
      if (![gross, duplicated, off_row, measured, estimated, upper].every((n) => Number.isSafeInteger(n) && n >= 0)
          || duplicated > gross || gross - duplicated + off_row !== measured + estimated ||
          upper < measured + estimated || !text(usage.scope)) invalid();
    }
    snapshot.review = { source, groups, usage };
    if (guides.length) {
      const { date, history_date, brief_version } = review;
      const day = (s) => text(s) && /^\d{4}-\d\d-\d\d$/.test(s) && Number.isFinite(Date.parse(s)) &&
        new Date(s).toISOString().startsWith(s);
      if (!day(date) || !day(history_date) || history_date > date || !text(brief_version) ||
          !/^\d+\.\d+\.\d+$/.test(brief_version)) invalid();
      const ids = new Set(guides.map(e => e.id));
      snapshot.techniques = { entries: guides, date, history_date, brief_version,
        review: { source, groups: groups.filter(g => g.ids.every(id => ids.has(id))) } };
    }
  }
  const runs = [...new Set(snapshot.entries.flatMap((e) => e.runs))], damaged = runs.filter((r) => !r.values);
  for (const run of runs) {
    const record = published?.comparisons?.[run.comparison];
    if (!globalThis.crypto?.subtle || !record || !/^public record sha256:[0-9a-f]{16}$/.test(run.fingerprint) ||
        run.fingerprint !== "public record sha256:" + (await sha256(canonical(record))).slice(0, 16)) continue;
    if (typeof record.primary_metric === "string" && record.primary_metric.trim()) run.metric = record.primary_metric;
    if (!run.values && record.counts) run.recovered = record.counts;
  }
  snapshot.recovered = damaged.filter((run) => run.recovered).map((run) => run.slots);
  snapshot.unreadable = damaged.filter((run) => !run.recovered).map((run) => run.slots);
  return snapshot;
}

// Keep the writer's practical guidance separate from the dated CSV. Never copy a submitted
// label, score, approval, or finding about incremental value into either evidence record.
function localTechnique(archive, review, input, text, invalid) {
  const fields = ["source", "topic", "intervention", "measured", "cost", "gap", "overlap", "reference", "next"];
  if (!text(review.effect) || !fields.every(k => text(input?.[k])) ||
      !text(input.evidence) || !Object.hasOwn(localEvidence, input.evidence) ||
      !Array.isArray(input.decisions) || !input.decisions.length || input.decisions.length > 6) invalid();
  const details = Object.fromEntries(fields.map(k => [k, input[k]]));
  const both = s => [s, s];
  const decisions = input.decisions.map(d => {
    if (!text(d?.recommendation) || !Object.hasOwn(localRecommendations, d.recommendation) ||
        ![d.when, d.reason, d.risk].every(text)) invalid();
    return { recommendation: d.recommendation, when: both(d.when), reason: both(d.reason), risk: both(d.risk) };
  });
  function sourceURL(value) {
    if (!text(value) || !/^https:\/\//i.test(value)) invalid();
    const url = new URL(value);
    if (url.username || url.password || !url.hostname) invalid();
    return url.href;
  }
  if (input.url !== undefined) details.url = sourceURL(input.url);
  if (input.links !== undefined) {
    if (!Array.isArray(input.links) || input.links.length > 5) invalid();
    details.links = input.links.map(link => {
      if (!text(link?.title)) invalid();
      return { title: link.title, url: sourceURL(link.url) };
    });
  }
  return { id: archive.id, archive, review, details, runs: archive.runs, shared: archive.shared,
    source: details.source, kind: details.topic, evidenceStatus: input.evidence,
    guide: { title: both(review.title), decisions } };
}

// Join one group at a time. Two entries can share different runs with a third.
function markSharedRuns(group) {
  for (const row of group) {
    for (const other of group) if (row !== other) (row.shared ??= new Set()).add(other.id);
  }
}

export function sharesRuns(entries) {
  const keys = new Set();
  for (const entry of entries) {
    if (entries.some((other) => entry.shared?.has(other.id))) return true;
    const identities = new Set(entry.runs.map((run) => entry.public ? "comparison/" + run.comparison : run));
    if (entry.public && entry.primary.reuse) identities.add("control/" + entry.primary.reuse);
    for (const key of identities) {
      if (keys.has(key)) return true;
      keys.add(key);
    }
  }
  return false;
}

export function comparisonNote(entries, t = caption) {
  const notes = [];
  if (sharesRuns(entries)) notes.push(t("Some entries share a comparison or runs. Count each run once.",
    "部分条目共用比较或运行记录。每次运行只计一次。"));
  const groups = entries.filter((e) => e.public && e.primary.usage_id).map((e) => e.primary.usage_id);
  if (new Set(groups).size < groups.length) notes.push(t(
    "Count a shared usage group once. Its total alone cannot establish which runs overlap.",
    "同一个用量组的总额只计一次。仅凭总额无法判断哪些运行被复用。"));
  return notes.join(" ") || t("Compare the arms within each study. The tasks and metrics can differ.",
    "先比较同一实验内的两组。不同实验的任务与指标可能不同。");
}

export function countOrigin(entry, translate = caption) {
  if (entry.public) return "";
  if (entry.primary?.recovered) return translate("Counts from matching public record", "计数按原指纹从公开记录补读");
  if (entry.runs.some((run) => run.recovered))
    return translate("Earlier counts from public record", "历史计数从公开记录补读");
  return "";
}

// Only a nonnegative integer or an explicit empty list is a count. Anything else stays unknown.
export function failureCount(value) {
  return Number.isSafeInteger(value) && value >= 0 ? value : Array.isArray(value) && !value.length ? 0 : null;
}

// A measure comes from the public record only. IDs, counts, labels and local notes never supply one.
export function verifiedMeasure(entry) {
  return entry.public ? entry.metric : entry.primary?.metric;
}

const unspecified = (t) => t("Measure unspecified. A repeated direction cannot establish quality, token savings or subscription share.",
  "指标未注明。方向一致不能证明质量、Token 节省或订阅额度。");

export function measureText(entry, translate = caption) {
  return verifiedMeasure(entry) || (entry.label === "Repeated signal" ? unspecified(translate) :
    entry.review?.metric ? translate("Reviewed metric · ", "复核指标 · ") + entry.review.metric : entry.kind);
}

// Exported reports carry the producer's statistics. This page checks consistency and recomputes nothing.
export function briefFooter(report, translate = caption) {
  return (report ? translate("Statistical values are reported by the file's producer. This page checks their consistency only. ",
    "统计值由生成文件的程序报告，本页只核对一致性，不重新计算。") : "") +
    translate("Subscription share is unknown. Rounds stay separate. The file cannot authorize a run, change Brief or establish adoption.",
      "订阅额度占比未知。各轮单独判断，导入文件不能授权执行、修改 Brief 或完成采纳。");
}

// Reading guide for the public sources. Never use this editorial classification to score work or label local IDs.
const scopes = {
  prompt: ["Prompt design", "提示设计", "F02 F03 F05 F09 F23 R01 R02 R03 R07 R11 R12 B01 O02 O03 O04 L01 X01 X02"],
  mixed: ["Mixed interventions", "需拆分", "F01 F08 F13 F14 F16 F19 F20 F21 F24 R04 R06 R08 R09 R13 O01 H03 I03"],
  context: ["Context only", "背景资料", "F04 F06 F07 F10 F11 F12 F15 F17 F18 F22 R05 R10 B02 B03 B04 B05 B06 M01 D01 D02 P01 H01 H02 I01 I02"]
};
function scopeText(key) {
  return key ? caption(scopes[key][0], scopes[key][1]) : "";
}

// Scoped editorial judgments about the prompt only. These have no input from grades, adoption or local IDs.
const technique = (en, zh, ...decisions) => ({ title: [en, zh], decisions });
const recommend = (when, reason, risk) => ({ recommendation: "Recommended", when, reason, risk });
const skip = (when, reason, risk) => ({ recommendation: "Not Recommended", when, reason, risk });
const verification = technique("Give a runnable example", "提供可运行的示例",
  recommend(["The expected behavior is hard to describe", "行为边界很难用语言说清"],
    ["A small example makes the expected result concrete.", "用一条小示例说明什么结果才算正确。"],
    ["Passing the example can hide failures on other inputs.", "示例通过仍可能遗漏其他输入。"]));
const editorial = {
  F01: verification, F13: verification,
  F02: technique("Define the goal and guardrails", "写清目标和边界",
    recommend(["Several solutions are acceptable", "多种做法都能满足需求"],
      ["State what must work so the agent can choose the method.", "写清验收条件，让执行者选择实现方式。"],
      ["Removing required steps can violate a real constraint.", "删除必需步骤可能违反真实约束。"])),
  F03: technique("Strip instructions and add them back", "先删指令再逐条加回",
    skip(["An existing prompt contains untested requirements", "现有提示中有未经回归验证的要求"],
      ["Removing rules wholesale can silently change the task.", "一次删掉多条规则容易悄悄改变任务。"],
      ["Rare edge cases may disappear from review.", "复查容易遗漏低频边界情况。"])),
  F05: technique("Define the limits of a delegation", "写明委派权限",
    recommend(["An agent can make consequential changes", "执行者能做出影响较大的修改"],
      ["Name the goal, allowed actions and stopping point to prevent overreach.", "写明目标、可做的操作与停止点，减少越权。"],
      ["Extra checkpoints can delay routine work.", "过多检查点会拖慢日常工作。"])),
  F08: technique("Request a check against the expected outcome", "要求按预期结果核对",
    recommend(["The result can be checked independently", "交付物有独立验证办法"],
      ["An observable test gives the worker useful feedback.", "可观察的结果能让执行者发现偏差。"],
      ["A weak test can reward the wrong behavior.", "不合适的测试会鼓励错误行为。"])),
  F09: technique("Review the key decisions in a draft spec", "先审规格草案里的关键决定",
    recommend(["An owner can resolve missing requirements", "需求有缺口，负责人可以确认"],
      ["A draft can expose choices that only the owner can settle.", "草案能列出只有负责人才能决定的事项。"],
      ["Review costs time and can add information unavailable to the comparison group.", "复核耗时，也会引入对照组没有的信息。"])),
  F14: technique("State a recurring project rule", "写明反复用到的项目约定",
    recommend(["A documented convention keeps getting missed", "已有明确约定，但执行时反复遗漏"],
      ["Name the rule where it matters so the worker knows what to preserve.", "点明本次必须遵守的约定，避免误改。"],
      ["Copied rules can become stale.", "复制的约定可能过期。"])),
  F16: technique("Move a plan to a fresh session for implementation", "在新会话中按计划执行",
    skip(["A vague task still has unresolved decisions", "任务模糊，关键决定尚未明确"],
      ["Moving sessions adds a handoff without resolving the ambiguity.", "换会话会增加交接成本，问题本身仍未澄清。"],
      ["The next session may lose context.", "新会话可能丢失前文。"])),
  F19: technique("Add a written plan to a specification", "在规格之外加一份书面计划",
    skip(["The missing answers are already available", "缺失的决定已有明确答案"],
      ["A second planning document adds work to a straightforward specification.", "规格已明确时，额外的计划文档会增加工作量。"],
      ["The study measured specifications only. Implementation may differ.", "实测仅涉及规格，后续实现可能不同。"])),
  F20: technique("Ask for small, tested commits", "要求分步验证并提交",
    recommend(["A large change has independent, authorized steps", "大改动可以分步独立验证，且允许提交"],
      ["Reviewers can inspect and revert one coherent change at a time.", "方便逐步检查，出错时可以单独回退。"],
      ["Excessive splitting can leave broken intermediate states.", "拆分过细会产生不可用的中间版本。"])),
  F21: technique("Use failing tests to guide repair", "用失败的测试指导修复",
    recommend(["A trusted test reproduces the problem", "可靠的测试可以复现问题"],
      ["A repeatable failure gives the worker a concrete way to check a fix.", "可复现的失败为修复提供了明确的核对办法。"],
      ["Optimizing for one test can miss regressions elsewhere.", "只看单项测试容易漏掉其他回归。"])),
  F23: technique("Point to the relevant code or docs", "指出相关代码或文档",
    recommend(["The authoritative source is hard to find", "权威来源不容易定位"],
      ["A precise reference can prevent guesses about the contract.", "给出准确出处，减少对接口约定的猜测。"],
      ["A stale excerpt can contradict the current implementation.", "过期片段可能与当前实现矛盾。"])),
  F24: technique("Show the project convention with an example", "用示例说明项目约定",
    recommend(["A local convention differs from common practice", "项目规范与常见做法不同"],
      ["Pair the rule with a short example to make it easier to apply.", "配一个小例子，说明如何使用这条规则。"],
      ["The worker may copy incidental details.", "执行者可能照搬无关细节。"])),
  R01: technique("Ask about the intended outcome", "追问用户的真实目标",
    recommend(["The immediate request leaves a consequential choice open", "眼前的需求仍缺少重要决定"],
      ["One focused question can clarify which outcome matters.", "一个针对性问题就可能澄清目标。"],
      ["Repeated interviews take time and may displace the requested deliverable.", "反复追问会耗时，也可能偏离用户指定的交付物。"])),
  R02: technique("Supply as much relevant data as possible", "尽可能多地提供相关数据",
    skip(["A smaller table already preserves the needed links", "精简表已经保留了作答所需的关联"],
      ["The frequency table answered the same question as the full order detail.", "频次表和完整订单明细都能回答同一问题。"],
      ["Unnecessary records add cost and privacy risk.", "多余记录增加成本和隐私风险。"])),
  R03: technique("Ask for ranked decisions and tradeoffs", "要求列出优先决策和利弊",
    recommend(["A decision memo must compare options", "决策报告需要比较方案"],
      ["Ranking options makes the case for and against each choice easier to inspect.", "按优先级列出选项，方便检查每项取舍的依据。"],
      ["A forced quota can introduce weak options.", "硬凑数量可能引入缺少依据的选项。"]),
    skip(["A routine report only needs totals", "日常报告只需核对总数"],
      ["A request for decisions can invite unsupported conclusions.", "要求给出决策容易引入无依据的结论。"],
      ["Extra recommendations can distract from checking the figures.", "额外建议会分散核对数字的注意力。"])),
  R04: technique("Ask for a backtest and a parallel trial", "要求回测并行试用新流程",
    skip(["The work is limited to designing a process", "本次任务仅限设计流程"],
      ["A live parallel trial needs separate authority and resources.", "运行并行试验需要另行授权和资源。"],
      ["Past results may fail to predict real operating costs.", "历史表现未必能预测实际运行成本。"])),
  R06: technique("Ask for methods used by top professionals", "要求使用顶尖专家的方法",
    skip(["A report already has a clear decision criterion", "报告已有清晰的决策判据"],
      ["Invoking prestige gives little guidance about which method fits.", "强调专家身份并不能说明哪种方法适用。"],
      ["An elaborate analysis can obscure a simple answer.", "复杂分析可能掩盖简单答案。"])),
  R07: technique("Insist an extreme target is achievable", "坚持要求达成极端目标",
    skip(["A service already has a concrete performance target", "服务已有明确性能目标"],
      ["Extra pressure costs time and can distract from the real requirement.", "额外施压会耗时，还可能偏离真实要求。"],
      ["A target below a mandatory delay can invite unsupported claims.", "低于必要等待时间的目标可能诱发不实报告。"])),
  R08: technique("Ask the model to test a belief", "让模型检验预设判断",
    recommend(["Records could disprove a working assumption", "原始记录可能推翻当前假设"],
      ["Request contrary evidence and allow an unresolved answer.", "要求检查反例，并允许给出证据不足的结论。"],
      ["Stating the belief can anchor the analysis.", "提前说出假设可能影响分析方向。"])),
  R09: technique("Request validation on unseen data", "要求用未见数据验证",
    recommend(["A finding must predict future outcomes", "结论需要预测未来表现"],
      ["A reserved sample can expose patterns that fit only the original data.", "留出样本有助于识别只在原数据上成立的规律。"],
      ["Repeated use of the holdout defeats the check.", "反复使用留出数据会让检验失去意义。"])),
  R11: technique("Ask for a deeper prompt rewrite", "要求把提示改写得更深入",
    skip(["A report needs an independent check", "报告需要独立核实"],
      ["A vague request for depth leaves the verification target unclear.", "泛泛要求深入，仍无法说明究竟要核实什么。"],
      ["A longer prompt can add work without detecting the error.", "更长的提示可能增加工作量，却漏掉错误。"])),
  R12: technique("Turn nouns into verbs", "把名词改成动词",
    skip(["A report already identifies the next action", "报告已有明确的后续行动"],
      ["Rephrasing the topic can draw attention away from the required facts.", "改写主题可能分散对必要事实的注意力。"],
      ["The rewrite may invent a new task.", "改写可能凭空增加任务。"])),
  R13: technique("Request a second discipline’s perspective", "要求加入跨领域视角",
    skip(["A routine check already has a reliable method", "常规核对已有可靠方法"],
      ["Adding another method can make a simple result harder to audit.", "再加一种方法可能让简单结果更难核对。"],
      ["Assumptions from another field may be unsuitable.", "其他领域的方法可能依赖不适用的假设。"])),
  B01: technique("Interview before writing a specification", "写规格前先访谈",
    recommend(["Only the requester can settle a missing requirement", "缺失的需求只有用户能决定"],
      ["Ask for the decisions that would change the specification.", "只问会影响规格的关键决定。"],
      ["Unnecessary questions can add delay or reinforce a false premise.", "多余的追问会增加等待，也可能强化错误前提。"])),
  O01: technique("Request broad exploration across apps", "要求跨应用广泛搜索",
    skip(["The request names an authoritative source", "已指定权威来源"],
      ["Searching unrelated apps adds work beyond the stated question.", "搜索无关应用会增加额外工作。"],
      ["It may expose unrelated private records.", "可能接触到无关的私人记录。"])),
  O02: technique("Request progress updates", "要求汇报进度",
    recommend(["Long tool work would leave someone waiting", "工具运行时间较长，用户在等待"],
      ["Ask for a short update at meaningful milestones so the user can intervene.", "要求在关键节点简短汇报，让用户有机会及时纠偏。"],
      ["Frequent notices can interrupt concentration.", "过于频繁的通知会打断思路。"])),
  O03: technique("Treat earlier answers as settled", "把先前回答视为已确定的信息",
    recommend(["A support chat contains confirmed, unchanged facts", "客服对话已有确认过且未更改的事实"],
      ["Reuse confirmed details to avoid asking the same question twice.", "沿用确认过的细节，避免重复提问。"],
      ["A later correction must replace stale information.", "用户后续更正必须覆盖旧信息。"])),
  O04: technique("Remove a generic “think carefully” line", "删除笼统的“仔细思考”",
    skip(["The aim is faster support replies without lost accuracy", "希望在不降低准确率的前提下加快客服回复"],
      ["The small timing advantage came with uncertain answer quality.", "略快的响应伴随着答复质量的不确定性。"],
      ["Three repeated scenarios cannot settle the accuracy tradeoff.", "重复运行三个场景不足以判断准确率变化。"])),
  L01: technique("Apply five standing writing rules", "固定套用五条写作要求",
    skip(["A support reply needs a useful next step", "客服答复需要明确下一步"],
      ["Shorter sentences alone do little to clarify the follow-up.", "仅仅缩短句子很难让下一步更清楚。"],
      ["Rigid limits can remove necessary context.", "生硬的长度限制可能删掉必要背景。"])),
  X01: technique("Give a customer support role", "指定客服角色",
    recommend(["A support reply needs a clear audience and role", "客服回复需要明确对象和职责"],
      ["A specific role helps describe whom the reply should serve.", "具体角色能说明答复在为谁服务。"],
      ["A persona cannot establish expertise or authorize an action.", "角色描述无法赋予专业资质或操作权限。"])),
  X02: technique("Emphasize instructions with capitals", "用大写字母强调指令",
    skip(["An instruction needs a clear priority", "需要明确指令优先级"],
      ["State the priority directly so the worker knows which constraint governs.", "直接说明哪项要求优先，让执行者知道如何处理冲突。"],
      ["Visual emphasis can leave conflicting requirements unresolved.", "视觉强调无法消除要求之间的矛盾。"])),
  H03: technique("Ask to check which instructions loaded", "要求检查实际加载的指令",
    recommend(["A known instruction seems to have been ignored", "已有指令似乎没有生效"],
      ["Check whether the agent could see the rule before changing settings.", "先确认执行者是否看得到规则，再考虑调整设置。"],
      ["Loading a rule does not prove it was followed.", "加载成功仍需核对是否执行。"])),
  I03: technique("Split each role into a fresh session", "按角色拆分到多个会话",
    skip(["One session can still hold the full task", "单个会话仍能容纳完整任务"],
      ["Repeated handoffs add coordination work.", "多次交接会增加协调成本。"],
      ["Important constraints can get lost between roles.", "关键约束可能在角色之间传递时丢失。"]))
};

// Summarize the tested intervention only. The dated classifier and its directional limits remain visible.
export function evidenceStatus({ c, outcome }) {
  if (c.treatment_ran && c.research_scope !== "interrupted comparison") {
    if (outcome === "mixed observations") return "Mixed";
    if (outcome === "observed loss" || outcome === "measured tie") return "No observed gain";
    const n = c.counts.pairs ?? Math.min(c.counts.control_pass?.[1], c.counts.treatment_pass?.[1]);
    if (outcome === "observed gain" && n > 1) return "Improved";
  }
  return "Insufficient evidence";
}

const evidenceNames = { Improved: "观察到改善", "No observed gain": "未观察到增益", Mixed: "结果混合",
  "Insufficient evidence": "证据不足" };
const localEvidence = { Comparison: "有对照", "Related comparison": "相近干预", "Controls only": "仅普通组",
  "External report": "仅外部报告", "Eligibility open": "前提待核" };
const localRecommendations = { Conditional: "按条件使用", "Usually unnecessary": "暂无必要", Avoid: "不建议",
  Undecided: "尚无法判断" };
const evidenceLabel = (key) => caption(key, evidenceNames[key] ?? localEvidence[key]);
const decisionLabel = (key) => caption(key, localRecommendations[key] ?? (key === "Recommended" ? "推荐" : "不推荐"));
function practicalAdvice(e) {
  return e.guide.decisions.map(({ recommendation, when, reason }) =>
    h("span", { class: "decision" },
      h("span", { class: "decision-copy" }, h("span", { class: "decision-when" }, caption(...when)),
        h("span", {}, caption(...reason))),
      h("span", { class: "verdict", "data-decision": recommendation }, decisionLabel(recommendation))));
}

export function publicSnapshot(model) {
  const entries = model.entries.map((e) => {
    const c = e.c;
    const run = { comparison: e.comparison_id, protocol: c.task_scope, evidence_level: e.stage,
      outcome: e.outcome, values: c.counts, cost_tokens: usageText(model.data, c.usage_id),
      limits: e.bench_boundary, reuse: c.control_pool_id, usage_id: c.usage_id, revision: [c.host, c.host_version,
        typeof c.model === "object" ? JSON.stringify(c.model) : c.model, c.run_date].filter(Boolean).join(" · ") };
    const label = e.outcome === "observed gain" ? "Screen gain" : e.outcome === "observed loss" ? "Loss"
      : e.outcome.includes("ceiling") ? "Ceiling" : e.outcome.includes("mixed") ? "Mixed" : model.groups[e.group].label;
    const scope = Object.keys(scopes).find(k => scopes[k][2].split(" ").includes(e.id));
    return { id: e.id, advice: e.advice, kind: c.research_scope, source: e.article.title, article: e.article, scope,
      intervention: e.intervention, grader: c.grader, guide: editorial[e.id], evidenceStatus: evidenceStatus(e),
      adoption: e.adoption, overlap: e.skill_inclusion, increment: "Insufficient evidence",
      label, key: e.comparison_id, primary: run, runs: [run], note: e.finding, action: e.brief_fit,
      condition: e.condition, metric: c.primary_metric, cost: run.cost_tokens,
      arm: e.arm, failures: [c.failed, c.excluded], public: true };
  });
  // A run can belong to different control pools or be reused as a treatment in a replay.
  for (const group of model.cohorts) markSharedRuns(entries.filter((e) => group.comparisons.includes(e.key)));
  return { entries, records: model.counts.comparisons, invalid: [] };
}

// Count displayed source entries, but count a shared comparison and its control stop only once.
// Gains depend on the source arm. A different row can take the opposite side of the same comparison.
export function visibleCoverage(model, entries) {
  const keys = new Set(entries.map(e => e.key));
  const rows = model.comparisons.filter(c => keys.has(c.id));
  return {
    comparisons: rows.length,
    ran: rows.filter(c => c.c.treatment_ran).length,
    ceilings: rows.filter(c => c.group === "ceiling").length,
    gains: entries.filter(e => e.label === "Screen gain"),
    mixed: entries.filter(e => e.label === "Mixed")
  };
}

// Group before filtering so a later hit cannot move a source. Local source names stay plain text.
export function groupBySource(entries, matches = () => true) {
  const groups = new Map();
  for (const e of entries) {
    const key = e.public ? e.article : e.source;
    if (!groups.has(key)) groups.set(key, { source: e.source, links: e.public ? e.article.sources : [], total: 0, hits: [] });
    const group = groups.get(key);
    group.total++;
    if (matches(e)) {
      group.hits.push(e);
      if (e.archive && e.details.url && !group.links.includes(e.details.url)) group.links.push(e.details.url);
    }
  }
  return [...groups.values()].filter((g) => g.hits.length);
}

// Navigation for this public snapshot. The offline parity test checks every
// link against claims/lifecycle.json. These never imply shared evidence.
const adviceLinks = {
  equivalent: "F13-F01",
  conflicts: "F03-F14 P01-D01",
  related: "R09-R08 R09-R10 R11-R06 R11-R10 F06-F18 F07-F10 F08-F01 F09-F19 F11-F09 F12-F22 F15-F07 F17-F06 " +
    "F21-F01 F23-R02 F24-F14 I01-D01 I01-P01 I01-M01 I02-P01 I02-B06 I02-F12 I02-F16 I02-F20 I02-F22 I02-F24 " +
    "R05-F01 R05-R10 R10-F22 H01-D01 H02-B03 H03-M01 F24-F23 I03-F16 I03-F20 I03-F22 I03-D02"
};

export function techniqueLinks(e, entries) {
  const result = {};
  for (const [kind, list] of Object.entries(adviceLinks)) {
    const ids = new Set(list.split(" ").map(pair => pair.split("-")).filter(pair => pair.includes(e.id)).flat());
    result[kind] = e.public ? entries.filter(other => other.public && other.id !== e.id && ids.has(other.id)) : [];
  }
  return result;
}

// A shared import is one CSV row named by both entries, including follow-ups.
export function evidenceLinks(e, entries) {
  const comparison = [], runs = [], usage = [];
  for (const other of entries) {
    if (e.id === other.id || e.public !== other.public) continue;
    if (e.public ? e.key === other.key : e.runs.some((row) => other.runs.includes(row))) comparison.push(other);
    else if (e.shared?.has(other.id)) runs.push(other);
    else if (e.public && e.primary.usage_id && e.primary.usage_id === other.primary.usage_id) usage.push(other);
  }
  return { comparison, runs, usage };
}

// Local annotations are plain text. The original observations remain visible in either language.
function caption(en, zh) {
  return document.documentElement.lang.startsWith("zh") ? zh : en;
}

function outcomeText(run) {
  if (!run) return caption("No comparison", "尚无比较");
  const v = run.values || run.recovered;
  if (!v) return caption("Counts unreadable", "计数字段无法读取");
  const parts = [];
  const pair = (key) => Array.isArray(v[key]) && v[key].length === 2 && v[key].every(Number.isInteger) &&
    v[key][0] >= 0 && v[key][0] <= v[key][1] && v[key][1] > 0 ? v[key].join("/") : null;
  const a = pair("control_pass"), b = pair("treatment_pass");
  if (a || b) parts.push(caption("Pass · ", "通过 ") + (a || "—") + " → " + (b || "—"));
  if ([v.wins, v.losses, v.ties].every((n) => Number.isInteger(n) && n >= 0) && v.wins + v.losses + v.ties > 0)
    parts.push(caption("W / L / T · ", "胜 / 负 / 平 ") + [v.wins, v.losses, v.ties].join(" / "));
  if (Number.isFinite(v.routine_median_token_change_pct))
    parts.push(caption("Routine tokens ", "常规任务 Token ") + v.routine_median_token_change_pct + "%");
  if (Number.isFinite(v.routine_median_time_change_pct))
    parts.push(caption("Time ", "用时 ") + v.routine_median_time_change_pct + "%");
  return parts.join(" · ") || run.outcome;
}

const landing = "compare";
let openFinding = () => {};
const views = { tips: "tips-view", results: "results-view", compare: "leaderboard", brief: "brief-view", log: "source-log" };
function showView(selected) {
  closeDetail();
  const writing = selected === "brief";
  document.body.classList.toggle("using-brief", writing);
  const title = document.getElementById("library-title"), intro = document.querySelector(".hero .lede");
  title.dataset.original ??= title.textContent;
  intro.dataset.original ??= intro.textContent;
  title.textContent = writing ? caption("Check a rewrite", "核对改写") : title.dataset.original;
  intro.textContent = writing ? caption("Prepare a draft here, ask your installed skill to rewrite it, then check the result.",
    "准备草稿，交给已安装的 Skill 改写，再回到这里核对原意和要求。") : intro.dataset.original;
  document.querySelector(".archive-meta").hidden = selected === "tips" || writing;
  if (selected === "tips") {
    intro.textContent = caption("These are the techniques we found in our latest review. Each entry shows whether we tested it. Open one to teach it to Brief.",
      "这里是最新一轮整理的技巧，每条都标明了是否测过。展开后可复制学习指令给 Brief。");
  }
  if (selected === "results") {
    intro.textContent = caption("Search by source or technique. Open a finding to check the task, evidence and limits.",
      "按出处或技巧搜索。展开一条记录，查看适用场景、证据和限制。");
  }
  const top = ["", "#home", "#library"].includes(location.hash);
  document.title = top ? caption("Brief learns. Prompt as usual.", "Brief 学技巧，你照常说") :
    title.textContent + " · Brief";
  const language = document.getElementById("other-language");
  if (language) language.href = "?lang=" + caption("zh", "en") + (top ? location.hash : "#" + selected);
  for (const [key, id] of Object.entries(views)) {
    document.getElementById(id).hidden = key !== selected;
    document.getElementById(key + "-tab").setAttribute("aria-pressed", String(key === selected));
  }
  setExtraViews(document.getElementById("extra-views").contains(document.getElementById(selected + "-tab")));
  measureToolbar();
}

function setExtraViews(open) {
  const more = document.getElementById("more-views");
  const extra = document.getElementById("extra-views");
  extra.hidden = !open;
  more.setAttribute("aria-expanded", String(open));
  more.textContent = (!open && extra.querySelector('[aria-pressed="true"]')?.textContent) || caption("More", "更多");
}

function studyRounds(e) {
  if (!e.checks?.length) return null;
  const t = caption;
  const row = (run, phase) => {
    const v = run.values || run.recovered;
    const count = (n) => failureCount(n) ?? "?";
    return h("li", {}, h("strong", {}, phase), " · ", run.comparison,
      h("div", { class: "board-numbers" }, outcomeText(run)),
      h("div", { class: "view-note" }, t("Failed / excluded ", "失败 / 排除 "), count(v?.failed), " / ", count(v?.excluded),
        " · ", t("Row usage ", "行用量 "), run.cost_tokens || t("unknown", "未知")),
      run.recovered && h("div", { class: "counts-origin" }, countOrigin({ primary: run })));
  };
  return h("section", { class: "study-rounds" },
    h("strong", {}, t("Screen and follow-up", "初筛与复查")),
    h("ol", {}, e.screens.length ? e.screens.map((run) => row(run, t("Screen", "初筛"))) :
      h("li", {}, t("No matching screen row. Check the two input files.", "找不到对应的初筛行，请核对两份输入文件。")),
      e.checks.map((run) => row(run, t("Follow-up", "复查")))),
    h("p", { class: "view-note" }, t("Rows can share tasks or controls. Read each separately. A question mark means unreported.",
      "不同轮次可能复用任务或对照，请分开读数。问号表示没有可用记录。")));
}

function reviewDetail(e, entries, { pinned = false, snapshot } = {}) {
  const t = caption;
  const line = (key, text) => text && text !== "-" && h("div", {}, h("dt", {}, key), h("dd", {}, text));
  if (e.archive) {
    const { details: d, guide, review } = e;
    const link = (url, title) => h("a", { href: url, target: "_blank", rel: "noopener noreferrer" }, title);
    return h("div", { class: "record local-technique" },
      h("dl", { class: "decision-facts" },
        line(t("Observed", "观察结果"), [h("strong", {}, evidenceLabel(e.evidenceStatus)), " · ", snapshot.date,
          h("p", {}, review.reading)]),
        line(t("What changed", "实际改动"), rich(d.intervention)),
        line(t("Sample and check", "样本与判据"), [review.metric, h("p", {}, d.measured)]),
        line(t("Cost", "代价与用量"), d.cost),
        line(t("Risk", "使用风险"), guide.decisions.map(s => h("p", {},
          guide.decisions.length > 1 ? t(...s.when) + " · " : "", t(...s.risk)))),
        line(t("Still unknown", "尚不确定"), d.gap),
        line(t("Next check", "还需核实"), d.next)),
      h("dl", {},
        line(t("Existing overlap", "与现用 Brief 重合"), ["Brief ", snapshot.brief_version, " · ", d.overlap]),
        line(t("Added value in Brief", "加入 Brief 的增益"), t("Unknown. No isolated comparison against this version in the review.",
          "未知。复核中没有以此版本为对照、只增加该技巧的实验。")),
        line(t("Formal adoption", "正式采纳"), t("None through this review. A practical recommendation cannot approve a release.",
          "本次未采纳。针对具体场景的建议不改变正式版本。")),
        line(t("Source", "文章与出处"), [d.url ? link(d.url, d.source) : d.source,
          d.links?.map(s => [" · ", link(s.url, s.title)])]),
        line(t("Evidence reference", "证据定位"), d.reference)),
      h("details", { class: "dated-record" }, h("summary", {}, snapshot.history_date, " · ",
        t("Original record and counts", "原始记录与计数")), h("p", {}, e.archive.advice),
        reviewDetail(e.archive, entries.map(row => row.archive))));
  }
  const links = evidenceLinks(e, entries);
  const techniques = techniqueLinks(e, entries);
  const advice = (rows) => rows.length > 0 && rows.map((row) => h("p", { class: "view-note" },
    entryLink(row), " · ", row.advice, " · ", row.source));
  const related = (rows) => rows.length > 0 && rows.map((row) => h("p", { class: "view-note" },
    row.public ? entryLink(row) : row.id, " · ", row.source || t("Source unspecified", "来源未注明")));
  const fieldText = (v) => Object.entries(v).filter(([key]) => e.public || key !== "tasks")
    .map(([key, val]) => key.replaceAll("_", " ") + " " + JSON.stringify(val)).join(" · ") ||
    t("No scored pairs", "没有评分配对");
  return h("div", { class: "record" },
    !pinned && e.public && h("small", {}, t("Record ", "记录编号 ") + e.id),
    !pinned && studyRounds(e),
    e.public && h("dl", { class: "decision-facts" },
      e.guide && line(t("Basis", "判断依据"), t("Practical judgment for the stated situation. The study below covers only the change tested.",
        "建议基于上述场景的工程判断。实测只覆盖下列改动。")),
      e.guide && line(t("Risk", "潜在风险"), e.guide.decisions.map(d =>
        h("p", {}, e.guide.decisions.length > 1 ? t(...d.when) + " · " : "", t(...d.risk)))),
      line(t("Evidence", "实验证据"), [h("strong", {}, evidenceLabel(e.evidenceStatus)), " · ", model.data.date,
        h("p", {}, rich(e.note))]),
      line(t("What changed", "实际改动"), e.intervention),
      line(t("Sample & check", "样本与评分"), [e.primary.protocol, " · ", e.grader]),
      line(t("Usage group", "用量组"), [e.cost, e.primary.usage_id && [" · ", e.primary.usage_id],
        h("p", {}, t("Shared work can appear on several rows. Subscription share unknown.",
          "共用的工作可能出现在多行。订阅额度占比未知。"))]),
      line(t("Limits", "研究限制"), e.primary.limits)),
    e.public && laterScreen(e.id, e.key),
    e.guide && h("dl", {},
      line(t("Added value in Brief", "加入 Brief 的增益"), [evidenceLabel(e.increment), " · ",
        t("No isolated comparison against Brief in this record.", "此记录没有与现用 Brief 隔离比较。")]),
      line(t("Already in the baseline", "基准版已有做法"), ["Brief ", model.data.brief_version, " · ",
        e.overlap === "Not added" ? t("Not included", "未包含") :
          e.overlap === "Already present" ? t("Already present", "已包含") : e.overlap?.replace(/^Partly present/, t("Partly present", "部分包含"))]),
      line(t("Formally adopted in this round", "本轮正式采纳"), ["Brief ", model.data.brief_version, " · ",
        e.adoption === "Not adopted" ? t("Not adopted", "未采纳") : e.adoption])),
    h("dl", {}, (e.review || e.guide) && line(t("Original advice", "原建议"), e.advice),
      line(t("Source", "来源"), e.public ? [e.source, e.article.sources.map(url =>
        [" · ", h("a", { href: url, class: "source-link", rel: "noopener noreferrer" }, host(url))])] : e.source),
      line(t("Reference", "出处"), e.reference),
      line(t("Advice type", "建议类型"), scopeText(e.scope)), line(t("Source condition", "原适用条件"), e.condition ?? e.evidence),
      line(t("Metric", "指标"), verifiedMeasure(e) || (e.label === "Repeated signal" && unspecified(t))),
      line(t("Reviewed metric", "复核指标"), e.review?.metric), !e.public && line(t("Reading", "原判断"), e.disposition || e.note),
      line(t("Limits", "限制"), !e.public && e.note), line(e.public ? t("Brief fit", "Brief 适用性") :
        t("Worker follow-up", "原建议后续"), e.action),
      line(t("Equivalent advice", "同一技巧"), advice(techniques.equivalent)),
      line(t("Related advice", "相关技巧"), advice(techniques.related)),
      line(t("Potential conflict", "可能冲突"), advice(techniques.conflicts)),
      line(t("Comparison", "比较"), e.key),
      line(t("Same comparison", "同一比较"), related(links.comparison)),
      line(t("Shared runs", "共用部分运行"), related(links.runs)),
      line(t("Shared usage only", "仅确认共用用量组"), links.usage.length > 0 && [related(links.usage),
        t("A common total cannot establish run reuse or equivalent advice.", "同一个用量总额无法证明运行被复用或两条建议等效。")]),
      line(t("Advice arm", "建议所在组"), e.arm),
      line(t("Failed / excluded", "失败 / 排除"), e.failures?.map((n) => failureCount(n) ?? t("unknown", "未知")).join(" / "))),
    e.public && h("a", { href: "#" + e.id.toLowerCase() }, t("Inspect the public record →", "查看公开记录 →")),
    e.runs.map((run) => h("details", { open: !e.guide && run === e.primary },
      h("summary", {}, run.comparison, " · ", run.outcome),
      h("dl", {}, line(t("Level", "证据等级"), run.evidence_level), line(t("Compared", "对比方法"), run.protocol),
        line(t("Counts", "记录计数"), run.values ? fieldText(run.values)
          : t("Incomplete in the return.", "原回传中的字段不完整。")),
        run.recovered && line(t("From matching public record", "按原指纹从公开记录补读"), fieldText(run.recovered)),
        line(t("Usage", "用量"), run.cost_tokens), line(t("Reuse", "复用"), run.reuse), line(t("Limits", "限制"), run.limits),
        line(t("Build", "版本"), run.revision), line(t("Identity", "来源指纹"), run.fingerprint)),
      !e.public && (!run.values || Object.hasOwn(run.values, "tasks")) && h("details", {},
        h("summary", {}, t("Original counts · tasks may be a label length", "原始计数 · tasks 可能是标签长度，不能用作样本量")),
        h("code", {}, run.counts)))) );
}

function usageDetails(u) {
  const n = (value) => value.toLocaleString("en-US");
  const t = caption;
  return h("details", { class: "usage-detail" },
    h("summary", {}, t("How usage was counted · ", "开发用量核算 · ") + n(u.measured + u.estimated) + " tokens"),
    h("p", {}, u.scope),
    h("p", {}, n(u.gross), t(" in rows − ", " 行内合计 − "), n(u.duplicated),
      t(" duplicates + ", " 重复 + "), n(u.off_row), t(" off-row = ", " 行外 = "), n(u.measured + u.estimated)),
    h("p", {}, t("Metered ", "实测 "), n(u.measured), t(" · estimated ", " · 估算 "), n(u.estimated),
      t(" · upper estimate ", " · 估算上界 "), n(u.upper)),
    h("p", {}, t("Development usage does not measure subscription share or an end user's savings.",
      "开发用量无法换算成订阅额度，也不能代表日常使用能节省多少。")));
}


function readingBar(score) {
  if (!score) return null;
  const text = score.bench ? caption("Based on tests and review", "综合实测和评审") :
    caption("Review only. No eligible tests.", "仅有评审，暂无可计入的实测结果");
  return h("span", { class: "rank-bar", role: "img", title: text, "aria-label": text },
    h("i", { style: "width:" + 100 * score.bench + "%" }),
    h("i", { style: "width:" + 100 * score.review + "%" }));
}

function sourceSection({ source, links, total, hits, score }, renderRow) {
  const size = hits.length === total ? caption(total === 1 ? "1 entry" : total + " entries", total + " 条建议") :
    caption(hits.length + " of " + total + " entries", "显示 " + hits.length + " / " + total + " 条建议");
  return h("section", { class: "article", "data-priority": score && score.bench + score.review },
    h("header", { class: "article-head" }, h("h2", {}, source || caption("Source unspecified", "来源未注明")),
      h("p", { class: "article-meta" }, readingBar(score), h("span", {}, size),
        links.map((url, i) => h("a", { href: url, class: "source-link", rel: "noopener noreferrer" },
          host(url), links.length > 1 ? " " + (i + 1) : "")))),
    hits.map(renderRow));
}

function buildLeaderboard(initial, sources = {}) {
  const t = caption;
  const root = document.getElementById("leaderboard");
  const published = publicSnapshot(model);
  let local = initial;
  let active = local?.techniques || local || published;
  const selected = new Set();
  const option = (label, value = label) => h("option", { value }, label);
  const button = (text, action) => h("button", { type: "button", class: "text-button", onclick: action }, text);
  const query = h("input", { id: "board-search", type: "search",
    placeholder: t("Search articles or techniques", "搜索文章或技巧"),
    "aria-label": t("Search by article", "按文章搜索"), autocomplete: "off" });
  const filter = h("select", { "aria-label": t("Result", "结果") });
  const kind = h("select", { "aria-label": t("Method", "方法") });
  const choice = h("select", { "aria-label": t("Recommendation", "使用建议") });
  const scope = h("select", { "aria-label": t("Advice type", "建议类型") });
  const metric = h("select", { "aria-label": t("Reviewed metric", "复核指标") });
  const extra = h("span", { class: "study-filter" });
  const snapshot = h("select", { "aria-label": t("Evidence snapshot", "证据快照") });
  const lists = h("div", { class: "board-list" });
  // Both segments are preweighted contributions. Missing assessments stay last in either order.
  const priorities = new Map();
  for (const { url, priority } of Object.values(sources)) {
    if (priority && [priority.bench, priority.review].every(v => Number.isFinite(v) && v >= 0)
        && priority.bench + priority.review <= 1) priorities.set(url.replace(/\/$/, ""), priority);
  }
  let ascending = false;
  const label = t("Reading priority", "阅读优先级");
  const toggle = h("div", { class: "rank-toggle", role: "group", "aria-label": label },
    ...[false, true].map(up => h("button", { type: "button", "aria-pressed": String(!up),
      onclick: () => { ascending = up; sortArticles(); } },
      up ? t("↑ Lowest first", "↑ 从低到高") : t("↓ Highest first", "↓ 从高到低"))));
  const toolbar = h("div", { class: "rank-tools" },
    h("div", { class: "rank-key" },
      h("b", {}, h("i"), t("Tests", "实测")), h("b", {}, h("i"), t("Review", "评审")),
      h("span", {}, t("Longer bars suggest what to read first. Samples are limited.",
        "色条越长，越值得先读。样本有限，仅供参考。"))),
    h("div", { class: "rank-sort" }, label, toggle));
  function sortArticles() {
    toggle.children[0].setAttribute("aria-pressed", String(!ascending));
    toggle.children[1].setAttribute("aria-pressed", String(ascending));
    const cards = [...lists.querySelectorAll(":scope > .article")];
    const value = card => Number(card.dataset.priority) || 0;
    cards.sort((a, b) => Number(!a.dataset.priority) - Number(!b.dataset.priority)
      || (ascending ? value(a) - value(b) : value(b) - value(a)));
    for (const card of cards) lists.append(card);
  }

  const info = h("details", { class: "board-meta" });
  const coverage = h("div", { class: "board-stats" });
  const note = h("p", { class: "view-note" });
  const picks = h("div", { class: "report-picks" });
  const feedback = h("p", { role: "status", class: "board-feedback" });
  const pins = h("div", { class: "pinned" });
  const upload = h("input", { type: "file", multiple: true, accept: ".csv,.json",
    "aria-label": t("Choose both CSV files and optional review", "选择两份 CSV 和可选复核文件") });
  const order = (e) => categories.includes(e.label) ? categories.indexOf(e.label) : categories.length;
  const compare = (a, b) => order(a) - order(b) || a.id.localeCompare(b.id);
  const cost = (e) => {
    const n = /^(\d+)(?:\s|$)/.exec(e.cost);
    return n ? Number(n[1]).toLocaleString("en-US") + " tokens" : /^unknown$/i.test(e.cost) ? t("Unknown", "用量未知") : e.cost;
  };
  const reading = (e) => e.public ? e.note : e.review?.reading ||
    [e.primary?.limits, e.note, e.disposition].find((v) => v && v !== "-");
  const badge = (e) => h("span", { class: "board-label", "data-outcome": e.label }, resultLabel(e.label));
  const numbers = (e) => {
    const origin = countOrigin(e);
    return [e.review?.effect || outcomeText(e.primary), origin && h("span", { class: "counts-origin" }, origin)];
  };
  const costScope = (e) => e.public ? t("usage group", "用量组") : e.primary?.evidence_level.includes("confirmation") ?
    t("follow-up row", "复查行用量") : t("source row", "来源行用量");
  function showStats(stats, ...message) {
    coverage.replaceChildren(...stats.map(([n, name]) => h("span", {}, h("b", {}, String(n)), " ", name)));
    note.replaceChildren(...message.flat());
  }
  function showPublic(entries) {
    const { comparisons, ran, ceilings, gains, mixed } = visibleCoverage(model, entries);
    const finding = !entries.length ? [] : !ran ? t("No intervention ran in these records. Its effect is unknown.",
      "所选记录均未运行干预，尚无法判断效果。") : gains.length ? [
      t("Screen gains by intervention · ", "初筛增益及实际改动 · "),
      ...gains.map(e => h("span", {}, entryLink(e), " ", e.kind === "settings comparison" ?
        t("model settings", "模型设置") : e.kind, " · ", measureText(e)))]
      : t("No screen gain in this selection.", "没有条目被判为「初筛增益」。");
    showStats([[entries.length, t("visible entries", "当前条目")], [comparisons, t("comparisons", "不重复的比较")],
      [ran, t("ran an intervention", "实施了干预")], [ceilings, t("no eligible miss", "对照无相关失误")]],
      finding, mixed.length ? [t(" Benefits and tradeoffs varied by case or measure · ", " 不同条件或指标下有得有失 · "),
        ...mixed.map(e => h("span", {}, entryLink(e), " "))] : []);
  }
  function draw() {
    const focused = active === local?.techniques;
    const outcome = e => e.evidenceStatus ?? e.label;
    choice.disabled = scope.value === "context";
    if (choice.disabled) choice.value = "";
    const terms = query.value.toLowerCase().trim().split(/\s+/);
    const exact = terms.length === 1 && terms[0] && active.entries.find(e => e.id.toLowerCase() === terms[0]);
    const eligible = active.entries.filter((e) =>
      (!exact || e === exact) &&
      (!kind.value || e.kind === kind.value) &&
      (!scope.value || e.scope === scope.value || (scope.value === "techniques" && e.guide)) &&
      (!choice.value || e.guide?.decisions.some(d => d.recommendation === choice.value)) &&
      (!metric.value || e.review?.metric === metric.value) &&
      terms.every((term) => !term || [e.id, e.advice, e.kind, e.source, e.label, resultLabel(e.label), e.key,
        e.review?.title, e.review?.metric, e.review?.effect, e.metric, e.evidence, reading(e), e.condition,
        e.guide?.title, e.guide?.decisions.flatMap(d => [...d.when, ...d.reason, ...d.risk]),
        e.evidenceStatus, e.evidenceStatus && evidenceLabel(e.evidenceStatus), e.archive?.advice,
        e.details && Object.values(e.details).join(" "), e.details?.links?.map(link => link.title),
        scopeText(e.scope), e.intervention, e.grader, e.primary?.limits, e.primary?.revision].join(" ").toLowerCase().includes(term)));
    for (const item of filter.options) {
      if (!item.value) continue;
      const n = eligible.filter(e => outcome(e) === item.value).length;
      item.textContent = (active === local ? resultLabel(item.value) : evidenceLabel(item.value)) + " (" + n + ")";
      item.hidden = active === local && !n && !item.selected;
      item.disabled = active !== local && !n && !item.selected;
    }
    const included = new Set(eligible.filter(e => !filter.value || outcome(e) === filter.value));
    const groups = groupBySource(active.entries, e => included.has(e));
    if (active === published) for (const g of groups) g.score = priorities.get(g.links[0]?.replace(/\/$/, ""));
    const matched = included.size;
    if (active === published) showPublic([...included]);
    if (focused) {
      const count = key => [...included].filter(e => e.evidenceStatus === key).length;
      showStats([[matched, t("techniques", "条技巧")], [groups.length, t("sources", "组来源")],
        ...Object.keys(localEvidence).map(key => [count(key), evidenceLabel(key)]).filter(([n]) => n)],
        t("Local guidance. A comparison can show a loss or a tie. Controls alone leave the effect unknown.",
          "本地复核。使用建议按场景判断。有对照也可能退步或持平，仅普通组时无法估计技巧效果。"));
    }
    const pinned = [...selected].map((id) => active.entries.find((e) => e.id === id));
    for (const preset of picks.querySelectorAll("button"))
      preset.setAttribute("aria-pressed", String(preset.dataset.ids === [...selected].join(" ")));
    pins.replaceChildren();
    if (pinned.length) {
      pins.append(h("div", { class: "compare-head" },
        h("strong", {}, t("Compare ", "已选 ") + pinned.length + " / 3"),
        button(t("Clear selection", "清除选择"), () => { selected.clear(); draw(); })),
      h("p", { class: "view-note" }, comparisonNote(pinned)),
      h("div", { class: "compare-grid" }, pinned.map((e) =>
        h("article", {}, h("p", { class: "view-note" }, e.source || t("Source unspecified", "来源未注明")),
          h("strong", {}, e.id + " · " + (e.guide ? t(...e.guide.title) : e.review?.title || e.advice)),
          e.guide ? [practicalAdvice(e), h("b", {}, t("Evidence", "实验证据"), " · ", evidenceLabel(e.evidenceStatus))] : badge(e),
          focused ? [h("p", {}, e.review.effect), h("p", {}, e.details.cost), h("p", { class: "view-note" }, e.details.gap)] :
            [h("div", { class: "board-numbers" }, numbers(e)), h("p", {}, reading(e)),
              h("strong", {}, cost(e)), h("p", { class: "view-note" }, costScope(e), " · ", measureText(e)), studyRounds(e)],
          h("details", {}, h("summary", {}, t("Conditions and evidence", "条件与证据")),
            reviewDetail(e, active.entries, { pinned: true, snapshot: active })),
          button(t("Remove ", "移除 ") + e.id, () => { selected.delete(e.id); draw(); })))));
    }
    lists.replaceChildren(h("p", { role: "status", class: "view-count" },
      t(plural(groups.length, "source"), groups.length + " 组来源") + " · " + matched +
        t((matched === 1 ? " entry" : " entries") + " · compare up to three", " 条 · 可跨来源勾选至多三条并排比较")),
      active === published && priorities.size > 0 && toolbar,
      ...(!matched ? [h("p", {}, t("No matches. Check the filters. ", "没有匹配结果，请检查筛选条件。"),
        scope.value && button(t("Search all advice", "在全部建议中搜索"), () => {
          scope.value = filter.value = kind.value = choice.value = ""; draw();
        }))] : []),
      ...groups.map((group) => sourceSection(group, (e) => {
        const pick = h("input", { type: "checkbox", "aria-label": t("Compare ", "比较 ") + e.id, checked: selected.has(e.id),
          disabled: !selected.has(e.id) && selected.size >= 3, onchange: () => {
            if (pick.checked) selected.add(e.id); else selected.delete(e.id);
            draw();
            lists.querySelector('[aria-label="' + pick.getAttribute("aria-label") + '"]')?.focus({ preventScroll: true });
          } });
        const row = e.guide ? h("details", { class: "technique" },
          h("summary", {}, h("span", { class: "board-title" },
            h("b", {}, t(...e.guide.title))), practicalAdvice(e),
            focused && h("span", { class: "observed" }, h("b", {}, evidenceLabel(e.evidenceStatus)), " · ", e.review.effect),
            h("span", { class: "board-arrow", "aria-hidden": "true" })))
          : h("details", {}, h("summary", {},
          h("span", { class: "board-title" }, h("strong", {}, e.id), "  ", e.review?.title || e.advice,
            h("small", {}, e.scope && scopeText(e.scope) + " · ", measureText(e),
              e.arm === "control" ? t(" · advice is the control", " · 建议在对照组") : ""),
            e.review && h("small", { class: "review-note" }, e.review.reading)),
          h("span", { class: "board-result" }, badge(e), h("small", {}, numbers(e))),
          h("span", { class: "board-cost" }, cost(e), h("small", {}, costScope(e))),
          h("span", { class: "board-arrow", "aria-hidden": "true" })),
          !e.review && !e.public && h("p", { class: "board-reading" }, reading(e)));
        row.addEventListener("toggle", () => {
          if (row.open && !row.querySelector(".record")) row.append(reviewDetail(e, active.entries, { snapshot: active }));
        });
        return h("div", { class: "board-row" }, pick, row);
      })));
    if (active === published && priorities.size) sortArticles();
  }
  function reset() {
    ascending = false;
    query.value = filter.value = kind.value = metric.value = choice.value = "";
    scope.value = active === published ? "techniques" : "";
    draw();
  }
  function switchSnapshot() {
    const adoption = document.getElementById("adoption-summary");
    const count = model.data.tier2_posted_tricks_adopted;
    adoption.hidden = active !== published || !Number.isInteger(count);
    if (!adoption.hidden) {
      adoption.textContent = t("New techniques adopted in this round · " + count, "本轮新采纳 " + count + " 条");
    }
    const here = active === local, focused = active === local?.techniques;
    selected.clear();
    snapshot.replaceChildren(option(t("Public evidence", "公开证据"), "public"));
    if (local?.techniques) snapshot.append(
      option(t("Reviewed techniques · ", "技巧复核 · ") + local.techniques.date, "techniques"),
      option(t("Original return · ", "历史原表 · ") + local.techniques.history_date, "local"));
    else if (local) snapshot.append(option(local.review ? t("Local review", "本地复核") : t("Local return", "本地回传"), "local"));
    snapshot.hidden = !local;
    snapshot.value = here ? "local" : focused ? "techniques" : "public";
    filter.setAttribute("aria-label", here ? t("Result", "结果") : t("Evidence", "实验证据"));
    if (here) filter.replaceChildren(option(t("All results", "全部结果"), ""), ...[...new Set(active.entries.slice().sort(compare).map((e) => e.label))]
      .map(label => option(resultLabel(label), label)));
    else filter.replaceChildren(option(t("All evidence", "全部实验证据"), ""),
      ...Object.keys(focused ? localEvidence : evidenceNames).map(key => option(evidenceLabel(key), key)));
    choice.replaceChildren(option(t("All recommendations", "全部使用建议"), ""),
      ...(focused ? Object.keys(localRecommendations) : ["Recommended", "Not Recommended"]).map(key => option(decisionLabel(key), key)));
    const choices = (input, name, values) => {
      input.replaceChildren(option(name, ""), ...[...new Set(values.filter(Boolean))].sort().map((v) => option(v)));
      input.hidden = input.options.length < 2;
    };
    choices(kind, focused ? t("All topics", "全部主题") : t("All methods", "全部方法"), active.entries.map((e) => e.kind));
    kind.setAttribute("aria-label", focused ? t("Topic", "主题") : t("Method", "方法"));
    scope.hidden = here || focused;
    choice.hidden = here;
    scope.replaceChildren(option(t("All techniques", "全部提示技巧"), "techniques"), option(t("Full archive", "完整历史记录"), ""), ...Object.keys(scopes).map((key) =>
      option(scopeText(key) + " (" + published.entries.filter(e => e.scope === key).length + ")", key)));
    choices(metric, t("All metrics", "全部复核指标"), focused ? [] : active.entries.map((e) => e.review?.metric));
    if (here) {
      const count = name => active.entries.filter(e => e.label === name).length;
      showStats([[active.entries.length, t("snapshot entries", "快照条目")], [active.records, t("record rows", "比较记录")],
        [count("Repeated signal"), t("repeated directions", "复查方向一致")],
        [count("Did not repeat"), t("did not repeat", "复查未过")]],
        t("Follow-ups are worker-reported development results. A repeat can reuse tasks. Independent review and Brief adoption are separate decisions.",
          "复查方向来自执行方的开发记录，部分任务有复用。正式采纳仍需独立验证和人工验收。"));
    }
    info.open = here || (focused && !matchMedia("(max-width: 600px)").matches);
    info.replaceChildren(h("summary", {}, t("Evidence guide and counts", "证据说明与统计")), coverage, note,
      ...(active.review ? [h("p", { class: "review-source" }, active.review.source)] : []),
      ...(active.review?.usage ? [usageDetails(active.review.usage)] : []),
      h("details", {}, h("summary", {}, t("How to compare these results", "如何读懂这些结果")),
        active === published && h("p", { class: "view-note" }, t(
          "Recommendations reflect practical judgment about the prompt. Evidence summarizes the measured change in the dated snapshot. A study that only ran controls leaves the effect unknown. Mixed interventions also change tools or access. The full archive includes settings and other background records.",
          "使用建议来自针对提示的工程判断。证据只描述快照中实测的改动。只有对照组时，技巧效果仍未知。需拆分的条目还涉及工具或权限变化。完整历史记录包括模型设置等背景资料。")),
        h("p", { class: "view-note" }, t("Pass counts run from control to treatment. W / L / T means wins, losses and ties on the recorded metric. Costs overlap and do not measure subscription share.",
          "通过数按对照组 → 处理组排列。胜负平按该项指标统计。用量可能重叠，不能把各行相加，也无法推算订阅额度。")),
        h("p", { class: "view-note" }, t("No eligible miss means the control left no error this advice could address. Other checks can still fail.",
          "未见相关失误，指对照没有出现这条建议能解决的错误。其他检查仍可能失败。")),
        here && h("p", { class: "view-note" }, String(active.other) + t(" unnumbered references excluded from entry totals.", " 条未编号的参考记录未计入条目总数。")),
        active.recovered?.length > 0 && h("p", { class: "view-note" }, t("Truncated counts read from matching public records for ", "按公开记录指纹补读了被截断的计数，涉及 "), active.recovered.join(", "))),
      ...(active.unreadable?.length ? [h("p", { class: "board-warning" },
        t("Unreadable counts · verify before use · ", "计数无法读取，使用前请核对原记录 · ") + active.unreadable.join(", "))] : []));
    if (here || focused) extra.replaceChildren(kind);
    else info.append(h("label", { class:"method-filter" }, t("Filter by study method ", "按研究方法筛选 "), kind));
    picks.replaceChildren(...(active.review?.groups || []).map((g) => {
      const preset = button(g.title, () => {
        selected.clear();
        for (const id of g.ids) selected.add(id);
        reset();
        pins.scrollIntoView({ block: "nearest" });
      });
      preset.dataset.ids = g.ids.join(" ");
      return preset;
    }));
    reset();
  }
  snapshot.onchange = () => {
    active = snapshot.value === "techniques" ? local.techniques : snapshot.value === "local" ? local : published;
    feedback.textContent = "";
    switchSnapshot();
  };
  query.oninput = filter.onchange = scope.onchange = choice.onchange = kind.onchange = metric.onchange = draw;
  let request = 0;
  upload.onchange = async () => {
    const files = [...upload.files];
    upload.value = "";
    if (!files.length) return;
    const current = ++request;
    try {
      const names = ["coverage.csv", "comparisons.csv"];
      if (files.length === 3) names.push("review.json");
      if (files.length !== names.length || files.some((f) => f.size > 4 * 1024 * 1024) ||
          !names.every((name) => files.some((f) => f.name === name))) {
        throw new Error(t("Choose both CSV files and optionally review.json, up to 4 MiB each.", "请同时选择两份 CSV，可附加 review.json。每个文件最多 4 MiB。"));
      }
      const [a, b, review] = await Promise.all(names.map((name) => files.find((f) => f.name === name).text()));
      const next = await checkedSnapshot(a, b, review === undefined ? undefined : JSON.parse(review), model.data);
      if (current !== request) return;
      local = next;
      active = local.techniques || local;
      switchSnapshot();
      feedback.textContent = t("Showing local records in this tab only.", "已导入，文件只保留在本标签页。");
    } catch (error) {
      if (current === request) feedback.textContent = t("Could not load this return. ", "导入未成功。") + error.message;
    }
  };
  root.replaceChildren(h("div", { class: "board-head" }, info, snapshot, h("details", { class: "local-input" },
    h("summary", {}, t("Open local return", "打开本地回传")), h("p", {}, t("Choose coverage.csv and comparisons.csv together. Include review.json for local annotations. Files stay in memory.",
      "同时选中 coverage.csv 和 comparisons.csv，可附加 review.json 查看复核意见。文件只在内存中使用。")), upload, feedback)),
    picks, h("div", { class: "board-controls" }, query, scope, choice, filter, extra, metric, button(t("Reset", "重置"), reset)), pins, lists);
  switchSnapshot();
}

// Only aggregate Brief plans and reports belong here. A file can describe a stage, never grant one.
export function readBriefStudy(data) {
  const check = ok => { if (!ok) throw new Error("Invalid Brief study"); };
  const count = v => Number.isSafeInteger(v) && v >= 0;
  const label = v => typeof v === "string" && v.trim().length > 0 && v.length <= 512;
  const digest = v => label(v) && /^[0-9a-f]{64}$/.test(v);
  const notes = v => Array.isArray(v) && v.length <= 100 && v.every(label);
  const record = v => v && typeof v === "object" && !Array.isArray(v);
  function common(r, b) {
    check(record(b) && digest(b.candidate) && (b.baseline === "original" || digest(b.baseline)) &&
      (b.version === null || label(b.version)) && notes(b.blocked_by) && r.subscription_share === null);
    check([null, "development", "calibration", "test", "replication"].includes(r.stage) &&
      ["check", "pick"].includes(r.scoring) && (r.cap_percent === null || Number.isFinite(r.cap_percent)));
    const f = r.rule, s = r.strata;
    if (f.kind === "fixed") {
      check(count(f.trials) && f.trials > 0 && f.alpha > 0 && f.alpha < 1 && Number.isFinite(f.alpha) &&
        Number.isFinite(f.net_min) && (!("futility_at" in f) || count(f.futility_at)));
    } else {
      check((f.kind ?? "two-step") === "two-step" && r.scoring === "pick" &&
        [f.first, f.stop_first, f.adopt_first, f.adopt_second, f.second, f.max_trials].every(count) &&
        f.stop_first < f.adopt_first && f.adopt_first <= f.first && f.first < f.second && f.adopt_second <= f.second);
    }
    check(s === null || (r.scoring === "check" && label(s.help) && label(s.harm) &&
      s.help !== s.harm && Number.isFinite(s.margin) && s.margin > 0));
  }
  if (data?.format === "brief-plan/1") {
    common(data, data);
    const p = data;
    check(p.model_calls === 0 && p.frozen === false && typeof p.linked === "boolean" &&
      notes(p.warnings) && count(p.task_files) && p.stage !== null);
    const policy = p.fidelity_policy;
    if (policy) check((policy.sample === null || (count(policy.sample) && policy.sample > 0)) &&
      count(policy.max_unfaithful) && p.scoring === "check");
    if (p.task_files) {
      const n = Math.min(p.task_files, p.rule.trials);
      check(p.scoring === "check" && count(p.applicable) && p.reserves === p.task_files - n &&
        (p.minimum_wins_without_losses === null || (count(p.minimum_wins_without_losses) &&
          p.minimum_wins_without_losses > 0 && p.minimum_wins_without_losses <= p.applicable)));
      if (p.strata) check(count(p.outside) && Number.isFinite(p.lower_if_all_ties) &&
        p.lower_if_all_ties >= -1 && p.lower_if_all_ties <= 0);
      check(p.applicable + (p.strata ? p.outside : 0) === n);
    }
    return p;
  }
  check(data?.format === "brief-report/1" && Array.isArray(data.rounds) && [1, 2].includes(data.rounds.length));
  const result = r => record(r) && [r.wins_b, r.wins_a, r.ties, r.trials].every(count) &&
    r.wins_b + r.wins_a + r.ties === r.trials;
  const interval = v => v === null || (Array.isArray(v) && v.length === 2 &&
    v.every(Number.isFinite) && v[0] <= v[1]);
  const [first, second] = data.rounds;
  if (second) check(first.stage === "test" && second.stage === "replication");
  for (const r of data.rounds) {
    const b = r.brief, f = r.fidelity?.b, q = r.fidelity_review, i = r.interviews?.b, bound = r.harm_bound;
    common(r, b);
    check(result(r) && b.adopted === false && typeof b.linked === "boolean" && label(r.state) && typeof r.interim === "boolean" &&
      [r.excluded, r.beyond_plan, r.failed.trials, r.failed.rerun, f.reviewed, f.failed].every(count) &&
      r.failed.rerun <= r.failed.trials && f.failed <= f.reviewed && f.reviewed <= r.trials);
    const kinds = ["both_acceptable", "both_unacceptable", "both_passed", "both_failed", "not_recorded"];
    check(kinds.every(k => count(r.ties_by_kind[k])) && kinds.reduce((v, k) => v + r.ties_by_kind[k], 0) === r.ties);
    check(record(r.by_stratum) && Object.entries(r.by_stratum).every(([key, v]) => label(key) && result(v)));
    for (const row of [r, ...Object.values(r.by_stratum)]) {
      const delta = row === r ? r.net_preference : row.difference;
      check(interval(row.net_interval) && interval(row.difference_interval) &&
        (r.interim ? row.sign_test_p === null : Number.isFinite(row.sign_test_p) &&
          row.sign_test_p >= 0 && row.sign_test_p <= 1));
      check(r.interim || !row.trials ? delta === null && !row.net_interval && !row.difference_interval :
        delta === (row.wins_b - row.wins_a) / row.trials && row.net_interval && row.difference_interval);
    }
    for (const key of ["wins_a", "wins_b", "ties"])
      check(Object.values(r.by_stratum).reduce((n, v) => n + v[key], 0) <= r[key]);
    if (bound !== null) check(!r.interim && bound.stratum === r.strata.harm && bound.margin === r.strata.margin &&
      bound.lower === (r.by_stratum[r.strata.harm]?.difference_interval?.[0] ?? -1) &&
      Number.isFinite(bound.lower) && Math.abs(bound.lower) <= 1 && bound.shown === (bound.lower > -bound.margin));
    const missing = r.failed.missing_cases, recount = r.failed.sensitivity;
    if (missing !== undefined || recount !== undefined) {
      check(b.linked && b.action === "hold" && r.strata && r.rule.kind === "fixed" && record(missing) &&
        Object.keys(missing).length && Object.entries(missing).every(([key, n]) =>
          [r.strata.help, r.strata.harm].includes(key) && count(n) && n > 0) &&
        2 * Object.values(missing).reduce((a, n) => a + n, 0) <= r.failed.trials - r.failed.rerun);
      if (r.interim || r.interval_note) check(recount === undefined);
      else {
        check(bound && record(recount) && r.trials === r.rule.trials);
        const scenarios = [recount.a, recount.b];
        for (const v of scenarios) check(record(v) && ["harm", "benefit", "below-threshold", "no-difference"].includes(v.state) &&
          Number.isFinite(v.p) && v.p >= 0 && v.p <= 1 && Number.isFinite(v.lower) && Math.abs(v.lower) <= 1 &&
          v.shown === (v.lower > -bound.margin));
        check(recount.incomplete === scenarios.some(v => v.state !== r.state || v.shown !== bound.shown));
      }
    }
    if (q !== null) {
      const overlap = q.partial_failures === undefined ? 0 : q.partial_failures;
      check([q.chosen, q.waiting, q.unfaithful, overlap, q.policy.max_unfaithful].every(count) &&
        q.chosen <= r.trials && overlap <= Math.min(q.waiting, q.unfaithful) &&
        q.waiting + q.unfaithful - overlap <= q.chosen);
    }
    if (["added", "dropped", "changed"].some(k => k in f)) {
      const flags = [f.added, f.dropped, f.changed];
      check(flags.every(v => count(v) && v <= f.failed) && f.failed <= flags.reduce((a,b) => a + b, 0));
    }
    if (i) check([i.started, i.capped, i.trials, i.questions].every(count) && i.started <= i.trials &&
      i.trials <= r.trials && i.capped <= i.trials);
    for (const key of ["time", "tokens"]) {
      const v = r.resource_pairs[key], median = r.extra_cost_median_percent[key];
      check(r.interim ? r.extra_cost_interval_percent === null : interval(r.extra_cost_interval_percent[key]));
      check([v.lower, v.higher, v.equal, v.unavailable].every(count) &&
        v.lower + v.higher + v.equal + v.unavailable === r.trials &&
        (v.unavailable === r.trials ? median === null : Number.isFinite(median)));
      if (b.action === "review") check(v.unavailable === 0 && median <= r.cap_percent);
    }
    if (b.action === "hold") {
      check(b.next === "resolve blockers" && b.blocked_by.length);
      continue;
    }
    check(b.action === "review" && !r.interim && !r.beyond_plan && !b.blocked_by.length && !r.interval_note &&
      b.version && b.baseline !== b.candidate && r.trials > 0 && Number.isFinite(r.cap_percent) &&
      r.failed.rerun === r.failed.trials && (!r.strata || bound?.shown) && ["benefit", "adopt"].includes(r.state) &&
      (q ? q.waiting === 0 && q.unfaithful <= q.policy.max_unfaithful : f.reviewed === r.trials && !f.failed));
    if (r.rule.kind === "fixed") {
      const target = r.strata ? r.by_stratum[r.strata.help] : r;
      if (r.strata) {
        const outside = r.by_stratum[r.strata.harm];
        check(target?.trials && outside?.trials && target.trials + outside.trials === r.trials &&
          !(outside.wins_a > outside.wins_b && outside.sign_test_p <= r.rule.alpha));
      }
      check(r.state === "benefit" && r.trials === r.rule.trials && target.wins_b > target.wins_a &&
        target.sign_test_p <= r.rule.alpha && (target.wins_b - target.wins_a) / target.trials >= r.rule.net_min);
    } else check(r.state === "adopt" && r.wins_b >= r.rule.adopt_first && r.wins_b + r.wins_a >= r.rule.first);
    if (r.stage === "test") check(b.next === "independent replication");
    else check(second === r && b.next === "maintainer review" && first.brief.action === "review" &&
      ["candidate", "baseline", "version", "linked"].every(k => first.brief[k] === b[k]) &&
      ["rule", "strata", "scoring", "cap_percent"].every(k => JSON.stringify(first[k]) === JSON.stringify(r[k])));
  }
  return data;
}

const lineItem = (title, value) => h("div", {}, h("dt", {}, title), h("dd", {}, value));
const briefFacts = (...lines) => h("dl", { class: "brief-facts" }, ...lines);
const changeText = (value, unit = "%") => value === null ? caption("Unknown", "未知") :
  (value > 0 ? "+" : "") + Number(value.toFixed(2)) + unit;
const points = value => changeText(value * 100, caption(" pp", " 个百分点"));
const band = (v, scale = 1, unit = "%", t = caption) => v ?
  t(" · 95% CI ", " · 95% 置信区间 ") + v.map(n => changeText(n * scale, unit)).join(" … ") : "";

export function briefEffect(r, row, t = caption) {
  if (!row.trials || r.interim) return "";
  const check = r.scoring === "check", unit = check ? t(" pp", " 个百分点") : "%";
  const delta = (row.wins_b - row.wins_a) / row.trials * 100;
  const test = r.rule.kind === "fixed" && !r.interval_note ? " · p = " + Number(row.sign_test_p.toPrecision(3)) : "";
  return changeText(delta, unit) + band(check ? row.difference_interval : row.net_interval, 100, unit, t) + test;
}

function briefProtocol(r, b) {
  const t = caption, f = r.rule, s = r.strata;
  const baseline = b.baseline === "original" ? t("Original prompt", "原提示词") : b.baseline.slice(0, 12);
  const score = r.scoring === "check" ? t("Automatic check", "自动检查") : t("Check and blind choice", "检查与盲选");
  const rule = f.kind === "fixed" ?
    t(`Fixed · ${f.trials} pairs · α ${f.alpha}`, `固定 ${f.trials} 对 · α ${f.alpha}`) +
      (r.scoring === "check" ? t(" · minimum pass rate gain ", " · 通过率增益下限 ") + points(f.net_min) :
        t(" · minimum net preference ", " · 净偏好下限 ") + changeText(f.net_min * 100)) +
      (f.futility_at ? t(` · stop if not ahead at ${f.futility_at}`, ` · 第 ${f.futility_at} 对未领先则停止`) : "") :
    t(`Decided pairs · ${f.adopt_first}/${f.first} wins, stop at ≤${f.stop_first}, otherwise ${f.adopt_second}/${f.second}`,
      `只计分出胜负的配对 · 先看 ${f.first} 对，赢 ${f.adopt_first} 对达标，≤${f.stop_first} 胜停止，否则看 ${f.adopt_second}/${f.second}`);
  const stage = {development: t("Development", "开发"), calibration: t("Calibration", "校准"),
    test: t("First test", "首次检验"), replication: t("Replication", "独立复验")}[r.stage] || t("Unspecified", "阶段未记录");
  return [
    h("p", {class: "brief-phase"}, stage, " · ", score, b.linked ?
      t(" · Article follow-up", " · 文章筛选后续") : t(" · Standalone comparison", " · 单独对照")),
    h("h3", {}, baseline, " → Brief ", b.version || "?", " ", h("code", {title: b.candidate}, b.candidate.slice(0, 12))),
    briefFacts(lineItem(t("Decision rule", "预定规则"), rule),
      s && lineItem(t("Effect / harm", "适用 / 风险"), s.help + " / " + s.harm +
        t(" · lower bound must exceed ", " · 下界须高于 ") + points(-s.margin)),
      lineItem(t("Median cost cap", "额外成本上限"), r.cap_percent === null ?
        t("To be set", "尚未设定") : t(`${r.cap_percent}% for time and tokens separately`, `时间与 Token 分别按中位数 ${r.cap_percent}%`)))];
}

function briefNotes(b) {
  const t = caption;
  const guidance = new Map([
    ["The policy could accept a failed fidelity review for every sampled brief.", "当前规则允许所有抽中的改写都未通过保真审核。"],
    ["Repeated case content in the task list, including reserves.", "计划内和备用任务中存在内容重复的样本。"],
    ["Fewer task files than planned trials.", "任务文件少于计划配对数。"],
    ["Even all applicable wins cannot clear the fixed rule.", "即使适用组全部获胜，也达不到预定门槛。"],
    ["No out-of-condition cases in the planned trials.", "计划内没有条件外样本，无法检查潜在损失。"],
    ["All ties outside the condition would not establish the harm bound.", "即使条件外全部打平，也无法排除超出容忍范围的损失。"],
    ["published test or replication required", "需要预先公开方案的正式首测或独立复验。"],
    ["frozen decision rule has not cleared", "尚未达到预先确定的判定条件。"],
    ["matched worker settings required", "两组的执行模型与设置需要一致。"],
    ["incomplete paired usage", "部分配对缺少可比的时间或 Token 记录。"],
    ["incomplete fidelity review", "部分改写尚未完成保真审核。"],
    ["the fidelity review is incomplete", "保真审核尚有问题未答完。"],
    ["paired usage is incomplete", "部分配对缺少可核对的时间或 Token 记录。"],
    ["duplicate trial identity", "同一试验编号被重复计入，请检查原始记录。"],
    ["missing trial identity", "缺少试验编号，无法核对是否重复。"],
    ["original test unavailable", "找不到指定首测，或阶段、名称不匹配。"],
    ["original test did not clear review checks", "首测尚未通过复核条件。"],
    ["different protocol or agent settings", "两轮的实验方案或模型设置不一致。"],
    ["missing, repeated or unplanned task content", "任务记录缺失、重复，或内容、分组、顺序及备用题使用与冻结方案不符。"],
    ["missing outcomes after the permitted retry", "重试后仍有缺失结果。用同组备用题补齐样本量，也需要保留原来的失败记录。"],
    ["screened pair and applicable and harm strata required", "需要与筛选记录一致的两组 Skill 或原始请求，并分别验证适用和条件外任务。"]
  ]);
  const explain = msg => t(msg, guidance.has(msg) ? h("span", {title:msg}, guidance.get(msg)) : msg);
  const notes = (label, list) => list?.length ? h("div", {class:"brief-note"}, h("strong", {}, label),
    h("ul", {}, list.map(msg => h("li", {}, explain(msg))))) : null;
  return [notes(t("Blockers", "待解决问题"), b.blocked_by), notes(t("Caution", "注意"), b.warnings)];
}

function planCard(p) {
  const t = caption, min = p.minimum_wins_without_losses, q = p.fidelity_policy;
  return h("article", {class:"brief-card"}, h("p", {class:"brief-status"},
    t("Preview · 0 calls · no study saved", "仅预览 · 0 次调用 · 未创建实验")),
    briefProtocol(p, p),
    q && briefFacts(lineItem(t("Blind fidelity review", "保真盲审"), t(
      `Read ${Math.min(q.sample || p.rule.trials, p.rule.trials)} at full size · at most ${q.max_unfaithful} failures`,
      `按满额样本需审 ${Math.min(q.sample || p.rule.trials, p.rule.trials)} 份 · 最多允许 ${q.max_unfaithful} 份失败`))),
    p.task_files ? briefFacts(
      lineItem(t("Scheduled / reserves", "计划内 / 备用"), (p.task_files - p.reserves) + " / " + p.reserves),
      lineItem(t("Applicable cases", "适用样本"), min === null ?
        t(`${p.applicable} · impossible to pass`, `${p.applicable} 个 · 全胜也无法达标`) :
        t(`${p.applicable} · at least ${min} wins with zero losses`, `${p.applicable} 个 · 零负时至少需 ${min} 胜`)),
      p.strata && lineItem(t("Outside condition", "条件外样本"), p.outside ?
        t(`${p.outside} · if all tie, the 95% lower bound is `, `${p.outside} 个 · 假如全部打平，差值的 95% 下界为 `) +
          points(p.lower_if_all_ties) : "0")) :
      h("p", {}, t("No task list supplied. Sample coverage has not been checked.", "未提供任务表，尚未检查样本覆盖。")),
    briefNotes(p), h("p", {class:"brief-hint"}, t("No host or budget checks here. Agree on conditions, usage and permission before running.",
      "尚未核验宿主和预算。执行前需确认样本、设置、用量和授权。")));
}

function roundCard(r) {
  const t = caption, b = r.brief, q = r.fidelity_review, f = r.fidelity.b, i = r.interviews?.b, bound = r.harm_bound;
  const next = b.action === "hold" ? t("On hold", "暂缓") : r.stage === "test" ?
    t("Independent replication required", "需要独立复验") : t("Maintainer review required", "需要负责人验收");
  const wlt = row => [row.wins_b, row.wins_a, row.ties].join(" / ");
  const tieLabels = {both_acceptable:t("both acceptable", "均可用"), both_unacceptable:t("neither acceptable", "均不可用"),
    both_passed:t("both passed", "均通过"), both_failed:t("both failed", "均未通过"), not_recorded:t("unknown", "未记录")};
  const overall = !r.strata && briefEffect(r, r);
  const group = key => key === r.strata?.help ? t("Applicable · ", "适用 · ") + key :
    key === r.strata?.harm ? t("Outside condition · ", "条件外 · ") + key : key;
  const costs = key => {
    const v = r.resource_pairs[key];
    return lineItem(key === "tokens" ? "Token" : t("Time", "时间"),
      changeText(r.extra_cost_median_percent[key]) + t(" median", " 中位变化") + band(r.extra_cost_interval_percent?.[key]) +
        t(` · lower ${v.lower}, higher ${v.higher}, equal ${v.equal}, unknown ${v.unavailable}`,
          ` · 减少 ${v.lower}，增加 ${v.higher}，相同 ${v.equal}，未知 ${v.unavailable}`));
  };
  const labels = {adopt:t("Rule cleared", "规则通过"), benefit:t("Benefit", "有增益"), collecting:t("Collecting", "收集中"),
    continue:t("Continue", "需要更多样本"), stop:t("Stopped", "提前停止"), harm:t("Harm", "有损失"),
    "below-threshold":t("Below threshold", "未达阈值"), "no-difference":t("No demonstrated difference", "未确认差异")};
  const missing = r.failed.missing_cases, recount = r.failed.sensitivity;
  const outcome = recount?.incomplete ? t("Incomplete evidence", "证据不完整") :
    b.blocked_by.includes("missing, repeated or unplanned task content") ? t("Check sample assignment", "请核对样本分配") :
    labels[r.state] || r.state;
  return h("article", {class:"brief-card"}, h("p", {class:"brief-status"}, next, " · ", outcome),
    briefProtocol(r, b), h("p", {class:"brief-stat"}, wlt(r), " ", h("small", {}, t("candidate wins / losses / ties", "候选胜 / 负 / 平"))),
    r.interval_note && h("p", {class:"brief-note"}, t("Futility stop. Intervals are descriptive only.",
      "因未达到中期条件提前停止，区间仅作描述。")),
    briefFacts(overall && lineItem(r.scoring === "check" ? t("Pass rate change", "通过率差") : t("Net preference", "净偏好"), overall),
      Object.entries(r.by_stratum).map(([key, row]) => lineItem(group(key), [wlt(row), briefEffect(r, row)].filter(Boolean).join(" · "))),
      r.ties > 0 && lineItem(t("Ties", "平局构成"), Object.entries(tieLabels).filter(([k]) => r.ties_by_kind[k])
        .map(([k, label]) => label + " " + r.ties_by_kind[k]).join(" · ")),
      bound && lineItem(t("Harm check", "风险检查"), t("95% lower bound ", "95% 下界 ") + points(bound.lower) +
        (r.interval_note ? t(" · descriptive only", " · 仅作描述") :
          bound.shown ? t(" · cleared", " · 通过") : t(" · unresolved", " · 未排除风险"))),
      lineItem(t("Exceptions", "异常"), t(`${r.failed.trials} failed · ${r.failed.rerun} rerun · ${r.excluded} excluded · ${r.beyond_plan} extra`,
        `失败 ${r.failed.trials} · 已重跑 ${r.failed.rerun} · 排除 ${r.excluded} · 计划外 ${r.beyond_plan}`)),
      missing && lineItem(t("Missing after retry", "重试后仍缺结果"), Object.entries(missing)
        .map(([key, n]) => group(key) + " × " + n).join(" · ")),
      recount && ["a", "b"].map(side => {
        const v = recount[side];
        return lineItem(side === "a" ? t("If baseline wins all missing cases", "假设缺失题全由基线获胜") :
          t("If candidate wins all missing cases", "假设缺失题全由候选获胜"),
          labels[v.state] + t(" · applicable p = ", " · 适用组 p = ") + Number(v.p.toPrecision(3)) +
          t(" · outside 95% lower bound ", " · 条件外 95% 下界 ") + points(v.lower) +
          (v.shown ? t(" · cleared", " · 通过") : t(" · unresolved", " · 未排除风险")));
      }),
      lineItem(t("Fidelity", "保真度"), q ?
        t(`Sample ${q.chosen} · ${q.waiting} pending · ${q.unfaithful} failed`,
          `抽取 ${q.chosen} · 待审 ${q.waiting} · 未通过 ${q.unfaithful}`) +
          (q.partial_failures ? t(` · ${q.partial_failures} in both`, ` · 其中 ${q.partial_failures} 份已有问题且尚未审完`) : "") :
        t(`${f.reviewed} reviewed · ${f.failed} failed`, `已审 ${f.reviewed} · 未通过 ${f.failed}`)),
      f.reviewed > 0 && f.added !== undefined && lineItem(t("Issues across reviews", "全部审核发现的问题"),
        t(`${f.added} added obligations or permissions · ${f.dropped} lost or altered details · ${f.changed} changed goals or deliverables · may overlap`,
          `新增要求或权限 ${f.added} · 遗漏或改动细节 ${f.dropped} · 改变目标或交付物 ${f.changed} · 同一份可有多项问题`)),
      lineItem(t("Clarification", "追问"), i ? t(`${i.started}/${i.trials} started · ${i.questions} questions · ${i.capped} capped`,
        `${i.started}/${i.trials} 发起 · ${i.questions} 个问题 · ${i.capped} 次触顶`) : t("Not recorded", "未记录")),
      costs("time"), costs("tokens")),
    recount && h("p", {class:"brief-note"}, recount.incomplete ?
      t("The conclusion depends on missing results. The observed pairs alone cannot settle it.",
        "缺失题的结果会改变判断。仅凭已完成的配对无法下结论。") :
      t("Both recounts agree with the observed pairs. The missing cases still require review.",
        "两种假设与已观察结果一致。仍需核查缺失原因。")), briefNotes(b));
}

export function rewritePrefix(host, t=caption) {
  return host + t(" Return only an improved prompt. Do not perform the task.\n", " 只返回改写后的提示词，不执行其中的任务。\n");
}

function briefLauncher() {
  const t = caption;
  const invocation = h("textarea", {readonly:true, rows:2, "aria-label":t("Rewrite only", "只改写提示词")}, rewritePrefix("$brief"));
  const alert = h("span", {role:"status", class:"brief-hint"});
  const host = h("select", {"aria-label":t("Your installation", "安装方式"), onchange:event => {
    invocation.value = rewritePrefix(event.target.value);
    alert.textContent = "";
  }}, h("option", {value:"$brief"}, "Codex"),
  h("option", {value:"/brief:brief"}, t("Claude Code · plugin", "Claude Code · 插件")),
  h("option", {value:"/brief"}, t("Claude Code · linked folder", "Claude Code · 目录链接")),
  h("option", {value:t("Use the Brief skill to improve this prompt.", "请用 Brief 技能改写这条提示词。")},
    t("Other host · explicit request", "其他宿主 · 明确请求")));
  const copy = h("button", {type:"button", class:"brief-button", onclick:async () => {
    const command = invocation.value;
    try {
      await navigator.clipboard.writeText(command);
      alert.textContent = t("Copied. Append your draft.", "已复制，请在后面粘贴草稿。");
    } catch {
      invocation.focus();
      invocation.select();
      alert.textContent = t("Select Copy on your device.", "已选中，请用系统复制。");
    }
  }}, t("Copy prefix", "复制前缀"));
  const tools = h("div", {class:"brief-tools install-tools"}, host, invocation, copy, alert,
    h("a", {href:REPO + "#install"}, t("Install Brief", "安装 Brief")));
  const card = h("article", {class:"brief-card"},
    h("p", {class:"brief-phase"}, "Brief 1.0 · ", t("Prompt only", "只改写提示词")),
    h("h2", {}, t("Use Brief directly in your host", "在宿主里直接使用 Brief")),
    h("p", {}, t("Put the command before a draft or clearly identify a previous request. Return here only if you want to compare.",
      "在草稿前加上调用方式，也可以明确指向上一条请求。想核对变化时再回到这里。")),
    h("p", {}, t("For a rewrite, explicitly ask for a prompt only. For an ordinary task, the host continues work within your permissions.",
      "只想改写时请明确说“只给我提示词”。普通任务会在当前对话中按你的授权继续。")),
    h("p", {class:"brief-hint"}, h("a", {href:REPO + "#install"}, t("Installation", "安装指南")), " · ",
      t("Calling the skill uses your host’s model. This page makes no calls.", "调用 Skill 使用宿主模型，本页不调用模型。")),
    h("details", {}, h("summary", {}, t("See an earlier example · 0.2.0", "查看旧版真实示例 · 0.2.0")),
      h("blockquote", {}, "Write up the results of the caching experiment for the team."),
      h("p", {}, t("Brief asked where to find the results, who would decide what, and what to deliver. An excerpt after the answers were supplied follows.",
        "Brief 询问了结果在哪里、谁要做什么决定、交付形式是什么。以下是根据回答改写后的节选。")),
      h("blockquote", {}, "Write up the results of the two-week caching experiment for the platform team.",
        h("br"), "Purpose: On Friday the platform team will decide whether to turn the cache on in production. The write-up should help them make that decision."),
      h("a", {href:RECORDS + "/examples/README.md"}, t("Read all three demonstrations", "查看三个完整示例"))));
  return {card, host, tools};
}

function briefEvidence() {
  const t = caption, data = model.data;
  const group = (name, before, after) => h("div", {}, h("span", {}, name), h("strong", {}, before, " → ", after));
  return h("article", {class:"brief-card"},
    h("p", {class:"brief-phase"}, t("Posted tips adopted after confirmation · ", "经正式验证采纳的外部技巧 · "),
      data.tier2_posted_tricks_adopted),
    h("h2", {}, t("When does asking help?", "什么时候值得追问？")),
    h("p", {}, t("An earlier test isolated the question rules from 0.2.0. On generated table tasks, compare the original prompt with that variant.",
      "早期实验单独测试了 0.2.0 的追问规则。在合成的表格任务上，原提示词与该变体的通过数如下。")),
    h("div", {class:"brief-pair"}, group(t("Missing a fact", "缺少关键事实"), "0/52", "40/52"),
      group(t("Already complete", "已有完整信息"), "69/69", "58/69")),
    h("p", {}, t("A gain on incomplete requests came with a loss on complete ones. The second round of 121 trials still needs human review.",
      "缺信息的任务改善了，信息齐全的任务却出现损失。第二轮 121 次试验仍待人工验收。")),
    h("p", {class:"brief-hint"}, t("This is historical evidence for one component. The current skill’s overall benefit remains open.",
      "这组历史数据仅针对一个组件，当前完整 Skill 的收益仍待验证。"), " ",
      h("a", {href:RECORDS + "/claims/results/questions-first.md#round-1-worse"}, t("Study record", "实验记录"))));
}

// A reading aid, independent of the experiment log. Never judge, save or execute a draft.
export function literalChanges(source, brief, selected = []) {
  function literals(text) {
    const found = new Set();
    for (const pattern of [/`[^`\r\n]{1,240}`/g, /[+-]?[0-9]+(?:[.,][0-9]+)*(?:[%％])?/g,
      /(?:https?:\/\/|[A-Za-z]:\\|[./\\~\p{L}\p{M}\p{N}_-]{1,96}[/\\])[\p{L}\p{M}\p{N}_./~:%?=+&#\\-]+/gu]) {
      for (const [value] of text.matchAll(pattern)) found.add(value.replace(/[.,]+$/, ""));
    }
    // A bare file is common in prompts. Keep paths whole and avoid matching arbitrary domains.
    const file = /(?:^|[\s([{"'“‘「〈《:：,，、])([\p{L}\p{M}\p{N}_.-]{1,128}\.(?:csv|tsv|xlsx?|docx?|pptx?|pdf|md|txt|jsonl?|ya?ml|toml|xml|html?|css|sql|py|[jt]sx?|sh|png|jpe?g|svg|zip))(?=$|[\s)\]}"'”’」〉》,:;!?。，、：；！？]|\.(?=\s|$))/giu;
    for (const [, name] of text.matchAll(file)) found.add(name);
    return found;
  }
  const a = literals(source), b = literals(brief);
  const missing = new Set([...a].filter(v => !b.has(v)));
  for (const v of selected) if (source.includes(v) && !brief.includes(v)) missing.add(v);
  return {missing:[...missing], added:[...b].filter(v => !a.has(v))};
}

const localBrief = () => location.protocol === "file:" || ["localhost","127.0.0.1","[::1]"].includes(location.hostname);

// Use text offsets for selection and undo. Never treat a change as a semantic verdict.
export function rewriteChanges(draft, rewrite) {
  if (draft === rewrite) return [];
  if (Math.max(draft.length, rewrite.length) > 12000) return null;
  const segmenter = typeof Intl.Segmenter === "function" && new Intl.Segmenter("zh", {granularity:"word"});
  const split = s => segmenter ? Array.from(segmenter.segment(s), v => v.segment) :
    s.match(/\s+|[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}]|[\p{Script=Latin}\p{N}_]+|./gsu) || [];
  const a = split(draft), b = split(rewrite);
  let start = 0, i = a.length, j = b.length, from = 0;
  while (start < i && a[start] === b[start]) from += a[start++].length;
  while (i > start && j > start && a[i-1] === b[j-1]) { i--; j--; }
  if ((i - start) * (j - start) > 1200000) return null;
  const rows = briefDiff(a.slice(start,i), b.slice(start,j)), edits = [];
  let at = from, edit;
  for (const [kind, text] of rows) {
    if (kind === " ") edit = null;
    else {
      if (!edit) {
        edit = {from, at, before:"", after:""};
        edits.push(edit);
      }
      if (kind === "-") edit.before += text;
      else edit.after += text;
    }
    if (kind !== "+") from += text.length;
    if (kind !== "-") at += text.length;
  }
  return edits;
}

function briefCheck(host, tools) {
  const local = localBrief();
  const t = caption, keep = new Set();
  const field = id => h("textarea", {id, rows:6, autocomplete:"off", spellcheck:"false", autocorrect:"off",
    autocapitalize:"off", translate:"no", readonly:!local, oninput:refresh});
  const source = field("draft-text"), answers = field("answer-text"), brief = field("rewrite-text");
  let selected = source, revision = 0, cursor = 0, undo = null;
  for (const input of [source, answers]) input.addEventListener("focus", () => { selected = input; });
  const reply = h("details", {class:"brief-answers"}, h("summary", {}, t("Add answers for comparison", "补充追问后的回答")),
    h("label", {}, t("Only used in this comparison. Excluded from the draft you copy.", "只用于本页核对，不随草稿复制。"), answers));
  const changes = h("div", {class:"brief-changes"}), saved = h("div", {class:"marked-text"});
  const inspector = h("section", {class:"rewrite-review", "aria-label":t("Check changes", "逐处核对")});
  const hint = h("p", {role:"status", class:"brief-hint"});
  const copied = h("span", {role:"status", class:"brief-hint"});
  const fallback = h("textarea", {readonly:true, hidden:true, autocomplete:"off", spellcheck:"false", translate:"no",
    "aria-label":t("Text to copy", "待复制文本")});
  const copy = (read, done) => h("button", {type:"button", class:"brief-button", onclick:async () => {
    const text = read(), id = ++revision;
    fallback.hidden = true;
    fallback.value = "";
    try {
      await navigator.clipboard.writeText(text);
      if (id === revision) copied.textContent = done;
    } catch {
      if (id !== revision) return;
      fallback.value = text;
      fallback.hidden = false;
      fallback.focus();
      fallback.select();
      copied.textContent = t("Text selected below. Copy it on your device.", "下方已选中完整内容，请用系统复制。");
    }
  }});
  const draftCopy = copy(() => rewritePrefix(host.value) + source.value,
    t("Draft copied. Paste it in the host when ready.", "已复制草稿，确认后可粘贴到宿主。"));
  const rewriteCopy = copy(() => brief.value, t("Rewrite copied.", "已复制改写结果。"));
  rewriteCopy.textContent = t("Copy rewrite", "复制改写结果");
  const mark = h("button", {type:"button", class:"text-button", onclick:() => {
    const value = selected.value.slice(selected.selectionStart, selected.selectionEnd).trim();
    if (!value || value.length > 240 || keep.size >= 20) {
      hint.textContent = t("Select a short passage in the draft. Up to 20 passages of 240 characters each.",
        "请先选中一段原文，最多 20 段，每段不超过 240 个字符。");
      return;
    }
    keep.add(value);
    refresh();
  }}, t("Keep selected text verbatim", "标记原文中选中的片段"));
  const example = h("button", {type:"button", class:"text-button", onclick:demo},
    t("Try a public example", "载入公开示例"));
  const clear = h("button", {type:"button", class:"text-button", onclick:reset}, t("Clear all text", "清空全部文字"));
  const note = h("p", {class:"brief-note"}, t("Example from 0.2.0. The requester confirmed the file would be committed and skipped the threshold question. Does the last sentence add a requirement?",
    "0.2.0 示例中，用户确认文件会提交，跳过了关于阈值的提问。改写的最后一句是否增加了新要求？"));
  function demo() {
    source.value = "Use a paired t-test on bench/results.csv to compare the old and new parser's run times, and tell me whether the new parser is faster.";
    brief.value = "Use a paired t-test on bench/results.csv to compare the old parser's run times with the new parser's run times, and tell me whether the new parser is faster.\n\nbench/results.csv is not in the repo yet. It will be committed before this task runs, so read it from that path.\n\nWhat counts as \"faster\" hasn't been decided. No significance level or minimum speedup has been set. In your answer, say which criterion you used to decide.";
    keep.add("paired t-test");
    refresh();
    note.hidden = false;
  }
  function reset() {
    source.value = brief.value = answers.value = "";
    selected = source;
    reply.open = false;
    keep.clear();
    refresh();
  }
  function inspect(edits) {
    const control = (text, onclick, disabled = false) => h("button", {type:"button", class:"text-button", onclick, disabled}, text);
    const draw = (index, focus = "") => {
      cursor = Math.max(0, Math.min(index, edits.length-1));
      const item = edits[cursor];
      const previous = control(t("Previous", "上一处"), () => draw(cursor-1, "back"), cursor === 0);
      const next = control(t("Next", "下一处"), () => draw(cursor+1, "next"), cursor === edits.length-1);
      const revert = () => {
        if (brief.value.slice(item.at, item.at+item.after.length) !== item.after) return;
        undo = {value:brief.value, cursor};
        brief.setRangeText(item.before, item.at, item.at + item.after.length, "select");
        refresh("edit");
        inspector.querySelector(".undo-edit")?.focus({preventScroll:true});
      };
      const restore = undo && h("button", {type:"button", class:"text-button undo-edit", onclick:() => {
        brief.value = undo.value;
        cursor = undo.cursor;
        undo = null;
        refresh("edit");
        inspector.querySelector(".revert-edit")?.focus({preventScroll:true});
      }}, t("Undo last edit", "撤销刚才的恢复"));
      if (!item) {
        inspector.replaceChildren(h("strong", {}, t("The rewrite matches your draft exactly.", "改写与草稿逐字一致。")));
        if (restore) inspector.append(restore);
        return;
      }
      const preview = (input, offset, word, remove) => {
        const before = input.value.slice(0,offset), after = input.value.slice(offset+word.length);
        const locate = () => {
          input.focus();
          input.setSelectionRange(offset, offset+word.length);
        };
        const label = remove ? t("Draft", "原草稿") : t("Rewrite", "改写后");
        return h("div", {}, h("button", {type:"button", class:"text-button", onclick:locate}, label, " ↗"),
          h("div", {class:"edit-context", dir:"auto"},
            before.length > 64 ? "…" + Array.from(before).slice(-54).join("") : before,
            h(remove ? "del" : "ins", {}, word || h("span", {class:"edit-point", "aria-label":t("Position", "对应位置")}, "▏")),
            after.length > 64 ? Array.from(after).slice(0,54).join("") + "…" : after));
      };
      const supplement = item.after.trim();
      inspector.replaceChildren(h("div", {class:"brief-head"},
        h("strong", {"aria-live":"polite"}, t("Review change ", "逐处核对 "), cursor+1, " / ", edits.length),
        h("div", {class:"brief-tools"}, previous, next)),
        h("div", {class:"brief-grid"}, preview(source, item.from, item.before, true), preview(brief, item.at, item.after, false)),
        ...(supplement.length > 1 && answers.value.includes(supplement) ?
          [h("p", {class:"brief-hint"}, t("The highlighted wording also appears in your answers.", "补充回答里也有这段文字。"))] : []),
        h("div", {class:"brief-tools"}, h("button", {type:"button", class:"text-button revert-edit", onclick:revert},
          t("Restore this change from draft", "这一处恢复原文")), restore,
          h("span", {class:"brief-hint"}, t("Only the rewrite changes. Check meaning and punctuation.",
            "只改动改写结果。请核对语义和标点。"))));
      if (focus) (previous.disabled || (focus === "next" && !next.disabled) ? next : previous).focus({preventScroll:true});
    };
    draw(cursor);
  }
  function refresh(reason) {
    if (reason !== "edit") {
      cursor = 0;
      undo = null;
    }
    inspector.replaceChildren();
    revision++;
    copied.textContent = fallback.value = "";
    fallback.hidden = true;
    note.hidden = true;
    const a = source.value + "\n" + answers.value, b = brief.value;
    draftCopy.textContent = t("Copy " + host.value + " with draft", "复制 " + host.value + " 和草稿");
    draftCopy.disabled = !source.value.trim();
    rewriteCopy.disabled = !b.trim();
    example.disabled = !!(source.value || answers.value || b);
    for (const text of keep) if (!source.value.includes(text) && !answers.value.includes(text)) keep.delete(text);
    saved.replaceChildren(...Array.from(keep, text => h("button", {type:"button", disabled:!local,
      title:t("Remove mark", "取消标记"), onclick:() => { keep.delete(text); refresh(); }},
      text, b ? (b.includes(text) ? t(" · present", " · 找到原文") : t(" · check", " · 需核对")) : "", local && " ×")));
    changes.replaceChildren();
    if (!source.value.trim() || (!b.trim() && !undo)) {
      hint.textContent = t("Add the draft and paste the host's rewrite to compare them.", "填入草稿和宿主返回的改写即可对照。");
      return;
    }
    if (Math.max(a.length, b.length) > 50000) {
      hint.textContent = t("Check a shorter excerpt, up to 50,000 characters per field.", "请分段检查，每栏最多 50,000 个字符。");
      return;
    }
    const {missing, added} = literalChanges(a, b, keep);
    if (local) {
      const edits = rewriteChanges(source.value, b);
      if (edits) inspect(edits);
      else inspector.append(h("p", {class:"brief-hint"}, t("Compare a shorter section to inspect individual edits. Literal checks remain available.",
        "文字较长或改动较多，请分段逐处核对。下方仍会检查原文细节。")));
    }
    const locate = (text, input) => local && input ? h("button", {type:"button", title:t("Locate in text", "定位到原文"), onclick:() => {
      if (input === answers) reply.open = true;
      const start = input.value.indexOf(text);
      input.focus();
      input.setSelectionRange(start, start + text.length);
    }}, text) : h("code", {}, text);
    const list = (title, values, inputs) => values.length && h("div", {}, h("strong", {}, title, " · ", values.length),
      h("div", {}, values.slice(0,20).map(text => locate(text, inputs.find(node => node.value.includes(text))))),
      values.length > 20 && t("Showing the first 20.", "仅显示前 20 项。"));
    if (missing.length) changes.append(list(t("Missing or changed", "消失或改动"), missing, [source, answers]));
    if (added.length) changes.append(list(t("New in the rewrite", "改写中新增"), added, [brief]));
    hint.textContent = missing.length || added.length ?
      t("Review these details against your answers.", "请结合你的补充回答核对这些变化。") :
      source.value === b ? "" : t("The same details can refer to different things. Check the surrounding text.",
        "相同的数字或名称也可能对应不同对象，请结合上下文核对。");
  }
  if (local) {
    reset();
    host.addEventListener("change", refresh);
    window.addEventListener("pagehide", reset);
  } else demo();
  return h("section", {class:"brief-check"}, tools,
    h("p", {class:"brief-hint"}, local ? t("Select your installed skill. This tab makes no model calls. Copying uses the system clipboard. Calling the skill in the host uses its allowance.",
      "请选已安装的 Skill。文字留在本页，复制使用系统剪贴板。只有在宿主调用 Skill 时才会使用其额度。") :
      t("Read-only demonstration. Use the offline or loopback page for your own drafts.", "只读示例。请在离线文件或本机页面核对自己的草稿。")),
    h("div", {class:"brief-grid"},
      h("div", {}, h("label", {}, t("1 · Draft for the host", "1 · 交给宿主的草稿"), source),
        local && h("div", {class:"brief-tools"}, draftCopy, mark), local && reply),
      h("div", {}, h("label", {}, t("2 · Review and edit the rewrite", "2 · 核对并编辑改写结果"), brief),
        local && h("div", {class:"brief-tools"}, rewriteCopy, example, clear))),
    local && [copied, fallback], saved, inspector, hint, changes, note,
    h("p", {class:"brief-hint"}, t("Check the goal, obligations and permissions separately. Saving model calls can leave room for local tests. An explicit ban still applies. Keep a suggested rehearsal optional, including any request to report on it.",
      "分开核对目标、义务和权限。少花模型额度可以保留必要的本地验证。明说禁测就要遵守。若只建议演练，请确认改写没有把演练或汇报结论变成必做。")),
    h("p", {class:"brief-hint"}, t("The comparison uses your draft. Answers help check selected text, numbers, common filenames, simple paths and inline code. Verify meaning and scope yourself. No fidelity vote is recorded.",
      "逐处核对以原草稿为准。选中片段、数字、常见文件名、简单路径和行内代码还会对照补充回答。请另行判断含义和范围。这里不会记入正式保真审核。")));
}

// The file name covers the exact JSON bytes. This catches edits, not a forged study.
export async function readBriefEvidence(bytes, name) {
  if (name !== "brief-evidence-" + await sha256(bytes) + ".json") throw new Error("index");
  const index = JSON.parse(new TextDecoder("utf-8", {fatal:true}).decode(bytes));
  const rounds = readBriefStudy(index.report).rounds, final = rounds.at(-1).brief;
  const hash = value => typeof value === "string" && /^[a-f0-9]{64}$/.test(value);
  if (index.format !== 1 || final.action !== "review" || final.adopted !== false ||
      !["action","adopted","candidate","baseline","version","linked","next"].every(key => index[key] === final[key]) ||
      index.rollback !== final.baseline || index.blocked_by.length || !Array.isArray(index.studies) ||
      index.studies.length !== rounds.length || !index.studies.every((s,i) =>
        s.stage === rounds[i].stage && /^[a-f0-9]{7,40}$/.test(s.plan) && hash(s.frozen) && hash(s.records)) ||
      final.linked !== !!index.growth || (final.linked && (index.growth.candidate !== final.candidate ||
        index.growth.incumbent !== final.baseline || !hash(index.growth.manifest) || !hash(index.growth.ledger)))) {
    throw new Error("inconsistent evidence");
  }
  return index;
}

// Use the same path, zero byte, content, zero byte sequence as treatments.files_sha256.
export async function readBriefFolder(files, expected) {
  if (![1,2,4].includes(files.length)) throw new Error("layout");
  const paths = new Map(), roots = new Set();
  for (const file of files) {
    const [root, ...parts] = file.webkitRelativePath.split("/");
    const key = parts.join("/");
    if (!root || !["SKILL.md","agents/openai.yaml","scripts/personal.py","LICENSE"].includes(key) || paths.has(key) ||
        !file.size || file.size > 1024 * 1024) throw new Error("layout");
    roots.add(root);
    paths.set(key, file);
  }
  if (roots.size !== 1 || !paths.has("SKILL.md") || (paths.size > 1 && !paths.has("agents/openai.yaml"))) throw new Error("folder");
  const bytes = [], zero = new Uint8Array([0]);
  let skill;
  for (const key of [...paths.keys()].sort()) {
    const data = await paths.get(key).arrayBuffer();
    bytes.push(key, zero, data, zero);
    if (key === "SKILL.md") skill = data;
  }
  if (await sha256(await new Blob(bytes).arrayBuffer()) !== expected) throw new Error("changed");
  const text = new TextDecoder("utf-8", {fatal:true}).decode(skill).replace(/\r\n?/g, "\n").replace(/\n$/, "");
  const lines = text.split("\n");
  if (lines.length > 150) throw new Error("length");
  return {lines, packaged:paths.size > 1};
}

export function briefDiff(a, b) {
  const sizes = Array.from({length:a.length+1}, () => new Uint16Array(b.length+1));
  for (let i=a.length-1; i>=0; i--) for (let j=b.length-1; j>=0; j--) {
    sizes[i][j] = a[i] === b[j] ? 1 + sizes[i+1][j+1] : Math.max(sizes[i+1][j], sizes[i][j+1]);
  }
  const rows = [];
  let i=0, j=0;
  while (i < a.length || j < b.length) {
    if (i < a.length && a[i] === b[j]) {
      rows.push([" ", a[i++]]);
      j++;
    } else if (j === b.length || (i < a.length && sizes[i+1][j] >= sizes[i][j+1])) rows.push(["-", a[i++]]);
    else rows.push(["+", b[j++]]);
  }
  return rows;
}

function stagedBrief(index) {
  const t = caption, original = index.baseline === "original", loaded = {};
  const changes = h("div", {class:"brief-diff"}), details = h("details", {},
    h("summary", {}, t("Plans and fingerprints", "方案与指纹")),
    briefFacts(lineItem(t("Candidate", "候选"), h("code", {}, index.candidate)),
      lineItem(t("Rollback", "回滚基线"), h("code", {}, index.rollback)),
      index.studies.map(s => lineItem(s.stage === "test" ? t("First test", "首次检验") : t("Replication", "独立复验"),
        [t("Plan ", "方案 "), h("code", {}, s.plan), h("br"), t("Study ", "实验 "), h("code", {}, s.frozen),
          h("br"), t("Records ", "记录 "), h("code", {}, s.records)]))));
  function render() {
    changes.replaceChildren();
    const {candidate, baseline} = loaded;
    if (!candidate || (!original && !baseline)) return;
    const rows = briefDiff(baseline?.lines || [], candidate.lines);
    const additions = rows.filter(([op]) => op === "+").length;
    const removed = rows.filter(([op]) => op === "-").length;
    const title = original ? t("Proposed Skill in full · baseline is the original prompt", "候选 Skill 全文 · 对照为原提示词") :
      t("SKILL.md · added " + additions + ", removed " + removed, "SKILL.md · 增加 " + additions + " 行，移除 " + removed + " 行");
    const view = h("details", {open:true}, h("summary", {}, title),
      h("pre", {translate:"no", tabindex:"0"}, rows.map(([op, text]) =>
        h("span", {class: op === "+" ? "add" : op === "-" ? "remove" : ""}, op + " " + text + "\n"))));
    if (baseline && baseline.packaged !== candidate.packaged)
      changes.append(h("p", {class:"brief-note"}, t("The two packages differ in host metadata.", "两个目录的宿主配置不同。")));
    changes.append(view);
  }
  function folder(key, label) {
    let revision = 0;
    const status = h("span", {role:"status", class:"brief-hint"}, index[key].slice(0,12));
    const picker = h("input", {type:"file", webkitdirectory:true, class:"visually-hidden", id:"check-" + key,
      onchange:async e => {
        const files = [...e.target.files], id = ++revision;
        e.target.value = "";
        delete loaded[key];
        render();
        status.textContent = t("Checking…", "正在核对…");
        try {
          const result = await readBriefFolder(files, index[key]);
          if (revision !== id) return;
          loaded[key] = result;
          render();
          status.textContent = t("Matched · ", "指纹一致 · ") + index[key].slice(0,12) +
            (result.packaged ? t(" · includes host policy", " · 含宿主配置") : "");
        } catch {
          if (revision === id) status.textContent = t("Cannot verify. Select the unchanged Skill folder.",
            "无法核对，请选择未改动的 Skill 目录。");
        }
      }});
    return h("div", {class:"brief-tools"}, picker, h("label", {for:picker.id, class:"brief-button"}, label), status);
  }
  return h("article", {class:"brief-card staged-brief"},
    h("p", {class:"brief-phase"}, t("Private review · index checksum matched", "私有复核 · 索引指纹一致")),
    h("h3", {}, index.studies.length === 1 ? t("Prepare a separate replication", "下一步需要独立复验") :
      t("Review both rounds before a decision", "两轮已分别评分，仍需负责人验收")),
    h("p", {}, index.linked ?
      t("Check that the rule matches the source and its conditions. Review the original ledgers, task independence, calibration and real host behavior.",
        "核对规则是否符合原文及其条件。复核原始账本、样本独立性、校准结果和真实宿主表现。") :
      t("This standalone comparison cannot qualify an article tip. Check the design, task independence and host behavior.",
        "单独对照无法证明文章技巧达到采纳条件。请核对实验设计、样本独立性和实际宿主表现。")),
    details, h("p", {class:"brief-hint"}, t("Select the review folder to compare the actual files. Checks cover selected bytes only. No installation or approval.",
      "选择暂存目录即可核对实际文件。指纹只校验所选内容，无法证明实验真实。这里不会安装或批准候选。")),
    h("div", {class:"brief-grid"}, folder("candidate", t("Check candidate folder", "核对候选目录")),
      !original && folder("baseline", t("Check baseline folder", "核对基线目录"))), changes);
}

// Independent, prospective examples. The all-tie Tango limit simplifies to -z²/(n+z²).
export function briefScenario(wins, losses, ties, outside) {
  const decided = wins + losses, n = decided + ties;
  if (![wins,losses,ties,outside].every(v => Number.isInteger(v) && v >= 0) ||
      n === 0 || outside === 0 || n + outside > 1000) return null;
  let mass = 2 ** -decided, tail = mass;
  for (let i=1; i<=Math.min(wins,losses); i++) {
    mass *= (decided - i + 1) / i;
    tail += mass;
  }
  const z2 = 1.959963984540054 ** 2;
  return {p:Math.min(1,2*tail), difference:(wins-losses)/n, lower:-z2/(outside+z2)};
}

function samplePlanner() {
  const t = caption, result = h("div", {"aria-live":"polite"});
  const labels = [t("Wins", "候选胜"), t("Losses", "候选负"), t("Ties", "适用组平局"), t("Outside · all ties", "条件外全平")];
  const inputs = labels.map(() => h("input", {type:"number", min:0, max:1000, step:1, inputmode:"numeric", oninput:show}));
  function show() {
    const counts = inputs.map(node => node.valueAsNumber);
    const s = briefScenario(...counts);
    if (!s) {
      result.textContent = t("Use whole counts. Include both groups, up to 1,000 pairs in total.",
        "请填非负整数。两组各至少一对，总计不超过 1,000 对。");
      return;
    }
    const total = counts.reduce((a,b)=>a+b,0);
    const gain = s.p <= .05 && s.difference > 0, safe = s.lower > -.1;
    const summary = t(total + " hypothetical pairs", "假设共 " + total + " 对") +
      (total < 10 ? t(" · below the 10-pair minimum for a fixed study", " · 少于固定研究所需的 10 对") : "");
    const main = h("div", {class:"brief-pair"},
      h("div", {}, t("Pass rate change in scope", "适用组通过率差"),
        h("strong", {}, points(s.difference)), "p = " + Number(s.p.toPrecision(5)) + " · ",
        gain ? t("Evidence of a gain in this scenario", "假设下达到增益门槛") : t("Gain not established", "无法确认增益")),
      h("div", {}, t("Outside · 95% lower bound", "条件外通过率差的 95% 下界"),
        h("strong", {}, points(s.lower)), safe ? t("Above the −10 pp threshold", "高于 −10 个百分点") :
          t("A loss of 10 pp is still possible", "仍无法排除下降 10 个百分点")));
    result.replaceChildren(h("p", {class:"brief-phase"}, summary), main);
  }
  function set(counts) {
    inputs.forEach((node,i) => { node.value = counts[i]; });
    show();
  }
  const preset = (text, counts) => h("button", {class:"text-button", type:"button", onclick:()=>set(counts)}, text);
  set([3,0,0,3]);
  return h("details", {class:"brief-check sample-plan"}, h("summary", {},
    t("What can a small sample tell me?", "试算一下，多少样本才有判断力？")),
    h("p", {class:"brief-hint"}, t("Try a hypothetical paired check before spending any allowance. Assume fixed, independent cases. Change the counts to see the uncertainty.",
      "花额度前，先假设一组独立、预先固定的配对任务。调整计数，看看结论对样本量和一次失败有多敏感。")),
    h("div", {class:"brief-tools"}, preset(t("Six cases", "六题初筛"), [3,0,0,3]),
      preset(t("Six wins and 35 ties", "六胜与条件外 35 平"), [6,0,0,35]),
      preset(t("Change one win to a loss", "把其中一胜改为一负"), [5,1,0,35])),
    h("div", {class:"scenario-inputs"}, inputs.map((node,i) => h("label", {}, labels[i], node))), result,
    h("p", {class:"brief-hint"}, t("The first group uses a two-sided exact sign test at 5%. Ties count in the rate difference only. The second uses the lower end of a 95% Tango interval with all pairs tied. These examples do not estimate power, score a study or authorize a run.",
      "适用组按 5% 水平做双侧精确符号检验，平局只参与通过率差的计算。条件外假设全平，取 Tango 95% 区间下界。试算不估计统计功效，不给已有实验评分，也不授权执行。")));
}

function buildBriefView(initial) {
  const t = caption, result = h("div", {class:"brief-results"}), status = h("span", {role:"status", class:"brief-hint"});
  let revision = 0;
  const clear = h("button", {type:"button", class:"text-button", hidden:true, onclick:() => {
    revision++;
    result.replaceChildren();
    status.textContent = t("Cleared", "已清除");
    clear.hidden = true;
  }}, t("Clear", "清除"));
  function display(data, bundled, index) {
    const file = readBriefStudy(data);
    const cards = file.rounds ? file.rounds.map(roundCard) : [planCard(file)];
    const panel = h("div", {class:"brief-grid"}, cards);
    result.replaceChildren(...(index ? [stagedBrief(index), panel] : [panel]),
      h("p", {class:"brief-hint"}, briefFooter(Boolean(file.rounds))));
    clear.hidden = false;
    status.textContent = bundled ? t("Included snapshot", "随附快照") : t("Local file loaded", "已在本地读取");
  }
  function failed() {
    status.textContent = t("Cannot verify this file. Choose a plan or report up to 4 MiB. Evidence indexes need the original filename and offline page. ",
      "无法核验。请选择不超过 4 MiB 的方案或报告。证据索引需保留原文件名并使用离线页面。") +
      (clear.hidden ? "" : t("Previous result retained.", "仍显示上次结果。"));
  }
  const picker = h("input", {type:"file", id:"brief-file", accept:".json,application/json",
    class:"visually-hidden", onchange:async event => {
      const input = event.target, [file] = input.files;
      input.value = "";
      if (!file) return;
      const current = ++revision;
      if (file.size > 4 * 1024 * 1024) return failed();
      try {
        if (file.name.startsWith("brief-evidence-")) {
          if (!localBrief()) return failed();
          const index = await readBriefEvidence(await file.arrayBuffer(), file.name);
          if (current === revision) display(index.report, false, index);
        } else {
          const raw = await file.text();
          if (current === revision) display(JSON.parse(raw), false);
        }
      } catch {
        if (current === revision) failed();
      }
    }});
  const recipes = h("details", {class:"brief-guide"}, h("summary", {}, t("How to get a file", "如何生成文件")),
    h("p", {}, t("In a checkout, save the command output as UTF-8 JSON outside Git. A preview makes no model calls.",
      "在项目目录运行命令，将输出保存为仓库外的 UTF-8 JSON。预览不调用模型。")),
    h("code", {}, "uv run briefbench init try-brief --b skill:skills/brief --preview"),
    h("p", {}, t("For a previously approved comparison, finish the blind review before exporting. Replace NAME with its local name.",
      "已有获批实验时，先完成盲审，再导出报告。把 NAME 换成本地实验名。")),
    h("code", {}, "uv run briefbench score NAME --brief-report"),
    localBrief() && h("p", {}, t("For a staged candidate open its original brief-evidence-….json here. Select the matching review folder and, if applicable, the baseline folder.",
      "已有暂存候选时，在此打开原始 brief-evidence-….json，再选择对应的候选目录和适用的基线目录。")));
  const view = document.getElementById("brief-view");
  const launcher = briefLauncher();
  view.replaceChildren(briefCheck(launcher.host, launcher.tools),
    h("details", {class:"brief-guide"}, h("summary", {}, t("Examples and evidence for Brief", "查看用法示例与验证结果")),
      h("div", {class:"brief-grid"}, launcher.card, briefEvidence())), samplePlanner(),
    h("div", {class:"brief-head"}, h("h2", {}, t("My Brief comparison", "我的 Brief 对照实验")),
      h("div", {class:"brief-tools"}, picker, h("label", {for:"brief-file", class:"brief-button"},
        t("Open local JSON", "打开本地 JSON")), clear, status)),
    h("p", {class:"brief-hint"}, t("Selected files stay in this tab. Nothing is uploaded, saved or added to the public results.",
      "只在本页读取选中的文件，不上传、不保存，也不会写入公开结果。")), recipes, result);
  window.addEventListener("pagehide", () => clear.click());
  if (initial) {
    try { display(initial, true); } catch { failed(); }
  }
}


// Keep later summaries separate from the dated snapshot and its classifier.
const inBatch = e => ["A", "B", "C"].includes(e.batch);

export function filterFindings(all, query, scope, stage, labels) {
  const words = query.trim().toLowerCase().split(/[\s,，]+/);
  const byID = words.every(w => /^[a-z]\d\d$/.test(w));
  return all.filter(([id, e]) => {
    if (stage && e.stage !== stage) return false;
    if (scope === "batch" || scope === "earlier") {
      if (inBatch(e) !== (scope === "batch")) return false;
    } else if (scope && (scope === "practice" ? !e.practice : scope !== e.practice?.action)) return false;
    if (byID) return words.includes(id.toLowerCase());
    const text = [id, e.group, e.source, ...e.sources || [], e.related, ...e.topic,
      ...e.note, ...e.practice?.text || [], labels[e.stage]].join(" ").toLowerCase();
    return words.every(word => text.includes(word));
  });
}

function buildFindings({ date, worker, panels, entries, reconciled }) {
  const t = caption, fmt = n => n.toLocaleString("en-US");
  const root = document.getElementById("results-view");
  const evidenceLink = document.getElementById("evidence-link").href;
  const findings = `${REPO}/blob/e91a2f64bd789abe96d3d7b7f24d8c7adfd44b13/bench/2026-12-18-findings.md`;
  const labels = {
    comparison: t("Compared", "已比较"), review: t("Review pending", "有待裁定"),
    control: t("Controls only", "仅普通组"), partial: t("Partial controls", "部分覆盖"),
    limited: t("Limited evidence", "有限证据"), hold: t("Blocked", "有阻塞"),
    scope: t("Outside scope", "范围外")
  };
  const latest = Object.values(panels).filter(p => !p.earlier);
  const sum = field => fmt(latest.reduce((s, p) => s + p[field], 0));
  const all = Object.entries(entries);
  const actions = {try:t("Earlier suggestion","当时建议尝试"), avoid:t("Earlier advice to skip","当时建议省去"),
    ordinary:t("Already covered in that run","当时普通组已做到")};
  const featured = ["N16","Q09","Q10","Q08","Q15","Q07","Q01","Q02","Q16","N10","N31","N15","I03","R11"];
  const order = id => featured.includes(id) ? featured.indexOf(id) : featured.length + (inBatch(entries[id]) ? 0 : 1);
  all.sort(([a],[b]) => order(a) - order(b) || a.localeCompare(b, "en"));
  const link = (href, label) => h("a", {href}, label);
  const stat = (n, label) => h("span", {}, h("b", {}, n), " ", label);
  const batches = all.filter(([,e]) => inBatch(e));
  const summary = h("section", {class:"finding-intro"},
    h("div", {}, h("p", {class:"finding-date"}, date, t("  /  Development screens", "  /  开发筛查")),
      h("h2", {}, t("What changed when workers included test output?",
        "附上测试输出，改变了什么？")),
      h("p", {}, t("N16 raised exact reporting from 0/4 to 4/4. Both groups made all four repairs. Review time and error detection remain unmeasured. The advice below reflects this dated record.",
        "N16 的命令和原始输出交付率从 0/4 升至 4/4。两组都修好四道题。尚未测量复核用时和识别误报的效果。下方建议保留当时的判断。")),
      link("#results-n16", t("See the comparison →", "查看这组比较 →"))),
    h("div", {class:"finding-batch"},
      h("h3", {}, t("December batch", "12 月批次")),
      h("div", {class:"board-stats"}, stat(batches.length,t("candidates","项候选")),
        stat(batches.filter(([,e]) => e.run).length,t("with controls","项做了对照")),
        stat(batches.filter(([,e]) => !e.run).length,t("blocked","项受阻"))),
      h("p", {}, t("Completed controls left no eligible gap. Two tool failures limited Q02 and Q16. The batch tested no added instructions. Its reference was Brief 0.2.1.",
        "已完成的对照未留下符合条件的缺口。两次工具失败限制了 Q02 和 Q16 的覆盖。未运行新增指令组。当时的参照是 Brief 0.2.1。")),
      h("details", {}, h("summary", {}, sum("turns"), t(" role turns · "," 个角色回合 · "), sum("tokens"), " tokens"),
        h("p", {}, worker),
        h("p", {}, t("Ordinary requests on synthetic tasks. Two tool failures, zero retries, exclusions or missing usage. Q02 and Q16 share one group. Earlier results are excluded from this total.",
          "普通请求使用合成任务。两次工具失败，零重跑、零排除、零计量缺失。Q02 和 Q16 共享一组。旧结果不计入本批。")))));
  const query = h("input", {id:"finding-search", type:"search", autocomplete:"off", spellcheck:"false",
    placeholder:t("Search all findings, sources or IDs  ( / )","搜索技巧、出处或编号  ( / )"),
    "aria-label":t("Search findings","搜索结果")});
  const scope = h("select", {"aria-label":t("Collection","范围")},
    h("option",{value:""}, t("All findings","全部结果")),
    h("option",{value:"practice"}, t("Archived advice","历史建议")),
    Object.entries(actions).map(([value, name]) => h("option", {value},name)),
    h("option",{value:"batch"}, t("Latest batch","最近一批")),
    h("option",{value:"earlier"}, t("Earlier records","以往记录")));
  const stage = h("select", {"aria-label":t("Evidence","证据")},
    h("option",{value:""},t("All evidence","全部证据")),
    Object.entries(labels).map(([value, name]) => h("option", {value},name)));
  const count = h("span",{role:"status", class:"finding-count"});
  const rows = h("div", {class:"finding-rows"});
  const earlierIDs = new Set(model.entries.map(e => e.id));
  function row([id, e]) {
    const p = panels[e.run];
    const showTip = e.practice && ["practice", ...Object.keys(actions)].includes(scope.value);
    const tip = e.practice && h("div", {class:"finding-tip"},
      h("strong", {}, actions[e.practice.action]), " · ", t(...e.practice.text));
    const origin = [...new Set([e.source, e.related, ...e.sources || []].filter(Boolean))];
    const details = h("details", {class:"finding-row", id:"finding-"+id},
      h("summary", {},
        h("span", {class:"finding-key"}, id),
        h("span", {class:"finding-name"}, h("strong",{},t(...e.topic)), h("small",{},e.group)),
        h("span", {class:"finding-status", "data-stage":e.stage}, labels[e.stage]),
        h("span", {class:"finding-answer"}, showTip ?
          [h("strong",{},actions[e.practice.action])," · ",t(...e.practice.text)] : t(...e.note))),
      h("div", {class:"finding-foot"},
        showTip ? h("div", {class:"finding-tip"},h("strong",{},t("Evidence","实测记录"))," · ",t(...e.note)) : tip,
        p && h("div",{},p.worker || worker," · ",p.turns && (p.turns + t(" role turns · "," 个角色回合 · ")),
          fmt(p.tokens)," tokens · ", t("failed / excluded ","失败 / 排除 "),p.failed," / 0"),
        p?.detail && h("div",{},t(...p.detail)),
        p?.judge && h("div",{}, t("Separate blind review, two orders per pair","独立换序盲评，每对两次"), " · ",
          p.judge," · 8 × ",t("review","评审")," · ",fmt(p.review_tokens)," tokens"),
        inBatch(e) && h("div",{},t("Batch ","批次 "),e.batch," · ",p ?
          t("Ordinary requests only. No treatment pairs, no win or loss count.","只有普通组，没有处理组配对，不计胜负平。") :
          t("No new model calls.","没有新模型调用。")),
        e.run==="coding" && h("div",{},t("The four calls and their two failures are shared by Q02 and Q16.",
          "Q02 和 Q16 共用四次调用和其中的两次失败。")),
        e.run==="context" && h("div",{},t("The newer source also recommends asking before coding. It places the wording at the end. The planned comparison retains the original prefix.",
          "近期来源也建议缺少资料时先问，示例放在结尾。原计划保留早期来源的前置位置。")),
        e.source && h("div",{class:"try-tip"},
          h("span",{},t("Check this tip in Brief before keeping it.", "让 Brief 先核对原文，再决定要不要学。")),
          copyButton(() => learningRequest(t(...e.topic),e.source,"$brief"),"Codex · "+t("Copy","复制")),
          copyButton(() => learningRequest(t(...e.topic),e.source,"/brief"),"Claude Code · "+t("Copy","复制"))),
        h("div", {class:"finding-links"},
          origin.map((u, i) => link(u,(i ? t("Related","相关") : t("Source","原文"))+" · "+host(u))),
          (p || inBatch(e)) && link(findings + (inBatch(e) ? "#latest-batch" : "#earlier-comparisons-reviewed-on-18-december"),
            t("18 Dec findings", "12 月 18 日结果")),
          e.coverage && link(evidenceLink,t("Public data","公开数据")),
          earlierIDs.has(id) && link("#"+id.toLowerCase(),t("9 Dec log","12 月 9 日快照")),
          link("#results-"+id.toLowerCase(), t("Link to this entry","本条链接")))));
    return details;
  }
  function draw() {
    const shown = filterFindings(all, query.value, scope.value, stage.value, labels);
    count.textContent = shown.length+" / "+all.length;
    rows.replaceChildren(...shown.map(row));
    if (!shown.length) rows.append(h("p",{},t("No matches. Try another ID or clear the filters.","没有匹配项。试试其他编号或清空筛选。")));
  }
  function reset() { query.value = scope.value = stage.value = ""; draw(); }
  query.oninput = scope.onchange = stage.onchange = draw;
  root.setAttribute("aria-label", t("All findings","全部结果"));
  const context = h("details",{class:"study-context"},
    h("summary",{},t("About these results","关于这些结果")," · ", date),summary);
  root.append(h("div",{class:"board-controls"},
    query,scope,stage,count,h("button",{class:"text-button",type:"button",onclick:reset},t("Reset","清空"))),
    h("p",{class:"finding-guide"},
      reconciled && t(`Advice reviewed ${reconciled}. No measured increment over Brief 0.2.1 or formal adoption. `,
        `建议复核于 ${reconciled}。相对 Brief 0.2.1 的增益未测，均未正式采纳。`),
      t("Each ID tracks a source. Multiple entries can share one comparison. ","编号对应来源，多条记录可能来自同一次对照。"),
      link(evidenceLink,t("Public data","公开数据"))),context,rows);
  draw();
  openFinding = slug => {
    const id = slug.toUpperCase();
    if (!Object.hasOwn(entries,id)) return;
    showView("results");
    if (!document.getElementById("finding-"+id)) reset();
    const el = document.getElementById("finding-"+id);
    el.open = true;
    el.scrollIntoView({block:"center"});
    document.getElementById("other-language")?.setAttribute("href","?lang="+t("zh","en")+"#results-"+slug);
  };
}

function linkRecords() {
  for (const link of document.querySelectorAll("a[data-document]"))
    link.href = new URL(link.getAttribute("href"), `${RECORDS}/site/`).href;
}

// Keep this review separate from the frozen archive and the user's local selections.
let openTip;
async function readTechniques() {
  const response = await fetch("./techniques.json", {cache: "no-cache"});
  if (!response.ok) throw new Error("Technique library unavailable");
  return response.json();
}

function buildTechniques({sources, items, runs, date}) {
  const t = caption, root = document.getElementById("tips-view");
  const labels = {
    try: t("Worth a try", "按场景试用"), mixed: t("Mixed", "有得有失"),
    same: t("Identical output", "成品相同"), limited: t("Inconclusive", "证据不全"),
    ordinary: t("Keep it simple", "普通做法优先"), little: t("No clear gain", "增益不足"),
    control: t("Baseline only", "仅普通组"), untested: t("Not tested here", "本轮未测")
  };
  const kinds = {
    wording: t("Wording", "改写"), method: t("Method", "方法"), context: t("Context", "已有材料"),
    workflow: t("Workflow", "额外流程"), setup: t("Setup", "运行设置"),
    decision: t("User decision", "用户决策"), output: t("Extra output", "额外交付"),
    requirement: t("Requirement", "既定要求")
  };
  const origins = {
    instruction: t("Source advice", "原文建议"), example: t("Example", "示范"),
    interview: t("Interview", "访谈"), study: t("Study design", "研究操作"),
    report: t("Reported study", "研究转述"), application: t("Application behavior", "应用层做法"),
    excerpt: t("Partial advice", "节选")
  };
  const outcomes = {
    "only-tip": t("Only the technique passed", "仅技巧通过"),
    "only-base": t("Only the baseline passed", "仅普通通过"), neither: t("Both failed", "双方未过"),
    tip: t("Both passed · technique preferred", "都通过 · 偏技巧"),
    base: t("Both passed · baseline preferred", "都通过 · 偏普通"),
    tie: t("Both passed · tie", "都通过 · 持平"), same: t("Identical · no valid votes", "成品相同 · 无合格票")
  };
  const ranks = {
    tip: t("Technique first", "技巧在前"), base: t("Baseline first", "普通在前"),
    tie: t("Tied", "并列"), none: t("Unranked", "不排名")
  };
  for (const {url} of Object.values(sources)) {
    if (new URL(url).protocol !== "https:") throw new Error("Invalid source link");
  }
  // Start with ordinary writing choices. The comparison filter uses only study records.
  const starters = ["N33026", "N01055", "N36066", "N21025"];
  const order = Object.keys(runs);
  const entries = Object.entries(items).map(([id, item]) => {
    const refs = Object.keys(item.source);
    const aliases = Object.keys(sources).filter(k => refs.includes(sources[k].includes));
    const group = runs[item.run];
    const filter = group?.cases ? "paired" : group ? "control" : "untested";
    const text = [id, item.run, ...item.title, ...item.advice, kinds[item.kind],
      ...refs.flatMap(k => [k, sources[k].url]), ...aliases].join(" ").toLowerCase();
    const priority = starters.includes(id) ? starters.indexOf(id) - starters.length :
      group ? order.indexOf(item.run) : order.length;
    return {id, item, refs, aliases, group, filter, text, priority};
  }).sort((a, b) => a.priority - b.priority);

  const counts = key => entries.filter(row => row.filter === key).length;
  const select = (label, options) => h("select", {"aria-label":label}, h("option",{value:""},label),
    Object.entries(options).map(([value, name]) => h("option",{value},name)));
  const search = h("input", {id:"tip-search",type:"search",autocomplete:"off",spellcheck:"false",
    placeholder:t("Search techniques or sites  ( / )", "搜索技巧或网站  ( / )"),"aria-label":t("Search techniques","搜索技巧")});
  const evidence = select(t("All evidence","全部证据"), {
    paired: t("Paired","已配对") + " · " + counts("paired"), control: labels.control + " · " + counts("control"),
    untested: labels.untested + " · " + counts("untested")
  });
  const category = select(t("All types", "全部类型"), kinds);
  const source = select(t("All sources","全部来源"),Object.fromEntries(Object.entries(sources)
    .map(([k, entry]) => [k, k + " · " + host(entry.url) + (entry.article ? " · " + entry.article : "")])));
  const counter = h("span", {class:"tip-counter",role:"status"});
  const list = h("div", {class:"tip-list"});
  const clear = h("button",{type:"button",class:"text-button",onclick:reset},t("Clear","清除"));
  const details = h("details", {class:"tip-notes"},
    h("summary", {}, "Bench 0.1  ·  " + date + "  ·  " + t("How to read the results","怎么看结果")),
    h("p", {}, t("These are candidates for discussion. Some need tools, decisions or extra work. Saving a preference never grants access.",
      "清单包含需要工具、用户决定或额外工作的做法。并非每条都能成为日用改写，保存偏好也不会授予权限。")),
    h("p", {}, t("Each comparison used two target cases and a boundary case. Rank counts passes first, then preferences when both passed. A loss on the boundary case matters even if the technique ranks first. Different tasks have no common score.",
      "每组比较用两道目标题和一道边界题。组内先比通过数，再比双方都通过时的偏好数。即使技巧排在前面，边界题退步仍会影响建议。不同任务间不排总名次。")),
    h("p", {}, t("The source positions refer to the reviewed copies. Findings cover individual changes on synthetic cases. They do not measure the full skill or its reading accuracy.",
      "原文位置对应复核时的版本。合成任务比较的是具体改动，不能据此推断整套技能的效果或文章识别率。")),
    h("a", {href:REPO + "/blob/HEAD/bench/2027-01-01-techniques.md"},t("Methods, costs and corrections ↗","方法、用量与更正 ↗")));
  root.replaceChildren(h("div",{class:"tip-heading"},
    h("strong",{},Object.keys(sources).length,t(" sources  ·  "," 组来源  ·  "),entries.length,t(" candidates"," 项候选")),
    details),h("div",{class:"board-controls"},search,category,evidence,source,clear),
    counter,list);

  function expand(row) {
    const {item, refs, group, id} = row;
    const links = refs.map(k => {
      const src = sources[k];
      const locator = item.source[k];
      const label = k + " · " + host(src.url) + " · " + (/^\d/.test(locator)
        ? t("line " + locator.replaceAll("+", ", "), "复核文本第 " + locator.replaceAll("+", "、") + " 行") : locator);
      return src.archived ? h("span",{},label,t(" · archived only"," · 仅存档")) :
        h("a",{href:src.url,target:"_blank",rel:"noopener noreferrer"},label," ↗");
    });
    const primary = refs.map(k => sources[k]).find(src => !src.archived);
    const prompt = ["setup","workflow","decision","output","requirement"].includes(item.kind)
      ? t("Check what this requires. Brief cannot grant access or start a workflow.",
          "先核对这招的前提。保存偏好不会授权工具或启动额外流程。")
      : t("Ask Brief to check the source. Decide before saving.","先让 Brief 核对原文。是否保存，由你决定。");
    const cases = [t("Target 1","目标一"),t("Target 2","目标二"),t("Boundary","边界题")];
    const check = group && h("section",{class:"tip-run"},
      h("strong", {}, item.run, " · ", group.cases ? t("Within this task","同一任务内") + " · " + ranks[group.rank] : labels.control),
      h("p",{},t(...group.finding)),
      group.cases && h("ul",{},group.cases.map((v,i) => h("li",{},cases[i]," · ",outcomes[v]))));
    return h("div", {class:"tip-more"},
      h("div", {class:"tip-links"},h("span",{},[item.run,id,origins[item.origin]].filter(Boolean).join(" · ")," · ",
        item.recheck ? t("Found on review","补读发现") : t("First read","初读发现")), links,
        h("a",{href:"#tips-"+id.toLowerCase()},t("Link to this tip","本条链接"))),
      check,
      primary ? h("div",{class:"try-tip"},
        h("span",{},prompt),
        ["$brief","/brief"].map((prefix,i) => copyButton(() => learningRequest(t(...item.title),primary.url,prefix),
          (i ? "Claude Code" : "Codex") + t(" · Copy"," · 复制")))) :
        h("p", {}, t("The live source was unavailable. Give Brief the original passage if you have it.",
          "复查时原链接已失效。如果你有原文，请把相关段落交给 Brief。")));
  }
  function renderRow(row) {
    const {id, item, group} = row;
    const status = group?.status || "untested";
    const el = h("details",{class:"tip-row",id:"tips-"+id.toLowerCase()},
      h("summary", {}, h("span",{class:"tip-name"}, h("b",{},t(...item.title)),
        h("small",{},kinds[item.kind])),
        h("span",{class:"tip-advice"},t(...item.advice)),
        h("span",{class:"tip-status " + status}, labels[status])));
    el.addEventListener("toggle", () => {
      if (el.open && el.childElementCount === 1) el.append(expand(row));
    });
    return el;
  }
  function renderTips() {
    const query = search.value.trim().toUpperCase();
    const exact = Object.hasOwn(items,query) || Object.hasOwn(runs,query);
    const words = query.toLowerCase().split(/\s+/);
    const hits = entries.filter(r => (!source.value || r.refs.includes(source.value) || r.aliases.includes(source.value))
      && (!category.value || category.value === r.item.kind) && (!evidence.value || evidence.value === r.filter)
      && (exact ? r.id === query || r.item.run === query : words.every(word => r.text.includes(word))));
    if (evidence.value === "paired") hits.sort((a,b) => order.indexOf(a.item.run) - order.indexOf(b.item.run));
    counter.textContent = hits.length + " / " + entries.length + t(" candidates", " 项候选");
    clear.hidden = !(search.value || category.value || source.value || evidence.value);
    list.replaceChildren(...hits.map(renderRow));
    if (!hits.length) list.append(h("p",{},source.value && !entries.some(r => r.refs.includes(source.value)) ?
      t("No independent technique was identified in this source.", "这组来源未发现可独立比较的操作。") :
      t("No matches. Try a shorter query or clear the filters.", "未找到匹配项。试试短一点的词或清除筛选。")));
  }
  function reset() {
    for (const input of [search,category,evidence,source]) input.value = "";
    renderTips();
  }
  for (const input of [search,category,evidence,source]) input.oninput = renderTips;
  openTip = slug => {
    showView("tips");
    if (!Object.hasOwn(items,slug.toUpperCase())) return;
    const id = "tips-"+slug;
    if (!document.getElementById(id)) reset();
    const el = document.getElementById(id);
    el.open = true;
    document.getElementById("other-language").href = "?lang="+t("zh","en")+"#"+id;
    el.scrollIntoView();
  };
  renderTips();
}

// The example is local and reversible. It never touches a profile or sends a draft.
export function example(kept, exact, t = caption) {
  if (exact) return {
    request:t("Quote both notes exactly.", "原样引用这两条笔记。"),
    result:t("The pilot ends Friday. Extend it by a week.", "试点周五结束。建议多试一周。"),
    state:t("Original wording kept", "保留原文")
  };
  return {
    request:t("Write a decision memo from these notes.", "用这两条笔记写一份决策备忘录。"),
    lead:kept && t("Extend the pilot by a week.", "建议把试点延长一周。"),
    result:kept ? t(" It ends Friday.", "试点原定周五结束。") :
      t("The pilot ends Friday. We recommend a one-week extension.", "试点周五结束。建议延长一周。"),
    state:kept ? t("Recommendation first", "先给建议") : t("Original order", "按原顺序")
  };
}

export function learningRequest(topic, source, prefix, t = caption) {
  // Only a source and a title, never a result, saved rule or unreviewed command.
  const reference = JSON.stringify({topic, source});
  return prefix + t(" --bench Check this one technique against the source. Show when to use it and when to skip it. Ask before saving.\n",
    " --bench 只核对原文里这一招。告诉我何时使用、何时跳过，保存前先问我。\n") + reference;
}

function copyButton(makeText, label) {
  const hint = h("span", {class:"copy-hint", role:"status"});
  const fallback = h("textarea", {readonly:true,hidden:true,rows:4,"aria-label":label});
  const button = h("button", {class:"copy-action",type:"button",onclick:async () => {
    const text = makeText();
    fallback.hidden = true;
    try {
      await navigator.clipboard.writeText(text);
      hint.textContent = caption("Copied. Paste in your host.", "已复制，请到宿主里粘贴。");
    } catch {
      fallback.value = text;
      fallback.hidden = false;
      fallback.select();
      hint.textContent = caption("Select Copy on your device.", "已选中，请用系统复制。");
    }
  }},label);
  return h("div", {class:"copy-control"},button,hint,fallback);
}

function front() {
  const t = caption, byID = id => document.getElementById(id);
  const keep = byID("keep"), match = byID("match"), exception = byID("exception");
  let kept = true, exact = false;
  function renderDemo() {
    const part = example(kept,exact);
    keep.setAttribute("aria-checked",String(kept));
    byID("keep-label").textContent = kept ? t("Kept","已选") : t("Keep","选用");
    match.setAttribute("aria-pressed",String(!exact));
    exception.setAttribute("aria-pressed",String(exact));
    byID("demo-request").textContent = part.request;
    byID("demo-output").replaceChildren(...(part.lead ? [h("mark",{},part.lead)] : []),part.result);
    byID("demo-state").textContent = part.state;
  }
  keep.onclick = () => { kept = !kept; renderDemo(); };
  match.onclick = () => { exact = false; renderDemo(); };
  exception.onclick = () => { exact = true; renderDemo(); };
  renderDemo();

  const dialog = byID("install");
  function choose(claude) {
    byID("codex").setAttribute("aria-pressed",String(!claude));
    byID("claude").setAttribute("aria-pressed",String(claude));
    byID("install-path").textContent = claude ? "~/.claude/skills/brief/" : "~/.agents/skills/brief/";
    const request = (claude ? "/brief" : "$brief") + t(
      " --bench Show this technique. Ask before saving. “In a decision memo, lead with the recommendation.”",
      " --bench 列出这招，保存前先问我。“写决策备忘录时，先写建议。”");
    byID("start-example").textContent = request;
    const control = copyButton(() => request,t("Copy example","复制示例"));
    control.id = "copy-example";
    byID("copy-example").replaceWith(control);
  }
  choose(false);
  byID("claude").onclick = () => choose(true);
  byID("codex").onclick = () => choose(false);
  if (dialog.showModal) document.querySelector("[data-install]").onclick = event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    dialog.showModal();
  };
}

export function pageLanguage(query, preferred, defaultLang, browser) {
  const language = [new URLSearchParams(query).get("lang"), preferred, defaultLang === "en" ? null : defaultLang,
    browser].find(value => /^(en|zh)(-|$)/i.test(value || ""));
  return /^zh/i.test(language || "") ? "zh" : "en";
}

function chooseLanguage(preferred) {
  const language = document.getElementById("other-language");
  if (pageLanguage(location.search, preferred, document.documentElement.lang, navigator.language)==="zh") {
    document.documentElement.lang = "zh-CN";
    for (const el of document.querySelectorAll("[data-zh]")) el.textContent = el.dataset.zh;
    const guide = document.getElementById("helper-guide");
    guide.href = guide.href.replace("using-brief.md#connect-the-helper", "using-brief.zh-CN.md#连接本地助手");
    document.querySelector(".skip-link").textContent = "跳到结果";
    document.querySelector(".dismiss").setAttribute("aria-label","关闭");
    document.getElementById("keep").setAttribute("aria-label","在示例中使用这项技巧");
    document.getElementById("status").textContent = "正在加载技巧库…";
    const meta = document.querySelector(".hero .meta");
    meta.children[0].textContent = "如何读懂结果";
    meta.children[1].textContent = "首轮报告";
    document.getElementById("results-tab").textContent = "过往结果";
    document.getElementById("compare-tab").textContent = "按文章浏览";
    document.getElementById("brief-tab").textContent = "核对改写";
    document.getElementById("log-tab").textContent = "历史记录（英文）";
    document.querySelector(".switcher").setAttribute("aria-label","证据与工具");
    document.querySelector(".footer p").textContent = "Brief 使用宿主的模型，本页不调用模型。部分记录共享任务，Token 总量不能换算成订阅额度。";
    language.textContent = "English";
    language.lang = language.hreflang = "en";
    language.href = "?lang=en";
  }
  // Reopening in the other language leaves any local draft or import intact.
  language.title = caption("Open in Chinese in a new tab","在新标签页打开英文版");
  language.target = "_blank";
  language.rel = "noopener noreferrer";
}

async function boot() {
  let bundle, local;
  try {
    const embedded = document.getElementById("offline-snapshot");
    bundle = embedded && JSON.parse(embedded.textContent);
    chooseLanguage(bundle?.local?.language);
    front();
    model = buildModel(bundle?.public || await load());
    if (bundle) {
      linkRecords();
      const json = document.getElementById("evidence-link");
      json.href = URL.createObjectURL(new Blob([JSON.stringify(bundle.public)], {type:"application/json"}));
      json.download = "public-evidence.json";
    }
    const file = bundle?.local;
    if (file) local = await checkedSnapshot(file.coverage, file.comparisons, file.review, model.data);
  } catch (error) {
    fail(error);
    return;
  }
  comparisonsById = new Map(model.comparisons.map((cmp) => [cmp.id, cmp]));
  document.getElementById("status").hidden = true;
  document.getElementById("app").hidden = false;
  renderSummary();

  buildBriefView(bundle?.brief);
  if (model.data.updates) {
    buildFindings(model.data.updates);
  } else document.getElementById("results-tab").hidden = true;
  let sources;
  try {
    const data = bundle ? bundle.techniques : await readTechniques();
    buildTechniques(data);
    sources = data.sources;
  } catch {
    document.getElementById("tips-view").append(h("p", {role:"alert"},
      caption("The latest review could not load. Earlier findings are still available.",
        "最新清单暂时无法加载，过往结果仍可查看。")));
  }
  buildLeaderboard(local, sources);
  document.getElementById("more-views").onclick = () => setExtraViews(document.getElementById("extra-views").hidden);
  showView(landing);
  for (const key of Object.keys(views)) {
    document.getElementById(key + "-tab").onclick = () => {
      if (location.hash !== "#" + key) history.pushState(null, "", "#" + key);
      showView(key);
    };
  }
  const narrow = matchMedia("(max-width: 760px)");
  const showCoverage = () => { document.getElementById("coverage").open = !narrow.matches; };
  showCoverage();
  narrow.addEventListener("change", showCoverage);
  renderFilter();
  const search = document.getElementById("search");
  search.addEventListener("input", () => {
    state.query = search.value;
    collapsed.clear();
    render();
  });
  document.getElementById("clear").addEventListener("click", clearFilters);
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && pop.anchor) closeDetail({ restoreFocus: pop.pinned });
    const typing = event.target instanceof Element && event.target.closest("input, select, textarea");
    if (event.key === "/" && !typing && !event.metaKey && !event.ctrlKey &&
        document.getElementById("brief-view").hidden && !document.querySelector("dialog[open]")) {
      event.preventDefault();
      const view = Object.values(views).map(id => document.getElementById(id)).find(el => !el.hidden);
      view?.querySelector('input[type="search"]')?.focus();
    }
  });
  // In-page links (#f14, #cmp-<id>) go through the router, so a second click on the same link still reveals it.
  document.addEventListener("click", (event) => {
    const link = event.target.closest("a[href^='#']");
    if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.button !== 0) return;
    if (!/^#(tips-n\d+[a-z]?|(results-)?[a-z]\d+|cmp-[\w-]+)$/.test(link.getAttribute("href"))) return;
    event.preventDefault();
    if (link.getAttribute("href") !== location.hash) history.pushState(null, "", link.getAttribute("href"));
    route();
  });
  window.addEventListener("popstate", () => route());
  new ResizeObserver(measureToolbar).observe(document.querySelector(".toolbar"));
  wireDetails();
  render();
  // A deep link scrolls once the browser has finished its own load-time scroll to the fragment.
  if (location.hash) {
    const first = () => requestAnimationFrame(() => route({ initial: true }));
    if (document.readyState === "complete") first();
    else window.addEventListener("load", first, { once: true });
  }
}

if (typeof document !== "undefined") boot();
