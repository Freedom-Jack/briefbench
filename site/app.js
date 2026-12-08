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

// Filter groups, in the order the filter pills show them. Each outcome label belongs to exactly one.
export const GROUPS = [
  { key: "gain", label: "Observed gain", outcomes: ["observed gain"] },
  { key: "loss", label: "Observed loss", outcomes: ["observed loss"] },
  { key: "mixed", label: "Mixed", outcomes: ["mixed observations"] },
  { key: "tie", label: "Tie", outcomes: ["measured tie", "no clear difference"] },
  { key: "component", label: "Component & activation", outcomes: ["component measured", "activation verified"] },
  { key: "unknown", label: "Effect unknown", outcomes: ["effect unknown"] },
  { key: "incomplete", label: "Incomplete", outcomes: ["incomplete"] },
];
// The summary bar keeps hues that are hard to tell apart away from each other.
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

const state = { view: "articles", query: "", group: "all", tested: "all" };
const open = new Set();      // articles the visitor opened while nothing is filtered
const closed = new Set();    // articles the visitor closed while a filter is on
let model;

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

function label(text) {
  return text.replaceAll("_", " ");
}

function host(url) {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
}

function badge(stage, outcome, group) {
  return h("span", { class: "badge", "data-group": group, title: `${stage} × ${outcome}` },
    h("span", { class: "badge-stage" }, label(stage)),
    h("span", { class: "badge-sep", "aria-hidden": "true" }, "×"),
    h("span", { class: "badge-outcome" }, outcome));
}

function entryLink(entry) {
  return h("a", { href: `#${entry.id.toLowerCase()}`, class: "id-link" }, entry.id);
}

function comparisonLink(id) {
  return h("a", { href: `#cmp-${id}`, class: "cmp-link" }, h("code", {}, id));
}

// ---- filtering

function words() {
  return state.query.toLowerCase().split(/\s+/).filter(Boolean);
}

function matches(haystack) {
  const text = haystack.join(" ").toLowerCase();
  return words().every((w) => text.includes(w));
}

function testedOk(c, tested) {
  return tested === "all" || (tested === "tested") === c.treatment_ran;
}

function entryText(e) {
  return [e.id, e.advice, e.finding, e.article.title, e.comparison_id, e.c.research_scope, e.skill_inclusion];
}

// `group` and `tested` default to the current filters; the pills pass their own to count what they would show.
function entryMatches(e, { group = state.group, tested = state.tested } = {}) {
  return (group === "all" || e.group === group) && testedOk(e.c, tested) && matches(entryText(e));
}

function comparisonMatches(cmp, { group = state.group, tested = state.tested } = {}) {
  const text = [cmp.id, cmp.c.task_scope, cmp.c.primary_metric, cmp.c.research_scope, cmp.c.control_pool_id || "",
    ...cmp.sources.flatMap(entryText)];
  return (group === "all" || cmp.group === group) && testedOk(cmp.c, tested) && matches(text);
}

function filtering() {
  return state.query.trim() !== "" || state.group !== "all" || state.tested !== "all";
}

// ---- summary

function renderSummary() {
  const { counts, data, entries } = model;
  document.getElementById("evidence-date").textContent = data.date;
  document.getElementById("evidence-date").setAttribute("datetime", data.date);
  for (const el of document.querySelectorAll("[data-brief-version]")) el.textContent = data.brief_version;
  const tiles = [
    [counts.articles, "articles"],
    [counts.entries, "source entries"],
    [counts.comparisons, "deduplicated comparisons"],
    [counts.pools, "shared control pools"],
  ];
  const tally = Object.fromEntries(GROUPS.map((g) => [g.key, 0]));
  for (const e of entries) tally[e.group] += 1;
  const byKey = Object.fromEntries(GROUPS.map((g) => [g.key, g]));
  const shown = BAR_ORDER.filter((key) => tally[key] > 0);
  const summary = document.getElementById("summary");
  summary.replaceChildren(
    h("dl", { class: "tiles" }, tiles.map(([n, what]) =>
      h("div", { class: "tile" }, h("dt", {}, what), h("dd", {}, String(n))))),
    h("div", { class: "breakdown" },
      h("p", { class: "breakdown-title", id: "breakdown-title" },
        `Outcomes across ${counts.entries} source entries, read from the advised arm`),
      h("div", { class: "bar", role: "img", "aria-labelledby": "breakdown-title",
        "aria-describedby": "breakdown-legend" },
        shown.map((key) => h("span", {
          class: "bar-seg", "data-group": key, style: `flex-grow:${tally[key]}`,
          title: `${byKey[key].label}: ${tally[key]} of ${counts.entries}`,
        }))),
      h("ul", { class: "legend", id: "breakdown-legend" }, shown.map((key) =>
        h("li", {}, h("button", {
          type: "button", class: "legend-item", "data-group": key, "data-filter-group": key,
          onclick: () => setGroup(state.group === key ? "all" : key),
        }, h("span", { class: "swatch", "aria-hidden": "true" }), `${byKey[key].label} `,
        h("strong", {}, String(tally[key]))))))),
  );
}

