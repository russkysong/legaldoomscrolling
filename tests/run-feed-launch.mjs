#!/usr/bin/env node
/**
 * Headless feed smoke test — real index.html served over HTTP.
 * Asserts against shipped subject JSON, not order-dependent array slicing (v15).
 */
import http from "http";
import { execFileSync } from "child_process";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";
import { chromium } from "playwright";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(__dirname, "..");
// Ephemeral port — avoids clashing with whatever already holds 8765 on the machine.
const PORT = 0;

const newAvatarSets = JSON.parse(
  fs.readFileSync(path.join(__dirname, "new-persona-avatars.json"), "utf8")
);

function loadSubject(rel) {
  return JSON.parse(fs.readFileSync(path.join(root, "public", rel), "utf8"));
}

function castHandlesFromDb(db) {
  const used = new Set();
  db.posts.forEach(p => {
    used.add(p.authorId);
    (p.comments || []).forEach(c => used.add(c.authorId));
  });
  return db.personas.filter(p => used.has(p.id)).map(p => `@${p.handle}`);
}

function newHandlesFromDb(db, avatarList) {
  const avatars = new Set(avatarList);
  return db.personas
    .filter(p => avatars.has(p.avatar?.src))
    .map(p => `@${p.handle}`);
}

function requireCatalogSubject(id) {
  const row = catalog.subjects.find(s => s.id === id);
  if (!row) throw new Error(`subjects.json missing ${id}`);
  if (!row.file || !fs.existsSync(path.join(root, "public", row.file))) {
    throw new Error(`subjects.json ${id} file missing: ${row.file}`);
  }
  if (!row.unitLabel) throw new Error(`subjects.json ${id} missing unitLabel`);
  if ("shorts" in row) throw new Error(`subjects.json ${id} still has shorts flag`);
  return row;
}

const catalog = loadSubject("subjects.json");
const evidenceMeta = requireCatalogSubject("evidence");
const wteMeta = requireCatalogSubject("wte");
requireCatalogSubject("pr");
requireCatalogSubject("civpro");
const familyMeta = requireCatalogSubject("family");
requireCatalogSubject("mpt");
const evidenceBank = loadSubject("subjects/evidence.json");
const sampleTree = evidenceBank.meta?.version === "public-sample-v1";
if (!sampleTree && familyMeta.quizType !== "written") throw new Error("family must use written quizzes");
if (sampleTree && familyMeta.quizType === "written") throw new Error("public sample family must stay multiple choice");

