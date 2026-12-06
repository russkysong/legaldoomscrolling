#!/usr/bin/env node
// PIN profiles live only in this browser. A PIN must be 4-8 digits, this device can
// save 3 new profiles per local day, and the 6th wrong PIN in a row is refused
// until the slowdown ends (15 minutes, doubling after each full wait).
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { TextDecoder, TextEncoder } from "node:util";
import { webcrypto } from "node:crypto";
import { JSDOM, VirtualConsole } from "jsdom";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const load = rel => JSON.parse(fs.readFileSync(path.join(root, "public", rel), "utf8"));
const files = { "subjects.json": load("subjects.json") };
const indexHtml = fs.readFileSync(path.join(root, "public", "index.html"), "utf8");
const pageHtml = `<!doctype html><html><head></head>${indexHtml.slice(indexHtml.indexOf("<body>"), indexHtml.indexOf("</body>") + 7)}</html>`;
const wait = ms => new Promise(r => setTimeout(r, ms));
const LENGTH = "PIN must be 4 to 8 digits.";
const CAP = "This browser already saved 3 new PIN profiles today. Try again tomorrow.";
const WRONG = "Wrong PIN or corrupted data.";

async function boot(local = {}, guest = null) {
  const virtualConsole = new VirtualConsole();
  const errors = [];
  virtualConsole.on("jsdomError", e => errors.push(String(e && (e.stack || e.message || e))));
  const dom = new JSDOM(pageHtml, {
    url: "https://legaldoomscrolling.test/#home",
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
      window.confirm = () => true;
      window.fetch = async url => {
        const p = String(url).replace(/^https:\/\/legaldoomscrolling\.test\//, "").split("?")[0];
        if (!files[p] && /^subjects\/[a-z0-9-]+\.json$/.test(p)) files[p] = load(p);
        if (!files[p]) throw new Error("unexpected fetch " + p);
        return { ok: true, json: async () => files[p] };
      };
    }
  });
  for (const [k, v] of Object.entries(local)) dom.window.localStorage.setItem(k, v);
  dom.window.sessionStorage.setItem("lds.entered", "guest");
  dom.window.sessionStorage.setItem("lds.guest", JSON.stringify(guest || { v: 2, activeSubject: null, railCollapsed: false, subjects: {} }));
  for (const name of ["quiz-picker.js", "expand.js", "media.js", "fsrs.umd.js", "fsrs-bridge.js", "learn-core.js", "app.js"]) {
    const s = dom.window.document.createElement("script");
    s.textContent = fs.readFileSync(path.join(root, "public", name), "utf8");
    dom.window.document.body.appendChild(s);
  }
  await wait(400);
  return { dom, w: dom.window, errors };
}

const pinBlobs = w => Array.from({ length: w.localStorage.length }, (_, i) => w.localStorage.key(i)).filter(k => k.startsWith("lds.pin."));
async function locatorFor(pin) {
  const digest = await webcrypto.subtle.digest("SHA-256", new TextEncoder().encode("lds-locator:" + pin));
  return "lds.pin." + Buffer.from(digest).toString("hex").slice(0, 16);
}
async function attempt(w, pin) {
  const hint = w.document.createElement("div");
  const input = w.document.createElement("input");
  input.value = pin;
  await w.submitPin(input, hint);
  return hint.textContent;
}
function watchDerive(w) {
  const subtle = w.crypto.subtle;
  const orig = subtle.deriveKey.bind(subtle);
  const box = { n: 0 };
  subtle.deriveKey = (...args) => { box.n += 1; return orig(...args); };
  return box;
}
function corruptBlob(w) {
  return JSON.stringify({
    v: 1,
    salt: w.btoa("0000000000000000"),
    iv: w.btoa("000000000000"),
    data: w.btoa("invalid")
  });
}

const { w, errors } = await boot();
assert.equal(w.document.querySelector("#dashPinInput").placeholder, "PIN (4-8 digits)");
w.sessionStorage.removeItem("lds.entered");
w.renderHome();
assert.equal(w.document.querySelector("#homePinInput").placeholder, "4-8 digits");
assert.match(w.document.querySelector("#homePinHint").textContent, /4 to 8 digits/);
w.sessionStorage.setItem("lds.entered", "guest");

