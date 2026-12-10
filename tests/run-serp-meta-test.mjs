#!/usr/bin/env node
/**
 * Assert shipped index.html SERP pack: title, meta, OG, single H1, FAQ h2 + 6 h3s.
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const html = fs.readFileSync(path.join(root, "public", "index.html"), "utf8");

const TAB_TITLE = "Legaldoomscrolling"; // browser tab name stays the brand (see run-feed-launch)
const TITLE = "Free Bar Exam Practice, No Sign-Up: Rule Feed, Quizzes & Spaced Review | Legaldoomscrolling";
const META =
  "Free bar exam practice, no sign-up: swipe rules, take MBE-style quizzes, get FSRS spaced review, and practice IRAC and MPT essays with AI feedback.";
const H1 = "Bar exam study feed: swipe, quiz, and spaced review";
const FAQ_QS = [
  "What is a bar exam study feed?",
  "How does Legaldoomscrolling use FSRS for bar exam review?",
  "Is Legaldoomscrolling an MBE quiz app?",
  "Can I swipe through bar exam flashcards like social media?",
  "How is a study feed different from endless outline PDFs?",
  "Is this for law school quizzes or only the bar?",
];

function fail(msg) {
  console.error("FAIL:", msg);
  process.exit(1);
}

function attrContent(name, attr = "content") {
  // name may be property= or name=
  const re = new RegExp(
    `<meta\\s+(?:property|name)="${name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}"\\s+${attr}="([^"]*)"`,
    "i"
  );
  const m = html.match(re);
  if (!m) fail(`missing meta ${name}`);
  return m[1];
}

const titleM = html.match(/<title>([^<]*)<\/title>/i);
if (!titleM) fail("missing <title>");
if (titleM[1] !== TAB_TITLE) fail(`tab title mismatch: ${titleM[1]}`);

const desc = attrContent("description");
if (desc !== META) fail(`meta description mismatch:\n  got: ${desc}\n  want: ${META}`);

const ogTitle = attrContent("og:title");
if (ogTitle !== TITLE) fail(`og:title mismatch:\n  got: ${ogTitle}\n  want: ${TITLE}`);

const ogDesc = attrContent("og:description");
if (ogDesc !== META) fail(`og:description mismatch:\n  got: ${ogDesc}\n  want: ${META}`);

const twTitle = attrContent("twitter:title");
if (twTitle !== TITLE) fail(`twitter:title mismatch:\n  got: ${twTitle}\n  want: ${TITLE}`);

const twDesc = attrContent("twitter:description");
if (twDesc !== META) fail(`twitter:description mismatch:\n  got: ${twDesc}\n  want: ${META}`);

const h1s = [...html.matchAll(/<h1[^>]*>([\s\S]*?)<\/h1>/gi)];
if (h1s.length !== 1) fail(`expected exactly one <h1>, got ${h1s.length}`);
const h1Text = h1s[0][1].replace(/<[^>]+>/g, "").trim();
if (h1Text !== H1) fail(`h1 text mismatch:\n  got: ${h1Text}\n  want: ${H1}`);
if (/display\s*:\s*none|sr-only/i.test(h1s[0][0])) fail("h1 must be visible (no display:none / sr-only)");

if (!/<h2[^>]*>\s*FAQ\s*<\/h2>/i.test(html)) fail("missing <h2>FAQ</h2>");

const landing = html.match(/<section class="seo-landing">([\s\S]*?)<\/section>/i);
if (!landing || !landing[1].includes("needs no sign-up")) fail("landing section must say it needs no sign-up");

const h3s = [...html.matchAll(/<h3[^>]*>([\s\S]*?)<\/h3>/gi)].map((m) =>
  m[1].replace(/<[^>]+>/g, "").trim()
);
for (const q of FAQ_QS) {
  if (!h3s.includes(q)) fail(`missing FAQ h3: ${q}`);
}
if (h3s.filter((t) => FAQ_QS.includes(t)).length !== 6) {
  fail(`expected 6 FAQ h3 questions, matched ${h3s.filter((t) => FAQ_QS.includes(t)).length}`);
}

if (!/class="seo-landing"/.test(html)) fail("missing section.seo-landing");
if (/NEEDS [A-Z]+ VERIFY/i.test(html)) fail("editorial VERIFY notes must not ship in HTML");

// 2026-10-13: no "not legal advice" / consult-a-lawyer / attorney-review disclaimers on the shipped page.
const REVIEW_DISCLAIMER = /not legal advice|legal advice|consult (an? |your )?(attorney|lawyer)|attorney[- ]review|lawyer review/i;
const hit = html.match(REVIEW_DISCLAIMER);
if (hit) fail(`index.html still has a review disclaimer: "${hit[0]}"`);

console.log("ok: SERP meta pack (title, meta, og, twitter, 1 h1, FAQ h2 + 6 h3)");
