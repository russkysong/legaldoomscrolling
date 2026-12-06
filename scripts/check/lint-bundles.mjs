#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const dirs = ["scripts/data/evidence", "scripts/data/wte", "scripts/data/crimpro"];
const skip = new Set(["personas.mjs", "catalog.mjs"]);
const isBundleFile = (f) => f.endsWith(".mjs") && !skip.has(f) && !f.startsWith("_");
const GENERIC_SCENARIO_RE = /The court compiled a closed record with named exhibits/;
const LEGACY_FILLER_RE = /under the doctrine actually tested by this call|on the charged facts presented here|as a categorical rule controlling this hypo|on the governing doctrinal elements presented|which misstates the governing elements on these facts|a path that skips the required doctrinal showing on these facts|which is not how the governing probate or trust rule resolves these facts|without regard to the elements that decide this issue|when measured against the doctrine tested here|under the competing doctrinal path the bar sometimes confuses with this rule|without satisfying the threshold the controlling authority actually uses|which is not how this doctrine works on these parties' facts|treating a neighboring label as if it controlled the outcome|so \w+ could use that theory against \w+ to control/;
const FILLER_RE = /that path (?:skips|treats|invents)|which skips an element the governing statute|treating nonprobate immunity or family custom|as if (?:kinship, moral fault, or a title label could replace the governing statute|the fiduciary could pick whichever representation or title system felt cleaner|a neighboring doctrine controlled without the elements required here)/;
const CHOPPED_EXPLANATION_RE = /This option fails:.*\.{3,}|\b(?:t|th|tha|whic|becaus) fails on these facts/;
const STOCK_DISTRACTOR_RE = /as though a minority abandonment, half-blood, or laughing-heir rule controlled without enactment|under an older dower, blood-maxims, or privity shortcut that is not the majority rule|as though later medical decline rewrote the moment of execution|as though reliability and privilege questions were interchangeable|that theory would decide the case without the elements the doctrine actually requires|without regard to the testator's documented contemporaneous statements|This choice would have a different party walk away with the asset|This choice skips an element the majority doctrine actually requires/;
let ok = true;

for (const dir of dirs) {
  const abs = path.join(root, dir);
  if (!fs.existsSync(abs)) continue;
  for (const file of fs.readdirSync(abs).filter(isBundleFile).sort()) {
    const rel = path.join(dir, file);
    let mod;
    try {
      mod = await import(pathToFileURL(path.join(root, rel)).href + `?t=${Date.now()}`);
    } catch (err) {
      console.log(`FAIL ${rel} import: ${err.message}`);
      ok = false;
      continue;
    }
    const bundles = Array.isArray(mod.bundles) ? mod.bundles : [];
    const quizzes = mod.quizzes && typeof mod.quizzes === "object" ? mod.quizzes : null;
    if (!bundles.length && !quizzes) {
      console.log(`FAIL ${rel} no bundles or quizzes`);
      ok = false;
      continue;
    }
    const items = [
      ...bundles.map(b => ({ id: b.rule?.id, quiz: b.quiz, postRequired: Boolean(b.post) })),
      ...Object.entries(quizzes || {}).map(([id, quiz]) => ({ id, quiz, postRequired: false })),
    ];
    for (const [i, b] of items.entries()) {
      const id = b.id || `#${i}`;
      if (!b.id) { console.log(`FAIL ${rel} item ${i} missing rule.id`); ok = false; }
      if (!Array.isArray(b.quiz) || b.quiz.length !== 10) { console.log(`FAIL ${id} quiz ${b.quiz?.length} != 10`); ok = false; }
      for (const [qi, q] of (b.quiz || []).entries()) {
        if (GENERIC_SCENARIO_RE.test(q.scenario || "")) {
          console.log(`FAIL ${id} q${qi + 1} placeholder facts`);
          ok = false;
        }
        if ((q.wrongExplanations || []).some(text => CHOPPED_EXPLANATION_RE.test(text || ""))) {
          console.log(`FAIL ${id} q${qi + 1} chopped wrong-answer explanation`);
          ok = false;
        }
        if (!Array.isArray(q.options) || q.options.length !== 4) {
          console.log(`FAIL ${id} q${qi + 1} options ${q.options?.length}`);
          ok = false;
        }
        if (q.options?.some(o => !o || String(o).length < 8)) {
          console.log(`FAIL ${id} q${qi + 1} tiny option`);
          ok = false;
        }
        for (const [oi, option] of (q.options || []).entries()) {
          if (STOCK_DISTRACTOR_RE.test(String(option || "")) || FILLER_RE.test(String(option || "")) || LEGACY_FILLER_RE.test(String(option || ""))) {
            console.log(`FAIL ${id} q${qi + 1}[${oi}] stock distractor pad`);
            ok = false;
          }
        }
      }
    }
    console.log(`ok ${rel} items=${items.length}`);
  }
}

if (!ok) process.exit(1);
console.log("BUNDLE LINT PASSED");
