#!/usr/bin/env node
/**
 * Regression guard for the Mac + main combine (combine/mac-plus-main-2026-10-26, docs/combine-mac-main-2026-10-26.md).
 * Every subject-text leaf that main changed after the merge base must not come back in a pre-main form:
 *   reverted   the current text equals the merge-base text that main replaced (a main fix lost to hunk resolution)
 *   re-cut     main extended a cut base text, and the current text is again a strict prefix of main's longer text
 *              (QA HR19 LDS #15 r1: p-bms hook "Bristol-Myers Squibb Co." vs main's full hook)
 * A leaf the Mac pass rewrote into different text passes; so does an item the combine removed entirely.
 *
 *   node scripts/check/check-main-fixes.mjs              # exit 1 on any finding
 *   node scripts/check/check-main-fixes.mjs --json
 *   node scripts/check/check-main-fixes.mjs --self-test
 *   node scripts/check/check-main-fixes.mjs --audit [--head <ref>]   # counts behind docs/combine-mac-main-2026-10-26.md
 *                                                              # "Main fixes re-checked" (head = working tree by default)
 *
 * BASE and MAIN are the combine's merge base and the main commit it merged (merge commit 7dd1b3f, parents 6e743e3 and
 * 5c0343c; `git merge-base 6e743e3 5c0343c` = ddb7a50). A clone without those commits (shallow) cannot run the check.
 */
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
export const BASE = "ddb7a50a6ab26e12e4d50985b38394c3743849fc";
export const MAIN = "5c0343cfa1679ae31253fb2454d854d0eab5b749";
export const MAC = "6e743e305fe8fa7f0ac8ad64d8d2f35045cf8f6a";
const SUBJECTS = ["civpro", "pr", "crimpro", "evidence", "wte", "family", "mpt"];

/** flatten JSON to leaf paths; arrays of objects with unique ids are keyed by id, other arrays by index */
export function flat(o, p = "", out = new Map()) {
  if (Array.isArray(o)) {
    const ids = o.map(x => (x && typeof x === "object" && !Array.isArray(x) ? x.id : undefined));
    const keyed = o.length > 0 && ids.every(Boolean) && new Set(ids).size === ids.length;
    o.forEach((v, i) => flat(v, `${p}/${keyed ? v.id : i}`, out));
  } else if (o && typeof o === "object") for (const [k, v] of Object.entries(o)) flat(v, p ? `${p}/${k}` : k, out);
  else out.set(p, o);
  return out;
}
const core = s => String(s).trim().replace(/[\s.…,;:]+$/, "");
/** findings for one file given parsed base, main and current trees */
export function compareTrees(file, base, main, cur) {
  const B = flat(base), M = flat(main), C = flat(cur), out = [];
  for (const [k, m] of M) {
    if (typeof m !== "string" || !B.has(k)) continue;
    const b = B.get(k);
    if (b === m || !C.has(k)) continue;
    const c = C.get(k);
    if (c === m) continue;
    if (c === b) { out.push({ id: `${file}#${k}`, kind: "reverted", current: c, main: m }); continue; }
    const repair = typeof b === "string" && m.length > b.length && m.startsWith(core(b));
    if (repair && typeof c === "string" && core(c).length < m.length && m.startsWith(core(c)))
      out.push({ id: `${file}#${k}`, kind: "re-cut", current: c, main: m });
  }
  return out;
}
function git(args) { return execFileSync("git", args, { cwd: root, encoding: "utf8", maxBuffer: 1 << 30, stdio: ["ignore", "pipe", "pipe"] }); }
function show(ref, file) { try { return JSON.parse(git(["show", `${ref}:${file}`])); } catch { return null; } }