for (const pin of ["123456789", "1".repeat(300), "123", "12ab"]) {
  assert.equal(await attempt(w, pin), LENGTH, pin + " must be rejected");
}
assert.deepEqual(pinBlobs(w), [], "a rejected PIN does not create a profile");

let confirms = 0;
w.confirm = () => { confirms += 1; return true; };
for (const pin of ["1001", "12345678", "1003"]) {
  assert.equal(await attempt(w, pin), "", pin + " should create a profile");
}
assert.equal(confirms, 3);
assert.equal(pinBlobs(w).length, 3);
assert.equal(await attempt(w, "1004"), CAP);
assert.equal(confirms, 3, "the 4th new profile is blocked before the create prompt");
assert.equal(pinBlobs(w).length, 3, "the 4th new profile is not stored");
assert.equal(await w.pinCreate("1004"), "capped");

w.localStorage.setItem(await locatorFor("5555"), corruptBlob(w));
const derives = watchDerive(w);
for (let i = 1; i <= 4; i++) assert.equal(await attempt(w, "5555"), WRONG, "wrong PIN " + i);
assert.equal(await attempt(w, "5555"), "Too many wrong PINs. Try again in 15 minutes.");
const afterFifth = derives.n;
assert.equal(afterFifth, 5, "each of the first five wrong PINs derives a key");
assert.equal(await attempt(w, "5555"), "Too many wrong PINs. Try again in 15 minutes.");
assert.equal(derives.n, afterFifth, "the 6th wrong PIN must not try the key again");
assert.equal(await w.pinUnlock("5555"), "locked");
assert.equal(derives.n, afterFifth, "a locked unlock does not derive a key");
const lock = JSON.parse(w.localStorage.getItem("lds.pin-lock"));
assert.equal(lock.waitMs, 30 * 60 * 1000, "the next wait doubles");
assert.ok(lock.until > Date.now() + 14 * 60 * 1000);

lock.until = Date.now() - 1000;
w.localStorage.setItem("lds.pin-lock", JSON.stringify(lock));
for (let i = 0; i < 4; i++) assert.equal(await attempt(w, "5555"), WRONG);
assert.equal(await attempt(w, "5555"), "Too many wrong PINs. Try again in 30 minutes.");
const doubled = JSON.parse(w.localStorage.getItem("lds.pin-lock"));
assert.equal(doubled.waitMs, 60 * 60 * 1000);
assert.equal(pinBlobs(w).length, 4, "wrong PINs do not create another profile");
assert.deepEqual(errors, []);
w.close();

{
  const yesterday = new Date();
  yesterday.setDate(yesterday.getDate() - 1);
  const day = yesterday.getFullYear() + "-" + String(yesterday.getMonth() + 1).padStart(2, "0") + "-" + String(yesterday.getDate()).padStart(2, "0");
  const prior = await boot({ "lds.pin-creates": JSON.stringify({ day, n: 3 }) });
  assert.equal(await attempt(prior.w, "4242"), "", "yesterday's three profiles do not use up today");
  assert.match(prior.w.document.querySelector("#home").textContent, /Signed in with PIN/);
  assert.deepEqual(prior.errors, []);
  prior.w.close();
}

{
  const guest = {
    v: 2, activeSubject: null, railCollapsed: false,
    subjects: { "kept-session": { recall: { r1: { mark: "gap", at: 1 } }, quiz: { totalAnswered: 0 } } }
  };
  const keep = await boot({ [await locatorFor("1234")]: corruptBlob({ btoa: s => Buffer.from(s).toString("base64") }) }, guest);
  let prompts = 0;
  keep.w.confirm = () => { prompts += 1; return false; };
  assert.equal(await attempt(keep.w, "1234"), "");
  assert.equal(prompts, 1, "guest progress still asks before switching accounts");
  assert.doesNotMatch(keep.w.document.querySelector("#home").textContent, /Signed in with PIN/);
  assert.deepEqual(keep.errors, []);
  keep.w.close();
}

console.log("pin guard ok");
