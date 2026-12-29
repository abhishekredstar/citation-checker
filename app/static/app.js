"use strict";

const LABELS = {
  supported: "Supported",
  partially_supported: "Partly supported",
  unsupported: "Unsupported",
};
const SEVERITY = ["supported", "partially_supported", "unsupported"];
const PLAY_MS = 2000; // time to mark all the claims, however many there are

const $ = (id) => document.getElementById(id);
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
const smallScreen = matchMedia("(max-width: 48rem)");

let limits = { max_answer_chars: 5000, max_source_chars: 40000, max_sources: 5 };
let examples = [];
// What is on the stage now. `run` goes up whenever that changes, so that late replies and
// half-finished animations can tell they are out of date.
let shown = { input: null, result: null, saved: false };
let run = 0;

/** Build an element. Text always goes in as text, never as HTML. */
function el(tag, { className, text, ...props } = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  node.append(...children);
  return node;
}

/* Form */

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
    refreshCounts();
  });
  const body = isUrl
    ? el("input", { type: "url", inputMode: "url", placeholder: "https://example.com/article" })
    : el("textarea", { rows: 5, placeholder: "Paste the source text" });
  body.classList.add("source-content");
  body.value = content;
  body.setAttribute("aria-label", isUrl ? "Source link" : "Source text");
  box.append(el("div", { className: "source-head" }, name, remove), body);
  $("sources").append(box);
  refreshCounts();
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

function showCount(node, used, max) {
  node.textContent = `${used.toLocaleString()} / ${max.toLocaleString()}`;
  node.classList.toggle("over", used > max);
}

function refreshCounts() {
  const input = readForm();
  const used = input.sources.reduce((sum, s) => sum + s.content.length, 0);
  showCount($("answer-count"), input.answer.length, limits.max_answer_chars);
  showCount($("source-count"), used, limits.max_source_chars);
  const full = document.querySelectorAll(".source").length >= limits.max_sources;
  $("add-text").disabled = $("add-url").disabled = full;
}

function openForm({ answer, sources }) {
  finishNow();
  run++; // ignore a reply that is still on its way
  showError("");
  $("answer").value = answer;
  $("sources").replaceChildren();
  sources.forEach((source) => addSource(source));
  refreshCounts();
  setTitle({ answer, sources });
  $("form").hidden = false;
  $("results").hidden = true;
  $("edit").hidden = true;
  $("own").hidden = true;
  $("answer").focus({ preventScroll: true });
  $("stage").scrollIntoView({ block: "start" });
}

function closeForm() {
  $("form").hidden = true;
  $("results").hidden = false;
  $("edit").hidden = false;
  $("own").hidden = false;
}

