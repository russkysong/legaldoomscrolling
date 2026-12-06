#!/usr/bin/env node
/**
 * Text-only study cards: shipped media.js steps builder + live feed.
 */
import fs from "fs";
import os from "os";
import http from "http";
import { execFileSync } from "child_process";
import path from "path";
import { createRequire } from "module";
import { fileURLToPath } from "url";
import { JSDOM } from "jsdom";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(__dirname, "..");
const require = createRequire(import.meta.url);
const scratch = process.env.SCRATCH_DIR
  || path.join(os.tmpdir(), "lds-media-test");

function assert(cond, msg) {
  if (!cond) throw new Error(msg);
}

fs.mkdirSync(scratch, { recursive: true });

function load(rel) {
  return JSON.parse(fs.readFileSync(path.join(root, "public", rel), "utf8"));
}

function assertNoVisualMedia(db, label) {
  for (const p of db.posts) {
    const fmt = p.media?.format;
    assert(fmt !== "image" && fmt !== "video", `${label} post ${p.id} still has ${fmt} media`);
    for (const s of p.media?.steps || []) {
      assert(!s.src && !s.image, `${label} post ${p.id} step has image src`);
    }
    for (const c of p.cards || []) {
      assert(!c.src && !c.image, `${label} post ${p.id} card has image src`);
    }
  }
}

const db = load("subjects/civpro.json");
const pr = load("subjects/pr.json");
const sampleTree = db.meta?.version === "public-sample-v1";
const steps = db.posts.find(p => p.id === "img-diversity-steps")
  || db.posts.find(p => p.media?.format === "steps");
const textThread = db.posts.find(p => p.type === "thread" && p.cards && p.cards.length && !p.media);
const textSingle = db.posts.find(p => p.type === "single" && !p.media);

assertNoVisualMedia(db, "civpro");
assertNoVisualMedia(pr, "pr");
assert(steps && steps.media?.format === "steps" && steps.media.steps.length >= 2, "fixture steps post missing");
assert(textThread && textSingle, "need text-only single + thread for regression");

const prRuleUnit = Object.fromEntries(pr.rules.map(r => [r.id, r.unit]));
const prStepsPosts = pr.posts.filter(p => p.media?.format === "steps");
const prUnits = new Set(prStepsPosts.map(p => prRuleUnit[p.ruleId]));
const prTopics = new Set(prStepsPosts.map(p => p.topic));
const allPrTopics = new Set(pr.rules.map(r => r.topic).filter(Boolean));
const prSteps = prStepsPosts.find(p => p.media.steps?.length >= 2);
assert(prSteps, "PR needs a steps fixture");
if (!sampleTree) {
  assert(prStepsPosts.length > 3, `PR needs substantial steps coverage, got ${prStepsPosts.length}`);
  for (const u of [1, 2, 3, 4, 5, 6, 7]) assert(prUnits.has(u), `PR unit ${u} missing steps`);
  for (const t of allPrTopics) assert(prTopics.has(t), `PR topic ${t} missing steps`);
} else {
  assert(prStepsPosts.length >= 1, "sample PR needs at least one steps post");
  for (const t of allPrTopics) assert(prTopics.has(t), `sample PR topic "${t}" missing steps`);
}

const civRuleUnit = Object.fromEntries(db.rules.map(r => [r.id, r.unit]));
const civStepsPosts = db.posts.filter(p => p.media?.format === "steps");
const civUnits = new Set(civStepsPosts.map(p => civRuleUnit[p.ruleId]));
const civTopics = new Set(civStepsPosts.map(p => p.topic));
const allCivTopics = new Set(db.rules.map(r => r.topic).filter(Boolean));
if (!sampleTree) {
  assert(civStepsPosts.length > 3, `Civ Pro needs substantial steps, got ${civStepsPosts.length}`);
  for (const u of [1, 2, 3, 4, 5, 6, 7]) assert(civUnits.has(u), `Civ Pro unit ${u} missing steps`);
  for (const t of allCivTopics) assert(civTopics.has(t), `Civ Pro topic ${t} missing steps`);
} else {
  assert(civStepsPosts.length >= 1, "sample Civ Pro needs at least one steps post");
  for (const t of allCivTopics) assert(civTopics.has(t), `sample Civ Pro topic "${t}" missing steps`);
}

const mediaJs = fs.readFileSync(path.join(root, "public", "media.js"), "utf8");
assert(!/function videoShortNode/.test(mediaJs), "media.js still has videoShortNode");
assert(!/function singleImageNode/.test(mediaJs), "media.js still has singleImageNode");

const dom = new JSDOM("<!DOCTYPE html><html><body></body></html>");
global.document = dom.window.document;
const { attachExpandable } = require(path.join(root, "public", "expand.js"));
const { mediaStepsNode } = require(path.join(root, "public", "media.js"));

const stepsNode = mediaStepsNode(document, steps.media.steps, { attachExpandable, cardLimit: 200 });
assert(stepsNode.classList.contains("media-steps"), "steps wrapper class");
const cards = stepsNode.querySelectorAll(".thread-card.media-step");
assert(cards.length === steps.media.steps.length, "one card per step");
assert(stepsNode.querySelectorAll("img").length === 0, "step cards are text-only (no images)");
steps.media.steps.forEach((s, i) => {
  assert(cards[i].querySelector("h4")?.textContent === s.heading, `step ${i} heading`);
  assert(cards[i].textContent.includes(s.body.slice(0, 40)), `step ${i} body text present`);
});
assert(stepsNode.querySelectorAll(".dots i").length === steps.media.steps.length, "dots match steps");

