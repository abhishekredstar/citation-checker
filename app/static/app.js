"use strict";

const LABELS = {
  supported: "Supported",
  partially_supported: "Partly supported",
  unsupported: "Unsupported",
};
const SEVERITY = ["supported", "partially_supported", "unsupported"];

const $ = (id) => document.getElementById(id);
let limits = { max_answer_chars: 5000, max_source_chars: 40000, max_sources: 5 };
let examples = [];
let current = null;

/** Build an element. Text always goes in as text, never as HTML. */
function el(tag, { className, text, ...props } = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  node.append(...children);
  return node;
}

/* Input */

function addSource({ type = "text", title = "", content = "" } = {}) {
  const isUrl = type === "url";
  const box = el("div", { className: "source" });
  box.dataset.type = type;
  const name = el("input", { className: "source-title", value: title, maxLength: 200 });
  name.placeholder = "Title (optional)";
  name.setAttribute("aria-label", "Source title");
  const remove = el("button", { type: "button", className: "quiet", text: "Remove" });
  remove.addEventListener("click", () => {
    box.remove();
    refresh();
  });
  const body = isUrl
    ? el("input", { type: "url", inputMode: "url", placeholder: "https://example.com/article" })
    : el("textarea", { rows: 5, placeholder: "Paste the source text" });
  body.classList.add("source-content");
  body.value = content;
  body.setAttribute("aria-label", isUrl ? "Source link" : "Source text");
  box.append(el("div", { className: "source-head" }, name, remove), body);
  $("sources").append(box);
  refresh();
  return body;
}

function readForm() {
  const sources = [...document.querySelectorAll(".source")]
    .map((box) => ({
      type: box.dataset.type,
      title: box.querySelector(".source-title").value.trim(),
      content: box.querySelector(".source-content").value.trim(),
    }))
    .filter((s) => s.content);
  return { answer: $("answer").value.trim(), sources };
}

function fillForm({ answer, sources }) {
  $("answer").value = answer;
  $("sources").replaceChildren();
  sources.forEach(addSource);
  refresh();
}

/** The example that is in the form, or undefined if the text was changed. */
function currentExample(input) {
  const key = JSON.stringify(input);
  return examples.find(({ answer, sources }) => JSON.stringify({ answer, sources }) === key);
}

function listExamples() {
  const groups = new Map();
  examples.forEach((example, i) => {
    if (!groups.has(example.level)) {
      groups.set(example.level, el("optgroup", { label: example.level }));
    }
    const option = el("option", { value: String(i), text: `${i + 1}. ${example.title}` });
    groups.get(example.level).append(option);
  });
  $("example").append(...groups.values());
}

function resetResults() {
  $("results").hidden = true;
  showError("");
}

function showCount(node, used, max) {
  node.textContent = `${used.toLocaleString()} / ${max.toLocaleString()}`;
  node.classList.toggle("over", used > max);
}

function refresh() {
  const input = readForm();
  const used = input.sources.reduce((sum, s) => sum + s.content.length, 0);
  showCount($("answer-count"), input.answer.length, limits.max_answer_chars);
  showCount($("source-count"), used, limits.max_source_chars);
  const full = document.querySelectorAll(".source").length >= limits.max_sources;
  $("add-text").disabled = $("add-url").disabled = full;
  const example = currentExample(input);
  $("example").value = example ? String(examples.indexOf(example)) : "";
  $("tip").textContent = example?.tip ?? "";
}

/* Checking */

async function requestCheck(input) {
  let response;
  try {
    response = await fetch("/api/check", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(input),
    });
  } catch {
    throw new Error("Could not reach the server. Check your connection and try again.");
  }
  const data = await response.json().catch(() => null);
  if (!response.ok || !data) {
    throw new Error(data?.error?.message ?? "Something went wrong. Please try again.");
  }
  return data;
}

function showError(message) {
  $("error").textContent = message;
  $("error").hidden = !message;
}

async function check({ live = false } = {}) {
  const input = readForm();
  showError("");
  if (!input.answer || !input.sources.length) {
    showError("Add an answer and at least one source.");
    return;
  }
  const saved = currentExample(input)?.result;
  if (!live && saved) {
    render(input.answer, saved, { saved: true });
    return;
  }
  $("submit").disabled = true;
  $("results").hidden = true;
  $("status").textContent = "Reading the answer and checking each claim. This takes a few seconds.";
  try {
    const result = await requestCheck(input);
    // Clear this first: removing the line later would shift the page after scrolling.
    $("status").textContent = "";
    render(input.answer, result);
  } catch (error) {
    showError(error.message);
  } finally {
    $("submit").disabled = false;
    $("status").textContent = "";
  }
}

/* Results */