function showError(message) {
  $("error").textContent = message;
  $("error").hidden = !message;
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

async function checkLive(input) {
  const before = shown;
  const mine = ++run;
  showError("");
  closeForm();
  $("edit").hidden = $("own").hidden = true;
  setTitle(input);
  showWaiting(input);
  $("stage").scrollIntoView({ block: "start" });
  try {
    const result = await requestCheck(input);
    if (mine === run) show(input, result);
  } catch (error) {
    if (mine !== run) return;
    // Put the last good result back behind the form, so Cancel has something to return to.
    shown = before;
    openForm(input);
    showError(error.message);
  }
}

function findExample({ answer, sources }) {
  const key = JSON.stringify({ answer, sources });
  return examples.find((e) => JSON.stringify({ answer: e.answer, sources: e.sources }) === key);
}

function setTitle(input) {
  const example = findExample(input);
  $("stage-title").textContent = example?.title ?? "Your text";
  $("tip").textContent = example?.tip ?? "";
  for (const card of document.querySelectorAll(".card")) {
    card.setAttribute("aria-current", String(examples[card.dataset.index] === example));
  }
}

function showExample(example, { scroll = true } = {}) {
  const { answer, sources } = example;
  showError("");
  closeForm();
  if (example.result) {
    show({ answer, sources }, example.result, { saved: true });
    if (scroll) $("stage").scrollIntoView({ block: "start" });
  } else {
    checkLive({ answer, sources });
  }
}

/* Stage */

function showWaiting({ answer, sources }) {
  $("marked").textContent = answer;
  $("evidence").replaceChildren();
  $("source-sheet").replaceChildren(...sources.map((s, i) => sourceDoc(s.title, i, s, [])));
  $("score-line").textContent = "Checking each claim…";
  $("announce").textContent = "Checking each claim. This takes a few seconds.";
  $("bar").classList.add("busy");
  $("bar").replaceChildren(el("span"));
  $("legend").replaceChildren();
  $("notes").replaceChildren(el("span", { text: "Gemini is reading. This takes a few seconds." }));
  $("all").hidden = $("skip").hidden = $("replay").hidden = true;
  $("meta").textContent = "";
  hideLink();
}

function show(input, result, { saved = false } = {}) {
  shown = { input, result, saved };
  $("edit").hidden = $("own").hidden = false;
  const { claims, meta } = result;
  setTitle(input);
  $("bar").classList.remove("busy");
  $("bar").replaceChildren(...claims.map((c) => el("span", { className: `bg-${c.label}` })));
  renderAnswer(input.answer, claims);
  $("claims").replaceChildren(...claims.map(claimRow));
  $("all").hidden = !claims.length;
  $("all-title").textContent = `All ${claims.length} claims`;
  renderNotes(meta, saved);
  $("meta").textContent = saved
    ? ""
    : `${(meta.latency_ms / 1000).toFixed(1)} s, ` +
      `${(meta.input_tokens + meta.output_tokens).toLocaleString()} tokens, ` +
      `$${meta.cost_usd.toFixed(5)} at paid-tier prices${meta.cached ? " (cached result)" : ""}`;
  play();
}

function renderNotes(meta, saved) {
  const notes = meta.warnings.map((text) => el("span", { text }));
  if (saved) {
    const live = el("button", { type: "button", className: "quiet small", text: "Run it live" });
    live.addEventListener("click", () => checkLive(shown.input));
    notes.push(el("span", { text: "Saved result from a real run." }), live);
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
  mark.addEventListener("click", () => choose(ids));
  mark.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      choose(ids);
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
  button.addEventListener("click", () => choose([claim.id]));
  return el("li", {}, button);
}

/* Marking animation */

function idsOf(mark) {
  return mark.dataset.ids.split(" ").map(Number);
}

/** Show the first `count` verdicts and hide the rest. */
function reveal(count) {
  const { claims } = shown.result;
  const done = claims.slice(0, count);
  const doneIds = new Set(done.map((c) => c.id));
  for (const mark of document.querySelectorAll(".mark")) {
    mark.classList.toggle("pending", !idsOf(mark).every((id) => doneIds.has(id)));
  }
  [...$("bar").children].forEach((part, i) => part.classList.toggle("pending", i >= count));

  const tally = (label) => done.filter((c) => c.label === label).length;
  $("score-line").textContent = claims.length
    ? `${tally("supported")} of ${claims.length} claims supported`
    : "No factual claims found in this answer";
  $("legend").replaceChildren(
    ...SEVERITY.map((label) =>
      el(
        "li",
        {},
        el("span", { className: `swatch bg-${label}` }),
        `${LABELS[label]}: ${tally(label)}`,
      ),
    ),
  );
}

async function play() {
  const mine = ++run;
  const total = shown.result.claims.length;
  if (reducedMotion.matches || !total) return finish();

  $("skip").hidden = false;
  $("replay").hidden = true;
  $("evidence").replaceChildren();
  renderSources([]);
  hideLink();
  reveal(0);
  for (let count = 1; count <= total; count++) {
    await wait(count === 1 ? 350 : Math.min(400, PLAY_MS / total));
    if (mine !== run) return;
    reveal(count);
  }
  await wait(400);
  if (mine === run) finish();
}

/** Jump to the end of the animation and open the first problem. */
function finish() {
  run++;
  const { claims } = shown.result;
  reveal(claims.length);
  $("skip").hidden = true;
  $("replay").hidden = reducedMotion.matches || !claims.length;
  $("announce").textContent = $("score-line").textContent;
  const first = claims.find((c) => c.label !== "supported") ?? claims[0];
  if (first && !smallScreen.matches) {
    select([first.id]);
  } else {
    // On a phone the verdict panel would cover the answer, so wait for a tap.
    const hint = el("p", { className: "tap", text: "Tap a highlight to see the evidence." });
    $("evidence").replaceChildren(...(first ? [hint] : []));
    renderSources([]);
    hideLink();
  }
}

/** Used when the visitor acts before the animation is over. */
function finishNow() {
  if (!$("skip").hidden) finish();
}

/* Evidence */

/** The visitor picked a claim: open it, and scroll if its highlight is out of view. */
function choose(ids) {
  finishNow();
  select(ids);
  document.querySelector(".mark.active")?.scrollIntoView({ block: "nearest" });
}

function select(ids) {
  const { claims } = shown.result;
  for (const mark of document.querySelectorAll(".mark")) {
    mark.classList.toggle("active", idsOf(mark).some((id) => ids.includes(id)));
  }
  const chosen = claims.filter((c) => ids.includes(c.id));
  const located = renderSources(chosen);
  $("evidence").replaceChildren(
    ...chosen.map((claim) => finding(claim, located.has(claim.id))),
    stepper(chosen[0]),
  );
  $("evidence").scrollTop = 0;

  const quote = document.querySelector(".quote");
  const sheet = $("source-sheet");
  if (quote) {
    // Scroll only inside the source sheet, never the whole page.
    const top = quote.getBoundingClientRect().top - sheet.getBoundingClientRect().top;
    sheet.scrollTop += top - sheet.clientHeight / 3;
    void quote.offsetWidth; // apply the "pending" state first, so the change animates
    document.querySelectorAll(".quote").forEach((node) => node.classList.remove("pending"));
  }
  drawLink({ animate: true });
}

function finding(claim, inSource) {
  const node = el(
    "div",
    { className: "finding" },
    el("span", { className: `tag ink-${claim.label}`, text: LABELS[claim.label] }),
    el("p", { className: "claim-text", text: claim.text }),
    el("p", { text: claim.explanation }),
  );
  if (claim.evidence_quote) {
    const origin = claim.quote_verified
      ? shown.result.source_titles[claim.source_index]
      : "Warning: this quote was not found word for word in the sources.";
    node.append(
      el(
        "div",
        { className: inSource ? "in-source" : "" },
        el("blockquote", { text: claim.evidence_quote }),
        el("p", { className: "origin", text: origin }),
      ),
    );
  }
  return node;
}

function stepper(claim) {
  const { claims } = shown.result;
  const at = claims.indexOf(claim);
  const step = (text, target) => {
    const button = el("button", { type: "button", className: "quiet small", text });
    button.disabled = !claims[target];
    button.addEventListener("click", () => {
      choose([claims[target].id]);
      // The buttons were just rebuilt. Keep keyboard focus on the one that was used.
      const again = [...document.querySelectorAll(".stepper button")];
      (again.find((b) => b.textContent === text && !b.disabled) ?? again.find((b) => !b.disabled))
        ?.focus({ preventScroll: true });
    });
    return button;
  };
  return el(
    "div",
    { className: "stepper" },
    step("Previous claim", at - 1),
    step("Next claim", at + 1),
  );
}

/** Same tolerance as the server's check: case, spacing and curly punctuation are ignored. */
function findQuote(quote, text) {
  const plain = (s) =>
    s
      .replace(/[\u2018\u2019]/g, "'")
      .replace(/[\u201c\u201d]/g, '"')
      .replace(/[\u2011\u2013\u2014]/g, "-")
      .replace(/\u00a0/g, " ");
  const haystack = plain(text);
  const spans = [];
  for (const part of quote.split(/\.\.\.|\u2026/)) {
    const words = plain(part).replace(/^[ "']+|[ "']+$/g, "").split(/\s+/).filter(Boolean);
    if (!words.length) continue;
    const pattern = words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("\\s+");
    const match = new RegExp(pattern, "i").exec(haystack);
    if (!match) return [];
    spans.push([match.index, match.index + match[0].length]);
  }
  return spans;
}

/** Draw every source and mark the chosen claims' quotes. Returns the ids that were marked. */
function renderSources(chosen) {
  const located = new Set();
  const docs = shown.input.sources.map((source, i) => {
    const quotes = chosen.filter((c) => c.quote_verified && c.source_index === i);
    return sourceDoc(shown.result.source_titles[i], i, source, quotes, located);
  });
  $("source-sheet").replaceChildren(...docs);
  return located;
}

function sourceDoc(title, index, source, claims, located = new Set()) {
  const body = el("p");
  if (source.type === "url") {
    // The browser does not have the page's text, only the quotes the server took from it.
    if (claims.length) {
      claims.forEach((c) => {
        body.append("… ", quoteMark(c.evidence_quote, c.label), " …\n");
        located.add(c.id);
      });
    } else {
      body.textContent = source.content;
    }
  } else {
    const spans = claims.flatMap((c) => {
      const found = findQuote(c.evidence_quote, source.content);
      if (found.length) located.add(c.id);
      return found.map(([start, end]) => ({ start, end, label: c.label }));
    });
    let at = 0;
    for (const { start, end, label } of spans.sort((a, b) => a.start - b.start)) {
      if (end <= at) continue;
      const from = Math.max(at, start);
      body.append(source.content.slice(at, from), quoteMark(source.content.slice(from, end), label));
      at = end;
    }
    body.append(source.content.slice(at));
  }
  const heading = el("h3", { text: title || `Source ${index + 1}` });
  return el("article", { className: "doc" }, heading, body);
}

function quoteMark(text, label) {
  return el("span", { className: `quote pending bg-${label}`, text });
}

/* Line from the claim to its evidence */

function hideLink() {
  $("link").style.visibility = "hidden";
}

function drawLink({ animate = false } = {}) {
  const mark = document.querySelector(".mark.active");
  const quote = document.querySelector(".quote");
  if (!mark || !quote) return hideLink();

  const desk = $("desk").getBoundingClientRect();
  const answer = $("answer-sheet").getBoundingClientRect();
  const sheet = $("source-sheet").getBoundingClientRect();
  const from = mark.getClientRects()[0];
  const to = quote.getClientRects()[0];
  if (!from || !to) return hideLink(); // the results are hidden behind the form
  const inside = (y, box) => Math.min(Math.max(y, box.top + 12), box.bottom - 12);

  const x1 = answer.right - desk.left;
  const x2 = sheet.left - desk.left;
  const y1 = inside(from.top + from.height / 2, answer) - desk.top;
  const y2 = inside(to.top + to.height / 2, sheet) - desk.top;
  const bend = (x2 - x1) / 2;
  $("link-path").setAttribute("d", `M${x1},${y1} C${x1 + bend},${y1} ${x2 - bend},${y2} ${x2},${y2}`);
  $("link-start").setAttribute("cx", x1);
  $("link-start").setAttribute("cy", y1);
  $("link-end").setAttribute("cx", x2);
  $("link-end").setAttribute("cy", y2);

  const link = $("link");
  const label = [...mark.classList].find((name) => name.startsWith("bg-"));
  link.setAttribute("class", `link ${label}`);
  link.style.visibility = "visible";
  if (animate) {
    void link.getBoundingClientRect(); // restart the drawing animation
    link.classList.add("draw");
  }
}

/* Examples and start */

function renderGallery() {
  const levels = [...new Set(examples.map((e) => e.level))];
  $("gallery").replaceChildren(
    ...levels.map((level) =>
      el(
        "div",
        { className: "group" },
        el("h3", { text: level }),
        el(
          "ul",
          { className: "cards" },
          ...examples.filter((e) => e.level === level).map((e) => el("li", {}, exampleCard(e))),
        ),
      ),
    ),
  );
}

function exampleCard(example) {
  const claims = example.result?.claims ?? [];
  const mini = el(
    "span",
    { className: "mini", ariaHidden: "true" },
    ...claims.map((c) => el("i", { className: `bg-${c.label}` })),
  );
  const card = el(
    "button",
    { type: "button", className: "card" },
    el("b", { text: example.title }),
    el("span", { className: "tip", text: example.tip }),
    mini,
  );
  card.dataset.index = examples.indexOf(example);
  card.addEventListener("click", () => showExample(example));
  return card;
}

function animateSteps() {
  if (reducedMotion.matches || !("IntersectionObserver" in window)) return;
  const steps = $("steps");
  steps.classList.add("waiting");
  const observer = new IntersectionObserver(
    (entries) => {
      if (!entries.some((e) => e.isIntersecting)) return;
      steps.classList.replace("waiting", "play");
      observer.disconnect();
    },
    { threshold: 0.2 },
  );
  observer.observe(steps);
}

async function start() {
  $("form").addEventListener("submit", (event) => {
    event.preventDefault();
    const input = readForm();
    if (!input.answer || !input.sources.length) {
      showError("Add an answer and at least one source.");
      return;
    }
    const example = findExample(input);
    if (example) showExample(example);
    else checkLive(input);
  });
  $("form").addEventListener("input", refreshCounts);
  $("add-text").addEventListener("click", () => addSource().focus());
  $("add-url").addEventListener("click", () => addSource({ type: "url" }).focus());
  $("edit").addEventListener("click", () => openForm(shown.input));
  $("own").addEventListener("click", () => openForm({ answer: "", sources: [{}] }));
  $("cancel").addEventListener("click", () => {
    showError("");
    if (!shown.result) return;
    closeForm();
    show(shown.input, shown.result, { saved: shown.saved });
  });
  $("skip").addEventListener("click", finishNow);
  $("replay").addEventListener("click", play);
  new ResizeObserver(() => drawLink()).observe($("desk"));
  $("source-sheet").addEventListener("scroll", () => drawLink());
  animateSteps();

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
  renderGallery();
  if (examples[0]) showExample(examples[0], { scroll: false });
  else openForm({ answer: "", sources: [{}] });
}

start();
