// BriefBench screening log: a static page computed entirely from bench/public-evidence.json.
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

const REPO = "https://github.com/Freedom-Jack/briefbench";
// The 9 December records cite that revision's runtime and reports. Review with the next evidence snapshot.
const RECORDS = `${REPO}/blob/87fd63cf172b73dd5b805dde199b744ba811d9ec`;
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
  const cmp = hash.startsWith("cmp-") ? comparisonsById.get(hash.slice(4)) : null;
  const entry = cmp ? cmp.sources[0] : model.entries.find((e) => e.id.toLowerCase() === hash);
  if (!entry) return;
  showBoard(false);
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
        if (url === EVIDENCE.deployed) {
          for (const link of document.querySelectorAll("a[data-document]")) {
            link.href = new URL(link.getAttribute("href"), `${RECORDS}/site/`).href;
          }
        }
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
  status.replaceChildren(
    h("p", {}, h("strong", {}, "The evidence file did not load. "), error.message),
    h("p", {}, "To preview locally, serve the repository root with ", h("code", {}, "uv run python -m http.server 8000 --bind 127.0.0.1"),
      " and open ", h("code", {}, "http://127.0.0.1:8000/site/"), ". Opening the file directly does not work. You can also read ",
      h("a", { href: `${RECORDS}/bench/campaign.md` }, "bench/campaign.md"), " on GitHub."));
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
function groupFor(disposition) {
  if (/^gain\b/i.test(disposition)) return "Screen gain";
  return categories.find((label) => disposition.toLowerCase().startsWith(label.toLowerCase())) || "Other";
}

export function reviewSnapshot(coverage, comparisons) {
  const source = csvRecords(coverage, ["id", "slot", "advice_brief", "source_group", "kind", "disposition", "canonical_comparison"]);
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
    const screen = runs.filter((r) => e.canonical_comparison.split("; ").includes(r.comparison)).at(-1)
      || runs.at(-1);
    let label = groupFor(e.disposition);
    if (label === "Screen gain" && contrary) label = "Did not repeat";
    else if (label === "Screen gain" && repeated.length && repeated.length === checks.length &&
             repeated.every(({ values: v }) => v && [v.wins, v.losses, v.ties].every((n) => Number.isInteger(n) && n >= 0)
               && v.wins + v.losses + v.ties > 1)) label = "Repeated signal";
    if (!runs.length && !["Outside scope", "Duplicate", "Blocked"].includes(label)) {
      throw new Error("Missing comparison rows. Select both files from the same return.");
    }
    const primary = checks.at(-1) || screen;
    return { id: e.id, advice: e.advice_brief, kind: e.kind, source: e.source_group, label, runs,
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
  const data = new TextEncoder().encode(text.replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n"));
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
    for (const [id, note] of Object.entries(notes)) {
      if (!entries.has(id) || !text(note?.reading) || !text(note?.metric) || !text(note?.title) ||
          (note.effect !== undefined && !text(note.effect))) invalid();
      entries.get(id).review = { title: note.title, metric: note.metric, reading: note.reading, effect: note.effect };
    }
    for (const ids of shared) {
      if (!valid(ids, 30)) invalid();
      for (const id of ids) {
        const others = entries.get(id).shared ??= new Set();
        for (const other of ids) if (id !== other) others.add(other);
      }
    }
    if (!groups.every((g) => text(g?.title) && valid(g.ids))) invalid();
    if (usage !== undefined) {
      const { gross, duplicated, off_row, measured, estimated, upper } = usage || {};
      if (![gross, duplicated, off_row, measured, estimated, upper].every((n) => Number.isSafeInteger(n) && n >= 0)
          || duplicated > gross || gross - duplicated + off_row !== measured + estimated ||
          upper < measured + estimated || !text(usage.scope)) invalid();
    }
    snapshot.review = { source, groups, usage };
  }
  const damaged = [...new Set(snapshot.entries.flatMap((e) => e.runs).filter((r) => !r.values))];
  for (const run of damaged) {
    const record = published?.comparisons?.[run.comparison];
    if (!globalThis.crypto?.subtle || !record?.counts || !/^public record sha256:[0-9a-f]{16}$/.test(run.fingerprint)) continue;
    if (run.fingerprint === "public record sha256:" + (await sha256(canonical(record))).slice(0, 16)) {
      run.recovered = record.counts;
    }
  }
  snapshot.recovered = damaged.filter((run) => run.recovered).map((run) => run.slots);
  snapshot.unreadable = damaged.filter((run) => !run.recovered).map((run) => run.slots);
  return snapshot;
}

export function sharesRuns(entries) {
  const keys = new Set();
  for (const entry of entries) {
    if (entries.some((other) => entry.shared?.has(other.id))) return true;
    const identities = new Set(entry.runs.map((run) => "comparison/" + run.comparison));
    if (entry.public) {
      if (entry.primary.reuse) identities.add("control/" + entry.primary.reuse);
      if (entry.primary.usage_id) identities.add("usage/" + entry.primary.usage_id);
    }
    for (const key of identities) {
      if (keys.has(key)) return true;
      keys.add(key);
    }
  }
  return false;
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
    return { id: e.id, advice: e.advice, kind: c.research_scope, source: e.article.title,
      label, key: e.comparison_id, primary: run, runs: [run], note: e.finding, action: e.brief_fit,
      evidence: e.condition, metric: c.primary_metric, cost: run.cost_tokens,
      arm: e.arm, failures: [c.failed, c.excluded], public: true };
  });
  return { entries, records: model.counts.comparisons, invalid: [] };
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

