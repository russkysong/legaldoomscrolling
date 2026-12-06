#!/usr/bin/env node
// The H1 + intro stay in the DOM so crawlers read them (Head ruling, 2026-10-18 22:35 KST): they ship as static
// HTML inside section#about. Hiding them visually (the About surface is [hidden] until #about) or moving them is allowed;
// removing them is not. Checked in three places: index.html, the deploy tree built by
// scripts/build/build-public.mjs (no deploy), and the live DOM after the app boots and visits every view.
import assert from "node:assert/strict";
import fs from "node:fs";
import { execFileSync } from "node:child_process";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { TextDecoder, TextEncoder } from "node:util";
import { webcrypto } from "node:crypto";
import { JSDOM, VirtualConsole } from "jsdom";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const H1 = "Bar exam study feed: swipe, quiz, and spaced review";
const INTRO_START = "A bar exam study feed is a continuous, swipeable stream of short legal rules and quizzes";

function checkStatic(html, where) {
  const d = new JSDOM(html).window.document;
  const h1s = d.querySelectorAll("h1");
  assert.equal(h1s.length, 1, `${where}: exactly one h1`);
  assert.equal(h1s[0].textContent.trim(), H1, `${where}: h1 text`);
  const landing = h1s[0].closest(".seo-landing");
  assert.ok(landing, `${where}: h1 sits in .seo-landing`);
  const intro = landing.querySelector("h1 + p");
  assert.ok(intro && intro.textContent.startsWith(INTRO_START), `${where}: intro paragraph follows the h1`);
  assert.ok(d.querySelector("section#about").contains(landing), `${where}: H1 + intro live in About`);
  // Not removed or emptied by markup: no hidden attribute, inline display:none or aria-hidden on the block itself or its parents below #about.
  for (let n = h1s[0]; n && n.id !== "about"; n = n.parentElement) {
    assert.equal(n.hasAttribute("hidden"), false, `${where}: <${n.tagName.toLowerCase()}> above the h1 is not [hidden]`);
    assert.equal(n.getAttribute("aria-hidden"), null, `${where}: <${n.tagName.toLowerCase()}> above the h1 is not aria-hidden`);
    assert.doesNotMatch(n.getAttribute("style") || "", /display\s*:\s*none/i, `${where}: no inline display:none`);
  }
  return { h1: h1s[0].outerHTML, intro: intro.outerHTML };
}

/* 1. source */
const indexHtml = fs.readFileSync(path.join(root, "public", "index.html"), "utf8");
const src = checkStatic(indexHtml, "index.html");

/* 2. built deploy tree (scripts/build/build-public.mjs allowlist; nothing is deployed) */
{
  const dest = fs.mkdtempSync(path.join(os.tmpdir(), "lds-stage-"));
  execFileSync(process.execPath, [path.join(root, "scripts/build/build-public.mjs"), dest], { stdio: "pipe" });
  const staged = path.join(dest, "index.html");
  assert.ok(fs.existsSync(staged), "index.html is in the built deploy tree");
  for (const internal of ["AGENTS.md", "CONSTITUTION.md", "package.json", "wrangler.jsonc", "docs", "scripts", "tests", "engine"]) {
    assert.equal(fs.existsSync(path.join(dest, internal)), false, `${internal} must not be in the deploy tree`);
  }
  const st = checkStatic(fs.readFileSync(staged, "utf8"), "staged index.html");
  assert.deepEqual(st, src, "staged H1 + intro are byte-identical to the source");
  fs.rmSync(dest, { recursive: true, force: true });
}

/* 3. live DOM: the app never removes or empties them on any view */
{
  const load = rel => JSON.parse(fs.readFileSync(path.join(root, "public", rel), "utf8"));
  const files = { "subjects.json": load("subjects.json"), "subjects/family.json": load("subjects/family.json"), "learn-filled-rules.json": load("learn-filled-rules.json") };
  const body = indexHtml.slice(indexHtml.indexOf("<body>"), indexHtml.indexOf("</body>") + 7);
  const virtualConsole = new VirtualConsole();
  const errors = [];
  virtualConsole.on("jsdomError", e => errors.push(String(e && (e.stack || e.message || e))));
  const dom = new JSDOM(`<!doctype html><html><head></head>${body}</html>`, {
    url: "https://legaldoomscrolling.test/#home", runScripts: "dangerously", virtualConsole,
    beforeParse(window) {
      window.TextEncoder = TextEncoder; window.TextDecoder = TextDecoder;
      Object.defineProperty(window, "crypto", { value: webcrypto });
      window.IntersectionObserver = class { observe() {} unobserve() {} disconnect() {} };
      window.requestAnimationFrame = cb => setTimeout(cb, 0);
      window.cancelAnimationFrame = id => clearTimeout(id);
      window.scrollTo = () => {};
      window.fetch = async url => {
        const p = String(url).replace(/^https:\/\/legaldoomscrolling\.test\//, "").split("?")[0];
        if (!files[p]) throw new Error("unexpected fetch " + p);
        return { ok: true, json: async () => files[p] };
      };
    }
  });
  const w = dom.window, doc = w.document;
  w.sessionStorage.setItem("lds.entered", "guest");
  w.sessionStorage.setItem("lds.guest", JSON.stringify({ v: 2, activeSubject: "family", railCollapsed: false, subjects: {} }));
  for (const name of ["quiz-picker.js", "expand.js", "media.js", "fsrs.umd.js", "fsrs-bridge.js", "learn-core.js", "app.js"]) {
    const s = doc.createElement("script"); s.textContent = fs.readFileSync(path.join(root, "public", name), "utf8"); doc.body.appendChild(s);
  }
  const wait = ms => new Promise(r => setTimeout(r, ms));
  await wait(500);
  for (const view of ["#home", "#feed", "#learn", "#quiz", "#write", "#progress", "#about", "#home"]) {
    w.location.hash = view; await wait(60);
    const h1s = doc.querySelectorAll("h1");
    assert.equal(h1s.length, 1, `${view}: one h1 in the live DOM`);
    assert.equal(h1s[0].outerHTML, src.h1, `${view}: h1 unchanged in the live DOM`);
    assert.equal(doc.querySelector(".seo-landing h1 + p").outerHTML, src.intro, `${view}: intro unchanged in the live DOM`);
    assert.ok(doc.querySelector("#about").contains(h1s[0]), `${view}: still inside About`);
    assert.equal(doc.querySelector("#about").hidden, view !== "#about", `${view}: About (with the H1 + intro) is shown only on #about`);
  }
  assert.deepEqual(errors, []);
  w.close();
}
console.log("about seo dom ok");
