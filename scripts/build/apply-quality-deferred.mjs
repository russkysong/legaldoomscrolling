#!/usr/bin/env node
/**
 * Deferred quality pass:
 * 1) Purge abstract Synthesis:/navigation-meta stems (rewrite or honest relabel)
 * 2) Strip embedded STEM_PAD from sources
 * 3) Generate bank-wide wrongExplanations[] (source options[0]=correct => WE[0]=null)
 * 4) Rewrite bundle .mjs files in place
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const rewrites = JSON.parse(
  fs.readFileSync(path.join(root, "scripts/data/_synthesis_rewrites.json"), "utf8")
);

const STEM_PAD_RE =
  /\s*(?:The parties preserved every objection on a closed record with named exhibits and a stipulated chronology, the court took the issue under the governing standard after full briefing on these concrete facts, and no unstated local variation, unpreserved argument, or off-record stipulation changes the analysis\.|The court took argument on a closed record with named exhibits, a stipulated timeline, and preserved objections from both sides before ruling\.|The court must resolve the issue on these named facts under the governing standard without inventing unstated local shortcuts\.|Counsel lodged a timely objection, the court heard sidebar argument with the full exhibit binder open, and the ruling was entered on a clean transcript before the next witness was sworn\.)+/gi;

const dirs = [
  "scripts/data/evidence",
  "scripts/data/wte",
  "scripts/data/crimpro",
];

function cleanScenario(scenario) {
  let s = String(scenario || "").trim();
  s = s.replace(/^Synthesis:\s*/i, "");
  s = s.replace(STEM_PAD_RE, " ").replace(/\s+/g, " ").trim();
  // collapse duplicated leftover pad fragments
  s = s.replace(STEM_PAD_RE, " ").replace(/\s+/g, " ").trim();
  return s;
}

function splitClauses(note) {
  return String(note || "")
    .split(/(?<=\.)\s+/)
    .map((c) => c.trim())
    .filter((c) => c.length >= 20);
}

function tokenize(s) {
  return new Set(
    String(s || "")
      .toLowerCase()
      .replace(/[^a-z0-9\s]/g, " ")
      .split(/\s+/)
      .filter((w) => w.length > 3)
  );
}

function overlapScore(a, b) {
  const A = tokenize(a);
  const B = tokenize(b);
  let n = 0;
  for (const w of A) if (B.has(w)) n++;
  return n;
}

function reasonForWrong(option, explanation, distractorNote, clauses, used) {
  // Prefer unused distractorNote clause with best overlap to this option
  let best = null;
  let bestScore = -1;
  for (const c of clauses) {
    if (used.has(c)) continue;
    const score = overlapScore(option, c) * 3 + overlapScore(explanation, c);
    if (score > bestScore) {
      bestScore = score;
      best = c;
    }
  }
  if (best && bestScore > 0) {
    used.add(best);
    return best.endsWith(".") ? best : `${best}.`;
  }

  // Craft a specific one-liner from the option claim
  const claim = String(option || "")
    .replace(/\s+/g, " ")
    .trim()
    .replace(/\.$/, "");
  const expl = String(explanation || "").trim();

  if (distractorNote && distractorNote.length >= 24 && clauses.length === 0) {
    return `${claim} fails on these facts. ${distractorNote}`;
  }
  if (expl) {
    return `This option fails: ${claim}. ${expl}`;
  }
  return `This option fails under the governing rule on these facts: ${claim}.`;
}

