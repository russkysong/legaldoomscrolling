#!/usr/bin/env node
// Copy only the public site into dist/ (the Pages output dir).
// Allowlist: anything not listed here never reaches the live site.
// Usage: node scripts/build/build-public.mjs [outDir]   (default: dist/)
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const out = path.resolve(process.argv[2] || path.join(root, "dist"));

const FILES = [
  "index.html", "_headers", "robots.txt", "sitemap.xml", "manifest.json",
  "favicon.svg", "apple-touch-icon.png", "icon-192.png", "icon-512.png", "og.png",
  "subjects.json", "learn-filled-rules.json", "404.html",
];
const ROOT_EXT = [".js", ".css"]; // app scripts and styles at the repo root
const DIRS = ["subjects", "avatars", "about", ".well-known"];

fs.rmSync(out, { recursive: true, force: true });
fs.mkdirSync(out, { recursive: true });

const copy = (rel) => {
  const src = path.join(root, rel);
  const dst = path.join(out, rel);
  fs.mkdirSync(path.dirname(dst), { recursive: true });
  fs.cpSync(src, dst, { recursive: true });
};

for (const f of FILES) {
  if (!fs.existsSync(path.join(root, f))) throw new Error(`missing public file: ${f}`);
  copy(f);
}
for (const f of fs.readdirSync(root)) {
  const st = fs.statSync(path.join(root, f));
  if (st.isFile() && ROOT_EXT.includes(path.extname(f))) copy(f);
}
for (const d of DIRS) {
  if (fs.existsSync(path.join(root, d))) copy(d);
}

// Guard: nothing internal may land in dist/.
const BANNED = /(^|\/)(AGENTS|CONSTITUTION|CONTEXT|SECURITY|program)\.md$|^(docs|scripts|tests|engine|functions|node_modules|\.superpowers|\.forgejo|\.cursor)\/|^(wrangler\.jsonc|package(-lock)?\.json|renovate\.json)$|\.md$/;
const walk = (dir, base = "") => fs.readdirSync(dir).flatMap((n) => {
  const rel = base ? `${base}/${n}` : n;
  return fs.statSync(path.join(dir, n)).isDirectory() ? walk(path.join(dir, n), rel) : [rel];
});
const files = walk(out);
const bad = files.filter((f) => BANNED.test(f));
if (bad.length) throw new Error(`internal files in dist/: ${bad.join(", ")}`);
console.log(`${path.relative(root, out) || out}: ${files.length} public files`);
