#!/usr/bin/env node
// Learn progress for PIN accounts lives inside the AES-GCM account blob (store.learn, written by persistPin in app.js),
// never as plaintext. Guests keep localStorage "lds.learn.v1". Checks: round trip through lock/unlock and a fresh page,
// migration of plaintext progress on unlock and on create, and a wrong PIN that neither reads nor migrates anything.
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { TextDecoder, TextEncoder } from "node:util";
import { webcrypto } from "node:crypto";
import { JSDOM, VirtualConsole } from "jsdom";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const load = rel => JSON.parse(fs.readFileSync(path.join(root, "public", rel), "utf8"));
const familyBank = load("subjects/family.json");
if (familyBank.meta?.version === "public-sample-v1") {
  console.log("LEARN PIN OK (public sample: densified Learn PIN fixtures skipped)");
  process.exit(0);
}
const files = { "subjects.json": load("subjects.json"), "subjects/family.json": familyBank, "learn-filled-rules.json": load("learn-filled-rules.json") };
const indexHtml = fs.readFileSync(path.join(root, "public", "index.html"), "utf8");
const pageHtml = `<!doctype html><html><head></head>${indexHtml.slice(indexHtml.indexOf("<body>"), indexHtml.indexOf("</body>") + 7)}</html>`;
const wait = ms => new Promise(r => setTimeout(r, ms));
const LEARN_KEY = "lds.learn.v1";
const PIN = "4821";

async function boot(hash, local = {}) {
  const virtualConsole = new VirtualConsole();
  const errors = [];
  virtualConsole.on("jsdomError", e => errors.push(String(e && (e.stack || e.message || e))));
  const dom = new JSDOM(pageHtml, {
    url: "https://legaldoomscrolling.test/" + hash,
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
        if (!files[p] && /^subjects\/[a-z0-9-]+\.json$/.test(p)) files[p] = load(p); // after Lock the store resets to the first subject
        if (!files[p]) throw new Error("unexpected fetch " + p);
        return { ok: true, json: async () => files[p] };
      };
    }
  });
  for (const [k, v] of Object.entries(local)) dom.window.localStorage.setItem(k, v);
  dom.window.sessionStorage.setItem("lds.entered", "guest");
  dom.window.sessionStorage.setItem("lds.guest", JSON.stringify({ v: 2, activeSubject: "family", railCollapsed: false, subjects: {} }));
  for (const name of ["quiz-picker.js", "expand.js", "media.js", "fsrs.umd.js", "fsrs-bridge.js", "learn-core.js", "app.js"]) {
    const s = dom.window.document.createElement("script");
    s.textContent = fs.readFileSync(path.join(root, "public", name), "utf8");
    dom.window.document.body.appendChild(s);
  }
  await wait(500);
  return { dom, w: dom.window, errors };
}
const allLocal = w => Object.fromEntries(Array.from({ length: w.localStorage.length }, (_, i) => w.localStorage.key(i)).map(k => [k, w.localStorage.getItem(k)]));
const pinKeys = w => Object.keys(allLocal(w)).filter(k => k.startsWith("lds.pin."));
const locatorFor = async pin => "lds.pin." + Buffer.from(await webcrypto.subtle.digest("SHA-256", new TextEncoder().encode("lds-locator:" + pin))).toString("hex").slice(0, 16);
// Independent decrypt with the same PBKDF2 → AES-GCM parameters as pinKeyFor() in app.js.
async function decryptBlob(raw, pin) {
  const blob = JSON.parse(raw);
  const unb64 = s => Uint8Array.from(Buffer.from(s, "base64"));
  const base = await webcrypto.subtle.importKey("raw", new TextEncoder().encode(pin), "PBKDF2", false, ["deriveKey"]);
  const key = await webcrypto.subtle.deriveKey({ name: "PBKDF2", salt: unb64(blob.salt), iterations: 150000, hash: "SHA-256" }, base, { name: "AES-GCM", length: 256 }, false, ["decrypt"]);
  return JSON.parse(new TextDecoder().decode(await webcrypto.subtle.decrypt({ name: "AES-GCM", iv: unb64(blob.iv) }, key, unb64(blob.data))));
}
async function gradeFirst(w, grade) {
  w.location.hash = "#learn/fam-marriage-status/recall"; await wait(60);
  const L = w.document.querySelector("#learn");
  const item = L.querySelector(".qcard").dataset.item;
  L.querySelector("[data-recall-check]").click();
  L.querySelector(`[data-grade="${grade}"]`).click();
  await wait(400); // saveSoon debounce + async encrypt
  return item;
}
const run = async (w, code) => w.eval(`(async () => { ${code} })()`);

