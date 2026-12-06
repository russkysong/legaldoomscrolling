#!/usr/bin/env node
// Build the deployable site: copy public/ into dist/ (the Pages output dir),
// then write the minified assets next to their sources.
// Everything under public/ is served; nothing outside it can reach the site.
// Usage: node scripts/build/build-public.mjs [outDir]   (default: dist/)
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const src = path.join(root, "public");
const out = path.resolve(process.argv[2] || path.join(root, "dist"));

// Files every build must contain at the output root.
const REQUIRED = [
  "index.html", "404.html", "_headers", "robots.txt", "sitemap.xml", "manifest.json",
  "favicon.svg", "apple-touch-icon.png", "icon-192.png", "icon-512.png", "og.png",
  "subjects.json", "learn-filled-rules.json", ".well-known/security.txt",
];

fs.rmSync(out, { recursive: true, force: true });
fs.cpSync(src, out, { recursive: true });
execFileSync(process.execPath, [path.join(root, "scripts", "build", "minify-assets.mjs"), out], { stdio: "inherit" });

const walk = (dir, base = "") => fs.readdirSync(dir).flatMap((n) => {
  const rel = base ? `${base}/${n}` : n;
  return fs.statSync(path.join(dir, n)).isDirectory() ? walk(path.join(dir, n), rel) : [rel];
});
const files = walk(out);

const missing = REQUIRED.filter((f) => !files.includes(f));
if (missing.length) throw new Error(`missing from ${path.relative(root, out) || out}: ${missing.join(", ")}`);

// Guard: no markdown or internal files may be served.
const BANNED = /\.md$|(^|\/)(AGENTS|CONSTITUTION|CONTEXT|program)\.|^(docs|scripts|tests|engine|functions|node_modules|\.forgejo|\.cursor)\/|^(wrangler\.jsonc|package(-lock)?\.json|renovate\.json)$/;
const bad = files.filter((f) => BANNED.test(f));
if (bad.length) throw new Error(`internal files in ${path.relative(root, out) || out}: ${bad.join(", ")}`);
console.log(`${path.relative(root, out) || out}: ${files.length} public files`);
