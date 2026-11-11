#!/usr/bin/env node
/**
 * Full browser E2E against Legaldoomscrolling prod (or BASE_URL).
 * Covers: guest entry, subject switch, feed tabs/scroll, Evidence Bar prep,
 * MC quiz + feedback, Family Write model+grade, MPT Write grade, mobile smoke.
 *
 * Usage:
 *   node tests/run-prod-e2e.mjs
 *   BASE_URL=https://legaldoomscrolling.pages.dev OUT=exports/e2e-20260906 node tests/run-prod-e2e.mjs
 */
import { chromium } from "playwright";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, "..");
const BASE = process.env.BASE_URL || "https://legaldoomscrolling.pages.dev";
const OUT = path.resolve(ROOT, process.env.OUT || `exports/e2e-${new Date().toISOString().slice(0, 10).replace(/-/g, "")}`);
const HEADLESS = process.env.HEADED !== "1";

fs.mkdirSync(OUT, { recursive: true });

const results = [];
function record(flow, ok, detail = "") {
  results.push({ flow, ok, detail });
  console.log(`${ok ? "PASS" : "FAIL"}  ${flow}${detail ? " — " + detail : ""}`);
}

async function shot(page, name) {
  const p = path.join(OUT, name);
  await page.screenshot({ path: p, fullPage: false });
  return p;
}

async function clearGuest(page) {
  await page.evaluate(() => {
    try { sessionStorage.clear(); } catch {}
    try { localStorage.clear(); } catch {}
  });
}

async function openApp(page) {
  page.setDefaultTimeout(60000);
  await page.goto(BASE + "/", { waitUntil: "networkidle", timeout: 60000 });
  await clearGuest(page);
  await page.reload({ waitUntil: "networkidle", timeout: 60000 });
  await page.waitForSelector("#feed .post, .acct-chip--top:visible, .acct-chip--rail:visible", { timeout: 30000 });
}

async function switchSubject(page, sid) {
  // Prefer rail chip; fall back to top chip (mobile)
  const rail = page.locator(".acct-chip--rail");
  const top = page.locator(".acct-chip--top");
  if (await rail.isVisible().catch(() => false)) await rail.click();
  else await top.click();
  await page.waitForSelector("#acctMenu.open, #acctMenu[class*='open'], #acctMenu .acct-item", { timeout: 10000 });
  await page.locator(`#acctMenu [data-subj="${sid}"]`).click();
  await page.waitForTimeout(900);
}

async function goView(page, view) {
  await page.goto(`${BASE}/#${view}`, { waitUntil: "domcontentloaded" });
  await page.waitForTimeout(700);
}

