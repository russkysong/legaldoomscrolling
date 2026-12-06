#!/usr/bin/env node
/**
 * Write minified copies of the site scripts and stylesheet into a build output
 * folder (default dist/). index.html references the *.min.* names; the source
 * files in public/ are left untouched and nothing minified is committed.
 * JS goes through terser (devDependency); CSS gets a plain whitespace squeeze.
 * Usage: node scripts/build/minify-assets.mjs [outDir]
 */
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const out = path.resolve(process.argv[2] || path.join(root, "dist"));
const terser = path.join(root, "node_modules", ".bin", process.platform === "win32" ? "terser.cmd" : "terser");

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

const minName = (src) => src.replace(/\.(js|css)$/, ".min.$1");
const withNewline = (s) => (s.endsWith("\n") ? s : s + "\n");

function minifyCss(src) {
  return src
    .replace(/\/\*[\s\S]*?\*\//g, "")
    .replace(/\s+/g, " ")
    .replace(/\s*([{}:;,>~+])\s*/g, "$1")
    .replace(/;}/g, "}")
    .trim();
}

function minifyJs(file) {
  if (!fs.existsSync(terser)) throw new Error("terser is not installed: run npm install");
  return execFileSync(terser, [file, "-c", "-m", "--comments", "false"], {
    encoding: "utf8",
    maxBuffer: 20 * 1024 * 1024,
  });
}

for (const rel of [...JS_SOURCES, ...CSS_SOURCES]) {
  const file = path.join(out, rel);
  if (!fs.existsSync(file)) throw new Error(`missing ${rel} in ${out}`);
  const min = rel.endsWith(".css") ? minifyCss(fs.readFileSync(file, "utf8")) : minifyJs(file);
  fs.writeFileSync(path.join(out, minName(rel)), withNewline(min));
}
console.log(`minified ${JS_SOURCES.length + CSS_SOURCES.length} assets in ${path.relative(root, out) || out}`);
