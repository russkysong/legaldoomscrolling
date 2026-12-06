#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const skip = new Set(["personas.mjs", "catalog.mjs"]);

async function report(name) {
  const dir = path.join(root, "scripts/data", name);
  const { catalog } = await import(pathToFileURL(path.join(dir, "catalog.mjs")).href);
  const byId = new Map();
  const files = fs.readdirSync(dir).filter(f => f.endsWith(".mjs") && !skip.has(f) && !f.startsWith("_")).sort();
  for (const file of files) {
    const mod = await import(pathToFileURL(path.join(dir, file)).href + `?t=${Date.now()}`);
    const list = mod.bundles || (Array.isArray(mod.default) ? mod.default : []);
    const incoming = [];
    if (Array.isArray(list)) incoming.push(...list);
    if (mod.quizzes && typeof mod.quizzes === "object") {
      for (const [id, quiz] of Object.entries(mod.quizzes)) {
        incoming.push({ rule: { id }, quiz });
      }
    }
    for (const bundle of incoming) {
      const id = bundle.rule?.id;
      if (!id) continue;
      const prev = byId.get(id) || {};
      // Same merge as scripts/build/build-new-subjects.mjs: a 10-item quiz wins over a shorter one.
      const quiz = (bundle.quiz?.length === 10 ? bundle.quiz : prev.quiz);
      byId.set(id, { ...prev, quiz });
    }
  }
  const covered = catalog.filter(r => (byId.get(r.id)?.quiz || []).length === 10);
  const missing = catalog.filter(r => (byId.get(r.id)?.quiz || []).length !== 10).map(r => r.id);
  console.log(`${name}: ${covered.length}/${catalog.length} rules  missing=${missing.length ? missing.join(", ") : "none"}`);
  return missing.length;
}

const n = (await report("evidence")) + (await report("wte"));
process.exit(n ? 1 : 0);