function buildWrongExplanations(q) {
  if (Array.isArray(q.wrongExplanations) && q.wrongExplanations.length === 4) {
    // Keep author-supplied (already source-aligned: null at 0)
    return q.wrongExplanations;
  }
  const options = q.options || [];
  if (options.length !== 4) return undefined;
  const clauses = splitClauses(q.distractorNote);
  const used = new Set();
  const we = [null, null, null, null];
  for (let i = 1; i < 4; i++) {
    we[i] = reasonForWrong(options[i], q.explanation, q.distractorNote, clauses, used);
  }
  // If all three identical and long, try to differentiate with option-leading phrases
  if (we[1] && we[1] === we[2] && we[2] === we[3]) {
    for (let i = 1; i < 4; i++) {
      const head = String(options[i]).trim();
      we[i] = `${head} is not the governing path on these facts. ${String(q.distractorNote || q.explanation || "")}`;
    }
  }
  return we;
}

function writeBundles(relDir, bundles) {
  const abs = path.join(root, relDir);
  // Group by original file — we reloaded per file, so caller writes per file
  const text = `export const bundles = ${JSON.stringify(bundles, null, 2)};\n`;
  return text;
}

const stats = {
  synthesisRewritten: 0,
  synthesisStripped: 0,
  padStripped: 0,
  weAdded: 0,
  weKept: 0,
  filesWritten: 0,
  quizTotal: 0,
};

for (const dir of dirs) {
  const abs = path.join(root, dir);
  const files = fs
    .readdirSync(abs)
    .filter(
      (f) =>
        f.endsWith(".mjs") &&
        !["personas.mjs", "catalog.mjs"].includes(f) &&
        !f.startsWith("_")
    )
    .sort();

  for (const file of files) {
    const rel = path.join(dir, file);
    const mod = await import(pathToFileURL(path.join(root, rel)).href + `?t=${Date.now()}`);
    const bundles = mod.bundles;
    if (!Array.isArray(bundles)) throw new Error(`No bundles in ${rel}`);
    let changed = false;

    for (const b of bundles) {
      const ruleId = b.rule?.id;
      (b.quiz || []).forEach((q, i) => {
        stats.quizTotal++;
        const key = `${ruleId}#${i}`;
        const before = String(q.scenario || "");
        const hadPad = STEM_PAD_RE.test(before);
        const hadSyn = /^Synthesis:/i.test(before.trim());

        if (rewrites[key]) {
          const r = rewrites[key];
          q.scenario = cleanScenario(r.scenario);
          if (r.call) q.call = r.call;
          if (Array.isArray(r.options) && r.options.length === 4) q.options = r.options;
          if (r.explanation) q.explanation = r.explanation;
          if (r.distractorNote) q.distractorNote = r.distractorNote;
          if (Array.isArray(r.wrongExplanations)) q.wrongExplanations = r.wrongExplanations;
          stats.synthesisRewritten++;
          changed = true;
        } else if (hadSyn || hadPad) {
          const cleaned = cleanScenario(before);
          if (cleaned !== before.trim()) {
            q.scenario = cleaned;
            changed = true;
            if (hadSyn) stats.synthesisStripped++;
            if (hadPad) stats.padStripped++;
          }
        } else {
          // still clean any residual pad
          const cleaned = cleanScenario(before);
          if (cleaned !== before.trim()) {
            q.scenario = cleaned;
            changed = true;
            stats.padStripped++;
          }
        }

        // Ensure scenario does not still start with Synthesis:
        if (/^Synthesis:/i.test(String(q.scenario || "").trim())) {
          q.scenario = cleanScenario(q.scenario);
          changed = true;
        }

        const beforeWe = q.wrongExplanations;
        const we = buildWrongExplanations(q);
        if (we) {
          if (!beforeWe) {
            q.wrongExplanations = we;
            stats.weAdded++;
            changed = true;
          } else {
            stats.weKept++;
          }
        }
      });
    }

    if (changed) {
      fs.writeFileSync(path.join(root, rel), writeBundles(dir, bundles));
      stats.filesWritten++;
      console.log(`wrote ${rel}`);
    }
  }
}

console.log(JSON.stringify(stats, null, 2));
fs.writeFileSync(
  path.join(root, "scripts/data/_deferred_stats.json"),
  JSON.stringify(stats, null, 2)
);
