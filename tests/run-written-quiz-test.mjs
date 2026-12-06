#!/usr/bin/env node
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";
import { TextDecoder, TextEncoder } from "node:util";
import { webcrypto } from "node:crypto";
import { JSDOM, VirtualConsole } from "jsdom";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const require = createRequire(import.meta.url);

function load(rel) {
  return JSON.parse(fs.readFileSync(path.join(root, "public", rel), "utf8"));
}

const catalog = load("subjects.json").subjects;
const familyMeta = catalog.find(s => s.id === "family");
assert.ok(familyMeta, "subjects.json missing family");
assert.ok(familyMeta.unitLabel, "family missing unitLabel");
assert.equal(familyMeta.file, "subjects/family.json");

const mptMeta = catalog.find(s => s.id === "mpt");
assert.ok(mptMeta, "subjects.json missing mpt");

const family = load("subjects/family.json");
const mpt = load("subjects/mpt.json");
const sampleTree = family.meta?.version === "public-sample-v1";

if (sampleTree) {
  // Public samples are multiple choice (README); written quizType lands with the private overlay.
  assert.notEqual(familyMeta.quizType, "written", "public sample family must stay multiple choice");
  assert.notEqual(mptMeta.quizType, "written", "public sample mpt must stay multiple choice");
  assert.ok((family.quiz || []).length >= 10, "sample family needs a quiz set");
  assert.ok((mpt.quiz || []).length >= 10, "sample mpt needs a quiz set");
} else {
  assert.equal(familyMeta.quizType, "written");
  assert.equal(mptMeta.quizType, "written");
  assert.ok((family.quiz || []).length >= 14, "family needs a deeper written bank");
  for (const q of family.quiz) {
    assert.equal(q.options, undefined, `${q.id} must not ship multiple-choice options`);
    assert.equal(q.correct, undefined, `${q.id} must not ship a correct index`);
    assert.ok(q.prompt && q.facts && q.model, `${q.id} needs prompt, facts, and model`);
    assert.ok(q.linkedPostId, `${q.id} needs linkedPostId`);
  }
  assert.ok((mpt.quiz || []).some(q => q.kind === "mpt"), "mpt subject needs at least one mpt task");
  for (const q of mpt.quiz) {
    assert.equal(q.kind, "mpt", `${q.id} should be an mpt task`);
    assert.ok(q.library && q.prompt && q.facts, `${q.id} needs library, prompt, and facts`);
    assert.equal(q.options, undefined, `${q.id} must not ship multiple-choice options`);
  }
  assert.ok(family.personas.some(p => !p.avatar?.src), "family needs at least one nickname-only account");
  assert.ok(mpt.personas.some(p => !p.avatar?.src), "mpt needs at least one nickname-only account");
}

const femaleAccount = /^(Mara|Riley|Fran|Lena|Mina)\b/i;
for (const p of [...family.personas, ...mpt.personas]) {
  assert.doesNotMatch(p.name, femaleAccount, `${p.id} must not be a female account`);
}

const html = fs.readFileSync(path.join(root, "public", "index.html"), "utf8");
assert.match(html, /id="write"/);
assert.match(html, /id="quiz"/);

const app = fs.readFileSync(path.join(root, "public", "app.js"), "utf8");
assert.match(app, /v: "write"/);
assert.match(app, /quizType/);

const mediaApi = require(path.join(root, "public", "media.js"));
assert.equal(typeof mediaApi.mediaStepsNode, "function");

const stepsDom = new JSDOM("<!doctype html><p></p>");
const node = mediaApi.mediaStepsNode(stepsDom.window.document, [
  { heading: "1", body: "Best interests, not parental preference, decide custody." },
]);
assert.ok(node && node.querySelector("h4"), "family feed still uses text steps");

const files = {
  "subjects.json": load("subjects.json"),
  "subjects/family.json": family,
};

const pageHtml = `<!doctype html>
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
      <section id="write" class="surface" hidden></section>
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
  activeSubject: "family",
  railCollapsed: false,
  subjects: {
    family: {
      gotIt: {}, saved: {}, seen: {}, feedTab: "forYou", author: null, barPrep: false, block: null,
      quiz: { answered: {}, qseen: {}, lastModeByRule: {}, correctRuleIds: [], tally: {}, streak: 0, bestStreak: 0, totalAnswered: 0, totalCorrect: 0 }
    }
  }
};

const virtualConsole = new VirtualConsole();
virtualConsole.sendTo(console, { omitJSDOMErrors: true });

const dom = new JSDOM(pageHtml, {
  url: "https://legaldoomscrolling.test/#quiz",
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
    window.requestAnimationFrame = cb => setTimeout(cb, 0);
    window.cancelAnimationFrame = id => clearTimeout(id);
    window.fetch = async (url) => {
      const pathname = String(url).replace(/^https:\/\/legaldoomscrolling\.test\//, "").split("?")[0];
      const data = files[pathname];
      if (!data) throw new Error("unexpected fetch " + pathname);
      return { ok: true, json: async () => data };
    };
  }
});

dom.window.sessionStorage.setItem("lds.guest", JSON.stringify(guest));
for (const name of ["quiz-picker.js", "expand.js", "media.js", "fsrs.umd.js", "fsrs-bridge.js", "app.js"]) {
  const script = dom.window.document.createElement("script");
  script.textContent = fs.readFileSync(path.join(root, "public", name), "utf8");
  dom.window.document.body.appendChild(script);
}

function wait(ms) {
  return new Promise(r => setTimeout(r, ms));
}

await wait(400);
if (!dom.window.document.querySelector("#quiz textarea")) await wait(800);

const quiz = dom.window.document.querySelector("#quiz");
assert.ok(quiz && !quiz.hidden, "quiz surface should be visible");

if (sampleTree) {
  assert.ok(quiz.querySelectorAll(".opt").length >= 4, "sample family quiz should render multiple-choice options");
  assert.equal(quiz.querySelector("textarea"), null, "sample family quiz must not render a written textarea");
  dom.window.close();
  console.log("WRITTEN QUIZ AND MPT SCHEMA OK (public sample MC)");
  process.exit(0);
}

assert.equal(quiz.querySelectorAll(".opt").length, 0, "written quiz must not render multiple-choice options");
assert.ok(quiz.querySelector("textarea"), "written quiz needs a textarea");
assert.ok((quiz.querySelector(".stem")?.textContent || "").trim().length > 20, "written quiz needs the call of the question");
assert.ok((quiz.querySelector(".written-facts")?.textContent || "").trim().length > 40, "written quiz needs facts");

quiz.querySelector("textarea").value = "Issue: whether the prenup is enforceable. Rule: voluntariness and disclosure. Application: because the schedule was withheld. Conclusion: unenforceable.";
quiz.querySelector("[data-written-submit]").click();
assert.match(quiz.querySelector(".explain")?.textContent || "", /model|IRAAC|Rule/i);
assert.equal(quiz.querySelectorAll(".opt").length, 0);

for (const img of quiz.ownerDocument.querySelectorAll("#sidePeople img")) {
  const src = img.getAttribute("src") || "";
  assert.ok(src && src !== "undefined", `sidebar img needs a real src, got ${src}`);
}
const nickRow = quiz.ownerDocument.querySelector('[data-author="fam-trap"]');
assert.ok(nickRow, "Status Trap should appear in the cast");
assert.equal(nickRow.querySelector("img"), null, "nickname-only accounts should show initials, not a broken photo");

dom.window.close();
console.log("WRITTEN QUIZ AND MPT SCHEMA OK");
