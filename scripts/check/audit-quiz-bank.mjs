#!/usr/bin/env node
/**
 * Per-rule quiz bank audit for understanding-mode content waves.
 *
 * Usage (from repo root):
 *   node scripts/check/audit-quiz-bank.mjs path/to/rule.complete.json [...]
 *
 * Expects each file to be a JSON array of exactly 10 questions for one ruleId
 * with modes 3 variant / 5 transfer / 2 synthesis.
 *
 * Protected originals are compared to git baseline ca72af2:subjects/civpro.json
 * (Civil Procedure). Char/word length ranks should be 2/3/3/2 when attainable;
 * wordRanks may be reported as warnings when ca72af2 keyed options constrain them.
 */
import fs from "node:fs";
import path from "node:path";
import cp from "node:child_process";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repo = path.resolve(__dirname, "..", "..");
const production = JSON.parse(fs.readFileSync(path.join(repo, "public", "subjects/civpro.json"), "utf8"));
const baseline = JSON.parse(
  cp.execFileSync("git", ["show", "ca72af2:subjects/civpro.json"], {
    cwd: repo,
    encoding: "utf8",
    maxBuffer: 50e6,
  })
);
const postIds = new Set(production.posts.map(p => p.id));
const allProdIds = new Map(production.quiz.map(q => [q.id, q.ruleId]));
const modes = { variant: 3, transfer: 5, synthesis: 2 };
const banned = /\b(always|never|every|whenever|automatically|categorically|necessarily|obviously|clearly|merely)\b/i;
const soft = /\b(exclusively|only possible|under no circumstances|regardless of|in all cases|without exception|cannot ever|may not ever)\b/i;
const optionPad = /on these record facts|given the briefing on these issues|as framed by the parties|under the governing procedural standard|on the concrete procedural record|\u00a0|\.{13,}$/;

function words(text) {
  return text.toLowerCase().replace(/[^a-z0-9'\s]/g, " ").split(/\s+/).filter(Boolean);
}
function grams(text, n = 8) {
  const w = words(text), out = [];
  for (let i = 0; i <= w.length - n; i++) out.push(w.slice(i, i + n).join(" "));
  return out;
}
function rank(options, correct, measure) {
  const values = options.map(measure);
  return 1 + values.filter(v => v < values[correct]).length;
}
function comparable(q) {
  const c = structuredClone(q);
  delete c.mode;
  return c;
}

let failed = false;
const files = process.argv.slice(2);
if (!files.length) {
  console.error("Usage: node scripts/check/audit-quiz-bank.mjs <bank.complete.json> [...]");
  process.exit(2);
}

for (const filename of files) {
  const bank = JSON.parse(fs.readFileSync(filename, "utf8"));
  const errors = [], warnings = [];
  const ruleId = bank[0]?.ruleId;
  if (bank.length !== 10) errors.push(`count ${bank.length}, expected 10`);
  if (!ruleId || bank.some(q => q.ruleId !== ruleId)) errors.push("mixed or missing ruleId");
  const ids = bank.map(q => q.id);
  if (new Set(ids).size !== ids.length) errors.push("duplicate IDs within bank");
  for (const [mode, expected] of Object.entries(modes)) {
    const actual = bank.filter(q => q.mode === mode).length;
    if (actual !== expected) errors.push(`${mode}=${actual}, expected ${expected}`);
  }
  const positions = [0, 1, 2, 3].map(i => bank.filter(q => q.correct === i).length);
  if (positions.join() !== "2,3,3,2") errors.push(`positions=${positions.join("/")}`);
  const charRanks = [1, 2, 3, 4].map(i => bank.filter(q => Array.isArray(q.options) && rank(q.options, q.correct, x => x.length) === i).length);
  const wordRanks = [1, 2, 3, 4].map(i => bank.filter(q => Array.isArray(q.options) && rank(q.options, q.correct, x => words(x).length) === i).length);
  if (charRanks.join() !== "2,3,3,2") errors.push(`charRanks=${charRanks.join("/")}`);
  if (wordRanks.join() !== "2,3,3,2") warnings.push(`wordRanks=${wordRanks.join("/")} (error only if attainable around ca72af2 keyed lengths)`);

  for (const q of bank) {
    if (!q.id || !q.ruleId || !q.linkedPostId || !q.topic || !q.mode) errors.push(`${q.id || "<missing>"}: missing contract field`);
    if (!postIds.has(q.linkedPostId)) errors.push(`${q.id}: invalid linkedPostId ${q.linkedPostId}`);
    if (!Array.isArray(q.options) || q.options.length !== 4) errors.push(`${q.id}: options != 4`);
    if (!Number.isInteger(q.correct) || q.correct < 0 || q.correct > 3) errors.push(`${q.id}: invalid correct`);
    if (typeof q.stem !== "string" || q.stem.length < 300 || !q.stem.trim().endsWith("?")) errors.push(`${q.id}: stem contract (${q.stem?.length || 0})`);
    if (/\.\?\s*$/.test(q.stem || "")) errors.push(`${q.id}: stem has broken call ".?"`);
    if (!q.explanation || !q.distractorNote) errors.push(`${q.id}: missing explanation/note`);
    const baselineQ = baseline.quiz.find(x => x.id === q.id);
    q.options?.forEach((o, i) => {
      if (typeof o === "string" && optionPad.test(o)) errors.push(`${q.id}[${i}]: stock pad / NBSP / long dots`);
      if (baselineQ?.options?.[i] === o) return;
      if (banned.test(o) || soft.test(o)) errors.push(`${q.id}[${i}]: cue '${o.match(banned)?.[0] || o.match(soft)?.[0]}'`);
    });
    const owner = allProdIds.get(q.id);
    if (owner && owner !== ruleId) errors.push(`${q.id}: collides with production rule ${owner}`);
  }

  const protectedIds = new Set(baseline.quiz.filter(q => q.ruleId === ruleId).map(q => q.id));
  const seenGrams = new Map();
  for (const q of bank) for (const g of grams(q.stem)) {
    const prior = seenGrams.get(g);
    if (prior && prior !== q.id && !(protectedIds.has(prior) && protectedIds.has(q.id))) errors.push(`8-gram overlap ${prior}/${q.id}: ${g}`);
    else seenGrams.set(g, q.id);
  }

  const protectedQs = baseline.quiz.filter(q => q.ruleId === ruleId);
  for (const old of protectedQs) {
    const now = bank.find(q => q.id === old.id);
    if (!now) errors.push(`protected ${old.id} missing`);
    else {
      if (now.stem !== old.stem || now.correct !== old.correct || now.explanation !== old.explanation) {
        errors.push(`protected ${old.id} stem/correct/explanation mismatch`);
      } else if (now.options?.[now.correct] !== old.options?.[old.correct]) {
        errors.push(`protected ${old.id} keyed option mismatch`);
      } else if (JSON.stringify(comparable(now)) !== JSON.stringify(comparable(old))) {
        warnings.push(`protected drift ${old.id}`);
      }
    }
  }

  console.log(JSON.stringify({ file: filename, ruleId, positions, charRanks, wordRanks, errors, warnings }, null, 2));
  if (errors.length) failed = true;
}
process.exit(failed ? 1 : 0);
