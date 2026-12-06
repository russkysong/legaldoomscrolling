#!/usr/bin/env node
// Learn tab core (learn-core.js): lesson extraction stays verbatim, SRS scheduling, Ready-for-quiz gate.
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const require = createRequire(import.meta.url);
const L = require(path.join(root, "public", "learn-core.js"));
const load = rel => JSON.parse(fs.readFileSync(path.join(root, "public", rel), "utf8"));
const family = load("subjects/family.json");
const sampleTree = family.meta?.version === "public-sample-v1";
const DAY = 24 * 60 * 60 * 1000;
const T0 = Date.UTC(2026, 9, 18, 11, 0, 0);

/* ---- lesson text comes only from the bundle ---- */
if (!sampleTree) {
  const items = L.topicLesson(family, "fam-marriage-status");
  assert.equal(items.length, 6, "Marriage status teaches its six rule posts");
  const bodies = new Set();
  for (const p of family.posts) {
    for (const c of [...(p.cards || []), ...((p.media && p.media.steps) || [])]) if (c && c.body) bodies.add(String(c.body).trim());
  }
  const inBundle = s => [...bodies].some(b => b.includes(s));
  for (const it of items) {
    assert.ok(bodies.has(it.rule), `${it.id}: blackletter is a verbatim card body`);
    assert.equal(it.elements.map(e => e.text).join(" "), it.rule.replace(/\s+/g, " "), `${it.id}: elements rejoin to the exact blackletter`);
    for (const e of it.elements) assert.ok(inBundle(e.text), `${it.id}: element is bundle text`);
    if (it.how) assert.ok(bodies.has(it.how), `${it.id}: how-it-works is a card body`);
    for (const t of it.traps) assert.ok(bodies.has(t), `${it.id}: trap is a card body`);
    for (const s of it.order) assert.ok(inBundle(s), `${it.id}: issue-order step is bundle text`);
    for (const x of it.extra) assert.ok(bodies.has(x.body), `${it.id}: extra section is a card body`);
    assert.ok(it.traps.length >= 1, `${it.id}: exam trap carried into Traps`);
  }
  assert.equal(items[0].id, "p-fam-marriage");
  assert.ok(items[0].elements.length > 1, "first Marriage status rule splits into steps");
  assert.deepEqual(items[1].order.length, 4, "Issue order arrows become four ordered steps");
}

/* sentence split keeps citations and initials whole */
assert.deepEqual(L.splitElements("See Obergefell v. Hodges for the floor. The U.S. Const. art. IV applies. Done."),
  ["See Obergefell v. Hodges for the floor.", "The U.S. Const. art. IV applies.", "Done."]);
assert.deepEqual(L.splitElements(""), []);

/* Recall-mode fallback (cards without a Blackletter heading): numbered steps become labelled elements, traps excluded */
const fallback = L.lessonItem({
  id: "p1", ruleId: "r1", hook: "A lawyer may not buy a piece of the dispute.",
  media: { steps: [
    { heading: "1 · Blackletter", body: "You cannot acquire a proprietary interest in the client's cause of action." },
    { heading: "2 · How it works", body: "Two carve-outs remain: a lien to secure fees and a reasonable contingent fee in a civil case." },
    { heading: "3 · Exam trap / tip", body: "Proprietary interest in the case is element three only." }
  ] }
});
assert.equal(fallback.source, "blackletter", "a numbered Blackletter step counts as the blackletter");
const generic = L.lessonItem({ id: "p2", ruleId: "r2", cards: [
  { heading: "1 · Confidential", body: "The communication was made in confidence." },
  { heading: "2 · Communication for legal advice", body: "It sought or gave legal help." },
  { heading: "Exam trap", body: "Presence of a stranger breaks confidence." }
] });
assert.equal(generic.source, "cards");
assert.deepEqual(generic.elements.map(e => e.label), ["Confidential", "Communication for legal advice"]);
assert.deepEqual(generic.traps, ["Presence of a stranger breaks confidence."]);
assert.equal(L.lessonItem({ id: "p3", ruleId: "r3", cards: [{ heading: "Exam trap", body: "Only a trap." }] }), null, "trap-only post teaches nothing");
assert.deepEqual(L.topicsWithoutLesson(family), [], "every Family topic has rule text");

/* ---- spaced repetition ---- */
let c = L.freshCard();
assert.equal(L.isDue(c, T0), true, "a new card is due");
const again = L.schedule(c, "again", T0);
assert.equal(again.last, "again");
assert.ok(again.due > T0 && again.due - T0 < DAY, "Again comes back the same day");
assert.equal(again.reps, 0);
assert.equal(L.recalledCorrectly(again), false);