const prStepsNode = mediaStepsNode(document, prSteps.media.steps, { attachExpandable, cardLimit: 200 });
assert(prStepsNode.querySelectorAll(".thread-card.media-step").length === prSteps.media.steps.length, "PR text step cards");
assert(prStepsNode.querySelectorAll("img").length === 0, "PR steps are text-only");

assert(textSingle.body && !textSingle.media, "text single has body, no media");
assert(textThread.cards?.length && !textThread.media, "text thread has cards, no media");

console.log("MEDIA UNIT OK");

function serve(dir) {
  return http.createServer((req, res) => {
    const url = req.url.split("?")[0];
    const file = path.join(dir, url === "/" ? "index.html" : url.replace(/^\//, ""));
    if (!file.startsWith(dir) || !fs.existsSync(file)) {
      res.writeHead(404); res.end(); return;
    }
    const ext = path.extname(file);
    const types = {
      ".html": "text/html", ".js": "text/javascript", ".css": "text/css",
      ".json": "application/json", ".jpg": "image/jpeg", ".png": "image/png",
      ".svg": "image/svg+xml", ".webp": "image/webp"
    };
    res.writeHead(200, { "Content-Type": types[ext] || "application/octet-stream" });
    fs.createReadStream(file).pipe(res);
  });
}

const logPath = path.join(scratch, "feed-media-launch.log");
const lines = [];
const log = s => { lines.push(s); console.log(s); };

async function runLaunch() {
  let chromium;
  try {
    ({ chromium } = await import("playwright"));
  } catch (e) {
    log("PLAYWRIGHT_IMPORT_FAIL " + e.message);
    fs.writeFileSync(logPath, lines.join("\n") + "\n");
    return false;
  }

  // index.html loads the minified assets, which only exist after a build
  const siteDir = fs.mkdtempSync(path.join(os.tmpdir(), "lds-site-"));
  execFileSync(process.execPath, [path.join(root, "scripts/build/build-public.mjs"), siteDir], { stdio: "pipe" });
  process.on("exit", () => fs.rmSync(siteDir, { recursive: true, force: true }));
  const server = serve(siteDir);
  await new Promise(r => server.listen(0, "127.0.0.1", r));
  const base = `http://127.0.0.1:${server.address().port}`;

  let browser;
  try {
    browser = await chromium.launch();
  } catch (e) {
    log("PLAYWRIGHT_LAUNCH_FAIL " + e.message);
    server.close();
    fs.writeFileSync(logPath, lines.join("\n") + "\n");
    return false;
  }

  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
    const logs = [];
    page.on("pageerror", e => logs.push(`[pageerror] ${e.message}`));

    await page.addInitScript(() => {
      sessionStorage.setItem("lds.guest", JSON.stringify({
        v: 2, activeSubject: "civpro", railCollapsed: false, subjects: { civpro: { gotIt: {}, saved: {}, seen: {}, feedTab: "forYou", author: null, quiz: { answered: {}, correctRuleIds: [], tally: {}, streak: 0, bestStreak: 0, totalAnswered: 0, totalCorrect: 0 } } }
      }));
    });
    await page.goto(`${base}/#feed`, { waitUntil: "networkidle" });
    await page.waitForSelector(".post", { timeout: 15000 });

    await page.evaluate(id => { location.hash = `#feed/post-${id}`; }, steps.id);
    await page.waitForSelector(`.post[data-id="${steps.id}"] .thread-slot .media-step h4`, { state: "attached", timeout: 20000 });

    const stepsResult = await page.evaluate((postId) => {
      const node = document.querySelector(`.post[data-id="${postId}"]`);
      const stepCards = [...(node?.querySelectorAll(".thread-slot .media-step") || [])];
      return {
        hasPost: !!node,
        hasLead: !!(node?.querySelector(".body-slot .post-body")?.textContent?.trim()),
        stepCount: stepCards.length,
        heading: stepCards[0]?.querySelector("h4")?.textContent || "",
        noImgs: (node?.querySelectorAll("img.step-img, .post-media--image, video").length || 0) === 0,
        shortsNav: [...document.querySelectorAll("[data-view]")].some(a => a.dataset.view === "shorts")
      };
    }, steps.id);

    assert(stepsResult.hasPost, "steps fixture post rendered");
    assert(stepsResult.hasLead, "steps post has lead body");
    assert(stepsResult.stepCount === steps.media.steps.length, "step card count");
    assert(stepsResult.noImgs, "step cards have no images or video");
    assert(stepsResult.heading === steps.media.steps[0].heading, "first step heading");
    assert(!stepsResult.shortsNav, "shorts nav should be gone");
    assert(!logs.some(l => l.startsWith("[pageerror]")), `page errors: ${logs.join("; ")}`);

    log(`LAUNCH OK steps=${JSON.stringify(stepsResult)}`);
  } finally {
    await browser.close();
    server.close();
  }
  return true;
}

const launched = await runLaunch();
if (!launched) log("FALLBACK: unit + static checks only (Playwright unavailable)");
fs.writeFileSync(logPath, lines.join("\n") + "\n");
console.log("ALL MEDIA TESTS PASSED");
console.log("log:", logPath);
