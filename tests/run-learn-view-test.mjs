#!/usr/bin/env node
// Learn tab end to end in jsdom: nav order, teach view, closed-book recall, SRS in localStorage, Ready-for-quiz gate,
// topic-filtered Quiz, Quiz without the gate, and the FAQ living in About. Harness adapted from tests/run-recall-test.mjs
// on wip/mac-2026-10-11 (22d5094).
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { TextDecoder, TextEncoder } from "node:util";
import { webcrypto } from "node:crypto";
import { JSDOM, VirtualConsole } from "jsdom";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const load = rel => JSON.parse(fs.readFileSync(path.join(root, "public", rel), "utf8"));
const family = load("subjects/family.json");
if (family.meta?.version === "public-sample-v1") {
  console.log("LEARN VIEW OK (public sample: densified Family Learn fixtures skipped)");
  process.exit(0);
}
// Filled-topic fixture. Since the 2026-10-26 Mac + main combine the bank gives every pr topic rule text, so the shipped
// learn-filled-rules.json is empty. To keep testing how Learn renders a filled topic and a left-empty one, pr is served with
// the third-party and MR 6.4 posts removed, and third-party is filled with two whole sentences from its own keyed explanations.
const prFixture = load("subjects/pr.json");
prFixture.posts = prFixture.posts.filter(p => !(p && (p.ruleId === "third-party" || p.ruleId === "mr-6.4-law-reform")));
const filledFixture = (() => {
  const qs = prFixture.quiz.filter(q => q && q.ruleId === "third-party");
  const texts = qs.flatMap(q => [q.explanation && [`${q.id}#explanation`, q.explanation], q.model && [`${q.id}#model`, q.model],
    Number.isInteger(q.correct) && q.options[q.correct] && [`${q.id}#option${q.correct}`, q.options[q.correct]]].filter(Boolean));
  const picks = [...new Set(qs.flatMap(q => (q.explanation || "").match(/[A-Z][^.!?]*[.!?](?=\s|$)/g) || []))].slice(0, 2);
  assert.equal(picks.length, 2, "fixture: two whole explanation sentences on pr/third-party");
  const cite = prFixture.rules.find(r => r && r.id === "third-party").cite;
  return { subjects: { pr: { "third-party": { cite, sentences: picks.map(text => ({ text, sources: texts.filter(([, t]) => t.includes(text)).map(([id]) => id) })) } } },
    unfilled: { pr: { "mr-6.4-law-reform": "fixture: posts removed for this test" } } };
})();
const files = { "subjects.json": load("subjects.json"), "subjects/family.json": family, "subjects/pr.json": prFixture, "learn-filled-rules.json": filledFixture };
const indexHtml = fs.readFileSync(path.join(root, "public", "index.html"), "utf8");
const body = indexHtml.slice(indexHtml.indexOf("<body>"), indexHtml.indexOf("</body>") + 7);
const pageHtml = `<!doctype html><html><head></head>${body}</html>`;
const wait = ms => new Promise(r => setTimeout(r, ms));