/* ---- 1. round trip: PIN account grades are encrypted, survive lock/unlock and a fresh page ---- */
let blobAfterRoundTrip, locator;
{
  const { w, errors } = await boot("#learn");
  await run(w, `await pinCreate(${JSON.stringify(PIN)}); await applyStoreSwap();`);
  assert.equal(w.eval("persistMode"), "pin");
  const item = await gradeFirst(w, "good");
  assert.equal(item, "p-fam-marriage");
  assert.equal(w.localStorage.getItem(LEARN_KEY), null, "a PIN account writes no plaintext Learn progress");
  locator = await locatorFor(PIN);
  assert.deepEqual(pinKeys(w), [locator]);
  const raw = w.localStorage.getItem(locator);
  for (const needle of ["p-fam-marriage", '"last"', '"good"', "family"]) assert.ok(!raw.includes(needle), `encrypted blob does not leak ${needle}`);
  for (const [k, v] of Object.entries(allLocal(w))) if (k !== locator) assert.ok(!v.includes("p-fam-marriage"), `no other localStorage key (${k}) holds Learn progress`);
  const dec = await decryptBlob(raw, PIN);
  assert.equal(dec.learn.family["p-fam-marriage"].last, "good", "Learn progress is inside the encrypted account blob");
  // lock: back to guest, nothing visible
  await run(w, `pinLock(); await applyStoreSwap();`);
  assert.equal(w.eval("persistMode"), "guest");
  assert.deepEqual(JSON.parse(JSON.stringify(w.eval("learnCards()"))), {}, "after lock the guest sees no account progress");
  assert.equal(w.localStorage.getItem(LEARN_KEY), null);
  // unlock again in the same page
  assert.equal(await run(w, `const r = await pinUnlock(${JSON.stringify(PIN)}); await applyStoreSwap(); return r;`), "unlocked");
  assert.equal(w.eval("learnCards()")["p-fam-marriage"].last, "good", "unlock restores Learn progress");
  await wait(400);
  blobAfterRoundTrip = w.localStorage.getItem(locator);
  assert.deepEqual(errors, []);
  w.close();
}
{
  // a fresh page with only the encrypted blob on the device
  const { w, errors } = await boot("#learn", { [locator]: blobAfterRoundTrip });
  assert.deepEqual(JSON.parse(JSON.stringify(w.eval("learnCards()"))), {}, "locked: nothing readable");
  assert.equal(await run(w, `const r = await pinUnlock(${JSON.stringify(PIN)}); await applyStoreSwap(); return r;`), "unlocked");
  assert.equal(w.eval("learnCards()")["p-fam-marriage"].last, "good", "progress round-trips through a new page");
  // Progress > Reset clears the account's Learn progress (inside the blob, not in localStorage)
  w.location.hash = "#progress"; await wait(60);
  w.document.querySelector("[data-reset]").click();
  await wait(400);
  assert.deepEqual(JSON.parse(JSON.stringify(w.eval("learnCards()"))), {});
  assert.deepEqual((await decryptBlob(w.localStorage.getItem(locator), PIN)).learn.family || {}, {}, "Reset clears Learn progress in the encrypted blob");
  assert.equal(w.localStorage.getItem(LEARN_KEY), null);
  assert.deepEqual(errors, []);
  w.close();
}

/* ---- 2. migration of existing plaintext ---- */
const card = (last, at) => ({ reps: 1, lapses: last === "again" ? 1 : 0, ease: 2.5, interval: 1, due: at + 86400000, last, at, views: 1 });
{
  // unlock: plaintext from before this change is folded into the account, newer card wins, plaintext removed
  const now = Date.now();
  const acct = await boot("#learn", { [locator]: blobAfterRoundTrip });
  const plain = { family: { "p-fam-marriage": card("again", 1000), "p-fam-marriage-2": card("easy", now - 5000) } };
  acct.w.localStorage.setItem(LEARN_KEY, JSON.stringify(plain));
  assert.equal(await run(acct.w, `const r = await pinUnlock(${JSON.stringify(PIN)}); await applyStoreSwap(); return r;`), "unlocked");
  assert.equal(acct.w.localStorage.getItem(LEARN_KEY), null, "plaintext removed after migration");
  const dec = await decryptBlob(acct.w.localStorage.getItem(locator), PIN);
  assert.equal(dec.learn.family["p-fam-marriage"].last, "good", "the account's newer card beats an older plaintext card");
  assert.equal(dec.learn.family["p-fam-marriage-2"].last, "easy", "plaintext-only cards move into the encrypted blob");
  assert.equal(acct.w.eval("learnCards()")["p-fam-marriage-2"].last, "easy");
  assert.deepEqual(acct.errors, []);
  acct.w.close();
}
{
  // create: a guest's plaintext progress becomes the new account's starting point (as the PIN create prompt says)
  const g = await boot("#learn");
  const item = await gradeFirst(g.w, "hard");
  assert.equal(JSON.parse(g.w.localStorage.getItem(LEARN_KEY)).family[item].last, "hard", "guest progress stays in localStorage lds.learn.v1");
  await run(g.w, `await pinCreate("7702"); await applyStoreSwap();`);
  assert.equal(g.w.localStorage.getItem(LEARN_KEY), null, "plaintext removed once the account is created");
  const dec = await decryptBlob(g.w.localStorage.getItem(await locatorFor("7702")), "7702");
  assert.equal(dec.learn.family[item].last, "hard", "guest progress migrated into the encrypted blob");
  assert.deepEqual(g.errors, []);
  g.w.close();
}

/* ---- 3. wrong PIN: no read, no migration, no write ---- */
{
  const plain = JSON.stringify({ family: { "p-fam-marriage-3": card("good", Date.now()) } });
  const { w, errors } = await boot("#learn", { [locator]: blobAfterRoundTrip, [LEARN_KEY]: plain });
  assert.equal(await run(w, `return await pinUnlock("9999");`), "none", "a different PIN finds no account");
  // same locator but the wrong key: decrypt must fail
  const wrongLoc = await locatorFor("9999");
  w.localStorage.setItem(wrongLoc, blobAfterRoundTrip);
  assert.equal(await run(w, `return await pinUnlock("9999");`), "wrong", "the wrong PIN cannot decrypt the blob");
  assert.equal(w.eval("persistMode"), "guest");
  assert.equal(w.localStorage.getItem(LEARN_KEY), plain, "a wrong PIN leaves guest plaintext untouched (no migration)");
  assert.equal(w.eval("learnCards()")["p-fam-marriage"], undefined, "account progress is not exposed");
  await wait(400);
  assert.equal(w.localStorage.getItem(locator), blobAfterRoundTrip, "the account blob is not rewritten");
  assert.equal(w.localStorage.getItem(wrongLoc), blobAfterRoundTrip);
  assert.deepEqual(errors, []);
  w.close();
}
console.log("learn pin ok");