const STOCK_PAD = "could use that theory against";
const toks = s => String(s).toLowerCase().match(/[\w'’]+/g) || [];
/** audit: every leaf where main changed base and head differs from main, by category, plus main's cut repairs */
function audit(headRef) {
  const n = { headIsBase: [], combineEdited: [], headIsMac: 0, prefixHits: 0, prefixPad: 0, suffixHits: 0, suffixPad: 0, suffixOther: [],
    repairs: 0, repairSame: 0, repairRewritten: 0, repairCutAgain: [] };
  for (const s of SUBJECTS) {
    const file = `subjects/${s}.json`;
    const b = show(BASE, file), m = show(MAIN, file), mac = show(MAC, file);
    const h = headRef ? show(headRef, file) : (fs.existsSync(path.join(root, "public", file)) ? JSON.parse(fs.readFileSync(path.join(root, "public", file), "utf8")) : null);
    if (!b || !m) continue;
    const B = flat(b), M = flat(m), X = flat(mac || {}), H = flat(h || {});
    for (const k of new Set([...B.keys(), ...M.keys()])) {
      const bv = B.get(k), mv = M.get(k), xv = X.get(k), hv = H.get(k);
      if (mv === bv || hv === mv) continue;
      const id = `${file}#${k}`;
      if (hv === bv && xv === bv) { n.headIsBase.push(id); continue; }
      if (hv !== xv) { n.combineEdited.push(id); continue; }
      n.headIsMac++;
      if (typeof mv !== "string" || typeof hv !== "string") continue;
      const c = core(hv);
      if (c.length >= 3 && mv.startsWith(c) && mv.length > c.length + 3) { n.prefixHits++; if (mv.includes(STOCK_PAD)) n.prefixPad++; }
      const ht = toks(hv), mt = toks(mv);
      if (ht.length < 3) continue;
      const end = ht.slice(-3).join(" ");
      for (let i = 0; i + 3 <= mt.length; i++) if (mt.slice(i, i + 3).join(" ") === end) {
        const rest = mt.slice(i + 3).join(" ");
        if (mt.length - i - 3 >= 4 && !ht.join(" ").includes(rest)) { n.suffixHits++; if (rest.includes(STOCK_PAD)) n.suffixPad++; else n.suffixOther.push(id); }
        break;
      }
    }
    for (const [k, mv] of M) {
      const bv = B.get(k);
      if (typeof mv !== "string" || typeof bv !== "string" || mv === bv) continue;
      const cb = core(bv);
      if (!(cb.length >= 3 && mv.startsWith(cb) && mv.length > cb.length + 2)) continue;
      n.repairs++;
      const hv = H.get(k);
      if (hv === mv) n.repairSame++;
      else if (typeof hv === "string" && mv.startsWith(core(hv)) && mv.length > core(hv).length + 2) n.repairCutAgain.push(`${file}#${k}`);
      else n.repairRewritten++;
    }
  }
  console.log(JSON.stringify({ base: BASE, main: MAIN, mac: MAC, head: headRef || "working tree", ...n }, null, 2));
}

function selfTest() {
  let fail = 0;
  const must = (c, m) => { if (!c) { console.error("self-test:", m); fail++; } };
  const hook = "Bristol-Myers Squibb Co. v. Superior Court, 582 U.S. 255 (2017) — the end of 'sue everyone, everywhere, together.'";
  const tree = (h, o) => ({ posts: [{ id: "p-bms", hook: h }, { id: "p-x", hook: "Same." }], quiz: [{ id: "q1", options: [o, "B"] }] });
  const base = tree("Bristol-Myers Squibb Co.", "Old wrong option on this record.");
  const main = tree(hook, "Main fixed option.");
  const kinds = cur => compareTrees("s.json", base, main, cur).map(f => `${f.id}:${f.kind}`).sort().join(",");
  must(kinds(tree("Bristol-Myers Squibb Co.", "Main fixed option.")) === "s.json#posts/p-bms/hook:reverted", "base text restored over main's fix not caught");
  must(kinds(tree("Bristol-Myers Squibb Co. v. Superior Court", "Main fixed option.")) === "s.json#posts/p-bms/hook:re-cut", "re-cut of main's repair not caught");
  must(kinds(tree(hook, "Old wrong option on this record.")) === "s.json#quiz/q1/options/0:reverted", "reverted option not caught");
  must(kinds(tree(hook, "Main fixed option.")) === "", "main's text flagged");
  must(kinds(tree("BMS ended nationwide mass joinder of unrelated claims.", "A Mac rewrite of the option.")) === "", "rewrite flagged");
  must(kinds({ posts: [{ id: "p-x", hook: "Same." }], quiz: [] }) === "", "removed item flagged");
  if (fail) process.exit(1);
  console.log("ok check-main-fixes self-test (reverted and re-cut main fixes caught; main text, rewrites and removed items pass)");
}

function main() {
  const args = process.argv.slice(2);
  if (args.includes("--self-test")) return selfTest();
  if (args.includes("--audit")) { const i = args.indexOf("--head"); return audit(i >= 0 ? args[i + 1] : null); }
  for (const c of [BASE, MAIN]) {
    try { git(["cat-file", "-e", `${c}^{commit}`]); }
    catch { console.error(`check-main-fixes: commit ${c.slice(0, 7)} is not in this clone (shallow?). Fetch full history: git fetch --unshallow`); process.exit(2); }
  }
  const findings = []; let files = 0;
  for (const s of SUBJECTS) {
    const file = `subjects/${s}.json`, p = path.join(root, "public", file);
    const b = show(BASE, file), m = show(MAIN, file);
    if (!b || !m || !fs.existsSync(p)) continue;
    files++;
    findings.push(...compareTrees(file, b, m, JSON.parse(fs.readFileSync(p, "utf8"))));
  }
  if (args.includes("--json")) { console.log(JSON.stringify({ base: BASE, main: MAIN, findings }, null, 2)); process.exit(findings.length ? 1 : 0); }
  for (const f of findings) console.error(`  ${f.id} [${f.kind}] current: ${f.current.slice(0, 120)}  || main: ${f.main.slice(0, 120)}`);
  console.log(`check-main-fixes: ${files} subject files vs base ${BASE.slice(0, 7)} and main ${MAIN.slice(0, 7)}, ${findings.length} main fixes lost`);
  process.exit(findings.length ? 1 : 0);
}
main();
