// BriefBench leaderboard: a static page computed entirely from bench/public-evidence.json.
// No framework and no dependencies. The pure functions at the top are exported so the offline
// tests can check them against scripts/bench.py; the page code runs only in a browser.

// Mirrors public_labels in scripts/bench.py. tests/test_public_site.py checks the two agree on every entry.
export function publicLabels(c, adviceArm = "treatment") {
  const counts = c.counts;
  const observed = c.treatment_ran || (Object.keys(counts).length > 0 && c.research_scope !== "preparation only");
  const stage = observed ? "development_observation" : "source_claim";
  if (!c.treatment_ran) return [stage, "effect unknown"];
  if (c.research_scope === "interrupted comparison") return [stage, "incomplete"];
  if (c.research_scope === "activation probe" && c.activation_verified) return [stage, "activation verified"];
  if (c.research_scope === "single-arm probe") return [stage, "component measured"];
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
  if (gains && losses) return [stage, "mixed observations"];
  if (gains || losses) return [stage, gains ? "observed gain" : "observed loss"];
  return [stage, counts.split ? "no clear difference" : "measured tie"];
}

// Result groups, as the legend and the filter name them. Each outcome label belongs to exactly one.
export const GROUPS = [
  { key: "gain", label: "Gain", outcomes: ["observed gain"],
    about: "The advice did better on the measured result." },
  { key: "loss", label: "Loss", outcomes: ["observed loss"],
    about: "The advice did worse on the measured result." },
  { key: "mixed", label: "Mixed", outcomes: ["mixed observations"],
    about: "Better on some tasks or measures, worse on others." },
  { key: "tie", label: "Tie", outcomes: ["measured tie", "no clear difference"],
    about: "No difference from the ordinary request." },
  { key: "component", label: "Component", outcomes: ["component measured", "activation verified"],
    about: "One part was measured alone, or a setting was shown to take effect. No head-to-head result." },
  { key: "incomplete", label: "Incomplete", outcomes: ["incomplete"],
    about: "The comparison stopped early or has no usable result." },
  { key: "unknown", label: "Unknown", outcomes: ["effect unknown"],
    about: "The advice itself never ran: only the ordinary request was tested, or nothing was tested yet." },
];
// The summary bar, the legend and the filter keep hues that are hard to tell apart away from each other.
const BAR_ORDER = ["gain", "tie", "mixed", "component", "loss", "incomplete", "unknown"];

export function groupOf(outcome) {
  const group = GROUPS.find((g) => g.outcomes.includes(outcome));
  if (!group) throw new Error(`Unknown outcome label: ${outcome}`);
  return group.key;
}

