#!/usr/bin/env node
/**
 * PROPOSED (not wired into npm test; waits for the owner's call on QA HR19 r5 B1): a length-tell ratchet against a base.
 * tests/validate-quiz-padding.mjs only fails a correct option >= 50 chars longer than the next for evidence, wte and
 * crimpro (NEW_SUBJECT), so a civpro or pr edit can create a tell unseen. This check adds, for every subject:
 *   per question changed vs the base (any option text differs):
 *     T1  the correct option becomes the strictly longest option when it was not;
 *     T2  the correct option's lead over the next-longest grows to >= 50 chars when it was < 50;
 *     T3  the correct option becomes the only option that still ends in stock pad (FILLER of check-option-history.mjs);
 *   per subject (bank level): the share of questions whose correct option is longest, and the count with a >= 50 lead,
 *     must not rise above the base.
 * It loosens nothing: validate-quiz-padding keeps its rule unchanged.
 *   node scripts/check/check-length-tell.mjs [--base origin/main] [--json]
 */
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { FILLER } from "./check-option-history.mjs";
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const argv = process.argv.slice(2);
const base = argv.includes("--base") ? argv[argv.indexOf("--base") + 1] : "origin/main";
const SUBJECTS = ["civpro", "pr", "evidence", "crimpro", "wte", "family", "mpt"];
const PAD_END = new RegExp(`(?:${FILLER.map(f => f.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})[.…\\s]*$`, "i");
const mc = d => (d.quiz || []).filter(q => Array.isArray(q.options) && Number.isInteger(q.correct) && q.options.length > 1);
const lead = q => { const L = q.options.map(o => String(o).length); return L[q.correct] - Math.max(...L.filter((_, j) => j !== q.correct)); };
const onlyCorrectPadded = q => q.options.every((o, j) => PAD_END.test(String(o)) === (j === q.correct));
const bad = []; const rows = [];
for (const s of SUBJECTS) {
  const f = `subjects/${s}.json`; if (!fs.existsSync(path.join(root, "public", f))) continue;
  const cur = mc(JSON.parse(fs.readFileSync(path.join(root, "public", f), "utf8")));
  let old; try { old = mc(JSON.parse(execFileSync("git", ["show", `${base}:${f}`], { cwd: root, encoding: "utf8", maxBuffer: 1 << 28 }))); } catch { continue; }
  const O = new Map(old.map(q => [q.id, q]));
  const share = qs => ({ n: qs.length, longest: qs.filter(q => lead(q) > 0).length, gap50: qs.filter(q => lead(q) >= 50).length });
  const a = share(old), b = share(cur); rows.push({ s, base: a, head: b });
  if (b.longest / b.n > a.longest / a.n) bad.push(`${s}: correct-longest share ${(100 * a.longest / a.n).toFixed(1)}% -> ${(100 * b.longest / b.n).toFixed(1)}%`);
  if (b.gap50 > a.gap50) bad.push(`${s}: >=50-char lead ${a.gap50} -> ${b.gap50}`);
  for (const q of cur) {
    const p = O.get(q.id); if (!p || p.correct !== q.correct || JSON.stringify(p.options) === JSON.stringify(q.options)) continue;
    if (lead(q) > 0 && lead(p) <= 0) bad.push(`${s} ${q.id}: T1 correct option now longest (lead ${lead(q)})`);
    if (lead(q) >= 50 && lead(p) < 50) bad.push(`${s} ${q.id}: T2 lead ${lead(p)} -> ${lead(q)}`);
    if (onlyCorrectPadded(q) && !onlyCorrectPadded(p)) bad.push(`${s} ${q.id}: T3 only the correct option still ends in stock pad`);
  }
}
if (argv.includes("--json")) { fs.writeSync(1, JSON.stringify({ base, rows, bad }, null, 1) + "\n"); process.exit(bad.length ? 1 : 0); }
for (const b of bad) console.error("  " + b);
const kinds = { T1: bad.filter(b => b.includes(": T1")).length, T2: bad.filter(b => b.includes(": T2")).length, T3: bad.filter(b => b.includes(": T3")).length, bank: bad.filter(b => !/: T\d/.test(b)).length };
console.log(`check-length-tell (proposed) vs ${base}: ${bad.length} problem(s) ${JSON.stringify(kinds)}`);
process.exit(bad.length ? 1 : 0);