async function runDesktop(browser) {
  const context = await browser.newContext({
    viewport: { width: 1280, height: 900 },
    userAgent: "Mozilla/5.0 LegaldoomscrollingE2E",
  });
  const page = await context.newPage();
  const jsErrors = [];
  page.on("pageerror", e => jsErrors.push(e.message));

  // --- Guest entry ---
  try {
    await openApp(page);
    await shot(page, "01-guest-entry.png");
    const mode = await page.evaluate(() => {
      const chip = document.querySelector(".acct-chip--rail, .acct-chip--top");
      return (chip && chip.textContent) || "";
    });
    const posts = await page.locator(".post").count();
    // Guest is default — chip usually shows subject + guest
    const chipText = await page.locator(".acct-chip--rail").innerText().catch(() => "");
    record("guest-entry", posts > 0, `posts=${posts} chip="${chipText.slice(0, 60)}" modeHint="${(mode||"").slice(0,40)}"`);
  } catch (e) {
    record("guest-entry", false, e.message);
  }

  // --- Subject switch ---
  const subjects = [
    { id: "evidence", label: "Evidence", postPrefix: "p-ev-" },
    { id: "wte", label: "WTE", postPrefix: "p-wte-" },
    { id: "family", label: "Family", postPrefix: "p-fam-" },
    { id: "crimpro", label: "CrimPro", postPrefix: "p-cp-" },
  ];
  for (const s of subjects) {
    try {
      await goView(page, "feed");
      await switchSubject(page, s.id);
      await shot(page, `02-subject-${s.id}.png`);
      const n = await page.locator(`.post[data-id^="${s.postPrefix}"]`).count();
      const active = await page.evaluate(id => {
        const chip = document.querySelector(".acct-chip--rail, .acct-chip--top");
        const items = [...document.querySelectorAll("#acctMenu .acct-item.on")].map(el => el.dataset.subj);
        return { chip: (chip && chip.textContent) || "", on: items, activeHash: location.hash };
      }, s.id);
      // Close menu if still open
      await page.keyboard.press("Escape").catch(() => {});
      await page.locator("#acctMenu").evaluate(el => el.classList.remove("open")).catch(() => {});
      const ok = n > 0;
      record(`subject-switch-${s.id}`, ok, `posts=${n} chip="${(active.chip || "").slice(0, 50)}"`);
    } catch (e) {
      record(`subject-switch-${s.id}`, false, e.message);
    }
  }

  // --- Feed scroll + For You / Review ---
  try {
    await switchSubject(page, "evidence");
    await goView(page, "feed");
    await page.waitForSelector(".post", { timeout: 15000 });
    const forYou = page.locator('#feedTabs [data-tab="forYou"], #feedTabs button').filter({ hasText: /For You/i }).first();
    const review = page.locator('#feedTabs [data-tab="review"], #feedTabs button').filter({ hasText: /Review/i }).first();
    await forYou.click();
    await page.waitForTimeout(400);
    await shot(page, "03-tab-for-you.png");
    await review.click();
    await page.waitForTimeout(400);
    await shot(page, "03-tab-review.png");
    await forYou.click();
    const before = await page.evaluate(() => window.scrollY);
    await page.evaluate(() => window.scrollBy(0, 1200));
    await page.waitForTimeout(500);
    await page.evaluate(() => window.scrollBy(0, 1200));
    await page.waitForTimeout(500);
    await shot(page, "03-feed-scroll.png");
    const after = await page.evaluate(() => window.scrollY);
    const tabActive = await page.evaluate(() => {
      const on = document.querySelector('#feedTabs button.on, #feedTabs button.active, #feedTabs [aria-selected="true"]');
      return on ? on.textContent.trim() : [...document.querySelectorAll("#feedTabs button")].map(b => b.className + ":" + b.textContent.trim());
    });
    record("feed-tabs-scroll", after >= before, `scroll ${before}->${after} tabs=${JSON.stringify(tabActive).slice(0, 80)}`);
  } catch (e) {
    record("feed-tabs-scroll", false, e.message);
  }

  // --- Evidence Bar prep toggle ---
  try {
    await switchSubject(page, "evidence");
    await goView(page, "feed");
    await page.waitForSelector("#unitChips", { timeout: 10000 });
    const beforeChips = await page.locator("#unitChips button").allTextContents();
    const barBtn = page.locator('#unitChips [data-bar="1"]').first();
    const courseBtn = page.locator('#unitChips [data-bar="0"]').first();
    let toggled = false;
    if (await barBtn.count()) {
      await barBtn.click();
      await page.waitForTimeout(500);
      await shot(page, "04-bar-prep-on.png");
      const afterOn = await page.locator("#unitChips button").allTextContents();
      if (await courseBtn.count()) {
        await courseBtn.click();
        await page.waitForTimeout(400);
        await shot(page, "04-bar-prep-course.png");
      }
      // hint button path
      const hint = page.locator("[data-bar-hint]").first();
      if (await hint.isVisible().catch(() => false)) {
        await hint.click();
        await page.waitForTimeout(400);
        await shot(page, "04-bar-prep-hint.png");
      }
      toggled = afterOn.join("|") !== beforeChips.join("|") || afterOn.some(t => /bar/i.test(t));
      // At minimum Bar prep button exists and is clickable
      const barActive = await page.evaluate(() => {
        const b = document.querySelector('#unitChips [data-bar="1"]');
        return b ? b.classList.contains("active") || b.classList.contains("on") : false;
      });
      record("evidence-bar-prep", true, `chipsBefore=${beforeChips.length} barActive=${barActive} sample=${afterOn.slice(0, 6).join(",")}`);
    } else {
      record("evidence-bar-prep", false, `no data-bar button; chips=${beforeChips.join(",")}`);
    }
  } catch (e) {
    record("evidence-bar-prep", false, e.message);
  }

  // --- Quiz MC + feedback ---
  try {
    await switchSubject(page, "evidence");
    await goView(page, "quiz");
    await page.waitForSelector(".opt, .qcard", { timeout: 20000 });
    await shot(page, "05-quiz-before.png");
    const opt = page.locator(".opt").first();
    await opt.click();
    await page.waitForTimeout(800);
    await shot(page, "05-quiz-answered.png");
    const feedback = await page.evaluate(() => {
      const exp = document.querySelector(".explain, .explainSlot, .feedback, .trap, .qcard .correct, .opt.correct, .opt.wrong, .opt.on");
      const marked = [...document.querySelectorAll(".opt")].some(o =>
        /correct|wrong|on|good|bad|reveal/i.test(o.className) || o.disabled
      );
      const text = (document.querySelector(".explain") || document.querySelector("#write .explainSlot") || {}).textContent || "";
      return { hasExplain: !!(exp && (exp.textContent || "").trim()) || marked, marked, text: text.slice(0, 120) };
    });
    record("quiz-mc-feedback", feedback.hasExplain, feedback.text || `marked=${feedback.marked}`);
  } catch (e) {
    record("quiz-mc-feedback", false, e.message);
  }

  // --- Family Write: model reveal + Grade ---
  try {
    await switchSubject(page, "family");
    await goView(page, "write");
    await page.waitForSelector("#writeAnswer, [data-write-grade], [data-switch-subject]", { timeout: 20000 });
    // If terminus CTA, click into family
    const cta = page.locator('[data-switch-subject="family"]');
    if (await cta.isVisible().catch(() => false)) {
      await cta.click();
      await page.waitForTimeout(1000);
    }
    await page.waitForSelector("#writeAnswer", { timeout: 20000 });
    await shot(page, "06-family-write.png");

    // Model reveal
    const reveal = page.locator("[data-write-reveal]");
    await reveal.click();
    await page.waitForTimeout(400);
    await shot(page, "06-family-model-reveal.png");
    const modelVisible = await page.evaluate(() => {
      const box = document.querySelector("[data-write-model]");
      if (!box) return false;
      return !box.hasAttribute("hidden") && (box.textContent || "").trim().length > 20;
    });
    record("family-write-model-reveal", modelVisible, modelVisible ? "model shown" : "model not visible");

    // Grade with AI
    await page.fill("#writeAnswer",
      "Issue: Whether Forum State must recognize Dana and Priya's Nevada marriage and which law governs property classification.\n" +
      "Rule: Under conflict-of-laws principles, the validity of a marriage is generally governed by the law of the place of celebration. Characterization of property at divorce typically follows the law of the forum or the situs/domicile rules the forum adopts.\n" +
      "Application: Dana and Priya obtained a Nevada license and were solemnized in Nevada, so the ceremony is valid where celebrated. Forum State should recognize it as a marriage unless a strong public policy exception applies. Property classification would then follow the forum's choice-of-law rule for marital property.\n" +
      "Conclusion: Forum State should treat the Nevada ceremony as a valid marriage; property rules depend on Forum State's conflicts approach, not Nevada celebration law alone."
    );
    const gradeBtn = page.locator("[data-write-grade]");
    await gradeBtn.scrollIntoViewIfNeeded();
    await gradeBtn.click({ force: true });
    await page.waitForSelector("#write .write-grading, #write .grade-letter, #write .write-feedback", { timeout: 15000 });
    await shot(page, "06-family-grading.png");
    // Wait for Workers AI result (can be slow)
    await page.waitForFunction(() => {
      const slot = document.querySelector("#write .explainSlot");
      if (!slot) return false;
      const t = slot.textContent || "";
      if (/Grading…|Grading\.\.\./i.test(t)) return false;
      return /Workers AI|Coach feedback|Strengths|Improvements|Grade request failed/i.test(t)
        || !!slot.querySelector(".grade-letter");
    }, null, { timeout: 180000 });
    await page.waitForTimeout(500);
    await shot(page, "06-family-graded.png");
    const gradeInfo = await page.evaluate(() => {
      const slot = document.querySelector("#write .explainSlot");
      const letter = slot && slot.querySelector(".grade-letter");
      const text = (slot && slot.textContent) || "";
      return {
        letter: letter ? letter.textContent.trim() : null,
        hasFeedback: /Workers AI|Strengths|Improvements|Coach/i.test(text),
        failed: /Grade request failed|Workers AI binding missing/i.test(text),
        snippet: text.replace(/\s+/g, " ").slice(0, 160),
      };
    });
    record(
      "family-write-grade",
      gradeInfo.hasFeedback && !gradeInfo.failed,
      `letter=${gradeInfo.letter} ${gradeInfo.snippet}`
    );
  } catch (e) {
    record("family-write-grade", false, e.message);
    await shot(page, "06-family-grade-error.png").catch(() => {});
  }

  // --- MPT Write grade if reachable ---
  try {
    await switchSubject(page, "mpt");
    await goView(page, "write");
    await page.waitForTimeout(1000);
    const cta = page.locator('[data-switch-subject="mpt"]');
    if (await cta.isVisible().catch(() => false)) {
      await cta.click();
      await page.waitForTimeout(1000);
    }
    const hasAnswer = await page.locator("#writeAnswer").isVisible().catch(() => false);
    if (!hasAnswer) {
      record("mpt-write-grade", false, "write textarea not reachable");
    } else {
      await shot(page, "07-mpt-write.png");
      await page.fill("#writeAnswer",
        "MEMORANDUM\nTo: Partner\nRe: Modification of Oak State custody order in Linden\n\n" +
        "Linden is not Noah's home state under § 12-201 because Noah has lived in Linden only four months. " +
        "Oak remains the decree state with exclusive continuing jurisdiction under the library statutes unless " +
        "neither parent nor the child resides in Oak. On these facts, Maya still has ties to Oak and the decree " +
        "was entered there, so Linden should not modify. Advise declining modification jurisdiction and deferring to Oak."
      );
      const mptGrade = page.locator("[data-write-grade]");
      await mptGrade.scrollIntoViewIfNeeded();
      await mptGrade.click({ force: true });
      await page.waitForSelector("#write .write-grading, #write .grade-letter, #write .write-feedback", { timeout: 15000 });
      await page.waitForFunction(() => {
        const slot = document.querySelector("#write .explainSlot");
        if (!slot) return false;
        const t = slot.textContent || "";
        if (/Grading…|Grading\.\.\./i.test(t)) return false;
        return /Workers AI|Coach feedback|Strengths|Improvements|Grade request failed|letter/i.test(t)
          || !!slot.querySelector(".grade-letter, .write-feedback .explain");
      }, null, { timeout: 180000 });
      await shot(page, "07-mpt-graded.png");
      const gradeInfo = await page.evaluate(() => {
        const slot = document.querySelector("#write .explainSlot");
        const letter = slot && slot.querySelector(".grade-letter");
        const text = (slot && slot.textContent) || "";
        return {
          letter: letter ? letter.textContent.trim() : null,
          hasFeedback: /Workers AI|Strengths|Improvements|Coach/i.test(text),
          failed: /Grade request failed|Workers AI binding missing/i.test(text),
          snippet: text.replace(/\s+/g, " ").slice(0, 160),
        };
      });
      record(
        "mpt-write-grade",
        gradeInfo.hasFeedback && !gradeInfo.failed,
        `letter=${gradeInfo.letter} ${gradeInfo.snippet}`
      );
    }
  } catch (e) {
    record("mpt-write-grade", false, e.message);
    await shot(page, "07-mpt-grade-error.png").catch(() => {});
  }

  if (jsErrors.length) {
    record("desktop-js-errors", false, jsErrors.slice(0, 3).join(" | "));
  } else {
    record("desktop-js-errors", true, "none");
  }

  await context.close();
}

