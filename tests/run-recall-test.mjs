#!/usr/bin/env node
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { TextDecoder, TextEncoder } from "node:util";
import { webcrypto } from "node:crypto";
import { JSDOM, VirtualConsole } from "jsdom";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");

function load(rel) {
  return JSON.parse(fs.readFileSync(path.join(root, "public", rel), "utf8"));
}

const family = load("subjects/family.json");
if (family.meta?.version === "public-sample-v1") {
  console.log("RECALL OK (public sample: densified Family Recall fixtures skipped)");
  process.exit(0);
}
const files = {
  "subjects.json": load("subjects.json"),
  "subjects/family.json": family,
};

function blackletterBody(ruleId) {
  const posts = family.posts
    .filter(p => p && p.ruleId === ruleId)
    .slice()
    .sort((a, b) => (a.createdOrder || 0) - (b.createdOrder || 0));
  for (const p of posts) {
    const card = (p.cards || []).find(c => c && c.heading === "Blackletter" && c.body && String(c.body).trim());
    if (card) return String(card.body).trim();
  }
  return "";
}

function snippetFor(ruleId) {
  const body = blackletterBody(ruleId);
  const snippet = body.slice(24, 94);
  assert.ok(snippet.length > 20, `${ruleId} needs a blackletter snippet`);
  return snippet;
}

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
      <section id="home" class="surface" hidden></section>
      <section id="feed" class="surface"></section>
      <section id="quiz" class="surface" hidden></section>
      <section id="recall" class="surface" hidden></section>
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

function wait(ms) {
  return new Promise(r => setTimeout(r, ms));
}

function guestFamily(dom) {
  return JSON.parse(dom.window.sessionStorage.getItem("lds.guest")).subjects.family;
}