// ---- toolbar

function renderPills() {
  const outcome = document.getElementById("outcome-pills");
  outcome.replaceChildren(
    pill("all", "All", () => setGroup("all")),
    ...GROUPS.map((g) => pill(g.key, g.label, () => setGroup(g.key))),
  );
  const tested = document.getElementById("tested-pills");
  tested.replaceChildren(
    pill("all", "All", () => setTested("all")),
    pill("tested", "Tested", () => setTested("tested")),
    pill("untested", "Controls only / untested", () => setTested("untested")),
  );
}

function pill(key, text, onclick) {
  return h("button", { type: "button", class: "pill", "data-key": key, "data-group": key, onclick, "aria-pressed": "false" },
    h("span", { class: "swatch", "aria-hidden": "true" }), text, " ", h("span", { class: "pill-count" }));
}

function updatePills() {
  const items = state.view === "articles" ? model.entries : model.comparisons;
  const test = state.view === "articles" ? entryMatches : comparisonMatches;
  const show = (el, n, pressed) => {
    el.querySelector(".pill-count").textContent = String(n);
    el.setAttribute("aria-pressed", String(pressed));
    el.classList.toggle("is-empty", n === 0);
  };
  for (const el of document.querySelectorAll("#outcome-pills .pill")) {
    const key = el.dataset.key;
    show(el, items.filter((item) => test(item, { group: key })).length, state.group === key);
  }
  for (const el of document.querySelectorAll("#tested-pills .pill")) {
    const key = el.dataset.key;
    show(el, items.filter((item) => test(item, { tested: key })).length, state.tested === key);
  }
  for (const el of document.querySelectorAll("[data-filter-group]")) {
    el.setAttribute("aria-pressed", String(state.group === el.dataset.filterGroup));
  }
  document.getElementById("clear").hidden = !filtering();
}

function setGroup(key) {
  state.group = key;
  closed.clear();
  render();
}

function setTested(key) {
  state.tested = key;
  closed.clear();
  render();
}

function setView(view, { push = true } = {}) {
  state.view = view;
  for (const tab of document.querySelectorAll("[role=tab]")) {
    const selected = tab.dataset.view === view;
    tab.setAttribute("aria-selected", String(selected));
    tab.tabIndex = selected ? 0 : -1;
  }
  document.getElementById("view-articles").hidden = view !== "articles";
  document.getElementById("view-comparisons").hidden = view !== "comparisons";
  if (push) history.replaceState(null, "", `#${view}`);
  render();
}

// ---- articles view

function renderArticles() {
  const root = document.getElementById("view-articles");
  const active = filtering();
  const list = h("div", { class: "articles" });
  let shown = 0;
  model.data.articles.forEach((article, index) => {
    const all = model.entries.filter((e) => e.articleIndex === index);
    const hits = all.filter((e) => entryMatches(e));
    if (active && hits.length === 0) return;
    shown += 1;
    const expanded = active ? !closed.has(index) : open.has(index);
    list.append(articleCard(article, index, all, active ? hits : all, expanded));
  });
  const tools = h("div", { class: "view-tools" },
    h("p", { class: "view-count", "aria-live": "polite" },
      active ? `${shown} of ${model.counts.articles} articles match` : `${model.counts.articles} articles`),
    h("div", { class: "view-actions" },
      h("button", { type: "button", class: "text-button", onclick: () => expandAll(true) }, "Expand all"),
      h("button", { type: "button", class: "text-button", onclick: () => expandAll(false) }, "Collapse all")));
  root.replaceChildren(tools, shown ? list : empty());
}