function serve(dir) {
  return http.createServer((req, res) => {
    const url = req.url.split("?")[0];
    const file = path.join(dir, url === "/" ? "index.html" : url.replace(/^\//, ""));
    if (!file.startsWith(dir) || !fs.existsSync(file)) {
      res.writeHead(404); res.end(); return;
    }
    const ext = path.extname(file);
    const types = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".jpg": "image/jpeg", ".png": "image/png", ".svg": "image/svg+xml", ".webp": "image/webp" };
    res.writeHead(200, { "Content-Type": types[ext] || "application/octet-stream" });
    fs.createReadStream(file).pipe(res);
  });
}

async function assertNoShorts(page, specId) {
  const shortsNav = await page.locator('[data-view="shorts"]').count();
  if (shortsNav) throw new Error(`${specId}: Shorts nav should be gone`);
  const origin = new URL(page.url()).origin;
  await page.goto(`${origin}/#shorts`, { waitUntil: "networkidle" });
  const shortsNavAfter = await page.locator('[data-view="shorts"]').count();
  if (shortsNavAfter) throw new Error(`${specId}: Shorts nav should stay gone after #shorts`);
  const feedHidden = await page.locator("#feed").isHidden();
  const shortsEl = await page.locator("#shorts").count();
  const videoCount = await page.locator("video").count();
  if (feedHidden || shortsEl || videoCount) {
    throw new Error(`${specId}: #shorts should land on feed (feedHidden=${feedHidden}, shortsEl=${shortsEl}, videos=${videoCount})`);
  }
}

async function assertSubjectWorks(page, spec) {
  await page.locator(".acct-chip--rail").click();
  await page.waitForSelector(`#acctMenu.open [data-subj="${spec.id}"]`, { timeout: 10000 });
  await page.locator(`#acctMenu [data-subj="${spec.id}"]`).click();
  await page.waitForSelector(`.post[data-id^="${spec.postPrefix}"]`, { timeout: 20000 });

  const feed = await page.evaluate(unitPrefix => {
    const first = document.querySelector(".post");
    const chips = [...document.querySelectorAll("#unitChips button")].map(b => b.textContent.trim());
    const numbered = chips.filter(t => t !== "All");
    return {
      activeName: document.querySelector(".acct-chip--rail .acct-name")?.textContent,
      postCount: document.querySelectorAll(".post").length,
      firstId: first?.dataset.id || "",
      hasBody: !!(first?.querySelector(".body-slot .post-body")?.textContent?.trim()),
      swipeCards: first?.querySelectorAll(".thread-slot .thread-card").length || 0,
      hasQuizButton: !!first?.querySelector('[data-act="test"]'),
      chips,
      chipsUseUnitLabel: numbered.length > 0 && numbered.every(t => t.startsWith(unitPrefix)),
      imageMedia: document.querySelectorAll(".post-media--image, img.post-media-img").length,
      videoMedia: document.querySelectorAll(".post-media--video, video.post-media-video").length
    };
  }, spec.unitPrefix);

  if (feed.activeName !== spec.name) {
    throw new Error(`${spec.id}: expected account "${spec.name}", got "${feed.activeName}"`);
  }
  if (feed.postCount < 1 || !feed.firstId.startsWith(spec.postPrefix)) {
    throw new Error(`${spec.id}: first post did not render (${feed.firstId})`);
  }
  if (!feed.hasBody) throw new Error(`${spec.id}: first post has empty body`);
  const kind = await page.locator(".post").first().getAttribute("data-kind");
  if (!["snack", "diary", "microquiz", "drill"].includes(kind || "") && feed.swipeCards < 3) {
    throw new Error(`${spec.id}: expected swipe cards (or snack/diary/quiz), got ${feed.swipeCards} kind=${kind}`);
  }
  if (spec.id === "evidence") {
    if (await page.locator("#feed .post--microquiz, #feed .post--drill, #feed .post--teaser").count()) {
      throw new Error("evidence: practice promotions must not appear in Feed");
    }
    if (await page.locator("#sessionHud, #feedTabs [data-mode], .energy-pill").count()) throw new Error("evidence: removed feed chrome returned");
    if (await page.locator('#railNav [data-view="progress"], #tabbar [data-view="progress"]').count()) throw new Error("Progress should be hidden from navigation");
    // ...but it must stay findable: the Dashboard links to it.
    if (!/data-home-progress/.test(await (await fetch(new URL("app.min.js", page.url()).href)).text())) throw new Error("Dashboard must link to Progress");
    // Feed polish: compact chrome + social kinds present in seeds
    if (!(await page.locator(".post--compact").count())) throw new Error("evidence: compact card chrome missing");
  }
  if (!feed.hasQuizButton) throw new Error(`${spec.id}: Test me button missing`);
  if (feed.imageMedia || feed.videoMedia) {
    throw new Error(`${spec.id}: feed still renders image/video media`);
  }
  if (spec.namedChips) {
    for (const name of spec.namedChips) {
      if (!feed.chips.includes(name)) {
        throw new Error(`${spec.id}: unit chips ${JSON.stringify(feed.chips)} missing "${name}"`);
      }
    }
    for (const name of spec.hiddenChips || []) {
      if (feed.chips.includes(name)) {
        throw new Error(`${spec.id}: unit chips ${JSON.stringify(feed.chips)} should hide "${name}"`);
      }
    }
  } else if (!feed.chipsUseUnitLabel) {
    throw new Error(`${spec.id}: unit chips ${JSON.stringify(feed.chips)} missing prefix "${spec.unitPrefix}"`);
  }
  if (spec.barRevealChips) {
    await page.locator("#topicFilters > summary").click();
    await page.locator('#unitChips [data-bar="1"]').click();
    const barChips = await page.evaluate(() => [...document.querySelectorAll("#unitChips button")].map(b => b.textContent.trim()));
    for (const name of spec.barRevealChips) {
      if (!barChips.includes(name)) {
        throw new Error(`${spec.id}: Bar prep chips ${JSON.stringify(barChips)} missing "${name}"`);
      }
    }
    await page.locator('#unitChips [data-bar="0"]').click();
  }

  await page.locator('#railNav a[data-view="quiz"]').click();
  if (spec.written) {
    await page.waitForSelector("#quiz textarea", { timeout: 15000 });
    const quiz = await page.evaluate(() => ({
      visible: document.querySelector("#quiz") && !document.querySelector("#quiz").hidden,
      prompt: (document.querySelector("#quiz .stem")?.textContent || "").trim().length,
      facts: (document.querySelector("#quiz .written-facts")?.textContent || "").trim().length,
      options: document.querySelectorAll("#quiz .opt").length,
      textarea: !!document.querySelector("#quiz textarea")
    }));
    if (!quiz.visible) throw new Error(`${spec.id}: quiz view not shown`);
    if (!quiz.textarea) throw new Error(`${spec.id}: written quiz needs a textarea`);
    if (quiz.options) throw new Error(`${spec.id}: written quiz still has options`);
    if (quiz.prompt < 20 || quiz.facts < 40) throw new Error(`${spec.id}: written quiz missing facts/prompt`);
  } else {
    await page.waitForSelector("#quiz .qcard .stem", { timeout: 15000 });
    const quiz = await page.evaluate(() => ({
      visible: document.querySelector("#quiz") && !document.querySelector("#quiz").hidden,
      stemLen: (document.querySelector("#quiz .stem")?.textContent || "").trim().length,
      options: document.querySelectorAll("#quiz .opt").length
    }));
    if (!quiz.visible) throw new Error(`${spec.id}: quiz view not shown`);
    if (quiz.stemLen < 50) throw new Error(`${spec.id}: quiz stem missing`);
    if (quiz.options !== 4) throw new Error(`${spec.id}: quiz needs 4 options, got ${quiz.options}`);
  }
  await assertNoShorts(page, spec.id);
  console.log(`${spec.id.toUpperCase()} FEED/QUIZ OK`);
}

const db = loadSubject("subjects/pr.json");
const BODY_LIMIT = 280;
// expand.js only truncates past 1.5x the limit — pick a post that actually gets a See more
const longPost = db.posts.find(p => typeof p.body === "string" && p.body.length > BODY_LIMIT * 1.5);
if (!longPost) throw new Error("Fixture needs a post body longer than 1.5x BODY_LIMIT");
if (db.posts.some(p => p.media?.format === "image" || p.media?.format === "video")) {
  throw new Error("PR fixtures still include image or video posts");
}
const expectedCast = new Set(castHandlesFromDb(db));
const newHandles = newHandlesFromDb(db, newAvatarSets.pr);

// Serve the built site (index.html loads the minified assets, which only exist after a build).
const siteDir = fs.mkdtempSync(path.join(process.env.TMPDIR || "/tmp", "lds-site-"));
execFileSync(process.execPath, [path.join(root, "scripts/build/build-public.mjs"), siteDir], { stdio: "pipe" });
process.on("exit", () => fs.rmSync(siteDir, { recursive: true, force: true }));
const server = serve(siteDir);
await new Promise(r => server.listen(PORT, "127.0.0.1", r));
const base = `http://127.0.0.1:${server.address().port}`;

const browser = await chromium.launch();
const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
// Local HTTP gate uses http://127.0.0.1:<ephemeral-port>. Cloudflare Web Analytics
// (index.html beacon) then POSTs to cloudflareinsights.com/cdn-cgi/rum, which CORS-fails
// (ACAO is http://127.0.0.1 without port) and poisons console with net::ERR_FAILED.
// Stub analytics so this harness asserts product behavior, not third-party RUM.
await context.route(/https:\/\/(static\.)?cloudflareinsights\.com\/.*/, async route => {
  if (route.request().resourceType() === "script") {
    await route.fulfill({
      status: 200,
      contentType: "application/javascript",
      body: "export {};"
    });
    return;
  }
  await route.fulfill({ status: 204, body: "" });
});
const page = await context.newPage();
// Scrolling through the feed can open the existing session check-in.
await page.addLocatorHandler(page.locator("#sessionSheet"), async () => {
  await page.locator("#sessionSheet [data-sheet-close]").first().click();
});
// Direct feed links must keep navigation, even before entering via the welcome page.
{
  const direct = await context.newPage();
  for (const width of [1280, 764, 390]) {
    await direct.setViewportSize({ width, height: 900 });
    await direct.goto(`${base}/#feed`, { waitUntil: "networkidle" });
    await direct.waitForSelector("#feed .post");
    const nav = width >= 700 ? "#railNav" : "#tabbar";
    for (const view of ["home", "feed", "recall", "quiz", "write"]) {
      if (!await direct.locator(`${nav} [data-view="${view}"]`).isVisible()) {
        throw new Error(`Direct feed at ${width}px hides ${view} navigation`);
      }
    }
    const account = width >= 700 ? ".acct-chip--rail" : ".acct-chip--top";
    if (!await direct.locator(account).isVisible()) throw new Error(`Direct feed at ${width}px hides account switcher`);
    if (await direct.evaluate(() => document.documentElement.scrollWidth > innerWidth)) throw new Error(`Direct feed overflows at ${width}px`);
    await direct.locator(`${nav} [data-view="recall"]`).click();
    await direct.locator("#recall [data-recall-start]").click();
    await direct.locator("#recallAnswer").waitFor({ state: "visible" });
    if (await direct.locator("#recall .model-answer").count()) throw new Error("Recall reveals the key before Check");
    await direct.locator("#recall [data-recall-check]").click();
    if (await direct.locator("#recall [data-recall-check]").isVisible()) throw new Error("Recall Check remains visible after revealing the key");
    if (!await direct.locator("#recall .model-answer").isVisible()) throw new Error(`Recall key hidden after Check at ${width}px`);
    if (!await direct.locator("#recall [data-recall-got]").isDisabled()) throw new Error("Blank Recall cannot mark Got it");
    if (await direct.evaluate(() => document.documentElement.scrollWidth > innerWidth)) throw new Error(`Recall overflows at ${width}px`);
  }
  await direct.close();
  console.log("DIRECT FEED NAVIGATION OK");
}
const logs = [];
page.on("console", m => logs.push(`[${m.type()}] ${m.text()}`));
page.on("pageerror", e => logs.push(`[pageerror] ${e.message}`));

{
  await page.goto(base + "/", { waitUntil: "networkidle" });
  if (await page.title() !== "Legaldoomscrolling") throw new Error("Keep the browser tab name Legaldoomscrolling");
  await page.waitForSelector('#home .dash--home, [data-view="home"].active', { timeout: 15000 });
  const open = await page.evaluate(() => {
    const names = [...document.querySelectorAll("#home [data-subj]")].map(b => b.textContent);
    return {
      view: document.body.dataset.view,
      hash: location.hash,
      feedHidden: !!document.querySelector("#feed")?.hidden,
      homeHidden: !!document.querySelector("#home")?.hidden,
      hasPin: !!document.querySelector("#homePinInput, #home [data-home-pin], #home input[type=password]"),
      hasGuest: !!document.querySelector("#home [data-guest]"),
      guestLabel: document.querySelector("#home [data-guest]")?.textContent || "",
      subjectCount: names.length,
      homeHasCivpro: names.some(t => /Civil Procedure/i.test(t)),
      homeHasPr: names.some(t => /Professional Responsibility/i.test(t)),
      feedPosts: document.querySelectorAll("#feed .post").length
    };
  });
  if (open.view !== "home" || open.hash !== "#home") {
    throw new Error(`cold open should land on dashboard, got view=${open.view} hash=${open.hash}`);
  }
  if (open.homeHidden || !open.feedHidden) {
    throw new Error(`cold open should show home and hide feed (homeHidden=${open.homeHidden} feedHidden=${open.feedHidden})`);
  }
  if (!open.hasPin) throw new Error("first page must offer PIN unlock");
  if (!open.hasGuest || !/guest/i.test(open.guestLabel)) {
    throw new Error("first page must offer Continue as guest");
  }
  if (open.subjectCount || open.homeHasCivpro || open.homeHasPr) {
    throw new Error("first page must not list subjects before PIN or guest");
  }
  if (open.feedPosts) throw new Error("cold open must not dump into a subject feed");

  await page.locator("#home [data-guest]").click();
  await page.waitForSelector("#home [data-subj]", { timeout: 10000 });
  const afterGuest = await page.evaluate(() => {
    const names = [...document.querySelectorAll("#home [data-subj]")].map(b => b.textContent);
    return {
      view: document.body.dataset.view,
      hash: location.hash,
      feedHidden: !!document.querySelector("#feed")?.hidden,
      homeHasCivpro: names.some(t => /Civil Procedure/i.test(t)),
      homeHasPr: names.some(t => /Professional Responsibility/i.test(t)),
      feedPosts: document.querySelectorAll("#feed .post").length
    };
  });
  if (afterGuest.view !== "home" || afterGuest.hash !== "#home") {
    throw new Error(`guest should stay on dashboard, got view=${afterGuest.view} hash=${afterGuest.hash}`);
  }
  if (!afterGuest.feedHidden) throw new Error("guest login must not open the feed");
  if (!afterGuest.homeHasCivpro || !afterGuest.homeHasPr) {
    throw new Error("after guest, dashboard must list Civil Procedure and Professional Responsibility");
  }
  if (afterGuest.feedPosts) throw new Error("guest login must not dump into a subject feed");
  console.log("COLD OPEN DASHBOARD OK");
}

await page.goto(`${base}/#feed`, { waitUntil: "networkidle" });
await page.waitForSelector(".post", { timeout: 10000 });

// Deep-link a known long post so See more is deterministic (feed shuffle is random).
await page.goto(`${base}/#feed/post-${longPost.id}`, { waitUntil: "networkidle" });
await page.waitForSelector(`.post[data-id="${longPost.id}"] .see-more`, { timeout: 15000 });

const result = await page.evaluate((postId) => {
  const commentBtn = document.querySelector('[data-act="comment"]');
  const svgPath = commentBtn?.querySelector("svg path")?.getAttribute("d") || "";
  const castHandles = [...document.querySelectorAll("#sidePeople .row")].map(
    r => r.querySelector(".name")?.textContent || ""
  );
  const target = document.querySelector(`.post[data-id="${postId}"]`);
  const firstPost = document.querySelector(".post");
  const previewCmts = firstPost?.querySelectorAll(".reply-preview .cmt").length || 0;
  const viewReplies = !!firstPost?.querySelector(".view-replies");
  return {
    postCount: document.querySelectorAll(".post").length,
    hasBubble: /21 15a2 2 0 0 1-2 2H7l-4 4V5/.test(svgPath),
    hasFootnote: /M4 7h10/.test(svgPath),
    seeMoreCount: document.querySelectorAll(".see-more").length,
    hasSeeMore: !!target?.querySelector(".see-more"),
    previewCmts,
    viewReplies,
    hasShortsNav: [...document.querySelectorAll("[data-view]")].some(a => a.dataset.view === "shorts" || /shorts/i.test(a.textContent || "")),
    unitChipsForPr: document.querySelectorAll("#unitChips [data-unit]").length,
    imageMedia: document.querySelectorAll(".post-media--image, img.post-media-img").length,
    videoMedia: document.querySelectorAll("video, .post-media--video").length,
    longPostId: postId,
    castHandles
  };
}, longPost.id);

const errors = logs.filter(l => l.startsWith("[pageerror]") || l.includes("Failed to load"));
if (errors.length) throw new Error("Console errors: " + errors.join("; "));
if (result.postCount < 1) throw new Error("No posts rendered");
if (!result.hasBubble || result.hasFootnote) throw new Error("Comment icon is not speech-bubble");
if (!result.hasSeeMore) throw new Error("No .see-more on feed (expected long post)");
if (result.previewCmts < 1) throw new Error("Reply preview should show at least 1 comment");
if (!result.viewReplies) throw new Error("Expected Show replies link when more than 1 comment");
if (result.hasShortsNav) throw new Error("Shorts nav should be gone");
if (!result.castHandles.length) throw new Error("Cast should list personas");
const writeNav = await page.locator('[data-view="write"]').count();
if (!writeNav) throw new Error("Write nav missing");
if (result.imageMedia || result.videoMedia) throw new Error("Feed should not render image or video media");

await assertNoShorts(page, "pr");

const actualCast = new Set(result.castHandles);
const missing = [...expectedCast].filter(h => !actualCast.has(h));
if (missing.length) throw new Error("Cast missing personas: " + missing.join(", "));

const missingNew = newHandles.filter(h => !actualCast.has(h));
if (missingNew.length) throw new Error("New personas not in cast: " + missingNew.join(", "));

if (sampleTree) {
  await assertSubjectWorks(page, {
    id: "evidence",
    name: evidenceMeta.name,
    postPrefix: "p-sample-relevance",
    unitPrefix: evidenceMeta.unitLabel,
    namedChips: ["Course", "Bar prep", "All", "Relevance sample"],
  });
  await assertSubjectWorks(page, {
    id: "wte",
    name: wteMeta.name,
    postPrefix: "p-sample-execution",
    unitPrefix: wteMeta.unitLabel,
    namedChips: ["Course", "Bar prep", "All", "Wills, Trusts & Estates sample"],
  });
  await assertSubjectWorks(page, {
    id: "family",
    name: familyMeta.name,
    postPrefix: "p-sample-marriage",
    unitPrefix: familyMeta.unitLabel,
    namedChips: ["Course", "Bar prep", "All", "Family Law sample"],
    written: false
  });
} else {
  await assertSubjectWorks(page, {
    id: "evidence",
    name: evidenceMeta.name,
    postPrefix: "p-ev-",
    unitPrefix: evidenceMeta.unitLabel,
    namedChips: ["Course", "Bar prep", "All", "Trial mechanics", "Competence", "Experts", "Character", "Hearsay def", "Confrontation", "Hearsay exceptions", "Impeachment", "Privileges"],
    hiddenChips: ["Relevance", "Policy exclusions", "Authentication", "Presumptions", "Judicial notice"],
    barRevealChips: ["Relevance", "Policy exclusions", "Authentication", "Presumptions", "Judicial notice"]
  });
  await assertSubjectWorks(page, {
    id: "wte",
    name: wteMeta.name,
    postPrefix: "p-wte-",
    unitPrefix: wteMeta.unitLabel
  });
  await assertSubjectWorks(page, {
    id: "family",
    name: familyMeta.name,
    postPrefix: "p-fam-",
    unitPrefix: familyMeta.unitLabel,
    written: true
  });
}

const subjectErrors = logs.filter(l => l.startsWith("[pageerror]") || l.includes("Failed to load"));
if (subjectErrors.length) throw new Error("Console errors after subject switch: " + subjectErrors.join("; "));


// Dense Daily (Progress, not in-feed) + guest warm-up honesty / artificial cap (smoke)
{
  await page.goto(`${base}/#feed`, { waitUntil: "networkidle" });
  await page.waitForSelector(".post", { timeout: 10000 });
  const denseCta = await page.locator(".post--dense-cta, [data-kind=denseDaily], .dense-daily-card").count();
  if (denseCta) throw new Error("Dense Daily in-feed promo CTA must be absent on For You");
  const interruptions = "#feed .post--microquiz, #feed .post--drill, #feed .post--teaser, #feed .pin-theater, #feed .why-chips, #feed .calib-strip, #feed [data-act=dense], #sessionSheet";
  if (await page.locator(interruptions).count()) throw new Error("Feed must contain posts without practice promotions");
  await page.evaluate(() => { while (feedCursor < feedList.length) loadMore(); });
  if (await page.locator(interruptions).count()) throw new Error("Scrolling to the end must not inject practice promotions or a session sheet");
  if (/Daily goal|Drill|FINAL 3 WEEKS/i.test(await page.locator("#feed .terminus").innerText())) throw new Error("Feed end must not pressure users to practice");

  const reading = await page.evaluate(() => {
    const original = DB.posts[0];
    const body = "A complete rule with an important exception. ".repeat(15);
    const fixture = { ...original, hook: "A complete rule with an important exception.", body };
    const node = postNode(fixture);
    const expand = node.querySelector(".see-more");
    expand.click();
    return {
      duplicate: !!node.querySelector(".post-hook"),
      full: node.querySelector(".post-body").textContent === body.trim(),
      clamped: node.querySelector(".post-body").classList.contains("post-body--twoline"),
      noise: !!node.querySelector(".views, .gotit .n, .author-shelf"),
      author: !!node.querySelector(".author-link[data-act=shelf]")
    };
  });
  if (reading.duplicate || !reading.full || reading.clamped || reading.noise || !reading.author) throw new Error("Feed reading polish failed: " + JSON.stringify(reading));
  const gotIt = page.locator("#feed .gotit").first();
  const pressed = await gotIt.getAttribute("aria-pressed");
  await gotIt.click();
  if (await gotIt.getAttribute("aria-pressed") === pressed) throw new Error("Got it must toggle its accessible state");
  const feedSample = await page.locator("#feed .sample-banner--feed, #feed > .sample-banner").count();
  if (feedSample) throw new Error("Guest sample banner must not inject on For You feed");
  // Dense Daily enable via Progress panel (replaces old feed-CTA click)
  await page.goto(`${base}/#progress`, { waitUntil: "networkidle" });
  await page.waitForSelector(".dense-pack-panel", { timeout: 10000 });
  await page.locator(".dense-pack-panel [data-act=dense-on]").first().click();
  await page.waitForFunction(() => !!document.querySelector(".daily-goal-chip--dense, .dense-pack-panel [data-act=dense-pack]"));
  const denseOn = await page.evaluate(() => {
    const chip = document.querySelector(".daily-goal-chip--dense, .session-hud .hud-chip--dense");
    return !!(chip || document.querySelector(".dense-pack-panel [data-act=dense-pack], .dense-pack-panel [data-act=dense-off]"));
  });
  if (!denseOn) throw new Error("Enabling Dense Daily from Progress did not update dense chrome");
  await page.goto(`${base}/#quiz`, { waitUntil: "networkidle" });
  await page.waitForSelector("#quiz", { timeout: 10000 });
  const warm = await page.locator(".sample-banner").count();
  if (!warm) throw new Error("Guest free-sample warm-up banner missing on quiz");
  const warmText = await page.locator(".sample-banner").first().innerText();
  if (!/warm-up|Free sample/i.test(warmText)) throw new Error("Warm-up banner copy missing");
  if (!/\d+\/10|10 Q|capped/i.test(warmText)) throw new Error("Warm-up banner must show artificial 10-Q cap");
  if (await page.locator("[data-act=full-adaptive]").count()) {
    throw new Error("Guest must not get Continue into full adaptive bypass");
  }
  // Artificial cap: inject exhausted guest tallies and require Unlock PIN gate (no more stems)
  await page.evaluate(() => {
    const raw = sessionStorage.getItem("lds.guest");
    const store = raw ? JSON.parse(raw) : null;
    if (!store || !store.activeSubject) throw new Error("no guest store");
    const sub = store.subjects[store.activeSubject] || (store.subjects[store.activeSubject] = {});
    sub.quiz = Object.assign({ answered: {}, qseen: {}, lastModeByRule: {}, correctRuleIds: [], tally: {}, streak: 0, bestStreak: 0, totalCorrect: 0 }, sub.quiz || {});
    sub.quiz.totalAnswered = 10;
    sessionStorage.setItem("lds.guest", JSON.stringify(store));
  });
  // Full reload so boot/loadStore picks up exhausted guest tallies
  await page.goto(`${base}/#quiz`, { waitUntil: "networkidle" });
  await page.reload({ waitUntil: "networkidle" });
  await page.waitForSelector("#quiz .guest-cap-gate, #quiz .sample-banner--locked", { timeout: 15000 });
  const gated = await page.evaluate(() => {
    const quiz = document.querySelector("#quiz");
    return {
      gate: !!quiz.querySelector(".guest-cap-gate, .sample-banner--locked"),
      unlock: !!quiz.querySelector("[data-act=open-account]"),
      stem: !!quiz.querySelector(".stem, .written-facts"),
      opts: quiz.querySelectorAll(".opt, .mq-opt").length,
      copy: (quiz.querySelector(".sample-banner, .guest-cap-gate")?.innerText || "").slice(0, 240)
    };
  });
  if (!gated.gate) throw new Error("Exhausted guest must show warm-up complete / cap gate");
  if (!gated.unlock) throw new Error("Cap gate must route to Unlock PIN / full bank");
  if (gated.stem || gated.opts) throw new Error("Cap gate must not serve more quiz stems/options");
  if (!/Unlock PIN|full bank|Warm-up complete|sample finished/i.test(gated.copy)) {
    throw new Error("Cap gate copy missing unlock route: " + gated.copy);
  }

  // Drill-10 auto-advance + guest cap contracts (no click required on Next)
  const chainUi = await page.evaluate(async () => {
    const src = await fetch((document.querySelector('script[src*="app.min.js"], script[src*="app.js"]') || {}).src || "").then(r => r.text());
    return {
      hasAutoConst: /CHAIN_AUTO_MS\s*=\s*\d+/.test(src),
      hasAutoCopy: /Advancing automatically/.test(src),
      hasAutoMarker: /data-auto-chain/.test(src),
      noRequiredNext: !/data-chain-next>Next Drill-10/.test(src),
      hasGuestCap: /GUEST_WARMUP_CAP\s*=\s*10/.test(src),
      noFullAdaptiveBypass: !/data-act="full-adaptive"/.test(src)
    };
  });
  if (!chainUi.hasAutoConst || !chainUi.hasAutoCopy || !chainUi.hasAutoMarker) {
    throw new Error("Drill-10 auto-advance contract missing from app.js: " + JSON.stringify(chainUi));
  }
  if (!chainUi.noRequiredNext) throw new Error("Next Drill-10 click button should be removed from auto-advance path");
  if (!chainUi.hasGuestCap) throw new Error("GUEST_WARMUP_CAP=10 missing from app.js");
  if (!chainUi.noFullAdaptiveBypass) throw new Error("full-adaptive bypass must be removed for real guest cap");
  await page.goto(`${base}/#progress`, { waitUntil: "networkidle" });
  await page.waitForSelector(".dense-pack-panel", { timeout: 10000 });
  const panel = await page.locator(".dense-pack-panel").count();
  if (!panel) throw new Error("Progress Dense Daily panel missing");

}

// Every eligible post must survive pagination, and expansion must remove visual clipping.
const completeFeeds = await page.evaluate(async () => {
  const results = [];
  for (const subject of SUBJECTS) {
    await loadSubject(subject.id);
    S.feedTab = "forYou"; S.author = null; S.unit = null; S.block = null; S.barPrep = true;
    if (recallPool().length !== DB.rules.length) throw new Error(`${subject.id}: a rule has no Recall answer key`);
    location.hash = "#feed";
    route();
    renderFeed(true);
    while (feedCursor < feedList.length) loadMore();
    const nodes = [...document.querySelectorAll("#feed .post[data-id]")];
    const ids = new Set(nodes.map(node => node.dataset.id));
    const eligible = unitPosts();
    if (ids.size !== eligible.length || nodes.length !== eligible.length || eligible.some(p => !ids.has(p.id))) {
      throw new Error(`${subject.id}: pagination dropped or duplicated a post`);
    }
    for (const node of nodes) {
      const expand = node.querySelector(".body-slot .see-more");
      if (expand) expand.click();
      const body = node.querySelector(".body-slot .post-body");
      if (!body || body.textContent !== (byPost[node.dataset.id].body || "").trim()) {
        throw new Error(`${subject.id}/${node.dataset.id}: expanded body lost text`);
      }
      if (body.scrollHeight > body.clientHeight + 1) throw new Error(`${subject.id}/${node.dataset.id}: expanded body is clipped`);
    }
    results.push({ subject: subject.id, posts: ids.size });
  }
  return results;
});
console.log("COMPLETE FEEDS OK " + JSON.stringify(completeFeeds));

await page.screenshot({ path: process.env.SCRATCH_LAUNCH_PNG || path.join(__dirname, "launch-feed.png"), fullPage: false });

console.log("LAUNCH FEED OK");
console.log(JSON.stringify({
  ...result,
  expectedCastCount: expectedCast.size,
  newHandlesExpected: newHandles,
  newHandlesInCast: newHandles.filter(h => actualCast.has(h))
}, null, 2));
console.log("CONSOLE LOG:");
console.log(logs.join("\n") || "(none)");

await browser.close();
server.close();