async function bootRecall(opts = {}) {
  const catalog = opts.catalog || files["subjects.json"];
  const bundles = opts.bundles || files;
  const guest = opts.guest || {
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
    url: "https://legaldoomscrolling.test/#recall",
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
        const data = pathname === "subjects.json" ? catalog : bundles[pathname];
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
  await wait(500);
  return dom;
}

const dom = await bootRecall();
const doc = dom.window.document;
const rail = doc.querySelector('#railNav [data-view="recall"]');
const tab = doc.querySelector('#tabbar [data-view="recall"]');
assert.ok(rail, "left rail should include Recall");
assert.match(rail.textContent, /Recall/);
assert.ok(tab, "phone tab bar should include Recall");
assert.equal(doc.body.dataset.view, "recall");

const recall = doc.querySelector("#recall");
assert.ok(recall && !recall.hidden, "Recall surface should be visible");
assert.match(recall.textContent, /marked Got it/);
assert.equal(recall.querySelector(".model-answer"), null, "start screen has no blackletter card");

const quizBefore = JSON.parse(JSON.stringify(guestFamily(dom).quiz));

recall.querySelector("[data-recall-start]").click();
await wait(50);
const card = doc.querySelector("#recall .qcard");
const ruleId = card?.dataset.rule;
assert.ok(ruleId, "Start should open a rule");
const snippet = snippetFor(ruleId);
assert.equal(doc.querySelector("#recall").textContent.includes(snippet), false, "blackletter stays off the page before Check");
assert.equal(doc.querySelector("[data-recall-got]"), null, "Got it appears only after Check");

doc.querySelector("[data-recall-check]").click();
assert.equal(doc.querySelector("#recall").textContent.includes(snippet), true, "Check reveals the blackletter");
const got = doc.querySelector("[data-recall-got]");
assert.equal(got.disabled, true, "empty recall cannot mark Got it");
doc.querySelector("[data-recall-gap]").click();
await wait(400);

const afterGap = guestFamily(dom);
assert.equal(afterGap.recall[ruleId].mark, "gap");
assert.equal(typeof afterGap.recall[ruleId].at, "number");
assert.deepEqual(afterGap.quiz, quizBefore, "a Recall mark must not touch quiz progress");

const next = doc.querySelector("#recall .qcard");
const nextId = next?.dataset.rule;
assert.ok(nextId && nextId !== ruleId, "a gap returns at the end, so the next card is a different rule");
const nextSnippet = snippetFor(nextId);
assert.equal(doc.querySelector("#recall").textContent.includes(nextSnippet), false);
doc.querySelector("#recallAnswer").value = "The test turns on the elements, not the story.";
doc.querySelector("[data-recall-check]").click();
const gotNext = doc.querySelector("[data-recall-got]");
assert.equal(gotNext.disabled, false, "a written recall can mark Got it");
gotNext.click();
await wait(400);

const afterGot = guestFamily(dom);
assert.equal(afterGot.recall[ruleId].mark, "gap");
assert.equal(afterGot.recall[nextId].mark, "got");
assert.deepEqual(afterGot.quiz, quizBefore, "Got it must not touch quiz progress");

// Opening an existing account must warn before discarding a Recall-only guest session.
const pinLocator = await dom.window.eval('pinLocatorFor("1234")');
dom.window.localStorage.setItem(pinLocator, JSON.stringify({
  v: 1, salt: dom.window.btoa("0000000000000000"),
  iv: dom.window.btoa("000000000000"), data: dom.window.btoa("invalid")
}));
let discardPrompts = 0;
dom.window.confirm = () => { discardPrompts++; return false; };
const pinInput = doc.createElement("input");
pinInput.value = "1234";
await dom.window.eval("submitPin")(pinInput, doc.createElement("div"));
assert.equal(discardPrompts, 1, "Recall-only progress needs the same discard warning as quiz progress");
assert.deepEqual(guestFamily(dom).recall, afterGot.recall, "canceling account switch preserves Recall marks");

dom.window.close();

const miniPersona = { id: "p", name: "Ada", handle: "ada", avatar: { color: "#333", initials: "A" } };
const mini = {
  personas: [miniPersona],
  rules: [
    { id: "step-rule", cite: "MR 1.8(i)", short: "Proprietary interest", unit: "1" },
    { id: "card-rule", cite: "MR 1.7", short: "Concurrent conflict", unit: "1" },
    { id: "hook-only", cite: "MR 1.6", short: "Confidentiality", unit: "1" }
  ],
  posts: [
    {
      id: "post-step", ruleId: "step-rule", authorId: "p", createdOrder: 1,
      hook: "A lawyer may not buy a piece of the dispute.",
      media: { steps: [
        { heading: "1 · Blackletter", body: "You cannot acquire a proprietary interest in the client's cause of action." },
        { heading: "2 · How it works", body: "Two carve-outs remain: a lien to secure fees and a reasonable contingent fee in a civil case." },
        { heading: "3 · Exam trap / tip", body: "Proprietary interest in the case is element three only." }
      ]},
      comments: []
    },
    {
      id: "post-card", ruleId: "card-rule", authorId: "p", createdOrder: 1,
      hook: "A slogan that is not the test to memorize.",
      cards: [{ heading: "The test", body: "Consent must be informed, confirmed in writing, and revocable." }],
      comments: [{ kind: "etip", body: "A comment tip that is not the card to memorize." }]
    },
    {
      id: "post-hook", ruleId: "hook-only", authorId: "p", createdOrder: 3,
      hook: "A catchy hook that ends before stating the whole.",
      body: "I finally understood this rule after another practice set.",
      comments: [{ kind: "etip", body: "Remember to study the elements before the exam tomorrow." }]
    }
  ],
  quiz: []
};
const miniDom = await bootRecall({
  catalog: { subjects: [{ id: "mini", name: "Mini", tag: "t", blurb: "", file: "subjects/mini.json", accent: "#6ea8fe", emoji: "•", unitLabel: "Ch " }] },
  bundles: { "subjects/mini.json": mini },
  guest: { v: 2, activeSubject: "mini", railCollapsed: false, subjects: { mini: { feedTab: "forYou", barPrep: false, block: null } } }
});
const miniDoc = miniDom.window.document;
const miniRecall = miniDoc.querySelector("#recall");
assert.match(miniRecall.textContent, /2 rules/);
assert.match(miniRecall.textContent, /1 skipped/, "hooks and comments cannot serve as Recall answer keys");
miniRecall.querySelector("[data-recall-start]").click();
await wait(50);
assert.equal(miniDoc.querySelector("#recall .qcard")?.dataset.rule, "step-rule");
miniDoc.querySelector("[data-recall-check]").click();
const stepKey = miniDoc.querySelector("#recall").textContent;
assert.match(stepKey, /Two carve-outs remain/);
assert.equal(stepKey.includes("element three only"), false, "numbered exam-trap steps stay out of the key");
miniDoc.querySelector("[data-recall-gap]").click();
await wait(400);
assert.equal(miniDoc.querySelector("#recall .qcard")?.dataset.rule, "card-rule");
assert.equal(miniDoc.querySelector("#recall").textContent.includes("confirmed in writing"), false);
miniDoc.querySelector("[data-recall-check]").click();
const cardKey = miniDoc.querySelector("#recall").textContent;
assert.match(cardKey, /confirmed in writing/);
assert.equal(cardKey.includes("slogan that is not the test"), false, "a card beats the hook");
miniDom.window.close();
console.log("recall ok");