function articleCard(article, index, all, visible, expanded) {
  const panelId = `article-${index}-panel`;
  const tally = new Map();
  for (const e of all) tally.set(e.group, (tally.get(e.group) || 0) + 1);
  const byKey = Object.fromEntries(GROUPS.map((g) => [g.key, g]));
  const sources = article.sources.length
    ? article.sources.map((url) => h("a", { href: url, class: "source-link", rel: "noopener" }, host(url)))
    : [h("span", { class: "muted" }, "No external source: proposed by the maintainer")];
  const toggle = h("button", {
    type: "button", class: "article-toggle", "aria-expanded": String(expanded), "aria-controls": panelId,
    onclick: () => toggleArticle(index, card),
  }, h("span", { class: "chevron", "aria-hidden": "true" }), h("span", { class: "article-title" }, article.title));
  const counted = visible.length === all.length
    ? `${all.length} ${all.length === 1 ? "trick" : "tricks"}`
    : `${visible.length} of ${all.length} tricks match`;
  const card = h("section", { class: "article", "data-index": String(index) },
    h("header", { class: "article-head" },
      h("h2", {}, toggle),
      h("div", { class: "article-meta" },
        h("span", { class: "sources" }, sources),
        h("span", { class: "trick-count" }, counted),
        h("span", { class: "mini-pills", "aria-label": "Outcomes in this article" },
          GROUPS.filter((g) => tally.has(g.key)).map((g) =>
            h("span", { class: "mini-pill", "data-group": g.key, title: byKey[g.key].label },
              h("span", { class: "swatch", "aria-hidden": "true" }), `${tally.get(g.key)} ${byKey[g.key].label.toLowerCase()}`))))),
    h("div", { class: "article-panel", id: panelId, hidden: !expanded },
      h("div", { class: "tricks" }, visible.map(trickCard))));
  return card;
}

function trickCard(e) {
  const shared = model.comparisons.find((cmp) => cmp.id === e.comparison_id).sources.filter((other) => other !== e);
  const usage = e.c.usage_id ? model.data.usage[e.c.usage_id] : null;
  const usageLine = usageText(model.data, e.c.usage_id);
  return h("article", { class: "trick", id: e.id.toLowerCase(), "data-group": e.group },
    h("header", { class: "trick-head" },
      h("span", { class: "trick-id" }, e.id),
      badge(e.stage, e.outcome, e.group)),
    h("h3", { class: "advice" }, rich(e.advice)),
    h("div", { class: "tags" },
      h("span", { class: "tag tag-scope", title: "Research scope" }, e.c.research_scope),
      h("span", { class: `tag ${e.c.treatment_ran ? "tag-ran" : "tag-not-ran"}` },
        e.c.treatment_ran ? "advice ran" : "advice never ran"),
      e.arm === "control" ? h("span", { class: "tag tag-arm", title:
        "This advice matches the comparison's control arm, so the outcome is read from that side." },
      "advice = control arm") : null),
    shared.length ? h("p", { class: "shared" },
      "Shares comparison ", comparisonLink(e.comparison_id), " with ",
      shared.flatMap((other, i) => [i ? ", " : "", entryLink(other)]),
      ". It is counted once in the comparisons view.") : null,
    h("dl", { class: "facts" },
      h("div", {}, h("dt", {}, "What happened"), h("dd", {}, rich(e.finding))),
      h("div", { class: "facts-row" },
        h("div", {}, h("dt", {}, "Usage"), h("dd", {},
          h("span", { class: usageLine === "unknown" ? "unknown" : "" }, usageLine),
          usage ? h("span", { class: "usage-scope" }, ` · ${e.c.usage_id}: ${usage.scope}`) : null)),
        h("div", {}, h("dt", {}, "In brief ", h("span", { "data-brief-version": "" }, model.data.brief_version), "?"),
          h("dd", {}, e.skill_inclusion)))),
    h("p", { class: "trick-foot" }, "Comparison ", comparisonLink(e.comparison_id)));
}

function toggleArticle(index, card) {
  const button = card.querySelector(".article-toggle");
  const panel = card.querySelector(".article-panel");
  const expanded = button.getAttribute("aria-expanded") !== "true";
  button.setAttribute("aria-expanded", String(expanded));
  panel.hidden = !expanded;
  if (filtering()) {
    if (expanded) closed.delete(index);
    else closed.add(index);
  } else if (expanded) open.add(index);
  else open.delete(index);
}

function expandAll(expanded) {
  model.data.articles.forEach((_, index) => {
    if (filtering()) {
      if (expanded) closed.delete(index);
      else closed.add(index);
    } else if (expanded) open.add(index);
    else open.delete(index);
  });
  renderArticles();
}