// Everything the page shows, derived once from the evidence file.
export function buildModel(data) {
  const entries = [];
  const users = new Map();
  data.articles.forEach((article, articleIndex) => {
    for (const row of article.entries) {
      const c = data.comparisons[row.comparison_id];
      const arm = row.advice_arm || "treatment";
      const [stage, outcome] = publicLabels(c, arm);
      const entry = { ...row, arm, article, articleIndex, c, stage, outcome, group: groupOf(outcome) };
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
    for (const { name } of own) {
      if (!cohorts.has(name)) cohorts.set(name, { name, ...data.run_groups[name], comparisons: [] });
      cohorts.get(name).comparisons.push(id);
    }
    return { id, c, sources, stage, outcome, group: groupOf(outcome), cohorts: own };
  });
  return {
    data,
    entries,
    comparisons,
    cohorts: [...cohorts.values()],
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
  return Array.isArray(v) ? `[${v.join(", ")}]` : String(v);
}

// ---------------------------------------------------------------------------------------------
// Page code. Runs only in a browser.

const REPO = "https://github.com/Freedom-Jack/briefbench";
// The deployed site serves the evidence next to index.html; a local preview of the repository reads it in place.
export const EVIDENCE = { deployed: "./public-evidence.json", repository: "../bench/public-evidence.json" };

const BY_KEY = Object.fromEntries(GROUPS.map((g) => [g.key, g]));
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

function chip(group, text = BY_KEY[group].label) {
  return h("span", { class: "chip", "data-group": group }, h("span", { class: "dot", "aria-hidden": "true" }), text);
}

function stageText(stage) {
  return stage === "development_observation" ? "Development observation" : "Source claim";
}

function ranText(c) {
  return c.treatment_ran ? "advice ran" : "advice never ran";
}

function inBrief(e) {
  return e.skill_inclusion !== "Not added";
}

function briefMark(e) {
  if (!inBrief(e)) return h("span", { class: "brief-mark" });
  const full = e.skill_inclusion.startsWith("Already present");
  return h("span", { class: `brief-mark ${full ? "is-full" : "is-part"}`,
    title: `brief ${model.data.brief_version}: ${e.skill_inclusion}` }, full ? "In brief" : "Partly in brief");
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

function matches(haystack) {
  const text = haystack.join(" ").toLowerCase();
  return words().every((w) => text.includes(w));
}

// `show` is "all", "ran" (the advice itself ran) or a result group.
function showOk(item, show) {
  if (show === "all") return true;
  if (show === "ran") return item.c.treatment_ran;
  return item.group === show;
}

function entryText(e) {
  return [e.id, e.advice, e.finding, e.article.title, e.comparison_id, e.c.research_scope, e.skill_inclusion,
    e.c.task_scope, e.c.primary_metric, e.c.control_pool_id || ""];
}

function entryMatches(e, show = state.show) {
  return showOk(e, show) && matches(entryText(e));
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
  const tally = Object.fromEntries(GROUPS.map((g) => [g.key, 0]));
  for (const e of entries) tally[e.group] += 1;
  const shown = BAR_ORDER.filter((key) => tally[key] > 0);
  const stat = (n, what) => h("span", { class: "stat" }, h("strong", {}, String(n)), ` ${what}`);
  document.getElementById("summary").replaceChildren(
    h("p", { class: "stats" },
      stat(counts.articles, "articles"),
      stat(counts.entries, "tricks"),
      stat(counts.comparisons, "comparisons"),
      stat(counts.pools, "shared control pools"),
      stat(entries.filter(inBrief).length, `already in brief ${data.brief_version}, fully or partly`)),
    h("p", { class: "breakdown-title", id: "breakdown-title" }, `Results for all ${counts.entries} tricks`,
      h("span", { class: "muted" }, " · select one to filter")),
    h("div", { class: "bar", role: "img", "aria-labelledby": "breakdown-title", "aria-describedby": "legend" },
      shown.map((key) => h("span", {
        class: "bar-seg", "data-group": key, style: `flex-grow:${tally[key]}`,
        title: `${BY_KEY[key].label}: ${tally[key]} of ${counts.entries}`,
      }))),
    h("ul", { class: "legend", id: "legend" }, shown.map((key) => h("li", {}, h("button", {
      type: "button", class: "legend-item", "data-group": key, "data-filter": key, "aria-pressed": "false",
      onclick: () => setShow(state.show === key ? "all" : key),
    },
    h("span", { class: "swatch", "aria-hidden": "true" }),
    h("span", { class: "legend-name" }, BY_KEY[key].label),
    h("span", { class: "legend-count" }, String(tally[key])),
    h("span", { class: "legend-about" }, BY_KEY[key].about))))),
    sharedNote(),
  );
}

// The results count tricks; say which tricks share one comparison, so no reader counts a shared result twice.
function sharedNote() {
  const shared = model.comparisons.filter((cmp) => cmp.sources.length > 1);
  if (!shared.length) return null;
  const { entries, comparisons } = model.counts;
  return h("p", { class: "shared-note" },
    "A comparison is one experiment: the advice against an ordinary request on the same tasks. Some tricks share one (",
    shared.flatMap((cmp, i) => [i ? "; " : "", cmp.sources.flatMap((e, j) => [j ? " and " : "", entryLink(e)])]),
    `), so the ${entries} tricks come from ${comparisons} separate comparisons.`);
}

// ---- toolbar

function renderFilter() {
  const select = document.getElementById("show");
  const option = (value, text) => h("option", { value, "data-label": text }, text);
  select.replaceChildren(
    option("all", "All results"),
    option("ran", "Advice ran"),
    h("optgroup", { label: "Result" }, BAR_ORDER.map((key) => option(key, BY_KEY[key].label))));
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
          ? `${tricks} of ${model.counts.entries} tricks match, in ${plural(articles, "article")}`
          : `${model.counts.entries} tricks from ${model.counts.articles} articles`),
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
  const said = GROUPS.filter((g) => all.some((e) => e.group === g.key))
    .map((g) => `${all.filter((e) => e.group === g.key).length} ${g.label.toLowerCase()}`);
  return h("span", { class: "strip", role: "img", "aria-label": `Results: ${said.join(", ")}` },
    all.map((e) => h("span", {
      class: hits.includes(e) ? "strip-cell" : "strip-cell is-dim", "data-group": e.group,
      title: `${e.id}: ${BY_KEY[e.group].label}`,
    })));
}

function trickRow(e) {
  const row = h("button", {
    type: "button", class: "row trick-row", id: e.id.toLowerCase(), "data-group": e.group, "data-detail": "",
    "aria-haspopup": "dialog", "aria-expanded": "false",
  },
  h("span", { class: "row-id" }, e.id),
  h("span", { class: "row-main" }, rich(e.advice)),
  chip(e.group),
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
  return [
    h("div", { class: "pop-head" }, h("span", { class: "row-id" }, e.id), chip(e.group, e.outcome)),
    h("h3", { class: "pop-title", id: "detail-title" }, rich(e.advice)),
    h("p", { class: "pop-from" }, e.article.title),
    h("p", { class: "pop-finding" }, rich(e.finding)),
    e.arm === "control" ? h("p", { class: "pop-note" }, "This advice is the ordinary side (control arm) of its "
      + "comparison, so its result is read from that side. In the counts below, its advice is the control.") : null,
    h("dl", { class: "pop-facts" },
      fact("Evidence", `${stageText(e.stage)} · ${ranText(e.c)}`),
      fact("Scope", e.c.research_scope),
      fact(`In brief ${model.data.brief_version}`, e.skill_inclusion)),
    h("p", { class: "pop-section" }, h("span", { class: "pop-label" }, "Comparison"), " ", h("code", {}, cmp.id),
      others.length ? [" · shared with ", others.flatMap((other, i) => [i ? ", " : "", entryLink(other),
        other.arm === "control" ? " (control arm)" : ""])] : null),
    h("dl", { class: "pop-facts" },
      fact("Tested on", rich(e.c.task_scope)),
      fact("Metric", rich(e.c.primary_metric)),
      fact("Counts", counts.length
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
  const hash = decodeURIComponent(location.hash.slice(1)).toLowerCase();
  const cmp = hash.startsWith("cmp-") ? comparisonsById.get(hash.slice(4)) : null;
  const entry = cmp ? cmp.sources[0] : model.entries.find((e) => e.id.toLowerCase() === hash);
  if (!entry) return;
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
      if (response.ok) return await response.json();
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
    h("p", {}, "To preview locally, serve the repository root with ", h("code", {}, "python3 -m http.server"),
      " and open ", h("code", {}, "/site/"), ". Opening the file directly does not work. You can also read ",
      h("a", { href: `${REPO}/blob/main/bench/campaign.md` }, "bench/campaign.md"), " on GitHub."));
}

async function boot() {
  let data;
  try {
    data = await load();
  } catch (error) {
    fail(error);
    return;
  }
  model = buildModel(data);
  comparisonsById = new Map(model.comparisons.map((cmp) => [cmp.id, cmp]));
  document.getElementById("status").hidden = true;
  document.getElementById("app").hidden = false;
  renderSummary();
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
      search.focus();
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
