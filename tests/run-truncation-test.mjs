#!/usr/bin/env node
/**
 * Fails on cut-off feed/quiz text and on a feed body that stays clamped once it is fully shown.
 *   node tests/run-truncation-test.mjs            (CSS from public/styles.css and the built styles.min.css)
 *   CSS_FILE=path/to/styles.css node tests/run-truncation-test.mjs   (check another stylesheet)
 * Corpus rules live in scripts/check/check-truncated-text.mjs; reviewed endings in scripts/check/truncation-exceptions.json.
 * History cuts live in scripts/check/check-option-history.mjs; reviewed ones in scripts/check/option-history-exceptions.json.
 * Main fixes lost in the Mac + main combine: scripts/check/check-main-fixes.mjs.
 */
import { createRequire } from "module";
import { execFileSync } from "child_process";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";
import { JSDOM } from "jsdom";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const require = createRequire(import.meta.url);
let failed = 0;
const assert = (cond, msg) => { if (cond) console.log("ok", msg); else { console.error("FAIL", msg); failed++; } };

// 1. corpus: no truncated or unfinished entries outside the reviewed list
// 1b. options cut against their own git history (scripts/check/check-option-history.mjs, reviewed list scripts/check/option-history-exceptions.json)
// 1c. main's fixes kept through the Mac + main combine (scripts/check/check-main-fixes.mjs)
const sampleTree = (() => {
  try {
    return JSON.parse(fs.readFileSync(path.join(root, "public", "subjects/evidence.json"), "utf8")).meta?.version === "public-sample-v1";
  } catch {
    return false;
  }
})();
const corpusScripts = ["check-truncated-text", "check-option-history"];
// check-main-fixes needs pre-rewrite history (BASE ddb7a50); skip on public samples / shallow clones.
if (!sampleTree) corpusScripts.push("check-main-fixes");
else console.log("ok check-main-fixes skipped on public-sample-v1 tree");
for (const script of corpusScripts)
  for (const args of [["--self-test"], []]) {
    try {
      const out = execFileSync("node", [path.join(root, `scripts/check/${script}.mjs`), ...args], { encoding: "utf8", maxBuffer: 64 << 20 });
      const last = out.trim().split("\n").pop() || "";
      // silence means the checker never ran (its direct-run guard failed), not that the corpus is clean
      assert(/\S/.test(last), last || `${script} ${args.join(" ") || "corpus scan"} printed nothing — checker did not run`);
    } catch (e) {
      process.stderr.write(String(e.stdout || "") + String(e.stderr || ""));
      assert(false, `${script} ${args.join(" ") || "corpus scan"}`);
    }
  }

// 2. clamp: rules that clamp a feed body must not match an expanded or short body
const dom = new JSDOM("<!DOCTYPE html><html><body></body></html>");
global.document = dom.window.document;
const { attachExpandable } = require(path.join(root, "public", "expand.js"));
const LIMIT = 120; // FEED_BODY_LIMIT, app.js:47
const long = "Putative-spouse doctrine protects a person who believed in good faith that a defective ceremony was valid. ".repeat(3).trim();
const short = "Short body that fits without a See more button but still runs past two lines on a phone screen.";
const host = document.createElement("div");
host.className = "body-slot";
document.body.appendChild(host);
// app.js adds post-body--twoline to every feed body after attachExpandable
const longBody = attachExpandable(host, long, "lead", LIMIT); longBody.classList.add("post-body--twoline");
const shortBody = attachExpandable(document.body.appendChild(document.createElement("div")), short, "lead", LIMIT); shortBody.classList.add("post-body--twoline");
const btn = host.querySelector(".see-more");
assert(longBody.classList.contains("is-truncated") && btn, "long body starts collapsed with See more");

function clampSelectors(css) {
  const out = [];
  const flat = css.replace(/\/\*[\s\S]*?\*\//g, "").replace(/@media[^{]*\{/g, "");
  for (const m of flat.matchAll(/([^{}]+)\{([^{}]*)\}/g)) {
    if (/-webkit-line-clamp\s*:\s*[1-9]|(?:^|;)\s*max-height\s*:|line-clamp\s*:\s*[1-9]/.test(m[2]))
      for (const s of m[1].split(",")) if (s.trim()) out.push(s.trim());
  }
  return out;
}
const matches = (el, sel) => { try { return el.matches(sel); } catch { return false; } };
// The minified stylesheet is a build product: build the site into a scratch folder and check that copy too.
let built = null;
if (!process.env.CSS_FILE) {
  built = fs.mkdtempSync(path.join(process.env.TMPDIR || "/tmp", "lds-truncation-"));
  execFileSync(process.execPath, [path.join(root, "scripts/build/build-public.mjs"), built], { stdio: "pipe" });
}
const files = process.env.CSS_FILE ? [process.env.CSS_FILE] : ["public/styles.css", path.join(built, "styles.min.css")];
for (const f of files) {
  const sels = clampSelectors(fs.readFileSync(path.resolve(root, f), "utf8"));
  const name = built && f.startsWith(built) ? "styles.min.css" : path.basename(f);
  assert(sels.some(s => matches(longBody, s)), `${name}: a clamp rule applies to the collapsed feed body`);
  btn.click();
  const expanded = sels.filter(s => matches(longBody, s));
  assert(btn.textContent === "Show less" && longBody.textContent === long, `${name}: See more shows the full text`);
  assert(expanded.length === 0, `${name}: no clamp/max-height rule matches the expanded body${expanded.length ? " (" + expanded.join(" | ") + ")" : ""}`);
  const onShort = sels.filter(s => matches(shortBody, s));
  assert(onShort.length === 0, `${name}: no clamp rule matches a short body that has no See more${onShort.length ? " (" + onShort.join(" | ") + ")" : ""}`);
  btn.click();
}

if (built) fs.rmSync(built, { recursive: true, force: true });
if (failed) { console.error(`run-truncation-test: ${failed} failure(s)`); process.exit(1); }
console.log("run-truncation-test: all passed");