// ---- comparisons view

function renderComparisons() {
  const root = document.getElementById("view-comparisons");
  const rows = model.comparisons.filter((cmp) => comparisonMatches(cmp));
  const table = h("table", { class: "comparisons" },
    h("caption", { class: "visually-hidden" }, "Deduplicated comparisons"),
    h("thead", {}, h("tr", {}, ["Comparison", "Sources", "Stage × outcome", "Scope · primary metric", "Observations",
      "Control pool"].map((t) => h("th", { scope: "col" }, t)))),
    h("tbody", {}, rows.map(comparisonRow)));
  root.replaceChildren(
    h("div", { class: "view-tools" },
      h("p", { class: "view-count", "aria-live": "polite" },
        filtering() ? `${rows.length} of ${model.counts.comparisons} comparisons match`
          : `${model.counts.comparisons} comparisons, each counted once`),
      h("p", { class: "view-note" },
        "Outcomes here are read from the treatment arm. A source whose advice is the control arm reads the opposite way.")),
    rows.length ? h("div", { class: "table-wrap" }, table) : empty(),
    cohortTable());
}

function comparisonRow(cmp) {
  const { c } = cmp;
  const counts = Object.entries(c.counts);
  return h("tr", { id: `cmp-${cmp.id}`, "data-group": cmp.group },
    h("th", { scope: "row", "data-label": "Comparison" }, h("code", {}, cmp.id),
      h("span", { class: "tag tag-scope" }, c.research_scope)),
    h("td", { "data-label": "Sources" }, h("span", { class: "source-ids" }, cmp.sources.map((e) =>
      h("span", { class: "source-id" }, entryLink(e), e.arm === "control" ? h("span", { class: "arm-note" }, " (control arm)") : null)))),
    h("td", { "data-label": "Stage × outcome" }, badge(cmp.stage, cmp.outcome, cmp.group)),
    h("td", { "data-label": "Scope · metric" }, h("span", {}, c.task_scope),
      h("span", { class: "metric" }, c.primary_metric)),
    h("td", { "data-label": "Observations" }, counts.length
      ? h("ul", { class: "counts" }, counts.map(([k, v]) => h("li", {}, h("span", { class: "count-key" }, k), " ",
        h("span", { class: "count-value" }, countValue(v)))))
      : h("span", { class: "unknown" }, "unmeasured"),
    cmp.cohorts.length ? h("details", { class: "row-cohorts" },
      h("summary", {}, `${cmp.cohorts.length} run ${cmp.cohorts.length === 1 ? "cohort" : "cohorts"}`),
      h("ul", {}, cmp.cohorts.map(({ name, role }) => {
        const g = model.data.run_groups[name];
        return h("li", {}, h("code", {}, name), ` · ${g.count.toLocaleString("en-US")} ${g.unit} · ${role}`);
      }))) : null),
    h("td", { "data-label": "Control pool" }, c.control_pool_id ? h("code", {}, c.control_pool_id) : h("span", { class: "muted" }, "—")));
}

function cohortTable() {
  return h("details", { class: "cohorts" },
    h("summary", {}, h("span", { class: "cohorts-title" }, "Shared controls and other scored work"),
      h("span", { class: "muted" }, ` · ${model.counts.cohorts} run cohorts, each counted once`)),
    h("p", { class: "view-note" }, "Each cohort appears once across both roles, including archived workers used for a replay. "
      + "Counts cover the primary observations. Usage groups can also include preparation, retries or reviews."),
    h("div", { class: "table-wrap" }, h("table", { class: "cohort-table" },
      h("thead", {}, h("tr", {}, ["Cohort", "Count", "Unit", "Comparisons using it"].map((t) => h("th", { scope: "col" }, t)))),
      h("tbody", {}, model.cohorts.map((g) => h("tr", {},
        h("th", { scope: "row", "data-label": "Cohort" }, h("code", {}, g.name)),
        h("td", { "data-label": "Count", class: "num" }, g.count.toLocaleString("en-US")),
        h("td", { "data-label": "Unit" }, g.unit),
        h("td", { "data-label": "Used by" }, g.comparisons.flatMap((id, i) => [i ? ", " : "", comparisonLink(id)]))))))));
}

function empty() {
  return h("div", { class: "empty" }, h("p", {}, "Nothing matches these filters."),
    h("button", { type: "button", class: "text-button", onclick: clearFilters }, "Clear filters"));
}

