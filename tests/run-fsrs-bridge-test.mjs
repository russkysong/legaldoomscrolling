#!/usr/bin/env node
import assert from "node:assert/strict";
import path from "node:path";
import { fileURLToPath } from "node:url";
import fs from "node:fs";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const umd = fs.readFileSync(path.join(root, "public", "fsrs.umd.js"), "utf8");
const bridge = fs.readFileSync(path.join(root, "public", "fsrs-bridge.js"), "utf8");
(0, eval)(umd);
(0, eval)(bridge);

const api = globalThis.LDSFsrs;
assert.ok(api, "LDSFsrs global");
assert.equal(api.gradeFor(false, 1000), api.Rating.Again);
assert.equal(api.gradeFor(true, 3000), api.Rating.Easy);
assert.equal(api.gradeFor(true, 12000), api.Rating.Good);
assert.equal(api.gradeFor(true, 40000), api.Rating.Hard);

const t = { right: 0, wrong: 0, streak: 0, last: null };
api.applyReview(t, false, 0, new Date("2026-01-01T00:00:00Z"));
assert.ok(t.fsrs, "persists fsrs card on wrong");
assert.equal(t.fsrs.state, api.State.Learning);
assert.ok(api.isCardDue(t, new Date("2026-01-01T01:00:00Z")));

api.applyReview(t, true, 5000, new Date("2026-01-01T01:00:00Z"));
assert.ok(t.fsrs.reps >= 1);
assert.ok(typeof t.due === "number");

const raw = JSON.parse(JSON.stringify(t));
assert.ok(raw.fsrs.due);

const app = fs.readFileSync(path.join(root, "public", "app.js"), "utf8");
assert.match(app, /LDSFsrs\.applyReview/);
assert.match(app, /untried rules|pure exploration slot/);
assert.match(app, /t\.last === "wrong"/);

console.log("FSRS bridge tests passed");