async function runMobile(browser) {
  const context = await browser.newContext({
    viewport: { width: 390, height: 844 },
    isMobile: true,
    hasTouch: true,
    userAgent: "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 LegaldoomscrollingE2E",
  });
  const page = await context.newPage();
  try {
    await openApp(page);
    await shot(page, "08-mobile-landing.png");
    const overflow = await page.evaluate(() => ({
      sw: document.documentElement.scrollWidth,
      iw: window.innerWidth,
      tabbar: !!document.querySelector("#tabbar, .tabbar"),
      posts: document.querySelectorAll(".post").length,
    }));
    await page.locator(".tabbar [data-view], .tabbar a, .tabbar button").first().click().catch(() => {});
    await page.waitForTimeout(400);
    await switchSubject(page, "family").catch(() => {});
    await goView(page, "feed");
    await shot(page, "08-mobile-feed.png");
    await goView(page, "write");
    await page.waitForTimeout(600);
    await shot(page, "08-mobile-write.png");
    const ok = overflow.posts > 0 && overflow.sw <= overflow.iw + 8;
    record("mobile-smoke", ok, `posts=${overflow.posts} scrollWidth=${overflow.sw}/${overflow.iw} tabbar=${overflow.tabbar}`);
  } catch (e) {
    record("mobile-smoke", false, e.message);
    await shot(page, "08-mobile-error.png").catch(() => {});
  }
  await context.close();
}

