#!/usr/bin/env node
/**
 * Structural + Playwright smoke checks for the CivPro Unit 6 offline export.
 * Run from project root: node tests/run-unit6-export-test.mjs
 */
import fs from "fs";
import path from "path";
import { pathToFileURL, fileURLToPath } from "url";
import { chromium } from "playwright";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(__dirname, "..");
const exportPath = path.join(root, "exports", "civpro-unit-6-outline.html");
const civproPath = path.join(root, "public", "subjects", "civpro.json");

const expectedRuleIds = [
  "cp-initial-disclosures",
  "cp-interrogatories",
  "cp-depositions",
  "cp-production-admissions",
  "cp-physical-exam",
  "cp-compel-sanctions",
  "cp-26f-conference",
  "cp-esi-spoliation",
  "cp-deposition-use",
  "cp-summary-judgment",
  "cp-sj-burden",
  "cp-sj-timing",
  "cp-sj-materials",
  "cp-jmol-directed",
  "cp-jmol-renewed",
];

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

function parseEmbeddedData(html) {
  const match = html.match(/<script id="unit6-data" type="application\/json">([\s\S]*?)<\/script>/);
  assert(match, "missing unit6-data script");
  return JSON.parse(match[1]);
}

function rejectExternalResources(html) {
  assert(!/<script\s[^>]*src=/i.test(html), "external script src found");
  assert(!/<link\s[^>]*rel=["']stylesheet["']/i.test(html), "external stylesheet found");
  assert(!/<video\b/i.test(html), "video tag found");

  const attrUrls = [...html.matchAll(/\b(?:src|href)=["'](https?:\/\/[^"']+)["']/gi)].map((m) => m[1]);
  assert(attrUrls.length === 0, `runtime http(s) resource attributes found: ${attrUrls.join(", ")}`);
}

function structuralChecks() {
  assert(fs.existsSync(exportPath), `missing export: ${exportPath}`);
  const html = fs.readFileSync(exportPath, "utf8");
  assert(html.includes("<title>Civil Procedure — Unit 6 Outline</title>"), "exact title missing");
  assert(html.includes('data-view="feed"'), "Feed control missing");
  assert(html.includes('data-view="quiz"'), "Quiz control missing");
  assert(html.includes("Basic Tools of Discovery"), "Chapter 20 label missing");
  assert(html.includes("Dispositive Motions"), "Chapter 21 label missing");
  assert(html.includes("Judgment As a Matter of Law"), "Chapter 22 label missing");
  rejectExternalResources(html);

  const data = parseEmbeddedData(html);
  const ruleIds = data.rules.map((rule) => rule.id).sort();
  assert(
    JSON.stringify(ruleIds) === JSON.stringify([...expectedRuleIds].sort()),
    `embedded rule IDs mismatch: ${ruleIds.join(", ")}`
  );

  const db = JSON.parse(fs.readFileSync(civproPath, "utf8"));
  const sourceQuizCount = db.quiz.filter((q) => expectedRuleIds.includes(q.ruleId)).length;
  assert(data.quiz.length === sourceQuizCount, `quiz count ${data.quiz.length} != source ${sourceQuizCount}`);

  const ruleSet = new Set(ruleIds);
  for (const question of data.quiz) {
    assert(ruleSet.has(question.ruleId), `quiz ${question.id} links outside Unit 6`);
    assert(Array.isArray(question.options) && question.options.length === 4, `quiz ${question.id} needs four options`);
    assert(
      Number.isInteger(question.correct) && question.correct >= 0 && question.correct < 4,
      `quiz ${question.id} has invalid correct index`
    );
  }

  for (const post of data.posts) {
    assert(ruleSet.has(post.ruleId), `post ${post.id} links outside Unit 6`);
    assert(post.media?.format !== "image", `post ${post.id} still has image media`);
    assert(post.media?.format !== "video", `post ${post.id} still has video media`);
  }

  assert(!html.toLowerCase().includes("professional responsibility"), "PR content leaked into export");
  assert(!html.includes("data-view=\"shorts\""), "Shorts view present");
  assert(!html.includes("Save"), "Save control present");
  assert(!/localStorage/.test(html), "localStorage persistence present");

  console.log("structural checks passed");
  return html;
}

async function smokeChecks() {
  const fileUrl = pathToFileURL(exportPath).href;
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  const logs = [];
  page.on("console", (msg) => {
    if (msg.type() === "error") logs.push(`[console.error] ${msg.text()}`);
  });
  page.on("pageerror", (err) => logs.push(`[pageerror] ${err.message}`));

  await page.goto(fileUrl, { waitUntil: "domcontentloaded" });
  await page.waitForSelector(".post", { timeout: 10000 });

  const allCount = await page.locator(".post").count();
  assert(allCount > 0, "feed should render posts");

  await page.click('#chapter-filter [data-chapter="21"]');
  await page.waitForFunction(() => {
    const posts = [...document.querySelectorAll(".post")];
    return posts.length > 0 && posts.every((post) => post.getAttribute("data-chapter") === "21");
  });
  const filtered = await page.locator(".post").count();
  assert(filtered > 0 && filtered < allCount, "chapter 21 filter should narrow the feed");

  const expand = page.locator(".post-expand").first();
  if (await expand.count()) {
    await expand.click();
    await page.waitForSelector('.post-expand[aria-expanded="true"]');
  }

  await page.click('[data-view="quiz"]');
  await page.waitForSelector("#quiz-question", { timeout: 5000 });
  const firstQuestion = await page.locator("#quiz-question").textContent();
  assert(firstQuestion && firstQuestion.trim().length > 0, "quiz question missing");

  await page.locator("#quiz-options .quiz-option").first().click();
  await page.waitForSelector("#quiz-feedback:not([hidden])");
  await page.waitForSelector("#quiz-explanation:not([hidden])");
  await page.click("#quiz-next");
  await page.waitForFunction((prev) => {
    const next = document.getElementById("quiz-question")?.textContent || "";
    return next && next !== prev;
  }, firstQuestion);

  assert(logs.length === 0, `console/page errors: ${logs.join(" | ")}`);
  await browser.close();
  console.log("playwright smoke passed");
}

structuralChecks();
await smokeChecks();
console.log("UNIT 6 EXPORT TESTS PASSED");
