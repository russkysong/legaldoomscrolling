#!/usr/bin/env node
// Build learn-filled-rules.json (shipped, read by the Learn tab) and docs/learn-filled-rules-2026-10-18.md (provenance
// for review) from scripts/data/learn-filled-picks.json.
// Picks are whole sentences copied from the same rule's bank items. This script never edits a sentence: it finds every
// bank item of that rule whose text contains the sentence verbatim and records those ids; a sentence with no match fails.
// Usage: node scripts/build/build-learn-filled.mjs [--check]   (--check: fail if the committed outputs are stale)
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const require = createRequire(import.meta.url);
const L = require(path.join(root, "public", "learn-core.js"));
const picks = JSON.parse(fs.readFileSync(path.join(root, "scripts/data/learn-filled-picks.json"), "utf8"));
const catalog = JSON.parse(fs.readFileSync(path.join(root, "public", "subjects.json"), "utf8")).subjects;
const OUT_JSON = path.join(root, "public", "learn-filled-rules.json");
const OUT_MD = path.join(root, "docs/learn-filled-rules-2026-10-18.md");

/** Every text field of a rule's bank items, as [sourceId, text]. Exported shape is mirrored in tests/run-learn-filled-test.mjs. */
export function ruleTexts(bundle, ruleId) {
  const out = [];
  for (const p of bundle.posts || []) {
    if (!p || p.ruleId !== ruleId) continue;
    if (p.body) out.push([p.id + "#body", p.body]);
    if (p.hook) out.push([p.id + "#hook", p.hook]);
    (p.cards || []).forEach((c, i) => c && c.body && out.push([`${p.id}#card${i}`, c.body]));
    ((p.media && p.media.steps) || []).forEach((c, i) => c && c.body && out.push([`${p.id}#step${i}`, c.body]));
  }
  for (const q of bundle.quiz || []) {
    if (!q || q.ruleId !== ruleId) continue;
    if (q.explanation) out.push([q.id + "#explanation", q.explanation]);
    // Only the keyed answer can be a source; a wrong option states something false by design.
    const key = (q.options || [])[q.correct];
    if (Number.isInteger(q.correct) && key) out.push([`${q.id}#option${q.correct}`, key]);
    if (q.model) out.push([q.id + "#model", q.model]);
  }
  return out;
}

const result = { generatedBy: "scripts/build/build-learn-filled.mjs", subjects: {}, unfilled: picks.unfilled || {} };
const md = [
  "# Learn: rule text filled from the bank (2026-10-18)",
  "",
  "Topics that had no Blackletter or rule card. Each rule below is whole sentences copied from that topic's own bank items",
  "(quiz explanations and post bodies); the ids after each sentence are every item that contains it word for word.",
  "Source picks: `scripts/data/learn-filled-picks.json`. Built by `node scripts/build/build-learn-filled.mjs`; checked by `tests/run-learn-filled-test.mjs`.",
  ""
];
let failed = 0, filledCount = 0;
for (const [sid, topics] of Object.entries(picks)) {
  if (sid === "unfilled") continue;
  const meta = catalog.find(s => s.id === sid);
  const bundle = JSON.parse(fs.readFileSync(path.join(root, "public", meta.file), "utf8"));
  result.subjects[sid] = {};
  md.push(`## ${meta.name}`, "");
  for (const [rid, sentences] of Object.entries(topics)) {
    const rule = bundle.rules.find(r => r && r.id === rid);
    if (!rule) { console.error(`FAIL ${sid}/${rid}: no such rule`); failed++; continue; }
    if (L.topicLesson(bundle, rid).length) { console.error(`FAIL ${sid}/${rid}: topic already has rule text`); failed++; continue; }
    const texts = ruleTexts(bundle, rid);
    const entry = { cite: rule.cite, sentences: [] };
    md.push(`### ${rule.cite} (\`${rid}\`)`, "");
    sentences.forEach((s, i) => {
      const sources = texts.filter(([, t]) => t.includes(s)).map(([id]) => id);
      if (!sources.length) { console.error(`FAIL ${sid}/${rid} sentence ${i + 1}: not found verbatim in the bank: ${s}`); failed++; }
      entry.sentences.push({ text: s, sources });
      md.push(`${i + 1}. ${s}`, `   - sources: ${sources.map(x => "`" + x + "`").join(", ")}`);
    });
    md.push("");
    result.subjects[sid][rid] = entry;
    filledCount++;
  }
}
const unf = Object.entries(result.unfilled).flatMap(([sid, m]) => Object.entries(m).map(([rid, why]) => `- ${sid}/\`${rid}\`: ${why}`));
md.push("## Left empty", "", ...(unf.length ? unf : ["None"]), "");
if (failed) { console.error(`${failed} problem(s)`); process.exit(1); }
const json = JSON.stringify(result, null, 1) + "\n";
const text = md.join("\n");
if (process.argv.includes("--check")) {
  const stale = [[OUT_JSON, json], [OUT_MD, text]].filter(([f, c]) => !fs.existsSync(f) || fs.readFileSync(f, "utf8") !== c);
  if (stale.length) { console.error("stale: " + stale.map(([f]) => path.relative(root, f)).join(", ")); process.exit(1); }
  console.log(`ok learn-filled outputs current (${filledCount} topics)`);
} else {
  fs.writeFileSync(OUT_JSON, json);
  fs.writeFileSync(OUT_MD, text);
  console.log(`wrote learn-filled-rules.json + docs/learn-filled-rules-2026-10-18.md (${filledCount} topics, ${unf.length} left empty)`);
}
