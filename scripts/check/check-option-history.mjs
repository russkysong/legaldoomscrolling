#!/usr/bin/env node
/**
 * Fails when a quiz option is a cut-off prefix of a longer version of the same option in git history.
 * For each option (same subject file, question id and option index) it reads every historic version reachable in
 * this repo (all refs, reflogs, and unreachable commits) and asks: is the current text, ignoring a trailing period,
 * dots and stock filler, a strict word prefix of a historic version that continues the same sentence?
 *   history-cut   the historic version continues past the current last word with real words, with no sentence end in
 *                 between (QA HR19 r4: "…can never arise under federal." vs "…under federal law.").
 *   history-cut   also when the cut is followed by stock filler: the text left after stripping the filler tail is a strict
 *                 word prefix of a historic version that continues with real words (QA HR19 r5: "…can never arise on this
 *                 record." vs "…can never arise under federal law.").
 *   filler-tail   the current text carries stock generator filler after a point where history ends the sentence
 *                 ("…findings on damages on based on the chronological docket." vs "…findings on damages.").
 * A continuation made only of stock filler ("…, on the facts presented.", "… under these circumstances") does not count.
 *
 *   node scripts/check/check-option-history.mjs                 # exit 1 on any finding not in the reviewed list
 *   node scripts/check/check-option-history.mjs --json          # findings with the longer historic versions
 *   node scripts/check/check-option-history.mjs --repos a,b     # also read the object databases of other clones (broken ones are skipped)
 *   node scripts/check/check-option-history.mjs --self-test
 *   node scripts/check/check-option-history.mjs --dir .lds-content --repos <old clone>   # scan the private bank's options
 *     (its own exception list); the bank checkout and --repos clones supply the history
 *
 * Reviewed findings live in scripts/check/option-history-exceptions.json keyed by "<file>#quiz/<id>/options/<i>" with the
 * sha256 of the exact current text and a reason; an entry that is gone, edited, or no longer flagged is stale and fails.
 * A shallow clone has no history to compare against, so the scan fails unless --allow-shallow is given.
 */