const good1 = L.schedule(c, "good", T0);
assert.equal(good1.interval, 1);
assert.equal(good1.due, T0 + DAY);
assert.equal(L.recalledCorrectly(good1), true);
assert.equal(L.isDue(good1, T0 + DAY - 1), false);
assert.equal(L.isDue(good1, T0 + DAY), true);
const good2 = L.schedule(good1, "good", T0 + DAY);
assert.equal(good2.interval, 6);
const good3 = L.schedule(good2, "good", T0 + 7 * DAY);
assert.equal(good3.interval, Math.round(6 * good2.ease));
assert.ok(good3.interval > good2.interval, "intervals grow with Good");

const easy1 = L.schedule(c, "easy", T0);
assert.ok(easy1.interval > good1.interval, "Easy beats Good on a new card");
assert.ok(easy1.ease > c.ease, "Easy raises ease");
const hard = L.schedule(good2, "hard", T0 + 7 * DAY);
assert.ok(hard.interval < L.schedule(good2, "good", T0 + 7 * DAY).interval, "Hard is shorter than Good");
assert.ok(hard.ease < good2.ease, "Hard lowers ease");

const lapse = L.schedule(good3, "again", T0 + 30 * DAY);
assert.equal(lapse.lapses, 1, "forgetting a learned card counts a lapse");
assert.equal(lapse.reps, 0);
assert.ok(lapse.ease >= 1.3, "ease never drops below the SM-2 floor");
let floor = L.freshCard();
for (let i = 0; i < 20; i++) floor = L.schedule(floor, "again", T0 + i);
assert.equal(floor.ease, 1.3);
assert.equal(c.views, 0, "schedule never mutates its input");
assert.throws(() => L.schedule(c, "meh", T0));
assert.deepEqual(L.reviveCard({ ease: -4, last: "bogus", reps: "x" }), L.freshCard(), "junk fields fall back to a fresh card");
assert.equal(L.reviveCard({ ease: 0.5 }).ease, 1.3, "stored ease below the floor is clamped");
assert.equal(L.previewLabel(c, "again", T0), "10m");
assert.equal(L.previewLabel(c, "good", T0), "1d");

/* cloze rotation covers every element */
let rot = L.freshCard();
const seen = new Set();
for (let i = 0; i < 5; i++) { seen.add(L.hiddenElementIndex(rot, 5)); rot = L.schedule(rot, "good", T0 + i * DAY); }
assert.equal(seen.size, 5, "each element is hidden once over five reviews");
assert.equal(L.hiddenElementIndex(rot, 0), -1);

assert.deepEqual(L.gateStatus([], {}), { total: 0, correct: 0, remaining: [], ready: false }, "empty topic never opens the gate");

if (sampleTree) {
  const sampleItems = L.topicLesson(family, "sample-marriage");
  assert.ok(sampleItems.length >= 1, "sample family rule teaches from the sample post");
  const sampleIds = sampleItems.map(it => it.id);
  const allGoodSample = Object.fromEntries(sampleIds.map(id => [id, good1]));
  assert.equal(L.gateStatus(sampleItems, allGoodSample).ready, true, "sample gate opens when recalled");
  console.log("LEARN CORE OK (public sample)");
  process.exit(0);
}

/* study order: not-yet-correct first (feed order), then due ones; not-due correct ones wait */
const items = L.topicLesson(family, "fam-marriage-status");
const ids = items.map(it => it.id);
const cards = { [ids[0]]: good1, [ids[1]]: again, [ids[2]]: L.schedule(c, "good", T0 - 2 * DAY) };
assert.deepEqual(L.studyQueue(items, cards, T0), [ids[1], ids[3], ids[4], ids[5], ids[2]]);

/* ---- Ready-for-quiz gate ---- */
let gate = L.gateStatus(items, {});
assert.equal(gate.ready, false);
assert.equal(gate.remaining.length, 6);
const allGood = Object.fromEntries(ids.map(id => [id, good1]));
gate = L.gateStatus(items, allGood);
assert.equal(gate.ready, true, "every rule recalled Good opens the gate");
assert.equal(gate.correct, 6);
assert.equal(L.gateStatus(items, { ...allGood, [ids[5]]: L.schedule(c, "hard", T0) }).ready, false, "Hard is not a correct recall");
assert.equal(L.gateStatus(items, { ...allGood, [ids[3]]: L.schedule(good1, "again", T0) }).ready, false, "a later Again closes the gate");
assert.equal(L.gateStatus(items, { ...allGood, [ids[2]]: easy1 }).ready, true, "Easy counts as correct");
const fiveOfSix = { ...allGood }; delete fiveOfSix[ids[4]];
assert.deepEqual(L.gateStatus(items, fiveOfSix).remaining, [ids[4]]);

console.log("learn-core ok");