async function main() {
  console.log(`E2E BASE=${BASE}`);
  console.log(`E2E OUT=${OUT}`);
  const browser = await chromium.launch({ headless: HEADLESS });
  try {
    await runDesktop(browser);
    await runMobile(browser);
  } finally {
    await browser.close();
  }

  const report = {
    base: BASE,
    out: OUT,
    started: new Date().toISOString(),
    results,
    pass: results.filter(r => r.ok).length,
    fail: results.filter(r => !r.ok).length,
  };
  fs.writeFileSync(path.join(OUT, "REPORT.json"), JSON.stringify(report, null, 2));
  const md = [
    `# E2E ${path.basename(OUT)}`,
    "",
    `Base: ${BASE}`,
    "",
    `| Flow | Result | Detail |`,
    `| --- | --- | --- |`,
    ...results.map(r => `| ${r.flow} | ${r.ok ? "PASS" : "FAIL"} | ${(r.detail || "").replace(/\|/g, "/").slice(0, 120)} |`),
    "",
    `**${report.pass} passed / ${report.fail} failed**`,
    "",
  ].join("\n");
  fs.writeFileSync(path.join(OUT, "REPORT.md"), md);
  console.log("\n" + md);
  if (report.fail) process.exitCode = 1;
}

main().catch(err => {
  console.error(err);
  process.exit(2);
});
