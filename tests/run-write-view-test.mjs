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
const mpt = load("subjects/mpt.json");
const catalog = load("subjects.json");
const files = {
  "subjects.json": catalog,
  "subjects/family.json": family,
  "subjects/mpt.json": mpt,
};
const sampleTree = family.meta?.version === "public-sample-v1";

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

function wait(ms) {
  return new Promise(r => setTimeout(r, ms));
}

async function bootWrite(activeSubject, fetchImpl) {
  const guest = {
    v: 2,
    activeSubject,
    railCollapsed: false,
    subjects: {
      [activeSubject]: {
        gotIt: {}, saved: {}, seen: {}, feedTab: "forYou", author: null, barPrep: false, block: null,
        quiz: { answered: {}, qseen: {}, lastModeByRule: {}, correctRuleIds: [], tally: {}, streak: 0, bestStreak: 0, totalAnswered: 0, totalCorrect: 0 }
      }
    }
  };
  const virtualConsole = new VirtualConsole();
  virtualConsole.sendTo(console, { omitJSDOMErrors: true });
  const dom = new JSDOM(pageHtml, {
    url: "https://legaldoomscrolling.test/#write",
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
      window.fetch = fetchImpl;
    }
  });
  dom.window.sessionStorage.setItem("lds.guest", JSON.stringify(guest));
  for (const name of ["quiz-picker.js", "expand.js", "media.js", "fsrs.umd.js", "fsrs-bridge.js", "app.js"]) {
    const script = dom.window.document.createElement("script");
    script.textContent = fs.readFileSync(path.join(root, "public", name), "utf8");
    dom.window.document.body.appendChild(script);
  }
  await wait(400);
  if (!dom.window.document.querySelector("#write textarea") && !dom.window.document.querySelector(".write-setup")) {
    await wait(800);
  }
  return dom;
}