import { createHash } from "node:crypto";
import { execFileSync, spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
// A site tree has subjects/ at its top (the private bank checkout) or under public/ (this repo).
const siteDir = d => (fs.existsSync(path.join(d, "subjects")) ? d : path.join(d, "public"));
const SUBJECTS = ["civpro", "pr", "crimpro", "evidence", "wte", "family", "mpt"];

// Stock filler the generators appended to options (each phrase occurs after unrelated options in many questions;
// the list was taken from those repeated tails in the history scan of 2026-10-18).
export const FILLER = [
  "under these circumstances", "on the facts before the court", "on the facts presented in this engagement", "on the facts presented",
  "on this procedural record", "in light of the preserved objections", "considering the concrete requested remedy",
  "based on the chronological docket history", "after considering all allegations and the motion's procedural posture",
  "based on the lawyer's role and the client's instructions as recited", "in light of the client's relationship to counsel",
  "on these facts and without an additional exception", "on these licensing facts", "on this record", "on these facts", "in this posture", "under this standard",
  "for this dispute", "under these facts", "given the posture of the case", "given the posture", "as presented here", "as framed here",
  "for present purposes", "in this setting", "on the concrete procedural record", "under the governing procedural standard",
  "under the governing standard", "on the complete record described", "under the sequence of events given",
  "given the briefing on these issues", "even when the remaining circumstances in the question are considered together",
  "given the arrangement as it actually operates", "based on what the lawyer knew at the time", "on these record facts",
  "because a nearby contests or tax doctrine is being asked to decide this administration", "in light of docket chronology shown",
  "as framed by the parties here", "considering preserved objections carefully", "based on timing and prejudice findings",
  "reflecting the requested remedy sought", "in light of the stated communications", "in this procedural posture", "in this procedural",
  "under the timeline and communications stated here", "considering the payment or gift at issue in this scenario",
  "even when the other stated facts are weighed together",
  // Stock tails the Mac content pass (wip/mac-2026-10-26) stripped from options; each repeats after unrelated options in
  // many questions (list them with `node scripts/check/check-option-history.mjs --json` on combine/mac-plus-main-2026-10-26).
  "which skips an element the governing statute actually requires on these facts",
  "on these charged facts as presented",
  "given the record the court must apply",
  "when measured against the doctrine tested here",
  "under the competing doctrinal path the bar sometimes confuses with this rule",
  "a path that skips the required doctrinal showing on these facts",
  "under the doctrine actually tested by this call",
  "on the governing doctrinal elements presented",
  "under the governing constitutional standard",
  "as a categorical rule controlling this hypo",
  "under a categorical rule controlling this hypo",
  "without satisfying the threshold the controlling authority actually uses",
  "which misstates the governing elements on these facts",
  "on the facts as preserved in the trial record",
  "under the facts preserved for review",
  "without regard to the elements that decide this issue",
  "contrary to how the doctrine allocates the burden here",
  "on the charged facts",
  "as a mandatory rule that no trial court may qualify or limit",
  "overlooking a required foundation step in this setting",
  "as if a neighboring doctrine controlled without the elements required here",
  "in this procedural setting",
  "which is not how this doctrine works on these parties facts",
  "and no finding of that kind is required or permitted on this record",
  "when measured against the doctrine the call actually tests",
  "which is not how the governing probate or trust rule resolves these facts",
  "on the charged facts presented in this problem record",
  "which overstates a nearby doctrine and ignores the facts that actually matter",
  "even though that rule is not the governing majority approach on this pattern",
  "that path treats labels as outcomes without the governing test",
  "treating nonprobate immunity or family custom as if it rewrote the code distribution",
  "as if kinship moral fault or a title label could replace the governing statute",
  "on the idea that actual survival oral promises or fairness charts override the writing rules",
  "on a discarded common law theory the majority code does not apply to this estate",
  "as if the fiduciary could pick whichever representation or title system felt cleaner",
  "even if every relative objects to that outcome in probate court",
  "regardless of whether the instrument was duly attested or holographic",
  "for purposes of the issue actually posed here",
  "as the suppression motion frames this precise dispute",
  "under the doctrine as applied to these facts",
  "on the charged facts presented here",
  "rather than substituting a lookalike doctrine that the facts do not support under the governing code",
];
const FUNC = new Set(("the a an of to with for and or nor by in on at from that under before after whether their its his her this these " +
  "those each every any some than because if when while into upon about against between among through without within which who may " +
  "must can is are was were be has have had not as per via unless until during over such").split(" "));
const words = s => (s.toLowerCase().match(/[a-z0-9]+/g) || []);
// Templated generator tails with names and quoted stem chunks spliced in (WTE wrong options); a historic version whose
// continuation contains one is the padded version, not the original sentence.
export const GENERATOR_TAIL = /mixing that miss with|invoked that lookalike rule instead of the graded doctrine|as if that neighboring path decided|from enforcing the majority rule|could use that theory against|skip the elements \w+ actually needs|as if \w+ lost\b/i;
// A phrase with a single content word ("on these facts", "in this posture") is short: it only counts as filler when the
// whole phrase appears word for word, so "of the facts" or a lone "record" is not swallowed as "on these facts"/"on this record"
// (QA HR19 LDS #15 r1: short generic tails widened the allowlist).
const FG = FILLER.map(f => words(f)).map(w => ({ all: w, content: w.filter(x => !FUNC.has(x)) })).filter(f => f.content.length)
  .map(f => ({ ...f, short: f.content.length === 1, lead: f.all.findIndex(x => !FUNC.has(x)) }));
/** exact word-for-word match of a short phrase whose first content word sits at ws[i]; returns words consumed from i */
function exactShort(ws, i, f) {
  const before = f.all.slice(0, f.lead), after = f.all.slice(f.lead);
  if (i < before.length || before.some((x, n) => ws[i - before.length + n] !== x)) return 0;
  return after.every((x, n) => ws[i + n] === x) ? after.length : 0;
}
const FIRST = new Set(FG.flatMap(f => f.content));

/** true when ws (lowercase words) holds only stock filler: whole filler phrases, function-word noise between them, and
 *  cut-off pieces of filler (a filler phrase's leading words at the end, or a clipped filler word such as "con").
 *  A lone real word is not filler: "facts" alone is not "on these facts" unless a function word leads into it. */
export function onlyFiller(ws) {
  if (!ws.some(w => !FUNC.has(w))) return true;
  let i = 0;
  while (i < ws.length) {
    if (FUNC.has(ws[i])) { i++; continue; }
    let adv = 0;
    for (const f of FG) {
      if (f.short) { adv = Math.max(adv, exactShort(ws, i, f)); continue; }
      // a long phrase cut short mid-run, word for word over at least three words ("on the facts" of "on the facts presented")
      if (i >= f.lead && f.all.slice(0, f.lead).every((x, n) => ws[i - f.lead + n] === x)) {
        let m = f.lead; while (m < f.all.length && ws[i - f.lead + m] === f.all[m]) m++;
        if (m >= 3 && m < f.all.length) adv = Math.max(adv, m - f.lead);
      }
      // match f's content words against ws from i, skipping function words in ws
      let j = i, k = 0;
      while (k < f.content.length && j < ws.length) {
        if (ws[j] === f.content[k]) { k++; j++; }
        else if (FUNC.has(ws[j]) && k > 0) j++;
        else break;
      }
      const atEnd = j >= ws.length || ws.slice(j).every(w => FUNC.has(w));
      const ledIn = i > 0 && FUNC.has(ws[i - 1]);
      if (k === f.content.length && (f.content.length > 1 || ledIn)) adv = Math.max(adv, j - i);
      else if (k > 0 && atEnd && (k > 1 || ledIn || i > 0 || (f.content.length > 1 && j > i + 1))) adv = Math.max(adv, ws.length - i); // filler phrase cut short at the end
      else if (k > 2 && k < f.content.length) adv = Math.max(adv, j - i); // filler phrase cut short mid-run ("based on the chronological docket on this record")
      else if (k === 0 || k < f.content.length) {
        const w = ws[k === 0 ? i : j];
        const last = (k === 0 ? i : j) === ws.length - 1;
        if (w && (w.length >= 3 || (last && k > 0)) && w !== f.content[k] && f.content[k].startsWith(w) && (i > 0 || ws.length > 1))
          adv = Math.max(adv, (k === 0 ? i : j) + 1 - i);                                      // clipped filler word ("con", "sou")
      }
    }
    if (!adv) return false;
    i += adv;
  }
  return true;
}
/** strip trailing stock filler and function words from a word list */
export function stripFillerTail(ws) {
  let w = [...ws];
  for (let n = 0; n < w.length; n++) {
    const tail = w.slice(n);
    if (FUNC.has(tail[0]) && tail.some(x => !FUNC.has(x)) && onlyFiller(tail)) { w = w.slice(0, n); break; }
  }
  while (w.length && FUNC.has(w[w.length - 1])) w.pop();
  return w;
}
const tokens = s => [...s.matchAll(/[A-Za-z0-9]+/g)].map(m => ({ w: m[0].toLowerCase(), s: m.index, e: m.index + m[0].length }));
const SENT_END = /[.!?…]/;

/** compare one current option with one historic version; returns null, {kind:"cut"|"filler-tail", cont} */
export function compare(cur, hist) {
  if (hist === cur) return null;
  const c = cur.trim().replace(/[\s.…]+$/, "");
  const commaCut = /[,;:(—–-]$/.test(c);
  const ct = tokens(c).map(t => t.w);
  const ht = tokens(hist);
  if (!ct.length) return null;
  // 1. current = an authored sentence of the historic version + stock filler that history puts after its sentence end
  const cs = stripFillerTail(ct);
  if (cs.length < ct.length && cs.length && ht.length > cs.length && cs.every((w, i) => ht[i].w === w)) {
    const sep = hist.slice(ht[cs.length - 1].e, ht[cs.length].s);
    if (SENT_END.test(sep)) return { kind: "filler-tail", cont: ct.slice(cs.length).join(" ") };
  }
  // 2. current is a strict word prefix of the historic version
  if (ht.length > ct.length && ct.every((w, i) => ht[i].w === w)) {
    const sep = hist.slice(ht[ct.length - 1].e, ht[ct.length].s);
    if (!SENT_END.test(sep) || commaCut) {
      const rest = hist.slice(ht[ct.length].s);
      if (GENERATOR_TAIL.test(rest)) return null;
      const m = rest.match(/[.!?…](?:\s|$)|\.{2,}/);
      const cont = words(m ? rest.slice(0, m.index) : rest);
      if (commaCut ? cont.length : !onlyFiller(cont)) return { kind: "cut", cont: cont.join(" ") };
    }
    return null;
  }
  // 2b. mid-word clip: the current words match the historic version except the last, which is a clipped start of the
  //     historic word ("…under federal la." vs "…under federal law."); a plural or suffix change (claim/claims) is not a clip
  const n = ct.length, lw = ct[n - 1];
  if (ht.length >= n && n > 1 && ct.slice(0, -1).every((w, i) => ht[i].w === w) && ht[n - 1].w !== lw && ht[n - 1].w.startsWith(lw) &&
      lw.length >= 2 && ht[n - 1].w.length - lw.length >= 1 && !/^(?:s|es|ed|d|ing|ly|er|ers|ment|ments|al|ally|ion|ions|ive|ity|ance|ence|able|ible)$/.test(ht[n - 1].w.slice(lw.length)))
    return { kind: "cut", midword: true, cont: ht[n - 1].w.slice(lw.length) };
  // 3. current = a cut + stock filler: the core left after stripping the filler tail is a strict word prefix of the
  //    historic version, which carries real words up to its sentence end (QA HR19 r5: "…can never arise on this record."
  //    vs "…can never arise under federal law.")
  if (cs.length < ct.length && cs.length && ht.length > cs.length && cs.every((w, i) => ht[i].w === w)) {
    const sep = hist.slice(ht[cs.length - 1].e, ht[cs.length].s);
    if (!SENT_END.test(sep)) {
      const rest = hist.slice(ht[cs.length].s);
      if (GENERATOR_TAIL.test(rest)) return null;
      const m = rest.match(/[.!?…](?:\s|$)|\.{2,}/);
      const cont = words(m ? rest.slice(0, m.index) : rest);
      if (cont.length && !onlyFiller(cont)) return { kind: "cut", pad: true, cont: cont.join(" ") };
    }
  }
  return null;
}

function git(args, opts = {}) { return execFileSync("git", args, { cwd: root, encoding: "utf8", maxBuffer: 1 << 30, ...opts }); }
/** every historic version of every option: Map "<file>#<id>#<i>" -> Map(text -> Set(blob)) */
export function loadHistory(repos = [root]) {
  const H = new Map(); const seenBlob = new Set(); const seenGit = new Set(); let blobs = 0;
  const want = new Map(SUBJECTS.map(s => [`subjects/${s}.json`, s]));
  for (const repo of repos) {
    if (!fs.existsSync(path.join(repo, ".git"))) { console.error(`check-option-history: skipping ${repo} (not a git checkout)`); continue; }
    let gd;
    try { gd = fs.realpathSync(path.resolve(repo, git(["rev-parse", "--git-common-dir"], { cwd: repo, stdio: ["ignore", "pipe", "ignore"] }).trim())); }
    catch { console.error(`check-option-history: skipping ${repo} (broken checkout: git cannot open it)`); if (repo === root) throw new Error("this checkout is not a usable git repository"); continue; }
    if (seenGit.has(gd)) continue; seenGit.add(gd);
    const list = [];
    let revs;
    try { revs = git(["rev-list", "--all", "--reflog", "--objects"], { cwd: repo, stdio: ["ignore", "pipe", "ignore"] }); }
    catch { console.error(`check-option-history: skipping ${repo} (broken checkout: rev-list failed)`); if (repo === root) throw new Error("cannot list this checkout's history"); continue; }
    for (const l of revs.split("\n")) {
      const sp = l.indexOf(" "); if (sp < 0) continue;
      const p = l.slice(sp + 1); if (want.has(p)) list.push([l.slice(0, sp), want.get(p)]);
    }
    const fsck = spawnSync("git", ["fsck", "--unreachable", "--no-reflogs"], { cwd: repo, encoding: "utf8", maxBuffer: 1 << 28 }).stdout || "";
    const dang = fsck.split("\n").filter(l => l.startsWith("unreachable commit")).map(l => l.split(" ")[2]);
    if (dang.length) for (const l of git(["rev-list", "--objects", ...dang], { cwd: repo }).split("\n")) {
      const sp = l.indexOf(" "); if (sp > 0 && want.has(l.slice(sp + 1))) list.push([l.slice(0, sp), want.get(l.slice(sp + 1))]);
    }
    for (const [b, subj] of list) {
      if (seenBlob.has(b)) continue; seenBlob.add(b);
      let d; try { d = JSON.parse(git(["cat-file", "blob", b], { cwd: repo })); } catch { continue; }
      blobs++;
      for (const q of (d && d.quiz) || []) (q && Array.isArray(q.options) ? q.options : []).forEach((o, i) => {
        if (typeof o !== "string") return;
        const k = `${subj}#${q.id}#${i}`;
        if (!H.has(k)) H.set(k, new Map());
        const m = H.get(k); if (!m.has(o)) m.set(o, new Set()); m.get(o).add(b.slice(0, 8));
      });
    }
  }
  return { H, blobs, gitDirs: seenGit.size };
}
const sha256 = t => createHash("sha256").update(t).digest("hex");
export function scan(H, dir = root) {
  const findings = []; let options = 0;
  for (const s of SUBJECTS) {
    const f = path.join(siteDir(dir), `subjects/${s}.json`); if (!fs.existsSync(f)) continue;
    for (const q of JSON.parse(fs.readFileSync(f, "utf8")).quiz || []) (q.options || []).forEach((o, i) => {
      if (typeof o !== "string") return; options++;
      const hist = H.get(`${s}#${q.id}#${i}`); if (!hist) return;
      const longer = [];
      for (const [h, bl] of hist) { const r = compare(o, h); if (r) longer.push({ ...r, text: h, blobs: bl.size }); }
      if (longer.length) findings.push({ id: `subjects/${s}.json#quiz/${q.id}/options/${i}`, text: o, correct: q.correct === i,
        kind: longer.some(l => l.kind === "cut") ? "history-cut" : "filler-tail", longer: longer.sort((a, b) => b.blobs - a.blobs) });
    });
  }
  return { findings, options };
}
export function loadExceptions(dir = root) {
  const p = path.join(dir, "scripts/check/option-history-exceptions.json");
  return fs.existsSync(p) ? JSON.parse(fs.readFileSync(p, "utf8")).exceptions : {};
}
export function stale(findings, exceptions, textOf) {
  const hit = new Set(findings.map(f => f.id)); const out = [];
  for (const [id, ex] of Object.entries(exceptions)) {
    const t = textOf(id);
    if (t == null) out.push({ id, why: "entry gone" });
    else if (sha256(t) !== ex.sha256) out.push({ id, why: "text changed since review" });
    else if (!hit.has(id)) out.push({ id, why: "no longer flagged" });
  }
  return out;
}
function textOfFactory(dir = root) {
  const cache = {};
  return id => {
    const m = id.match(/^(subjects\/\w+\.json)#quiz\/(.+)\/options\/(\d+)$/); if (!m) return null;
    cache[m[1]] ??= JSON.parse(fs.readFileSync(path.join(siteDir(dir), m[1]), "utf8"));
    const q = (cache[m[1]].quiz || []).find(x => x.id === m[2]); const o = q && (q.options || [])[+m[3]];
    return typeof o === "string" ? o : null;
  };
}

function selfTest() {
  let fail = 0;
  const must = (cond, msg) => { if (!cond) { console.error("self-test:", msg); fail++; } };
  const cut = (c, h) => compare(c, h)?.kind;
  // QA HR19 r4 shapes: a period right after a cut, lowercased/de-punctuated cut versions, comma cuts
  must(cut("no because a contract cause of action can never arise under federal.", "No, because a contract cause of action can never arise under federal law.") === "cut", "wp-bk1 '…under federal.' missed");
  must(cut("the motion must attach the requests before the court may consider good.", "The motion must attach the requests before the court may consider good cause.") === "cut", "po-2 '…consider good.' missed");
  must(cut("Yes. Lawyers may share it without regard to matter staffing, practice area,.", "Yes. Lawyers may share it without regard to matter staffing, practice area, or an advisory request from the listener.") === "cut", "comma cut missed");
  must(cut("no because the 185 000 demand establishes jurisdiction between the indiana parties to the supply.", "No, because the $185,000 demand establishes jurisdiction between the Indiana parties to the supply contract.") === "cut", "number/case-folded cut missed");
  must(cut("Grant it, because the conference precedes discovery", "Grant it, because the conference precedes discovery under these circumstances in this…") === undefined, "filler-only continuation flagged");
  must(cut("Yes, because foreign defendants receive no federal due-process protection.", "Yes, because foreign defendants receive no federal due-process protection, on the facts presented.") === undefined, "comma + filler flagged");
  must(cut("The partner must act.", "The partner must act. A second sentence follows here.") === undefined, "later sentence dropped is not a cut");
  must(cut("Allow early discovery only if plaintiff first serves initial disclosures.", "allow early discovery only if plaintiff first serves initial disclosures in this given the posture of the case given the briefing on these issues.") === undefined, "pad salad flagged");
  must(cut("Retain the claim because predominance protects broader state claims", "Retain the claim because predominance protects broader state claims con under this standard for this dispute.") === undefined, "cut pad fragment 'con' flagged");
  must(cut("Retain the claim because predominance protects broader state claims", "Retain the claim because predominance protects broader state claims as framed by the parties here con.") === undefined, "clipped pad word at the end flagged");
  must(cut("Require C to retry the issue to resolve the conflict.", "require c to retry the issue to resolve the conflict in this procedural considering") === undefined, "pad run ending on a clipped pad phrase flagged");
  must(cut("No, because a contract cause of action can never arise under federal la.", "No, because a contract cause of action can never arise under federal law.") === "cut", "O6 mid-word clip '…under federal la.' missed");
  must(cut("Deny it because the court lacks the claim.", "Deny it because the court lacks the claims.") === undefined, "plural change flagged as a clip");
  must(cut("Agency decisions are binding only within the agency.", "agency decisions are binding only within the agency on the facts based on the chronological docket on this record on these facts.") === undefined, "pad run with a filler phrase cut short mid-run flagged");
  must(cut("whether impleader authorizes all claims against that party on these citizenship.", "Whether impleader authorizes all claims against that party on these citizenship facts.") === "cut", "lone real word after cut missed");
  must(cut("de novo review of the jury's findings on damages on based on the chronological docket.", "De novo review of the jury's findings on damages. on based on the chronological docket history") === "filler-tail", "filler tail after a history sentence end missed");
  // QA HR19 r5: a cut followed by stock filler (O2, O3) and live shapes (waiver-2/0, sjm-2/2)
  must(cut("No, because a contract cause of action can never arise on this record.", "No, because a contract cause of action can never arise under federal law.") === "cut", "O2 cut + pad '…never arise on this record.' missed");
  must(cut("No, because a contract cause of action can never arise under federal on these facts in this posture.", "No, because a contract cause of action can never arise under federal law.") === "cut", "O3 cut + pad '…under federal on these facts in this posture.' missed");
  must(cut("no because returning the waiver document to the plaintiff constitutes consent to the forum's on this record on these facts.", "No, because returning the waiver document to the plaintiff constitutes consent to the forum's personal jurisdiction.") === "cut", "waiver-2/0 cut + pad missed");
  must(cut("yes because the court may compare only the complaint and answer when deciding summary on this record.", "Yes, because the court may compare only the complaint and answer when deciding summary judgment.") === "cut", "sjm-2/2 cut + pad missed");
  must(cut("Deny the motion because the clause controls on this record.", "Deny the motion because the clause controls.") === undefined, "pad on a complete history sentence flagged as a cut");
  must(cut("Deny the motion because the clause controls on this record.", "Deny the motion because the clause controls under these circumstances in this posture.") === undefined, "pad vs longer pad flagged as a cut");
  must(cut("Deny the motion because the clause controls on this record.", "Deny the motion because the clause controls. It also binds the heirs.") !== "cut", "pad vs a dropped second sentence flagged as a cut");
  must(cut("As a failed trust that results to Imani on this record.", "As a failed trust that results to Imani, as if Imani lost $15,000 because Hugo invoked that lookalike rule instead of the graded doctrine") === undefined, "pad vs WTE generator tail flagged");
  must(cut("A clean option.", "A clean option.") === undefined, "identical text flagged");
  must(cut("As a failed trust that results to Imani as a fee.", "As a failed trust that results to Imani as a fee, as if Imani lost $15,000 because Hugo invoked that lookalike rule instead of the graded doctrine") === undefined, "WTE generator tail flagged");
  must(cut("Deny the motion because the clause controls.", "Deny the motion because the clause is void.") === undefined, "different wording flagged");
  // scan + exceptions + stale detection
  const H = new Map([["civpro#q-t#0", new Map([["No, because it can never arise under federal law.", new Set(["aaaa"])]])]]);
  const tmp = fs.mkdtempSync(path.join(process.env.TMPDIR || "/tmp", "ohist-"));
  fs.mkdirSync(path.join(tmp, "subjects"));
  fs.writeFileSync(path.join(tmp, "subjects/civpro.json"), JSON.stringify({ quiz: [{ id: "q-t", options: ["no because it can never arise under federal.", "b"], correct: 1 }] }));
  const { findings } = scan(H, tmp);
  must(findings.length === 1 && findings[0].kind === "history-cut", "scan missed planted cut");
  const tof = textOfFactory(tmp);
  must(stale(findings, { [findings[0].id]: { sha256: sha256("no because it can never arise under federal.") } }, tof).length === 0, "valid exception reported stale");
  must(stale([], { [findings[0].id]: { sha256: sha256("no because it can never arise under federal.") } }, tof).length === 1, "unflagged exception not stale");
  must(stale(findings, { [findings[0].id]: { sha256: sha256("old") } }, tof).length === 1, "edited text not stale");
  fs.rmSync(tmp, { recursive: true });
  if (fail) process.exit(1);
  console.log("ok check-option-history self-test (period-after-cut, cut + stock pad (O2/O3), mid-word clip (O6), case-folded and comma cuts caught; filler-only, comma+filler, dropped sentence, pad salad, pad fragments and WTE generator tails pass; filler tail caught; stale exceptions detected)");
}

// pathToFileURL: a plain "file://" + argv[1] never matches when the path has a space ("02 tools" -> %20)
if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  const argv = process.argv.slice(2);
  if (argv.includes("--self-test")) { selfTest(); process.exit(0); }
  const di = argv.indexOf("--dir");
  const dir = di >= 0 ? path.resolve(argv[di + 1] || "") : root;
  const label = di >= 0 ? ` [${path.relative(root, dir) || dir}]` : "";
  if (di >= 0 && !fs.existsSync(path.join(siteDir(dir), "subjects.json"))) { console.error(`check-option-history${label}: no subjects.json in ${dir}`); process.exit(2); }
  const shallowAt = d => { try { return git(["rev-parse", "--is-shallow-repository"], { cwd: d, stdio: ["ignore", "pipe", "ignore"] }).trim() === "true"; } catch { return false; } };
  const shallow = shallowAt(dir);
  if (shallow && !argv.includes("--allow-shallow")) { console.error(`check-option-history${label}: shallow clone, no history to compare (fetch --unshallow or pass --allow-shallow)`); process.exit(1); }
  const ri = argv.indexOf("--repos");
  const repos = [root, ...(dir !== root ? [dir] : []), ...(ri >= 0 ? argv[ri + 1].split(",").filter(Boolean) : [])];
  const { H, blobs, gitDirs } = loadHistory(repos);
  const { findings, options } = scan(H, dir);
  if (argv.includes("--json")) { fs.writeSync(1, JSON.stringify({ blobs, gitDirs, options, findings }, null, 1) + "\n"); process.exit(0); } // writeSync: a pipe would cut a large console.log at exit
  // The exception list is pinned to the private bank's options; on the public sample tree every entry is stale by
  // construction, so there it is not enforced (cuts against history are still reported).
  let sample = false;
  try { sample = JSON.parse(fs.readFileSync(path.join(siteDir(dir), "subjects/evidence.json"), "utf8")).meta?.version === "public-sample-v1"; } catch {}
  const exceptions = sample ? {} : loadExceptions(dir);
  if (sample) console.log("  public sample tree: bank exception list not enforced here");
  const tof = textOfFactory(dir);
  const live = findings.filter(f => !(exceptions[f.id] && exceptions[f.id].sha256 === sha256(f.text)));
  const st = stale(findings, exceptions, tof);
  for (const f of live) console.error(`  ${f.id} [${f.kind}] …${f.text.slice(-70)}  || history: …${f.longer[0].cont.slice(0, 70)}`);
  for (const s of st) console.error(`  stale exception ${s.id}: ${s.why}`);
  const byKind = {}; for (const f of live) byKind[f.kind] = (byKind[f.kind] || 0) + 1;
  console.log(`check-option-history${label}: ${options} options vs ${blobs} historic subject files (${gitDirs} object db), ${live.length} cut against history, ${findings.length - live.length} reviewed exceptions (${Object.keys(exceptions).length} in file, ${st.length} stale)`, JSON.stringify(byKind));
  process.exit(live.length || st.length ? 1 : 0);
}