function showBoard(show) {
  closeDetail();
  document.getElementById("leaderboard").hidden = !show;
  document.getElementById("source-log").hidden = show;
  document.getElementById("compare-tab").setAttribute("aria-pressed", String(show));
  document.getElementById("log-tab").setAttribute("aria-pressed", String(!show));
  measureToolbar();
}

function reviewDetail(e) {
  const t = caption;
  const line = (key, text) => text && text !== "-" && h("div", {}, h("dt", {}, key), h("dd", {}, text));
  const fieldText = (v) => Object.entries(v).filter(([key]) => e.public || key !== "tasks")
    .map(([key, val]) => key.replaceAll("_", " ") + " " + JSON.stringify(val)).join(" · ") ||
    t("No scored pairs", "没有评分配对");
  return h("div", { class: "record" },
    h("dl", {}, e.review && line(t("Original advice", "原建议"), e.advice),
      line(t("Source", "来源"), e.source), line(t("Reference", "出处"), e.reference), line(t("Scope", "范围"), e.evidence),
      line(t("Metric", "指标"), e.review?.metric || e.metric), line(t("Reading", "原判断"), e.disposition || e.note),
      line(t("Limits", "限制"), !e.public && e.note), line(e.public ? t("Brief fit", "Brief 适用性") :
        t("Worker follow-up", "原建议后续"), e.action),
      line(t("Comparison", "比较"), e.key), line(t("Also uses runs from", "部分运行与以下条目共用"), e.shared && [...e.shared].join(", ")),
      line(t("Advice arm", "建议所在组"), e.arm),
      line(t("Failed / excluded", "失败 / 排除"), e.failures?.map((n) => n ?? "unknown").join(" / "))),
    e.public && h("a", { href: "#" + e.id.toLowerCase() }, t("Inspect the public record →", "查看公开记录 →")),
    e.runs.map((run) => h("details", { open: run === e.primary },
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

function buildLeaderboard(initial) {
  const t = caption;
  const root = document.getElementById("leaderboard");
  const published = publicSnapshot(model);
  let local = initial;
  let active = local || published;
  const selected = new Set();
  const option = (label, value = label) => h("option", { value }, label);
  const button = (text, action) => h("button", { type: "button", class: "text-button", onclick: action }, text);
  const query = h("input", { id: "board-search", type: "search",
    placeholder: t("Search advice, settings or ID", "查建议、指标、中文点评或 ID"),
    "aria-label": t("Search the leaderboard", "搜索排行榜"), autocomplete: "off" });
  const filter = h("select", { "aria-label": t("Result", "结果") });
  const kind = h("select", { "aria-label": t("Method", "方法") });
  const metric = h("select", { "aria-label": t("Reviewed metric", "复核指标") });
  const snapshot = h("select", { "aria-label": t("Evidence snapshot", "证据快照") });
  const lists = h("div", { class: "board-list" });
  const info = h("div", { class: "board-meta" });
  const picks = h("div", { class: "report-picks" });
  const feedback = h("p", { role: "status", class: "board-feedback" });
  const pins = h("div", { class: "pinned" });
  const upload = h("input", { type: "file", multiple: true, accept: ".csv,.json",
    "aria-label": t("Choose both CSV files and optional review", "选择两份 CSV 和可选复核文件") });
  const order = (e) => categories.includes(e.label) ? categories.indexOf(e.label) : categories.length;
  const compare = (a, b) => order(a) - order(b) || a.id.localeCompare(b.id);
  const cost = (e) => {
    const n = /^(\d+)(?:\s|$)/.exec(e.cost);
    return n ? Number(n[1]).toLocaleString("en-US") + " tokens" : e.cost;
  };
  const reading = (e) => e.public ? e.note : e.review?.reading ||
    [e.primary?.limits, e.note, e.disposition].find((v) => v && v !== "-");
  const translations = new Map(categories.map((key, i) => [key, ["复查方向一致", "初筛增益", "复查未过", "结果混合",
    "出现损失", "尚无定论", "对照已满分", "暂时受阻", "范围外", "重复建议", "其他"][i]]));
  const labelText = (key) => t(key, translations.get(key) || key);
  const badge = (e) => h("span", { class: "board-label", "data-outcome": e.label }, labelText(e.label));
  const count = (name) => active.entries.filter((e) => e.label === name).length;
  const numbers = (e) => e.review?.effect || outcomeText(e.primary);
  const costScope = (e) => e.public ? t("usage group", "用量组") : e.primary?.evidence_level.includes("confirmation") ?
    t("follow-up row", "复查行用量") : t("source row", "来源行用量");
  function draw() {
    const terms = query.value.toLowerCase().trim().split(/\s+/);
    const hits = active.entries.filter((e) =>
      (!filter.value || e.label === filter.value) && (!kind.value || e.kind === kind.value) &&
      (!metric.value || e.review?.metric === metric.value) &&
      terms.every((term) => !term || [e.id, e.advice, e.kind, e.source, e.label, labelText(e.label), e.key,
        e.review?.title, e.review?.metric, e.review?.effect, e.metric, e.evidence, reading(e),
        e.primary?.limits, e.primary?.revision].join(" ").toLowerCase().includes(term))).sort(compare);
    const pinned = [...selected].map((id) => active.entries.find((e) => e.id === id));
    for (const preset of picks.querySelectorAll("button"))
      preset.setAttribute("aria-pressed", String(preset.dataset.ids === [...selected].join(" ")));
    pins.replaceChildren();
    if (pinned.length) {
      pins.append(h("div", { class: "compare-head" },
        h("strong", {}, t("Compare ", "已选 ") + pinned.length + " / 3"),
        button(t("Clear selection", "清除选择"), () => { selected.clear(); draw(); })),
      h("p", { class: "view-note" }, sharesRuns(pinned)
        ? t("These entries share a comparison, controls or usage. Count each run once.", "所选条目共享部分运行或用量记录，计算总用量时只能计一次。")
        : t("Compare the arms within each study. The tasks and metrics can differ.", "先比较同一实验内的两组。不同实验的任务与指标可能不同。")),
      h("div", { class: "compare-grid" }, pinned.map((e) =>
        h("article", {}, h("strong", {}, e.id + " · " + (e.review?.title || e.advice)), badge(e),
          h("div", { class: "board-numbers" }, numbers(e)),
          h("p", {}, reading(e)), h("strong", {}, cost(e)), h("p", { class: "view-note" }, costScope(e), " · ", e.review?.metric || e.metric || e.kind),
          h("details", {}, h("summary", {}, t("Conditions and evidence", "条件与证据")), reviewDetail(e)),
          button(t("Remove ", "移除 ") + e.id, () => { selected.delete(e.id); draw(); })))));
    }
    lists.replaceChildren(h("p", { role: "status", class: "view-count" },
      hits.length + " / " + active.entries.length + t(" entries · select up to three to compare", " 条 · 勾选至多三条并排比较")),
      ...(!hits.length ? [h("p", {}, t("No matches. Try another term or reset the filters.", "没有符合条件的结果。试试其他关键词或重置筛选。"))] : []),
      ...hits.map((e) => {
        const pick = h("input", { type: "checkbox", "aria-label": t("Compare ", "比较 ") + e.id, checked: selected.has(e.id),
          disabled: !selected.has(e.id) && selected.size >= 3, onchange: () => {
            if (pick.checked) selected.add(e.id); else selected.delete(e.id);
            draw();
            lists.querySelector('[aria-label="' + pick.getAttribute("aria-label") + '"]')?.focus({ preventScroll: true });
          } });
        const row = h("details", {}, h("summary", {},
          h("span", { class: "board-title" }, h("strong", {}, e.id), "  ", e.review?.title || e.advice,
            h("small", {}, e.review?.metric || e.metric || e.kind, e.arm === "control" ? t(" · advice is the control", " · 建议在对照组") : ""),
            e.review && h("small", { class: "review-note" }, e.review.reading)),
          h("span", { class: "board-result" }, badge(e), h("small", {}, numbers(e))),
          h("span", { class: "board-cost" }, cost(e), h("small", {}, costScope(e))),
          h("span", { class: "board-arrow", "aria-hidden": "true" }, "+")),
          !e.review && h("p", { class: "board-reading" }, reading(e)));
        row.addEventListener("toggle", () => {
          if (row.open && !row.querySelector(".record")) row.append(reviewDetail(e));
        });
        return h("div", { class: "board-row" }, pick, row);
      }));
  }
  function reset() {
    query.value = filter.value = kind.value = metric.value = "";
    draw();
  }
  function switchSnapshot() {
    const here = active === local;
    selected.clear();
    snapshot.replaceChildren(option(t("Public evidence", "公开证据"), "public"));
    if (local) snapshot.append(option(local.review ? t("Local review", "本地复核") : t("Local return", "本地回传"), "local"));
    snapshot.value = here ? "local" : "public";
    filter.replaceChildren(option(t("All results", "全部结果"), ""), ...[...new Set(active.entries.slice().sort(compare).map((e) => e.label))]
      .map((label) => option(labelText(label) + " (" + count(label) + ")", label)));
    const choices = (input, name, values) => {
      input.replaceChildren(option(name, ""), ...[...new Set(values.filter(Boolean))].sort().map((v) => option(v)));
      input.hidden = input.options.length < 2;
    };
    choices(kind, t("All methods", "全部方法"), active.entries.map((e) => e.kind));
    choices(metric, t("All metrics", "全部复核指标"), active.entries.map((e) => e.review?.metric));
    const stats = [[active.entries.length, t("entries", "来源条目")], [active.records, here ? t("record rows", "比较记录") : t("comparisons", "比较")],
      ...(here ? [[count("Repeated signal"), t("repeated directions", "复查方向一致")], [count("Did not repeat"), t("did not repeat", "复查未过")]]
        : [[count("Screen gain"), t("screen gains", "初筛增益")], [count("Ceiling"), t("ceilings", "对照满分")]])];
    info.replaceChildren(h("div", { class: "board-stats" }, stats.map(([n, label]) =>
      h("span", {}, h("b", {}, String(n)), " ", label))),
      h("p", { class: "view-note" }, here
        ? t("Follow-ups are worker-reported development results. A repeat can reuse tasks. Independent review and Brief adoption are separate decisions.",
          "复查方向来自执行方的开发记录，部分任务有复用。正式采纳仍需独立验证和人工验收。")
        : t("Public evidence · ordered by result group, then ID. A gain can concern quality, time or cost.",
          "公开证据按结果分组，同组依编号排列。增益可以是质量、用时或成本变化。")),
      ...(active.review ? [h("p", { class: "review-source" }, active.review.source)] : []),
      ...(active.review?.usage ? [usageDetails(active.review.usage)] : []),
      h("details", {}, h("summary", {}, t("How to compare these results", "如何读懂这些结果")),
        h("p", { class: "view-note" }, t("Pass counts run from control to treatment. W / L / T means wins, losses and ties on the recorded metric. Costs overlap and do not measure subscription share.",
          "通过数按对照组 → 处理组排列。胜负平按该项指标统计。用量可能重叠，不能把各行相加，也无法推算订阅额度。")),
        here && h("p", { class: "view-note" }, String(active.other) + t(" unnumbered references excluded from entry totals.", " 条未编号的参考记录未计入条目总数。")),
        active.recovered?.length > 0 && h("p", { class: "view-note" }, t("Truncated counts read from matching public records for ", "按公开记录指纹补读了被截断的计数，涉及 "), active.recovered.join(", "))),
      ...(active.unreadable?.length ? [h("p", { class: "board-warning" },
        t("Unreadable counts · verify before use · ", "计数无法读取，使用前请核对原记录 · ") + active.unreadable.join(", "))] : []));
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
  snapshot.onchange = () => { active = snapshot.value === "local" ? local : published; feedback.textContent = ""; switchSnapshot(); };
  query.oninput = filter.onchange = kind.onchange = metric.onchange = draw;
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
      active = local = next;
      switchSnapshot();
      feedback.textContent = t("Showing local records in this tab only.", "已导入，文件只保留在本标签页。");
    } catch (error) {
      if (current === request) feedback.textContent = t("Could not load this return. ", "导入未成功。") + error.message;
    }
  };
  root.replaceChildren(h("div", { class: "board-head" }, snapshot, h("details", { class: "local-input" },
    h("summary", {}, t("Open local return", "打开本地回传")), h("p", {}, t("Choose coverage.csv and comparisons.csv together. Include review.json for local annotations. Files stay in memory.",
      "同时选中 coverage.csv 和 comparisons.csv，可附加 review.json 查看复核意见。文件只在内存中使用。")), upload, feedback)),
    info, picks, h("div", { class: "board-controls" }, query, filter, kind, metric, button(t("Reset", "重置"), reset)), pins, lists);
  switchSnapshot();
}

async function boot() {
  let bundle, local;
  try {
    const embedded = document.getElementById("offline-snapshot");
    bundle = embedded && JSON.parse(embedded.textContent);
    model = buildModel(bundle?.public || await load());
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
  buildLeaderboard(local);
  document.getElementById("compare-tab").onclick = () => showBoard(true);
  document.getElementById("log-tab").onclick = () => showBoard(false);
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
    if (event.key === "/" && !typing && !event.metaKey && !event.ctrlKey) {
      event.preventDefault();
      (document.getElementById("source-log").hidden ? document.getElementById("board-search") : search).focus();
    }
  });
  // In-page links (#f14, #cmp-<id>) go through the router, so a second click on the same link still reveals it.
  document.addEventListener("click", (event) => {
    const link = event.target.closest("a[href^='#']");
    if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.button !== 0) return;
    if (!/^#([a-z]\d+|cmp-[\w-]+)$/.test(link.getAttribute("href"))) return;   // e.g. the skip link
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
