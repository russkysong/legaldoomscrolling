#!/usr/bin/env node
/**
 * Emit minified root assets for Cloudflare Pages (deploys "." as-is).
 * JS via terser (npx, not a package.json dep). CSS via trivial squeeze.
 * --check fails if committed *.min.* are stale vs sources.
 */
import { execFileSync } from "child_process";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(__dirname, "..", "..");
const checkOnly = process.argv.includes("--check");

const JS_SOURCES = [
  "expand.js",
  "media.js",
  "quiz-picker.js",
  "fsrs.umd.js",
  "fsrs-bridge.js",
  "learn-core.js",
  "app.js",
  "fsrs-late.js",
];
const CSS_SOURCES = ["styles.css"];

function outName(src) {
  if (src.endsWith(".css")) return src.replace(/\.css$/, ".min.css");
  return src.replace(/\.js$/, ".min.js");
}

function minifyCss(src) {
  let out = src.replace(/\/\*[\s\S]*?\*\//g, "");
  out = out.replace(/\s+/g, " ");
  out = out.replace(/\s*([{}:;,>~+])\s*/g, "$1");
  out = out.replace(/;}/g, "}");
  return out.trim() + "\n";
}

function minifyJsWithTerser(srcPath) {
  // Prefer local bin if present; else npx --yes (no package.json dep).
  const local = path.join(root, "node_modules", ".bin", "terser");
  const bin = fs.existsSync(local) ? local : "npx";
  const args = fs.existsSync(local)
    ? [srcPath, "-c", "-m", "--comments", "false"]
    : ["--yes", "terser", srcPath, "-c", "-m", "--comments", "false"];
  return execFileSync(bin, args, { encoding: "utf8", cwd: root, maxBuffer: 20 * 1024 * 1024 });
}

function pct(before, after) {
  if (!before) return "0%";
  return `-${((1 - after / before) * 100).toFixed(1)}%`;
}

function processOne(rel, kind) {
  const srcPath = path.join(root, rel);
  if (!fs.existsSync(srcPath)) {
    console.error(`missing source ${rel}`);
    process.exitCode = 1;
    return;
  }
  const destRel = outName(rel);
  const destPath = path.join(root, destRel);
  const raw = fs.readFileSync(srcPath, "utf8");
  const min = kind === "css" ? minifyCss(raw) : minifyJsWithTerser(srcPath);
  const normalized = min.endsWith("\n") ? min : min + "\n";
  if (checkOnly) {
    if (!fs.existsSync(destPath)) {
      console.error(`missing ${destRel}`);
      process.exitCode = 1;
      return;
    }
    const existing = fs.readFileSync(destPath, "utf8");
    if (existing !== normalized) {
      console.error(`stale ${destRel} — run: npm run build:minify`);
      process.exitCode = 1;
      return;
    }
    console.log(`ok ${destRel} (${Buffer.byteLength(raw)} → ${Buffer.byteLength(normalized)} bytes, ${pct(Buffer.byteLength(raw), Buffer.byteLength(normalized))})`);
    return;
  }
  fs.writeFileSync(destPath, normalized);
  console.log(`wrote ${destRel} (${Buffer.byteLength(raw)} → ${Buffer.byteLength(normalized)} bytes, ${pct(Buffer.byteLength(raw), Buffer.byteLength(normalized))})`);
}

for (const rel of JS_SOURCES) processOne(rel, "js");
for (const rel of CSS_SOURCES) processOne(rel, "css");
if (checkOnly && process.exitCode) {
  console.error("minify check failed");
  process.exit(1);
}
