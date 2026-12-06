#!/usr/bin/env node
/**
 * Exercises shipped expand.js truncateAt / attachExpandable on real DOM.
 * Run from project root: node tests/run-expand-test.mjs (v15)
 */
import { createRequire } from "module";
import fs from "node:fs";
import os from "node:os";
import { execFileSync } from "node:child_process";
import path from "path";
import { fileURLToPath } from "url";
import { JSDOM } from "jsdom";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(__dirname, "..");
const require = createRequire(import.meta.url);

const dom = new JSDOM("<!DOCTYPE html><html><body></body></html>");
global.document = dom.window.document;

const { truncateAt, attachExpandable } = require(path.join(root, "public", "expand.js"));

function assert(cond, msg) {
  if (!cond) throw new Error(msg);
}

const long = "jurisdiction ".repeat(40).trim();
const cut = truncateAt(long, 80);
assert(cut.length <= 83, "truncateAt respects limit");
assert(long.length > 80, "fixture is long enough");

const shortParent = document.createElement("div");
attachExpandable(shortParent, "Short post.", "", 280);
assert(shortParent.querySelector(".see-more") === null, "short body has no See more");
assert(shortParent.querySelector(".post-body").textContent === "Short post.", "short body renders full text");

// slightly-over-limit body renders whole — a See more hiding two words is noise
const nearParent = document.createElement("div");
const near = "x".repeat(120); // limit 100, under the 1.5x slack
attachExpandable(nearParent, near, "", 100);
assert(nearParent.querySelector(".see-more") === null, "near-limit body has no See more");
assert(nearParent.querySelector(".post-body").textContent === near, "near-limit body renders full text");

const longParent = document.createElement("div");
const full = "complete ".repeat(60).trim();
attachExpandable(longParent, full, "", 50);
const btn = longParent.querySelector(".see-more");
const body = longParent.querySelector(".post-body");
assert(btn && body, "long body gets See more control");
assert(btn.textContent === "See more", "initial label is See more");
assert(body.classList.contains("is-truncated"), "starts truncated");
assert(body.textContent.endsWith("…"), "truncated ends with ellipsis");

btn.click();
assert(!body.classList.contains("is-truncated"), "expanded removes truncated class");
assert(body.textContent === full, "expanded shows full text");
assert(btn.textContent === "Show less", "expanded label is Show less");

btn.click();
assert(body.classList.contains("is-truncated"), "collapse restores truncated class");
assert(btn.textContent === "See more", "collapse restores See more");

// Offline feed preparation must preserve the text that See more needs to reveal.
const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "lds-feed-preservation-"));
try {
  fs.mkdirSync(path.join(scratch, "scripts", "build"), { recursive: true });
  fs.mkdirSync(path.join(scratch, "public", "subjects"), { recursive: true });
  const post = {
    id: "post", ruleId: "rule", authorId: "author", type: "single",
    body: "The complete teaching rule, including every exception. ".repeat(25),
    cards: Array.from({ length: 7 }, (_, i) => ({ heading: `Step ${i + 1}`, body: `Full explanation ${i + 1}.` })),
    comments: []
  };
  const fixture = {
    personas: [{ id: "author", name: "Author", handle: "author", role: "blackletter" }],
    rules: [{ id: "rule", short: "Test rule", cite: "Test" }], posts: [post], quiz: []
  };
  const subjects = ["pr", "civpro", "evidence", "crimpro", "wte", "family", "mpt"];
  for (const name of ["apply-feed-wave-seeds.mjs", "apply-feed-polish.mjs"]) {
    for (const subject of subjects) fs.writeFileSync(path.join(scratch, "public", "subjects", `${subject}.json`), JSON.stringify(fixture));
    const script = path.join(scratch, "scripts", "build", name);
    fs.copyFileSync(path.join(root, "scripts", "build", name), script);
    execFileSync(process.execPath, [script], { stdio: "pipe" });
    for (const subject of subjects) {
      const actual = JSON.parse(fs.readFileSync(path.join(scratch, "public", "subjects", `${subject}.json`))).posts[0];
      assert(actual.body === post.body, `${name}: ${subject} must retain the full body`);
      assert(JSON.stringify(actual.cards) === JSON.stringify(post.cards), `${name}: ${subject} must retain all cards`);
      assert(actual.type === post.type && actual.authorId === post.authorId, `${name}: ${subject} must preserve the authored post`);
    }
  }
} finally {
  fs.rmSync(scratch, { recursive: true, force: true });
}

console.log("ALL EXPAND TESTS PASSED");
