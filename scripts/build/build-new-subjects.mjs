#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { compileSubject } from "../lib/subject-bundle.mjs";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "..");

async function loadDirBundles(dir) {
  const skip = new Set(["personas.mjs", "catalog.mjs"]);
  const files = fs.readdirSync(dir).filter(f => f.endsWith(".mjs") && !skip.has(f) && !f.startsWith("_")).sort();
  const bundles = [];
  for (const file of files) {
    const mod = await import(pathToFileURL(path.join(dir, file)).href);
    const list = mod.bundles || (Array.isArray(mod.default) ? mod.default : []);
    if (Array.isArray(list)) bundles.push(...list);
    if (mod.quizzes && typeof mod.quizzes === "object") {
      for (const [id, quiz] of Object.entries(mod.quizzes)) {
        bundles.push({ rule: { id }, quiz });
      }
    }
    if (!Array.isArray(list) && !mod.quizzes) {
      throw new Error(`${file} must export bundles or quizzes`);
    }
  }
  return bundles;
}

function alignCatalog(catalog, bundles, label) {
  const byId = new Map();
  for (const bundle of bundles) {
    const id = bundle.rule?.id;
    if (!id) throw new Error(`${label} bundle missing rule.id`);
    const prev = byId.get(id) || {};
    const quiz = (bundle.quiz?.length === 10 ? bundle.quiz : prev.quiz);
    const post = bundle.post || prev.post;
    byId.set(id, { ...prev, ...bundle, quiz, post, rule: { ...prev.rule, ...bundle.rule } });
  }
  const missing = catalog.filter(r => (byId.get(r.id)?.quiz || []).length !== 10).map(r => r.id);
  const extra = [...byId.keys()].filter(id => !catalog.some(r => r.id === id));
  if (missing.length || extra.length) {
    throw new Error(`${label} catalog mismatch\n missing-or-short: ${missing.join(", ")}\n extra: ${extra.join(", ")}`);
  }
  return catalog.map(r => {
    const bundle = byId.get(r.id);
    return { ...bundle, rule: { ...r, ...bundle.rule, id: r.id, unit: r.unit, topic: r.topic } };
  });
}

async function buildOne(name, meta, personasMod, catalogMod, dataDir, outFile) {
  const { personas } = await import(pathToFileURL(personasMod).href);
  const { catalog } = await import(pathToFileURL(catalogMod).href);
  const raw = await loadDirBundles(dataDir);
  const bundles = alignCatalog(catalog, raw, name);
  const db = compileSubject({ meta, personas, bundles });
  const out = JSON.stringify(db, null, 2) + "\n";
  if (check) {
    const same = fs.existsSync(outFile) && fs.readFileSync(outFile, "utf8") === out;
    console.log(`${name}: ${same ? "in sync" : "OUT OF SYNC"} with ${path.relative(root, outFile)}`);
    if (!same) drift.push(name);
    return;
  }
  fs.writeFileSync(outFile, out);
  console.log(`${name}: rules=${db.rules.length} posts=${db.posts.length} quiz=${db.quiz.length} -> ${path.relative(root, outFile)}`);
}

// --check: rebuild in memory and fail if subjects/*.json differs from scripts/data (no files written).
const check = process.argv.includes("--check");
const sampleTree = (() => {
  try {
    return JSON.parse(fs.readFileSync(path.join(root, "public", "subjects/evidence.json"), "utf8")).meta?.version === "public-sample-v1";
  } catch {
    return false;
  }
})();
if (check && sampleTree) {
  console.log("build-new-subjects --check: skipped on public-sample-v1 tree");
  process.exit(0);
}
const only = process.argv.slice(2).find(a => !a.startsWith("--"));
const drift = [];
const jobs = [
  ["evidence", {
    topic: "Evidence — FRE / MBE (21 chapters)",
    subject: "Evidence",
    version: "2026-09-09-v14-evidence-quality",
  }, "scripts/data/evidence/personas.mjs", "scripts/data/evidence/catalog.mjs", "scripts/data/evidence", "subjects/evidence.json"],
  ["wte", {
    topic: "Wills, Trusts & Estates — UPC/UTC (23 units)",
    subject: "Wills, Trusts & Estates",
    version: "2026-09-09-v13-wte-quality",
  }, "scripts/data/wte/personas.mjs", "scripts/data/wte/catalog.mjs", "scripts/data/wte", "subjects/wte.json"],
  ["crimpro", {
    topic: "Constitutional Criminal Procedure — 4th/5th/6th + trial rights (MBE)",
    subject: "Constitutional Criminal Procedure",
    version: "2026-09-09-v14-crimpro-quality",
  }, "scripts/data/crimpro/personas.mjs", "scripts/data/crimpro/catalog.mjs", "scripts/data/crimpro", "subjects/crimpro.json"],
];

for (const [name, meta, personas, catalog, dir, out] of jobs) {
  if (only && only !== name) continue;
  await buildOne(
    name,
    meta,
    path.join(root, personas),
    path.join(root, catalog),
    path.join(root, dir),
    path.join(root, "public", out),
  );
}
if (check && drift.length) {
  console.error(`build-new-subjects --check: ${drift.join(", ")} differ from their scripts/data source; edit scripts/data and run npm run build:subjects`);
  process.exit(1);
}