async function boot(hash, subject = "family") {
  const virtualConsole = new VirtualConsole();
  const errors = [];
  virtualConsole.on("jsdomError", e => errors.push(String(e && (e.stack || e.message || e))));
  const dom = new JSDOM(pageHtml, {
    url: "https://legaldoomscrolling.test/" + hash,
    runScripts: "dangerously",
    virtualConsole,
    beforeParse(window) {
      window.TextEncoder = TextEncoder;
      window.TextDecoder = TextDecoder;
      Object.defineProperty(window, "crypto", { value: webcrypto });
      window.IntersectionObserver = class { observe() {} unobserve() {} disconnect() {} };
      window.requestAnimationFrame = cb => setTimeout(cb, 0);
      window.cancelAnimationFrame = id => clearTimeout(id);
      window.scrollTo = () => {};
      window.fetch = async url => {
        const p = String(url).replace(/^https:\/\/legaldoomscrolling\.test\//, "").split("?")[0];
        const data = files[p];
        if (!data) throw new Error("unexpected fetch " + p);
        return { ok: true, json: async () => data };
      };
    }
  });
  dom.window.sessionStorage.setItem("lds.entered", "guest");
  dom.window.sessionStorage.setItem("lds.guest", JSON.stringify({ v: 2, activeSubject: subject, railCollapsed: false, subjects: {} }));
  for (const name of ["quiz-picker.js", "expand.js", "media.js", "fsrs.umd.js", "fsrs-bridge.js", "learn-core.js", "app.js"]) {
    const s = dom.window.document.createElement("script");
    s.textContent = fs.readFileSync(path.join(root, "public", name), "utf8");
    dom.window.document.body.appendChild(s);
  }
  await wait(500);
  return { dom, doc: dom.window.document, errors };
}
const guestFamily = dom => JSON.parse(dom.window.sessionStorage.getItem("lds.guest")).subjects.family;
const learnStore = dom => JSON.parse(dom.window.localStorage.getItem("lds.learn.v1") || "{}").family || {};
const go = async (dom, hash) => { dom.window.location.hash = hash; await wait(60); };

/* ---- static page: FAQ moved from the page bottom into the About surface ---- */
{
  const d = new JSDOM(indexHtml).window.document;
  const about = d.querySelector("section#about.surface");
  assert.ok(about, "About surface exists in index.html");
  assert.match(about.querySelector("h2").textContent, /^FAQ$/);
  assert.equal(about.querySelectorAll("h3").length, 6, "all six FAQ questions moved into About");
  // 2026-10-18: the H1 + intro moved from the page bottom into About as well.
  const landing = d.querySelector(".seo-landing");
  assert.ok(about.contains(landing), "the H1 + intro block now lives inside About");
  assert.ok(about.contains(d.querySelector("h1")), "the single h1 is in About");
  assert.equal(d.querySelectorAll("h1").length, 1, "still a single h1");
  let after = d.querySelector("body > .shell").nextElementSibling, outside = [];
  for (; after; after = after.nextElementSibling) if (after.matches("h1, h2, h3, section, p") || after.querySelector("h1, h2, h3, p")) outside.push(after.outerHTML.slice(0, 60));
  assert.deepEqual(outside, [], "nothing readable is left below the app shell on any tab");
  assert.equal(d.querySelector("#quiz").textContent.trim(), "", "Quiz surface ships empty (no FAQ)");
  const order = [...d.querySelectorAll("main.center > section.surface")].map(s => s.id);
  assert.ok(order.indexOf("learn") > order.indexOf("feed") && order.indexOf("learn") < order.indexOf("quiz"), "Learn surface sits before Quiz");
  assert.ok(/learn-core\.min\.js/.test(indexHtml), "index.html loads learn-core");
}

/* ---- nav ----
   Expectation changed in the 2026-10-26 Mac + main combine (docs/combine-mac-main-2026-10-26.md): the Mac snapshot keeps
   its own Recall tab, so #recall opens Recall (tests/run-recall-test.mjs) instead of redirecting to Learn, and Recall sits
   between Feed and Learn. Was: boot("#recall") landing on #learn, nav Dashboard/Feed/Learn/Quiz/Write/About. */
const { dom, doc, errors } = await boot("#learn");
assert.equal(dom.window.location.hash, "#learn");
assert.deepEqual([...doc.querySelectorAll("#railNav a")].map(a => a.textContent.trim()), ["Dashboard", "Feed", "Recall", "Learn", "Quiz", "Write", "About"]);
assert.deepEqual([...doc.querySelectorAll("#tabbar a")].map(a => a.dataset.view), ["home", "feed", "recall", "learn", "quiz", "write", "about"]);
assert.equal(doc.body.dataset.view, "learn");
const topics = [...doc.querySelectorAll("#learn [data-topic]")].map(a => a.dataset.topic);
assert.equal(topics.length, family.rules.length, "every Family topic is listed");
assert.ok(topics.includes("fam-marriage-status"));

/* ---- teach view ---- */
await go(dom, "#learn/fam-marriage-status");
const learn = doc.querySelector("#learn");
assert.match(learn.querySelector(".learn-crumb").textContent, /Family Law\s*›\s*Marriage status/);
const articles = learn.querySelectorAll(".learn-item");
assert.equal(articles.length, 6);
const first = articles[0];
const heads = [...first.querySelectorAll("h4")].map(h => h.textContent);
assert.deepEqual(heads.slice(0, 3), ["Blackletter", "Elements, step by step", "How it works"]);
assert.ok(heads.includes("Traps"));
const bl = family.posts.find(p => p.id === "p-fam-marriage").cards.find(c => c.heading === "Blackletter").body;
assert.equal(first.querySelector(".learn-rule").textContent, bl, "teach view shows the bank's blackletter verbatim");
assert.equal(learn.querySelector("[data-learn-gate]").dataset.learnGate, "open");
assert.ok(learn.querySelector('[data-learn-gate="open"] a[href="#quiz/topic-fam-marriage-status"]'), "Quiz stays reachable before the gate");
// Pattern written with \s escapes so this file itself carries no banned wording (same convention as check-added-disclaimers.mjs).
assert.doesNotMatch(learn.textContent, /legal\s+advice|educational\s+(use|purposes)|for\s+study\s+only|consult\s+(an?\s+)?(attorney|lawyer)/i);

/* ---- recall: closed book, reveal, self-grade ---- */
const quizBefore = JSON.stringify(guestFamily(dom).quiz || {});
learn.querySelector("[data-learn-start]").click();
await wait(60);
assert.equal(dom.window.location.hash, "#learn/fam-marriage-status/recall");
let card = learn.querySelector(".qcard");
assert.equal(card.dataset.item, "p-fam-marriage");
assert.equal(card.dataset.mode, "rule", "first pass hides the whole rule");
assert.equal(learn.textContent.includes(bl.slice(10, 70)), false, "rule text stays hidden before Check");
assert.equal(learn.querySelector("[data-grade]"), null, "grades appear only after Check");
learn.querySelector("[data-recall-check]").click();
assert.equal(learn.querySelector(".model-answer").textContent, bl, "Check reveals the blackletter");
assert.match(learn.querySelector(".recall-yours").textContent, /recalled in your head/, "a blank answer counts as recalling in her head");
assert.deepEqual([...learn.querySelectorAll("[data-grade]")].map(b => b.dataset.grade), ["again", "hard", "good", "easy"]);
// QA F1 (HR19, 2026-10-18): after Check the Check button is really gone, a second Check does not re-run the reveal,
// and keyboard focus lands on Good instead of falling back to <body>.
{
  const checkBtn = learn.querySelector("[data-recall-check]");
  assert.equal(checkBtn.hidden, true, "Check is hidden after reveal");
  const css = doc.createElement("style");
  css.textContent = fs.readFileSync(path.join(root, "public", "styles.css"), "utf8");
  doc.head.appendChild(css);
  assert.equal(dom.window.getComputedStyle(checkBtn).display, "none", "styles.css keeps a hidden .btn hidden (.btn display must not beat [hidden])");
  const plain = doc.createElement("button"); plain.className = "btn"; learn.appendChild(plain);
  assert.notEqual(dom.window.getComputedStyle(plain).display, "none", "a visible .btn still shows (guards the computed-style check)");
  plain.remove(); css.remove();
  assert.equal(doc.activeElement, learn.querySelector('[data-grade="good"]'), "focus moves to Good after Check");
  const goodBefore = learn.querySelector('[data-grade="good"]');
  learn.querySelector("#recallAnswer").value = "typed after reveal";
  checkBtn.click();
  assert.equal(learn.querySelector('[data-grade="good"]'), goodBefore, "a second Check click does not rebuild the key");
  assert.match(learn.querySelector(".recall-yours").textContent, /recalled in your head/, "the revealed recall is unchanged by a second Check");
}
learn.querySelector('[data-grade="again"]').click();
await wait(60);
let saved = learnStore(dom)["p-fam-marriage"];
assert.equal(saved.last, "again");
assert.ok(saved.due > Date.now(), "Again schedules a short relearn");
card = learn.querySelector(".qcard");
assert.equal(card.dataset.item, "p-fam-marriage-2", "a missed rule goes to the back of the pass");

/* hide-one-element mode */
learn.querySelector('[data-learn-mode="element"]').click();
await wait(20);
card = learn.querySelector(".qcard");
assert.equal(card.dataset.mode, "element");
const blank = learn.querySelector(".learn-blank");
assert.ok(blank, "one element is hidden");
assert.equal(learn.querySelectorAll(".learn-cloze li").length, 3);
learn.querySelector("#recallAnswer").value = "Valid where celebrated, valid everywhere.";
learn.querySelector("[data-recall-check]").click();
assert.ok(blank.classList.contains("is-revealed"), "Check reveals the hidden element");
assert.match(learn.querySelector(".recall-yours").textContent, /Valid where celebrated/);
learn.querySelector('[data-grade="good"]').click();
await wait(60);

/* finish the pass: Good on every remaining card (including the requeued first one) */
for (let i = 0; i < 10 && learn.querySelector("[data-recall-check]"); i++) {
  learn.querySelector("[data-recall-check]").click();
  learn.querySelector('[data-grade="good"]').click();
  await wait(40);
}
assert.equal(dom.window.location.hash, "#learn/fam-marriage-status", "an empty queue returns to the topic");
const ls = learnStore(dom);
assert.equal(Object.keys(ls).length, 6, "SRS state per rule in localStorage");
assert.ok(Object.values(ls).every(c => c.last === "good" && c.due > Date.now()));
assert.equal(ls["p-fam-marriage"].views, 2, "first rule was seen twice (Again then Good)");
assert.equal(JSON.stringify(guestFamily(dom).quiz || {}), quizBefore, "Learn grades never touch quiz progress");

/* ---- gate ---- */
const gate = learn.querySelector('[data-learn-gate="ready"]');
assert.ok(gate, "all six recalled opens Ready for quiz");
assert.match(gate.textContent, /Ready for quiz/);
assert.match(gate.textContent, /All 6 rules in Marriage status recalled/);
await go(dom, "#learn");
assert.match(doc.querySelector('#learn [data-topic="fam-marriage-status"]').textContent, /Ready for quiz/);
await go(dom, "#learn/fam-marriage-status");
doc.querySelector('#learn [data-learn-gate="ready"] [data-learn-quiz]').click();
await wait(60);

/* ---- topic-filtered quiz ---- */
assert.equal(doc.body.dataset.view, "quiz");
const quiz = doc.querySelector("#quiz");
assert.match(quiz.querySelector(".quiz-topic-chip").textContent, /Topic:\s*Marriage status/);
const rulesOnTopic = new Set(family.quiz.filter(q => q.ruleId === "fam-marriage-status").map(q => q.id));
const pool = dom.window.eval("quizPool().map(q => q.id)");
assert.ok(pool.length > 0 && pool.every(id => rulesOnTopic.has(id)), "filtered pool holds only Marriage status prompts");
assert.equal(pool.length, rulesOnTopic.size);
assert.equal(quiz.querySelector(".qchip").textContent, "Marriage status");

/* clearing the filter restores the full pool */
await go(dom, "#quiz/all");
assert.equal(quiz.querySelector(".quiz-topic-chip"), null);
assert.equal(dom.window.eval("quizPool().length"), family.quiz.length);
assert.deepEqual(errors, [], "no script errors");
dom.window.close();

/* ---- Quiz works with no Learn progress at all ---- */
{
  const fresh = await boot("#quiz");
  assert.equal(fresh.doc.body.dataset.view, "quiz");
  assert.ok(fresh.doc.querySelector("#quiz .qcard"), "Quiz renders without passing the gate");
  assert.equal(fresh.doc.querySelector("#quiz .quiz-topic-chip"), null);
  assert.equal(fresh.dom.window.localStorage.getItem("lds.learn.v1"), null);
  await go(fresh.dom, "#about");
  assert.equal(fresh.doc.body.dataset.view, "about");
  assert.equal(fresh.doc.querySelector("#about").hidden, false);
  assert.equal(fresh.doc.querySelector("#quiz").hidden, true);
  assert.equal(fresh.doc.querySelectorAll("#about h3").length, 6);
  assert.ok(fresh.doc.querySelector('#railNav a[data-view="about"]').classList.contains("active"));
  assert.deepEqual(fresh.errors, []);
  fresh.dom.window.close();
}
/* ---- a filled topic (no rule card in the bank) teaches its bank sentences ---- */
{
  const pr = await boot("#learn/third-party", "pr");
  const filled = filledFixture.subjects.pr["third-party"];
  const L = pr.doc.querySelector("#learn");
  assert.equal(L.querySelectorAll(".learn-item").length, 1);
  assert.equal(L.querySelector(".learn-item h4").textContent, "Rule");
  assert.equal(L.querySelector(".learn-rule").textContent, filled.sentences.map(x => x.text).join(" "));
  assert.deepEqual([...L.querySelectorAll(".learn-steps li")].map(li => li.textContent), filled.sentences.map(x => x.text));
  await go(pr.dom, "#learn");
  const missing = pr.doc.querySelector("#learn .learn-missing");
  assert.equal(missing && missing.textContent.trim(), "No rule text in the bank yet for: MR 6.4.", "only the left-empty topic is listed as missing");
  assert.equal(pr.doc.querySelectorAll('#learn [data-topic="third-party"]').length, 1);
  assert.deepEqual(pr.errors, []);
  pr.dom.window.close();
}
console.log("learn view ok");
