#!/usr/bin/env node
/**
 * Specifies mode-aware quiz selection. Task 2 will extract app.js's legacy
 * picker into quiz-picker.js so this test can exercise it deterministically.
 */
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const appSource = fs.readFileSync(path.join(root, "public", "app.js"), "utf8");
assert.match(appSource, /function pickVariant\(/, "app.js still contains the legacy picker to extract");

const require = createRequire(import.meta.url);
try {
  ({ pickQuestionId } = require(path.join(root, "public", "quiz-picker.js")));
} catch (error) {
  throw new Error(
    "Expected quiz-picker.js to CommonJS-export pickQuestionId. The pure picker module is intentionally missing until Task 2.",
    { cause: error }
  );
}

const questions = [
  { id: "v", mode: "variant" }, { id: "t", mode: "transfer" },
  { id: "s", mode: "synthesis" }
];

assert.equal(pickQuestionId(questions, { v: 0, t: 0, s: 0 }, "variant", () => 0), "t");
assert.equal(pickQuestionId(questions, { v: 0, t: 3, s: 1 }, "transfer", () => 0), "v");
assert.equal(pickQuestionId([{ id: "only", mode: "variant" }], {}, "variant", () => 0), "only");

console.log("ALL QUIZ MODE TESTS PASSED");