function clearFilters() {
  state.query = "";
  state.group = "all";
  state.tested = "all";
  document.getElementById("search").value = "";
  closed.clear();
  render();
}

// ---- routing: #articles, #comparisons, #f14 (a source entry) and #cmp-<id> (a comparison)

function route({ initial = false } = {}) {
  const hash = decodeURIComponent(location.hash.slice(1));
  if (hash === "articles" || hash === "comparisons") {
    if (state.view !== hash) setView(hash, { push: false });
    return;
  }
  const entry = model.entries.find((e) => e.id.toLowerCase() === hash.toLowerCase());
  if (entry) {
    if (!entryMatches(entry)) clearFilters();
    if (state.view !== "articles") setView("articles", { push: false });
    if (filtering()) closed.delete(entry.articleIndex);
    else open.add(entry.articleIndex);
    renderArticles();
    reveal(entry.id.toLowerCase(), { smooth: !initial });
    return;
  }
  const cmp = hash.startsWith("cmp-") && model.comparisons.find((x) => x.id === hash.slice(4));
  if (cmp) {
    if (!comparisonMatches(cmp)) clearFilters();
    if (state.view !== "comparisons") setView("comparisons", { push: false });
    reveal(`cmp-${cmp.id}`, { smooth: !initial });
  }
}

// Linked cards scroll to just below the sticky toolbar, whatever height its wrapped rows give it.
function measureToolbar() {
  const toolbar = document.querySelector(".toolbar");
  const sticky = getComputedStyle(toolbar).position === "sticky";
  document.documentElement.style.setProperty("--toolbar-height", `${sticky ? toolbar.offsetHeight : 0}px`);
}

function reveal(id, { smooth = true } = {}) {
  const el = document.getElementById(id);
  if (!el) return;
  measureToolbar();
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  el.scrollIntoView({ behavior: smooth && !reduce ? "smooth" : "auto", block: "start" });
  el.classList.remove("flash");
  void el.offsetWidth;
  el.classList.add("flash");
}

// ---- boot

function render() {
  updatePills();
  if (state.view === "articles") renderArticles();
  else renderComparisons();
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
  document.getElementById("status").hidden = true;
  document.getElementById("app").hidden = false;
  renderSummary();
  renderPills();
  const search = document.getElementById("search");
  search.addEventListener("input", () => {
    state.query = search.value;
    closed.clear();
    render();
  });
  document.getElementById("clear").addEventListener("click", clearFilters);
  const tabs = [...document.querySelectorAll("[role=tab]")];
  for (const tab of tabs) {
    tab.addEventListener("click", () => {
      setView(tab.dataset.view);
      const main = document.getElementById("main");
      if (main.getBoundingClientRect().top < 0) {
        measureToolbar();
        main.scrollIntoView({ block: "start" });
      }
    });
    tab.addEventListener("keydown", (event) => {
      if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") return;
      const next = tabs[(tabs.indexOf(tab) + (event.key === "ArrowRight" ? 1 : tabs.length - 1)) % tabs.length];
      next.focus();
      setView(next.dataset.view);
    });
  }
  document.addEventListener("keydown", (event) => {
    if (event.key === "/" && document.activeElement !== search && !event.metaKey && !event.ctrlKey) {
      event.preventDefault();
      search.focus();
    }
  });
  // In-page links (#f14, #cmp-<id>) go through the router, so a second click on the same link still reveals it.
  document.addEventListener("click", (event) => {
    const link = event.target.closest("a[href^='#']");
    if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.button !== 0) return;
    if (!/^#(articles|comparisons|[a-z]\d+|cmp-[\w-]+)$/.test(link.getAttribute("href"))) return;   // e.g. the skip link
    event.preventDefault();
    if (link.getAttribute("href") !== location.hash) history.pushState(null, "", link.getAttribute("href"));
    route();
  });
  window.addEventListener("popstate", route);
  new ResizeObserver(measureToolbar).observe(document.querySelector(".toolbar"));
  const start = location.hash.slice(1) === "comparisons" || location.hash.startsWith("#cmp-") ? "comparisons" : "articles";
  setView(start, { push: false });
  // A deep link scrolls once the browser has finished its own load-time scroll to the fragment.
  if (location.hash) {
    const first = () => requestAnimationFrame(() => route({ initial: true }));
    if (document.readyState === "complete") first();
    else window.addEventListener("load", first, { once: true });
  }
}

if (typeof document !== "undefined") boot();
