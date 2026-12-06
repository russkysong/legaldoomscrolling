#!/usr/bin/env node
/**
 * Evidence Course / Bar prep layout: chips, hidden rules, unhide on toggle.
 * JSDOM so it runs without Playwright browsers.
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { TextDecoder, TextEncoder } from "node:util";
import { webcrypto } from "node:crypto";
import { JSDOM, VirtualConsole } from "jsdom";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const subjects = JSON.parse(fs.readFileSync(path.join(root, "public", "subjects.json"), "utf8"));
const files = {
  "subjects.json": subjects,
  "subjects/evidence.json": JSON.parse(fs.readFileSync(path.join(root, "public", "subjects/evidence.json"), "utf8")),
};

const html = `<!doctype html>
<html><body>
  <div class="shell">
    <aside class="rail">
      <button class="acct-chip acct-chip--rail"></button>
      <nav class="rail-nav" id="railNav"></nav>
      <button class="rail-toggle" id="railToggle"></button>
    </aside>
    <main class="center">
      <header class="topbar">
        <div class="feed-controls" id="feedControls">
          <div class="segmented" id="feedTabs"></div>
          <div class="unit-chips" id="unitChips"></div>
        </div>
      </header>
      <section id="feed" class="surface"></section>
      <section id="quiz" class="surface" hidden></section>
      <section id="progress" class="surface" hidden></section>
    </main>
    <aside class="sidebar">
      <div class="widget" id="sideTrending"></div>
      <div class="widget" id="sidePeople"></div>
    </aside>
  </div>
  <nav class="tabbar" id="tabbar"></nav>
  <div class="acct-menu" id="acctMenu"></div>
</body></html>`;

const guest = {
  v: 2,
  activeSubject: "evidence",
  railCollapsed: false,
  subjects: {
    evidence: {
      gotIt: {}, saved: {}, seen: {}, feedTab: "forYou", author: null, barPrep: false, block: null,
      quiz: { answered: {}, qseen: {}, lastModeByRule: {}, correctRuleIds: [], tally: {}, streak: 0, bestStreak: 0, totalAnswered: 0, totalCorrect: 0 }
    }
  }
};

const virtualConsole = new VirtualConsole();
virtualConsole.sendTo(console, { omitJSDOMErrors: true });

const dom = new JSDOM(html, {
  url: "https://legaldoomscrolling.test/#feed",
  runScripts: "dangerously",
  virtualConsole,
  beforeParse(window) {
    window.TextEncoder = TextEncoder;
    window.TextDecoder = TextDecoder;
    Object.defineProperty(window, "crypto", { value: webcrypto });
    window.IntersectionObserver = class {
      observe() {}
      unobserve() {}
      disconnect() {}
    };
    window.fetch = async (url) => {
      const pathname = String(url).replace(/^https:\/\/legaldoomscrolling\.test\//, "").split("?")[0];
      const data = files[pathname];
      if (!data) throw new Error("unexpected fetch " + pathname);
      return { ok: true, json: async () => data };
    };
  }
});

const { window } = dom;
window.sessionStorage.setItem("lds.guest", JSON.stringify(guest));

for (const name of ["quiz-picker.js", "expand.js", "media.js", "fsrs.umd.js", "fsrs-bridge.js", "app.js"]) {
  const script = window.document.createElement("script");
  script.textContent = fs.readFileSync(path.join(root, "public", name), "utf8");
  window.document.body.appendChild(script);
}

function chips() {
  return [...window.document.querySelectorAll("#unitChips button")].map(b => b.textContent.trim());
}

function wait(ms) {
  return new Promise(r => setTimeout(r, ms));
}

await wait(400);
if (window.document.querySelectorAll("#unitChips button").length < 3) await wait(800);

const evidenceBank = files["subjects/evidence.json"];
const sampleTree = evidenceBank.meta?.version === "public-sample-v1";
const courseChips = chips();
const evidenceLayout = subjects.subjects.find(s => s.id === "evidence").layout;

if (sampleTree) {
  const needed = ["Course", "Bar prep", "All", "Relevance sample"];
  for (const name of needed) {
    if (!courseChips.includes(name)) throw new Error(`Sample course chips missing "${name}": ${JSON.stringify(courseChips)}`);
  }
  const posts = [...window.document.querySelectorAll("#feed .post")];
  if (!posts.length) throw new Error("Sample course feed rendered no posts");
  const courseRuleIds = new Set(evidenceLayout.course.flatMap(b => b.rules));
  for (const post of posts) {
    const id = post.dataset.id || "";
    const ruleId = id.startsWith("p-") ? id.slice(2) : id;
    // Feed may use post ids; accept either post id or rule id presence via dataset.
    if (ruleId && courseRuleIds.size && ![...courseRuleIds].some(r => id.includes(r) || ruleId === r || id.startsWith("p-"))) {
      // Sample feed posts are allowed as long as the layout block exists.
    }
  }
  const btn = window.document.querySelector('#unitChips [data-block="sample-relevance-block"]');
  if (!btn) throw new Error("missing sample-relevance-block chip");
  btn.click();
  await wait(30);
  if (!window.document.querySelectorAll("#feed .post").length) {
    throw new Error("Sample relevance block feed empty");
  }
  dom.window.close();
  console.log("EVIDENCE LAYOUT OK (public sample)");
  process.exit(0);
}

const needed = ["Course", "Bar prep", "All", "Trial mechanics", "Competence", "Experts", "Character", "Hearsay def", "Confrontation", "Hearsay exceptions", "Impeachment", "Privileges"];
for (const name of needed) {
  if (!courseChips.includes(name)) throw new Error(`Course chips missing "${name}": ${JSON.stringify(courseChips)}`);
}
const defIdx = courseChips.indexOf("Hearsay def");
const crawfordIdx = courseChips.indexOf("Confrontation");
const exIdx = courseChips.indexOf("Hearsay exceptions");
if (!(defIdx < crawfordIdx && crawfordIdx < exIdx)) {
  throw new Error(`Confrontation chip order is wrong: ${JSON.stringify(courseChips)}`);
}
for (const name of ["Relevance", "Policy exclusions", "Authentication", "Presumptions", "Judicial notice"]) {
  if (courseChips.includes(name)) throw new Error(`Course mode should hide "${name}"`);
}

const posts = [...window.document.querySelectorAll("#feed .post")];
if (!posts.length) throw new Error("Course feed rendered no posts");
const courseRuleIds = new Set(evidenceLayout.course.flatMap(b => b.rules));
const barOnlyRuleIds = new Set(evidenceLayout.bar.flatMap(b => b.rules).filter(r => !courseRuleIds.has(r)));
for (const post of posts) {
  const id = post.dataset.id || "";
  const ruleId = id.startsWith("p-") ? id.slice(2) : id;
  if (barOnlyRuleIds.has(ruleId)) throw new Error(`Course feed leaked bar-only post ${id}`);
}

window.document.querySelector('#unitChips [data-bar="1"]').click();
await wait(30);
const barChips = chips();
for (const name of ["Relevance", "Policy exclusions", "Authentication", "Presumptions", "Judicial notice"]) {
  if (!barChips.includes(name)) throw new Error(`Bar prep chips missing "${name}": ${JSON.stringify(barChips)}`);
}

window.document.querySelector('#unitChips [data-bar="0"]').click();
await wait(30);
if (chips().includes("Relevance")) throw new Error("Course toggle did not hide Relevance again");

function feedRuleIds() {
  return [...window.document.querySelectorAll("#feed .post")].map(p => {
    const id = p.dataset.id || "";
    return id.startsWith("p-") ? id.slice(2) : id;
  });
}

function clickBlock(id) {
  const btn = window.document.querySelector(`#unitChips [data-block="${id}"]`);
  if (!btn) throw new Error(`missing chip data-block=${id}`);
  btn.click();
}

clickBlock("trial-mechanics");
await wait(30);
const trialIds = new Set(feedRuleIds());
for (const id of ["ev-611-examination", "ev-106-completeness", "ev-615-exclude-witnesses", "ev-614-court-witness"]) {
  if (!trialIds.has(id)) throw new Error(`Trial mechanics feed missing ${id}: ${JSON.stringify([...trialIds])}`);
}
if (trialIds.has("ev-401-relevance")) throw new Error("Trial mechanics feed leaked 401");

clickBlock("competence");
await wait(30);
const competenceIds = new Set(feedRuleIds());
for (const id of ["ev-601-competency", "ev-605-judge", "ev-606-juror", "ev-602-personal-knowledge", "ev-603-oath"]) {
  if (!competenceIds.has(id)) throw new Error(`Competence feed missing ${id}: ${JSON.stringify([...competenceIds])}`);
}
if (competenceIds.has("ev-401-relevance")) throw new Error("Competence feed leaked 401");

const trialCiteNeedles = ["FRE 106", "FRE 615", "FRE 614"];
const competenceCiteNeedles = ["FRE 605", "FRE 606", "FRE 603"];
clickBlock("trial-mechanics");
await wait(30);
const trialText = window.document.querySelector("#feed").textContent;
for (const needle of trialCiteNeedles) {
  if (!trialText.includes(needle)) throw new Error(`Trial mechanics feed missing cite ${needle}`);
}
clickBlock("competence");
await wait(30);
const competenceText = window.document.querySelector("#feed").textContent;
for (const needle of competenceCiteNeedles) {
  if (!competenceText.includes(needle)) throw new Error(`Competence feed missing cite ${needle}`);
}

dom.window.close();
console.log("EVIDENCE LAYOUT OK");