const ready = await bootWrite("family", async (url) => {
  const pathname = String(url).replace(/^https:\/\/legaldoomscrolling\.test\//, "").split("?")[0];
  const data = files[pathname];
  if (!data) throw new Error("unexpected fetch " + pathname);
  return { ok: true, json: async () => data };
});
const readyWrite = ready.window.document.querySelector("#write");
if (sampleTree) {
  assert.match(readyWrite?.textContent || "", /Write is for essay subjects|Multiple-choice subjects stay on Quiz/i);
  ready.window.close();
  console.log("WRITE VIEW OK (public sample: no essay quizType)");
  process.exit(0);
}
assert.match(readyWrite?.textContent || "", /Workers AI|pre-written model/i);
assert.ok(readyWrite.querySelector(".write-picker--topics") || family.quiz.length <= 1, "Family Write should show topic chips, not a flat 88-prompt strip");
assert.ok(readyWrite.querySelector(".write-topic-nav") || family.quiz.length <= 1, "Family Write should navigate prompts within the active topic");
assert.ok(readyWrite.querySelector(".write-all-prompts") || family.quiz.length <= 1, "Family Write keeps full bank behind All prompts");
assert.match(readyWrite?.textContent || "", /All prompts/i);
assert.match(readyWrite?.textContent || "", /9 topics|topics/i);
assert.ok(readyWrite.querySelector(".write-heritage"), "Write keeps the IRAC practice line");
assert.equal(readyWrite.querySelector("a[href*=\"iraccoach\"]"), null, "Write must not link to iraccoach.pages.dev (taken down by the owner's order)");
assert.ok(readyWrite.querySelector("[data-write-reveal]"), "Write needs model-answer reveal");
assert.ok(readyWrite.querySelector(".write-actions"), "Write needs action row");
assert.equal(readyWrite.querySelector("[data-write-grade]")?.hidden, false, "Family Grade should be available without /status");
ready.window.close();

const gradeCalls = [];
const online = await bootWrite("family", async (url, init = {}) => {
  const raw = String(url);
  const pathname = raw.replace(/^https:\/\/legaldoomscrolling\.test\//, "").split("?")[0];
  if (pathname === "api/write-feedback" || pathname === "/api/write-feedback") {
    const body = JSON.parse(init.body || "{}");
    gradeCalls.push(body);
    return {
      ok: true,
      json: async () => ({
        summary: "Tighten the rule statement against the UPAA disclosure prong.",
        strengths: ["named the parties", "used the withheld schedule"],
        improvements: ["State the UPAA voluntariness / disclosure split as elements."],
        sections: {
          issue: { score: "Good", comment: "named the parties" },
          rule: { score: "Needs Work", comment: "state the UPAA split" },
          application: { score: "Good", comment: "used the withheld schedule" },
          conclusion: { score: "Good", comment: "one line" }
        },
        letter: "B"
      })
    };
  }
  const data = files[pathname];
  if (!data) throw new Error("unexpected fetch " + pathname);
  return { ok: true, json: async () => data };
});

const write = online.window.document.querySelector("#write");
assert.ok(write && !write.hidden, "Write surface should be visible");
assert.ok(write.querySelector("textarea"), "Write needs a textarea");
write.querySelector("textarea").value = "Issue: whether the agreement binds. Rule: voluntary and disclosed. Application: because the schedule was withheld. Conclusion: unenforceable.";
write.querySelector("[data-write-grade]").click();
await wait(400);
assert.equal(gradeCalls.length, 1);
assert.equal(gradeCalls[0].area, "Family Law");
assert.match(gradeCalls[0].answer, /withheld/);
assert.ok(gradeCalls[0].model && gradeCalls[0].model.length > 40, "must send pre-written model");
assert.match(write.textContent, /Tighten the rule statement/);
assert.match(write.textContent, /UPAA/);
assert.ok(write.querySelector(".write-feedback"), "graded Write should use write-feedback card");
assert.ok(write.querySelector(".grade-letter"), "graded Write should show letter badge");
assert.match(write.querySelector(".grade-letter")?.textContent || "", /B/);
assert.ok(write.querySelector(".irac-grid") || write.querySelector(".irac-row"), "graded Write should show IRAC sections");
const completeQuiz = JSON.parse(online.window.sessionStorage.getItem("lds.guest")).subjects.family.quiz;
assert.equal(completeQuiz.totalAnswered, 1, "complete grade should count toward progress");
assert.equal(completeQuiz.totalCorrect, 1);
online.window.close();

const mptCalls = [];
const mptDom = await bootWrite("mpt", async (url, init = {}) => {
  const pathname = String(url).replace(/^https:\/\/legaldoomscrolling\.test\//, "").split("?")[0];
  if (pathname === "api/write-feedback" || pathname === "/api/write-feedback") {
    const body = JSON.parse(init.body || "{}");
    mptCalls.push(body);
    return {
      ok: true,
      json: async () => ({
        summary: "Stay inside the Linden library.",
        strengths: ["Spotted the four-month clock"],
        improvements: ["Cite § 12-204 and Perez expressly"],
        sections: {
          task: { score: "Good", comment: "Answered modification power only." },
          library: { score: "Needs Work", comment: "Name the sections." },
          application: { score: "Good", comment: "Four months is not six." },
          conclusion: { score: "Good", comment: "Advise filing in Oak." }
        },
        letter: "B+"
      })
    };
  }
  const data = files[pathname];
  if (!data) throw new Error("unexpected fetch " + pathname);
  return { ok: true, json: async () => data };
});
const mptWrite = mptDom.window.document.querySelector("#write");
assert.ok(mptWrite.querySelector(".write-library"), "MPT Write needs the closed-universe library");
assert.match(mptWrite.textContent, /Workers AI/);
mptWrite.querySelector("textarea").value = "Linden lacks home-state jurisdiction because Noah has lived there only four months.";
mptWrite.querySelector("[data-write-grade]").click();
await wait(50);
assert.equal(mptCalls.length, 1);
assert.equal(mptCalls[0].area, "MPT");
assert.equal(mptCalls[0].kind, "mpt");
assert.match(mptCalls[0].answer, /four months/);
assert.ok(mptCalls[0].library && mptCalls[0].library.includes("12-201"), "must send closed-universe library");
assert.ok(mptCalls[0].model && mptCalls[0].model.length > 40, "must send pre-written model");
assert.match(mptWrite.textContent, /Stay inside the Linden library/);
assert.ok(mptWrite.querySelector(".grade-letter"), "MPT Write should show letter badge");
mptDom.window.close();

async function bootGrade(fetchImpl) {
  return bootWrite("family", async (url, init = {}) => {
    const pathname = String(url).replace(/^https:\/\/legaldoomscrolling.test\//, "").split("?")[0];
    if (pathname === "api/write-feedback" || pathname === "/api/write-feedback") {
      return fetchImpl(init);
    }
    const data = files[pathname];
    if (!data) throw new Error("unexpected fetch " + pathname);
    return { ok: true, json: async () => data };
  });
}

function guestFamilyQuiz(dom) {
  return JSON.parse(dom.window.sessionStorage.getItem("lds.guest")).subjects.family.quiz;
}

function progressSnapshot(quiz, qid, ruleId) {
  const tally = quiz.tally[ruleId] || {};
  return {
    totalAnswered: quiz.totalAnswered,
    totalCorrect: quiz.totalCorrect,
    streak: quiz.streak,
    bestStreak: quiz.bestStreak,
    qseen: quiz.qseen?.[qid] || 0,
    right: tally.right || 0,
    wrong: tally.wrong || 0,
    ruleStreak: tally.streak || 0,
    last: tally.last || null,
    due: tally.due ?? null,
    box: tally.box ?? null,
    fsrs: tally.fsrs || null,
  };
}

const familyPrompt = family.quiz[0];
const emptyProgress = {
  totalAnswered: 0,
  totalCorrect: 0,
  streak: 0,
  bestStreak: 0,
  qseen: 0,
  right: 0,
  wrong: 0,
  ruleStreak: 0,
  last: null,
  due: null,
  box: null,
  fsrs: null,
};

const COMPLETE_CLIENT = {
  summary: "Tighten the rule statement against the UPAA disclosure prong.",
  strengths: ["named the parties", "used the withheld schedule"],
  improvements: ["State the UPAA voluntariness / disclosure split as elements."],
  sections: {
    issue: { score: "Good", comment: "named the parties" },
    rule: { score: "Needs Work", comment: "state the UPAA split" },
    application: { score: "Good", comment: "used the withheld schedule" },
    conclusion: { score: "Good", comment: "one line" }
  },
  letter: "B"
};

const incompleteDom = await bootGrade(() => ({
  ok: true,
  json: async () => ({
    summary: "Looks fine.",
    letter: "B",
    strengths: [],
    improvements: [],
  }),
}));
const incompleteWrite = incompleteDom.window.document.querySelector("#write");
incompleteWrite.querySelector("textarea").value = "Issue: whether the agreement binds. Conclusion: unenforceable.";
incompleteWrite.querySelector("[data-write-grade]").click();
await wait(400);
const incompleteQuiz = guestFamilyQuiz(incompleteDom);
assert.equal(incompleteQuiz.totalAnswered, 0, "incomplete 200 must not update progress");
assert.equal(incompleteQuiz.totalCorrect, 0);
assert.doesNotMatch(incompleteWrite.querySelector(".grade-letter")?.textContent || "", /^B$/);
assert.match(incompleteWrite.textContent, /Incomplete feedback|Grade request failed/i);
incompleteDom.window.close();

const failedDom = await bootGrade(() => ({
  ok: false,
  status: 502,
  json: async () => ({
    error: "Incomplete feedback. Try again.",
    summary: "Could not parse model feedback. Try again.",
    letter: "B",
    strengths: [],
    improvements: [],
  }),
}));
const failedWrite = failedDom.window.document.querySelector("#write");
failedWrite.querySelector("textarea").value = "Issue: whether the agreement binds. Conclusion: unenforceable.";
failedWrite.querySelector("[data-write-grade]").click();
await wait(400);
const failedQuiz = guestFamilyQuiz(failedDom);
assert.equal(failedQuiz.totalAnswered, 0, "invalid 502 must not update progress");
assert.equal(failedQuiz.totalCorrect, 0);
assert.doesNotMatch(failedWrite.querySelector(".grade-letter")?.textContent || "", /^B$/);
assert.match(failedWrite.textContent, /Incomplete feedback|Grade request failed/i);
failedDom.window.close();

const failLetterDom = await bootGrade(() => ({
  ok: true,
  json: async () => ({
    summary: "The rule statement never named disclosure.",
    strengths: ["Named the parties"],
    improvements: ["State the UPAA split."],
    sections: {
      issue: { score: "Good", comment: "named the parties" },
      rule: { score: "Needs Work", comment: "state the UPAA split" },
      application: { score: "Needs Work", comment: "schedule is unused" },
      conclusion: { score: "Good", comment: "unenforceable" }
    },
    letter: "C"
  }),
}));
const failLetterWrite = failLetterDom.window.document.querySelector("#write");
failLetterWrite.querySelector("textarea").value = "Issue: whether the agreement binds. Conclusion: unenforceable.";
failLetterWrite.querySelector("[data-write-grade]").click();
await wait(400);
const failLetterQuiz = guestFamilyQuiz(failLetterDom);
assert.equal(failLetterQuiz.totalAnswered, 1, "complete failing letter still records progress");
assert.equal(failLetterQuiz.totalCorrect, 0);
assert.match(failLetterWrite.querySelector(".grade-letter")?.textContent || "", /C/);
failLetterDom.window.close();

async function gradeAndSnapshot(payload) {
  const dom = await bootGrade(() => ({
    ok: true,
    json: async () => payload,
  }));
  const surface = dom.window.document.querySelector("#write");
  surface.querySelector("textarea").value = "Issue: whether the agreement binds. Conclusion: unenforceable.";
  surface.querySelector("[data-write-grade]").click();
  await wait(400);
  const snap = progressSnapshot(guestFamilyQuiz(dom), familyPrompt.id, familyPrompt.ruleId);
  const text = surface.textContent || "";
  const letterText = surface.querySelector(".grade-letter")?.textContent || "";
  dom.window.close();
  return { snap, text, letterText };
}

const objectSummaryView = await gradeAndSnapshot({
  ...COMPLETE_CLIENT,
  summary: { text: "Tighten the rule statement against the UPAA disclosure prong." },
});
assert.deepEqual(objectSummaryView.snap, emptyProgress, "object summary must not update progress");
assert.doesNotMatch(objectSummaryView.letterText, /^B$/);
assert.match(objectSummaryView.text, /Incomplete feedback|Grade request failed/i);

const objectCommentView = await gradeAndSnapshot({
  ...COMPLETE_CLIENT,
  sections: {
    ...COMPLETE_CLIENT.sections,
    application: { score: "Good", comment: { text: "used the withheld schedule" } },
  },
});
assert.deepEqual(objectCommentView.snap, emptyProgress, "object comment must not update progress");
assert.doesNotMatch(objectCommentView.letterText, /^B$/);

const malformedListView = await gradeAndSnapshot({
  ...COMPLETE_CLIENT,
  strengths: "malformed list",
  improvements: "also malformed",
});
assert.deepEqual(malformedListView.snap, emptyProgress, "malformed lists must not update progress");
assert.doesNotMatch(malformedListView.letterText, /^B$/);
assert.match(malformedListView.text, /Incomplete feedback|Grade request failed/i);

const writeApi = fs.readFileSync(path.join(root, "functions/api/write-feedback.js"), "utf8");
assert.doesNotMatch(writeApi, /EXTRACTED STUDENT REASONING/);
assert.doesNotMatch(writeApi, /2026-09-12-g7/);
assert.match(writeApi, /prompt, facts, model, answer/);
assert.doesNotMatch(writeApi, /acceptable_alternatives/);

console.log("WRITE VIEW OK");