function render(answer, result, { saved = false } = {}) {
  current = result;
  const { score, claims, meta } = result;
  $("score-line").textContent = score.total
    ? `${score.supported} of ${score.total} claims supported`
    : "No factual claims found in this answer";

  const sorted = SEVERITY.flatMap((label) => claims.filter((c) => c.label === label));
  $("bar").replaceChildren(...sorted.map((c) => el("span", { className: `bg-${c.label}` })));
  $("legend").replaceChildren(
    ...SEVERITY.map((label) =>
      el(
        "li",
        {},
        el("span", { className: `swatch bg-${label}` }),
        `${LABELS[label]}: ${score[label]}`,
      ),
    ),
  );

  renderNotes(meta, saved);
  renderAnswer(answer, claims);
  $("claims").replaceChildren(...claims.map(claimRow));
  $("evidence").hidden = !claims.length;
  $("meta").textContent = saved
    ? ""
    : `${(meta.latency_ms / 1000).toFixed(1)} s, ` +
      `${(meta.input_tokens + meta.output_tokens).toLocaleString()} tokens, ` +
      `$${meta.cost_usd.toFixed(5)} at paid-tier prices${meta.cached ? " (cached result)" : ""}`;

  $("results").hidden = false;
  const firstProblem = claims.find((c) => c.label !== "supported") ?? claims[0];
  if (firstProblem) select([firstProblem.id]);
  $("results").scrollIntoView({ block: "start" });
  $("results").focus({ preventScroll: true });
}

function renderNotes(meta, saved) {
  const notes = meta.warnings.map((text) => el("p", { className: "note", text }));
  if (saved) {
    const rerun = el("button", { type: "button", className: "quiet", text: "Run it live" });
    rerun.addEventListener("click", () => check({ live: true }));
    const text = "This is a saved result from a real run of this example.";
    notes.push(el("div", { className: "note" }, el("span", { text }), rerun));
  }
  $("notes").replaceChildren(...notes);
}

/** Claims can overlap, so cut the answer at every claim boundary and colour each piece. */
function renderAnswer(answer, claims) {
  // The server counts Unicode code points. JavaScript strings count UTF-16 units.
  const chars = Array.from(answer);
  const edges = [0, chars.length, ...claims.flatMap((c) => [c.start, c.end])];
  const cuts = [...new Set(edges)].sort((a, b) => a - b);
  const pieces = cuts.slice(1).map((end, i) => {
    const start = cuts[i];
    const text = chars.slice(start, end).join("");
    const covering = claims.filter((c) => c.start <= start && c.end >= end);
    if (!covering.length) return document.createTextNode(text);
    return highlight(text, covering);
  });
  $("marked").replaceChildren(...pieces);
}

function highlight(text, covering) {
  const worst = SEVERITY.findLast((label) => covering.some((c) => c.label === label));
  const ids = covering.map((c) => c.id);
  // A real <button> cannot wrap across lines, so this is a span with button behaviour.
  const mark = el("span", { className: `mark bg-${worst}`, text, tabIndex: 0, role: "button" });
  mark.setAttribute("aria-label", `${text} (${LABELS[worst]})`);
  mark.dataset.ids = ids.join(" ");
  mark.addEventListener("click", () => select(ids));
  mark.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      select(ids);
    }
  });
  return mark;
}

function claimRow(claim) {
  const button = el(
    "button",
    { type: "button" },
    el("span", { text: claim.text }),
    el("span", { className: `tag ink-${claim.label}`, text: LABELS[claim.label] }),
  );
  button.addEventListener("click", () => {
    select([claim.id]);
    $("evidence").scrollIntoView({ block: "center" });
  });
  return el("li", {}, button);
}

function select(ids) {
  for (const mark of document.querySelectorAll(".mark")) {
    const own = mark.dataset.ids.split(" ").map(Number);
    mark.classList.toggle("active", own.some((id) => ids.includes(id)));
  }
  const chosen = current.claims.filter((c) => ids.includes(c.id));
  $("evidence").replaceChildren(...chosen.map(finding));
  $("evidence").scrollTop = 0;
}

function finding(claim) {
  const node = el(
    "div",
    { className: "finding" },
    el("span", { className: `tag ink-${claim.label}`, text: LABELS[claim.label] }),
    el("p", { className: "claim-text", text: claim.text }),
    el("p", { text: claim.explanation }),
  );
  if (claim.evidence_quote) {
    const origin = claim.quote_verified
      ? current.source_titles[claim.source_index]
      : "Warning: this quote was not found word for word in the sources.";
    node.append(
      el("blockquote", { text: claim.evidence_quote }),
      el("p", { className: "origin", text: origin }),
    );
  }
  return node;
}

/* Start */

async function start() {
  $("form").addEventListener("submit", (event) => {
    event.preventDefault();
    check();
  });
  $("form").addEventListener("input", (event) => {
    // The menu fires "input" before "change". Refreshing here would reset it to match the old
    // text, and the visitor's choice would be lost.
    if (event.target !== $("example")) refresh();
  });
  $("add-text").addEventListener("click", () => addSource().focus());
  $("add-url").addEventListener("click", () => addSource({ type: "url" }).focus());
  const startBlank = () => {
    fillForm({ answer: "", sources: [{}] });
    resetResults();
    $("answer").focus();
  };
  $("clear").addEventListener("click", startBlank);
  $("example").addEventListener("change", (event) => {
    const chosen = examples[Number(event.target.value)];
    if (event.target.value === "" || !chosen) return startBlank();
    fillForm(chosen);
    resetResults();
  });

  const load = (url) => fetch(url).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const [config, saved] = await Promise.all([load("/api/config"), load("/static/examples.json")]);
  if (config) {
    limits = config;
    if (config.github_url) {
      $("github").href = config.github_url;
      $("github").hidden = false;
    }
  }
  examples = saved ?? [];
  listExamples();
  fillForm(examples[0] ?? { answer: "", sources: [{}] });
}

start();
