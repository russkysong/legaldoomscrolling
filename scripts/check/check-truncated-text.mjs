#!/usr/bin/env node
/**
 * Fails when shipped feed/quiz text ends mid-word or mid-sentence, carries a stray ellipsis or
 * dot padding, or (for prose fields) has no terminal punctuation.
 * Scans every subject bank listed in subjects.json: posts (body, hook, thread cards, step media),
 * replies, quiz stems/options/explanations/wrongExplanations/model answers, persona bios.
 *
 *   node scripts/check/check-truncated-text.mjs            # report + exit 1 on any non-excepted finding
 *   node scripts/check/check-truncated-text.mjs --json     # machine-readable findings (all, incl. excepted)
 *   node scripts/check/check-truncated-text.mjs --self-test
 *   node scripts/check/check-truncated-text.mjs --dir .lds-content   # scan the private bank checkout (its own exceptions)
 *   add --if-present to skip (exit 0) when that folder is missing; without it a missing bank is an error
 *
 * Reviewed exceptions (deliberate trailing-off quotes, label-style lines) live in
 * scripts/check/truncation-exceptions.json keyed by "<file>#<entry path>" with the exact text and a reason.
 */
import { createHash } from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
// A site tree has subjects/ at its top (the private bank checkout) or under public/ (this repo).
const siteDir = d => (fs.existsSync(path.join(d, "subjects")) ? d : path.join(d, "public"));

// Fields read as sentences in the UI. Labels (headings, option chips, cites) get the weaker checks.
const PROSE = new Set([
  "posts.body", "posts.hook", "posts.cards.body", "posts.media.steps.body",
  "quiz.stem", "quiz.explanation", "quiz.distractorNote", "quiz.wrongExplanations",
  "quiz.facts", "quiz.model", "quiz.prompt", "personas.bio",
]);
// Social replies are written lowercase/unpunctuated on purpose; they only get the cut checks.
const CASUAL = new Set(["posts.comments.body"]);
const LABEL = new Set([
  "quiz.options", "posts.cards.heading", "posts.media.steps.heading",
  "rules.short", "rules.cite", "subjects.blurb", "meta.topic",
]);

// Words that cannot close an English sentence; "v." / "e.g." etc. are citation stubs.
const DANGLING = new Set(("the a an and or nor of its their my your our whether because than from " +
  "between including per via versus unless whereas although though " +
  // verbs/modals that usually leave a sentence hanging; legit elliptical endings ("…the incomplete sale itself is.")
  // are listed one by one in scripts/check/truncation-exceptions.json
  "is are was were be been being would could should shall will may must if while such each with").split(" "));
const ABBREV_STUB = /(?:\bv\.|\bvs\.|\be\.g\.|\bi\.e\.|\bcf\.|\bSee|§+|¶)\s*$/;
// A sentence field that stops on a case-name or code abbreviation was cut at the abbreviation's period, which a
// sentence splitter mistook for a sentence end (QA HR19 LDS #15 r1: p-bms hook "Bristol-Myers Squibb Co.", a steps body
// "California's statute really does — Cal." followed by a step that is just "Civ."). Code and reporter abbreviations
// never close a sentence; a company suffix only counts when the field is no longer than a case name.
const CODE_ABBREV_END = /(?:^|[\s(—–-])(?:Cal|Civ|Proc|Crim|Evid|Supp|Cir|Stat|Ann|Rev|Gen|Admin|Dept|Univ|Nat'l|Int'l|Ass'n|Mfg|Bros)\.\s*$/;
const CORP_ABBREV_END = /(?:^|\s)(?:Co|Corp|Inc|Ltd|L\.L\.C|LLC)\.\s*$/;
export function abbrevStub(text) {
  const t = String(text).trim();
  if (CODE_ABBREV_END.test(t)) return "abbrev-stub:" + t.match(/(\S+)$/)[1];
  if (CORP_ABBREV_END.test(t) && t.split(/\s+/).length <= 6) return "abbrev-stub:" + t.match(/(\S+)$/)[1];
  return null;
}
const TERMINAL = /(?:[.!?。？！)\]"'”’:;*→]|[다요죠까음함됨임]\.?|[\u2190-\u21ff\u2600-\u27bf]|\p{Extended_Pictographic})$/u;
const ELLIPSIS_END = /(?:…|\.\.\.)\s*["'”’)]?$/;
const PAD_DOTS = /\.{4,}|…{2,}|…\.|\.…|…\s*\.{2,}/;
const INNER_CUT = /[A-Za-z]{2,}(?:\.\.\.|…)\s+[A-Z]/; // "Kyllo-sty... Gates" style splice

// Stock padding appended to wrong options (see scripts/devtools/truncation-repair/we_heads.py); an explanation that echoes
// the option may stop right before it.
const OPTION_PAD = /^\s*(?:,|—|–)?\s*(?:which skips an element the governing statute actually requires|under the competing doctrinal path the bar sometimes confuses|under the doctrine actually tested by this call|which misstates the governing elements on these facts|which is not how this doctrine works on these parties' facts|which overstates a nearby doctrine|as if a neighboring doctrine controlled without the elements|under the facts preserved for review|which is not how the governing probate or trust rule resolves|rather than substituting a lookalike doctrine|a path that skips the required doctrinal showing)/;
const ECHO_AFTER = /^\s*(?:\.{3}|…)?\s*(?:\.\s|\.$|fails on these facts|is not the governing)/;
// A wrong-answer explanation that quotes its option but stops mid-option ("...as a matter of constitut fails on these facts.")
export function optionEchoCut(text, options) {
  for (const raw of options || []) {
    if (typeof raw !== "string") continue;
    const o = raw.trim();
    for (const p of [0, "This option fails: ".length]) {
      if (p && !text.startsWith("This option fails: ")) continue;
      let k = 0;
      while (k < o.length && p + k < text.length && o[k] === text[p + k]) k++;
      while (k && text[p + k - 1] === " ") k--;
      const restO = o.slice(k), restT = text.slice(p + k);
      if (k < 15 || !restO.replace(/\.$/, "").trim() || /^[,;:]/.test(restO) || OPTION_PAD.test(restO)) continue;
      if (ECHO_AFTER.test(restT)) return true;
    }
  }
  return false;
}

// Function-word salad a length padder appended ("... but not yet all any can may did had has in on at by.")
const FUNCTION_WORD_RUN = /(?:\b(?:but|not|yet|all|any|can|may|did|had|has|in|on|at|by|to|of|or|if|as|so|no|an|me|we|us|it|be|and|for|the|a|from|with|upon|over|under|after|before|about|within|without|also|then|than|thus|such|into)\b[\s.]+){10,}/i;

// Answer options are full propositions, so ending on a preposition, determiner or the bare verb "seek" ("seek.",
// "any.", "on.") is a cut even with a period after it; real phrasal endings ("comes in.") are reviewed exceptions.
const OPTION_DANGLING = /^(to|for|with|under|into|that|which|at|as|without|within|before|beyond|by|about|against|after|on|in|between|including|per|via|unless|despite|any|every|this|these|those|my|your|our|its|their|whose|when|where|seek)$/i;
// Generator pad phrases that follow a cut word ("qualified benef on this record", "docket chro on these facts").
const PAD_AFTER = /^(?:\s+(?:on this record|under this standard|under these|for this dispute|in this posture|in this|on these facts|as presented here|as presented|under the governing|under the facts|which skips|fails on these facts|is not the governing))|^[.,]?\s*$|^,\s+which skips/i;
const FRAG_FIELDS = new Set(["quiz.options", "quiz.wrongExplanations", "quiz.stem", "quiz.explanation", "quiz.distractorNote", "posts.body", "posts.hook", "posts.cards.body", "posts.media.steps.body"]);
// A rare token that is a strict prefix of a common corpus word and sits right before a pad phrase or the end.
export function fragmentBeforePad(text, vocab, prefixes) {
  for (const m of text.matchAll(/\b([a-z]{2,})\b/g)) {
    const w = m[1];
    if ((vocab.get(w) || 0) > 2 || !prefixes.has(w)) continue;
    if (PAD_AFTER.test(text.slice(m.index + w.length))) return w;
  }
  return "";
}
// A function word sitting right before a stock pad phrase is a cut the padder papered over: "…a sufficient
// relationship with the on this record.", "…binds the in this posture.", "…given the posture of for this dispute".
const PAD_PHRASE = String.raw`(?:on this record|on these facts|in this posture|under this standard|for this dispute|under these facts|given the posture|as presented here|as framed here|for present purposes|in this setting|on the concrete procedural record|under the governing(?: \w+)? standard)`;
const PAD_FUNC = String.raw`(?:the|a|an|of|to|with|for|and|or|nor|by|in|on|at|from|that|under|before|after|whether|their|its|his|her|my|your|our|this|these|those|each|every|any|some|than|because|if|when|while|into|onto|upon|about|against|between|among|across|through|without|within|whose|which|who|may|must|can|could|would|should|shall|will|is|are|was|were|be|been|has|have|had|not|as|per|via|unless|until|during|toward|over|beyond|including|such)`;
const DANGLING_BEFORE_PAD = new RegExp(String.raw`(\w+\s+)?\b(${PAD_FUNC})\s+${PAD_PHRASE}\b`, "gi");
// Only a trailing run of pad phrases counts ("…must in this setting be joined" is filler mid-sentence, not a cut).
const PAD_TAIL = new RegExp(String.raw`^(?:[\s,]+${PAD_PHRASE}\b)*[\s.,;:!?)"'”’]*$`, "i");
// "comes in on these facts", "relies on on this record": phrasal verbs whose particle can close a sentence.
const PHRASAL = /^(?:come|comes|came|coming|stay|stays|stayed|keep|keeps|kept|get|gets|got|let|lets|weigh|weighs|rely|relies|relied|turn|turns|turned|depend|depends|focus|focuses|based|sign|signs|signed|opt|opts|opted|step|steps|stepped|take|takes|took|bring|brings|brought|put|puts|let)$/i;
export function danglingBeforePad(text) {
  const s = String(text);
  for (const m of s.matchAll(DANGLING_BEFORE_PAD)) {
    const w = m[2].toLowerCase(), prev = (m[1] || "").trim();
    if ((w === "in" || w === "on") && PHRASAL.test(prev)) continue;
    if (PAD_TAIL.test(s.slice(m.index + m[0].length))) return w;
  }
  return "";
}
export function buildPrefixes(vocab) {
  const p = new Set();
  for (const [w, n] of vocab) if (n >= 5) for (let k = 2; k <= w.length - 2; k++) p.add(w.slice(0, k));
  return p;
}

// An option that stops on "if", "whether" or a bare "is" (with or without a period) leaves its condition or
// predicate unsaid: "…her separate claim if.", "…if probable cause is", "…whether the second claim is.".
// A pronoun or comparative before "is" is a real ending ("…than it is.", "…as the rule is."), so those pass.
// QA HR19 r5: the same holds for "was", "are" and "were" ("…whether the claim was.", "…the parties to the first action are."),
// and "whether"/"if" inside an "as … as" or "what … is" clause does not make it a real ending ("…as broad as whether the claim is.").
const BE_END = /\b(?:is|was|are|were)\.?$/i;
const OPEN_IS_OK = /\b(?:only|not|and|but|than|nor)\s+(?:the\s+)?[\w-]+\s+(?:is|was|are|were)\.?$|\b(?:it|that|this|there|what|which|who|so|as|than|itself|is|they|these|those|we|you|he|she)\s+(?:is|was|are|were)\.?$|\b(?:what|whatever|how|who|whoever|whom|whichever|where|wherever|however)\b(?![^,;.]*\b(?:whether|if)\b)[^,;.]*\b(?:is|was|are|were)\.?$|\bas\s+(?:\w+\s+){1,3}as\b(?![^,;.]*\b(?:whether|if)\b)[^,;.]*\b(?:is|was|are|were)\.?$/i;
export function optionOpenClause(t) {
  const s = String(t).replace(/\s+$/, "");
  if (/\b(?:if|whether)\.?$/i.test(s)) return /whether\.?$/i.test(s) ? "whether" : "if";
  if (BE_END.test(s) && !OPEN_IS_OK.test(s)) return /\bwhether\b[^.;]*\b(?:is|was|are|were)\.?$/i.test(s) ? "whether-is" : "is";
  // "…a party who." / "…to whoever the claim.": a relative pronoun with no clause after it
  if (/\b(?:who|whom|whose)\.?$/i.test(s) && !/\b(?:of|to|for|by|with|about|on|and|or|asks?|decides?|knows?|matters?|depends? on)\s+(?:who|whom)\.?$/i.test(s)) return "who";
  if (/\b(?:whoever|whomever)\s+(?:the|a|an|this|that|its|their)\s+[\w'’-]+\.?$/i.test(s)) return "whoever";
  // "…rests on the court's.": a preposition + possessive with its noun cut away. Elliptical possessives ("…never the
  // accused's", "…looks like the testator's", "…is the court's.") are real endings and pass.
  if (/\b(?:on|in|at|to|from|with|under|upon|by|for|about|over|within|beyond|into|against|through)\s+(?:the|a|an|this|that|each|every|any)\s+(?:[\w-]+\s+)?[\w-]+[’']s\.?$/i.test(s)) return "possessive";
  // "…despite cause." / "…despite ground.": "despite" before a bare cause/ground with its article or "good" cut away
  if (/\bdespite\s+(?:cause|ground|grounds|showing)\.?$/i.test(s)) return "despite-bare";
  // "…documents cannot otherwise be." / "…theory cannot be.": a modal + bare "be" with nothing after it
  if (/\b(?:cannot|can|must|may|might|will|would|should|could|to)(?:\s+(?:\w+ly|otherwise|not|never|always|still))?\s+be\.?$/i.test(s) && !/\b(?:how|what|whatever|who|where)\b[^,;.]*\bbe\.?$/i.test(s)) return "be";
  return "";
}

function lastWord(t) {
  // "(a)" / "Rule 37(a)." / "Firm A." are subsection and party labels, not dangling articles
  if (/[)\]]\.?$/.test(t) || /\b[A-Z]\.?$/.test(t)) return "";
  const m = t.replace(/[.…"'”’]+$/, "").match(/([A-Za-z]+)$/);
  return m ? m[1] : "";
}

export function classify(field, text, vocab) {
  const t = String(text).replace(/\s+$/, "");
  if (!t) return [];
  const prose = PROSE.has(field), casual = CASUAL.has(field), label = LABEL.has(field);
  if (!prose && !casual && !label) return [];
  const reasons = [];
  const words = t.split(/\s+/).length;
  if (ELLIPSIS_END.test(t)) reasons.push("ellipsis-end");
  if (PAD_DOTS.test(t)) reasons.push("dot-padding");
  if (!label && INNER_CUT.test(t)) reasons.push("inner-ellipsis-cut");
  if (FUNCTION_WORD_RUN.test(t + " ")) reasons.push("function-word-pad");
  const lw = lastWord(t);
  if (!label && words > 3 && lw && DANGLING.has(lw.toLowerCase())) reasons.push(`dangling-word:${lw}`);
  if (label && words > 3 && lw && /^(the|a|an|and|or|nor|of|its|their|whether|because|than|from)$/i.test(lw)) reasons.push(`dangling-word:${lw}`);
  // Answer options are full propositions, so a trailing preposition there is a cut, unlike a card heading ("What it is for")
  else if (field === "quiz.options" && words > 3 && lw && OPTION_DANGLING.test(lw)) reasons.push(`dangling-word:${lw}`);
  else if (field === "quiz.options" && words > 3 && optionOpenClause(t)) reasons.push(`open-clause:${optionOpenClause(t)}`);
  if (!label && ABBREV_STUB.test(t)) reasons.push("citation-stub");
  if (prose && abbrevStub(t)) reasons.push(abbrevStub(t));
  if (/[,(\-–—/&]$/.test(t)) reasons.push("dangling-punct");
  if (vocab && lw.length >= 3 && !(vocab.get(lw.toLowerCase()) > 1) && /[a-z]$/.test(t)) {
    const lo = lw.toLowerCase();
    for (const [w, n] of vocab) if (n >= 3 && w.length > lo.length && w.startsWith(lo)) { reasons.push(`mid-word:${lw}`); break; }
  }
  if (prose && words >= 4 && !TERMINAL.test(t)) reasons.push("no-terminal-punctuation");
  return reasons;
}

function* entries(db, file) {
  const at = (p, s) => ({ file, key: p, field: s });
  for (const p of db.personas || []) if (p.bio) yield { ...at(`personas/${p.id}/bio`, "personas.bio"), text: p.bio };
  for (const r of db.rules || []) {
    if (r.short) yield { ...at(`rules/${r.id}/short`, "rules.short"), text: r.short };
    if (r.cite) yield { ...at(`rules/${r.id}/cite`, "rules.cite"), text: r.cite };
  }
  for (const p of db.posts || []) {
    for (const f of ["body", "hook"]) if (p[f]) yield { ...at(`posts/${p.id}/${f}`, `posts.${f}`), text: p[f] };
    for (const [i, c] of (p.cards || []).entries()) {
      if (c.heading) yield { ...at(`posts/${p.id}/cards/${i}/heading`, "posts.cards.heading"), text: c.heading };
      if (c.body) yield { ...at(`posts/${p.id}/cards/${i}/body`, "posts.cards.body"), text: c.body };
    }
    for (const [i, s] of ((p.media && p.media.steps) || []).entries()) {
      if (s.heading) yield { ...at(`posts/${p.id}/media/steps/${i}/heading`, "posts.media.steps.heading"), text: s.heading };
      if (s.body) yield { ...at(`posts/${p.id}/media/steps/${i}/body`, "posts.media.steps.body"), text: s.body };
    }
    for (const c of p.comments || []) if (c.body) yield { ...at(`posts/${p.id}/comments/${c.id}/body`, "posts.comments.body"), text: c.body };
  }
  for (const q of db.quiz || []) {
    for (const f of ["stem", "explanation", "distractorNote", "facts", "model", "prompt"])
      if (typeof q[f] === "string" && q[f]) yield { ...at(`quiz/${q.id}/${f}`, `quiz.${f}`), text: q[f] };
    for (const [i, o] of (q.options || []).entries()) if (typeof o === "string") yield { ...at(`quiz/${q.id}/options/${i}`, "quiz.options"), text: o };
    for (const [i, o] of (q.wrongExplanations || []).entries()) if (typeof o === "string") yield { ...at(`quiz/${q.id}/wrongExplanations/${i}`, "quiz.wrongExplanations"), text: o, options: q.options };
  }
  if (db.meta && db.meta.topic) yield { ...at("meta/topic", "meta.topic"), text: db.meta.topic };
}

export function loadCorpus(dir = root) {
  const catalog = JSON.parse(fs.readFileSync(path.join(siteDir(dir), "subjects.json"), "utf8")).subjects;
  const all = [];
  for (const s of catalog) {
    if (s.blurb) all.push({ file: "subjects.json", key: `subjects/${s.id}/blurb`, field: "subjects.blurb", text: s.blurb });
    const db = JSON.parse(fs.readFileSync(path.join(siteDir(dir), s.file), "utf8"));
    for (const e of entries(db, s.file)) all.push(e);
  }
  return all;
}

export function buildVocab(all) {
  const vocab = new Map();
  for (const e of all) for (const w of e.text.toLowerCase().match(/[a-z]+/g) || []) vocab.set(w, (vocab.get(w) || 0) + 1);
  return vocab;
}

const sha256 = t => createHash("sha256").update(t).digest("hex");

export function scan(all, exceptions = {}) {
  const vocab = buildVocab(all);
  const prefixes = buildPrefixes(vocab);
  const findings = [];
  for (const e of all) {
    const reasons = classify(e.field, e.text, vocab);
    if (e.options && optionEchoCut(e.text, e.options)) reasons.push("option-echo-cut");
    if (FRAG_FIELDS.has(e.field)) { const fr = fragmentBeforePad(e.text, vocab, prefixes); if (fr) reasons.push(`fragment-before-pad:${fr}`); }
    if (FRAG_FIELDS.has(e.field) || e.field === "quiz.model" || e.field === "quiz.facts") { const dw = danglingBeforePad(e.text); if (dw) reasons.push(`dangling-before-pad:${dw}`); }
    if (!reasons.length) continue;
    const id = `${e.file}#${e.key}`;
    const ex = exceptions[id];
    findings.push({ id, field: e.field, reasons, tail: e.text.slice(-90), excepted: !!(ex && ex.sha256 === sha256(e.text)) });
  }
  return findings;
}

// An exception is stale when its entry is gone, its text changed, or the text no longer trips any rule; stale entries
// fail the scan so the file and the reported "reviewed" count always agree. "manual": true marks a reviewed cut that no
// rule can see (e.g. garbled "…despite ground."); it is still pinned by sha256 and counted separately.
export function staleExceptions(all, findings, exceptions) {
  const text = new Map(all.map(e => [`${e.file}#${e.key}`, e.text]));
  const hit = new Set(findings.map(f => f.id));
  const stale = [];
  for (const [id, ex] of Object.entries(exceptions)) {
    if (!text.has(id)) stale.push({ id, why: "entry no longer exists" });
    else if (ex.sha256 !== sha256(text.get(id))) stale.push({ id, why: "text changed since review" });
    else if (!hit.has(id) && !ex.manual) stale.push({ id, why: "no longer flagged by any rule" });
  }
  return stale;
}

// The only reviewed cuts that no rule can see. Pinned here by id and exact text so that dropping one from
// truncation-exceptions.json, editing it, or adding "manual": true to any other entry fails the scan (QA HR19 r4).
// q-cp-rule60-3 option 3 ("…despite ground.") was rewritten in the bank on 2026-11-22, so its pin is gone; the list is empty.
export const MANUAL_PINNED = {};
export function manualProblems(all, exceptions, pinned = MANUAL_PINNED) {
  const text = new Map(all.map(e => [`${e.file}#${e.key}`, e.text]));
  const out = [];
  for (const [id, pin] of Object.entries(pinned)) {
    const ex = exceptions[id];
    if (!ex || !ex.manual) out.push({ id, why: "pinned manual exception missing from truncation-exceptions.json" });
    else if (ex.sha256 !== pin.sha256) out.push({ id, why: "manual exception sha256 differs from the pinned text" });
    if (!text.has(id)) out.push({ id, why: "pinned manual entry no longer exists" });
    else if (sha256(text.get(id)) !== pin.sha256) out.push({ id, why: "pinned manual entry text changed" });
  }
  for (const [id, ex] of Object.entries(exceptions)) if (ex.manual && !pinned[id]) out.push({ id, why: "manual: true on an entry that is not in MANUAL_PINNED" });
  return out;
}

// The exception lists are pinned to the private bank's text. On the public sample tree (public-sample-v1) every entry is
// "stale" by construction, so there the scan still runs but the lists are not enforced; the bank is checked with --dir.
function isSampleTree(dir) {
  try { return JSON.parse(fs.readFileSync(path.join(siteDir(dir), "subjects/evidence.json"), "utf8")).meta?.version === "public-sample-v1"; }
  catch { return false; }
}
export function loadExceptions(dir = root) {
  const p = path.join(dir, "scripts/check/truncation-exceptions.json");
  return fs.existsSync(p) ? JSON.parse(fs.readFileSync(p, "utf8")).exceptions || {} : {};
}

function selfTest() {
  const bad = [
    ["posts.body", "Putative-spouse doctrine is for a person who believed a defective ceremony was vali"],
    ["posts.body", "Court-initiated sanctions use an order to show cause, not the."],
    ["posts.hook", "Client asks: do we have to just..."],
    ["quiz.wrongExplanations", "This option fails: privacy and curtilage-like approaches; Kyllo-sty.... Gates totality."],
    ["quiz.options", "Yes, because a party may refuse to answer any question touching matters reviewed with…............"],
    ["quiz.wrongExplanations", "Exclusion turns on attenuation and the officer's flagrancy. United States v."],
    ["posts.media.steps.body", "using any method the forum state allows for its own cour"],
    ["quiz.options", "No, because a prospective client cannot consent. but not yet all any can may did had has in on at by."],
    // QA HR19 LDS #15 r1: cuts at an abbreviation's period
    ["posts.hook", "Bristol-Myers Squibb Co."],
    ["posts.media.steps.body", "California's statute really does — Cal."],
    ["posts.media.steps.body", "Civ."],
  ];
  const good = [
    ["posts.body", "Putative-spouse doctrine protects a person who believed in good faith that a defective ceremony was valid."],
    ["posts.comments.body", "everyone consented, jurisdiction left the chat"],
    ["posts.cards.heading", "What it is for"],
    ["quiz.options", "Rule 12(b)(6)"],
    ["posts.body", "Timing is doing more work than I wanted it to."],
    ["posts.hook", "Bristol-Myers Squibb Co. v. Superior Court, 582 U.S. 255 (2017) — the end of 'sue everyone, everywhere, together.'"],
    ["posts.body", "The plaintiff sued the hardware maker in state court and then also named Acme Co."],
    ["rules.cite", "28 U.S.C. § 1446(b); Murphy Bros."],
  ];
  const vocab = new Map([["valid", 9], ["courts", 9], ["court", 9]]);
  let fail = 0;
  for (const [f, t] of bad) if (!classify(f, t, vocab).length) { console.error("self-test: missed", t); fail++; }
  for (const [f, t] of good) { const r = classify(f, t, vocab); if (r.length) { console.error("self-test: false hit", t, r); fail++; } }
  const fv = new Map([["beneficiaries", 9], ["chronology", 9], ["record", 9], ["on", 9], ["this", 9]]);
  const fp = buildPrefixes(fv);
  for (const t of ["but all qualified benef on this record", "in light of docket chro on these facts."])
    if (!fragmentBeforePad(t, fv, fp)) { console.error("self-test: missed fragment before pad", t); fail++; }
  if (fragmentBeforePad("all qualified beneficiaries on this record", fv, fp)) { console.error("self-test: false fragment hit"); fail++; }
  for (const t of ["No, because the recipient had no right to seek.", "The guardian ad litem's appointment satisfies any.", "places a federal issue on."])
    if (!classify("quiz.options", t, vocab).some(r => r.startsWith("dangling-word"))) { console.error("self-test: missed option dangling", t); fail++; }
  // T10 (QA HR19 r2 plant) and the shapes it stands for: a function word right before a pad phrase.
  for (const t of [" …within the period of the on these facts.", "Yes, because an in-state injury alone creates a sufficient relationship with the on this record.",
    "Yes, because a prior loss by operation of law binds the in this posture.", "Deny the motion because a nonparty with a on this record on this record on these facts.",
    "No, unless the corporation's control was disclosed and formally approved by in this posture.", "in this procedural given the posture of for this dispute in this posture."])
    if (!danglingBeforePad(t)) { console.error("self-test: missed dangling word before pad", t); fail++; }
  for (const t of ["The court may consider the affidavit on this record.", "Personal jurisdiction is proper on these facts.", "Arguing the posture in this posture is circular", "A dispute that turns on credibility under this standard goes to the jury.",
    "No, because joint owners must in this setting be joined for preclusion to attach.", "Should the flirty texts come in on this record?", "Yes—Oak may (and on these facts should) decline jurisdiction."])
    if (danglingBeforePad(t)) { console.error("self-test: false dangling-before-pad hit", t); fail++; }
  {
    const all = [{ file: "f", key: "a", text: "x" }, { file: "f", key: "b", text: "y" }];
    const ex = { "f#a": { sha256: sha256("x") }, "f#b": { sha256: sha256("old") }, "f#gone": { sha256: "0" } };
    const st = staleExceptions(all, [{ id: "f#b" }], ex).map(s => s.id).sort().join(",");
    if (st !== "f#a,f#b,f#gone") { console.error("self-test: stale-exception check wrong", st); fail++; }
    const st2 = staleExceptions(all, [], { "f#a": { sha256: sha256("x"), manual: true }, "f#b": { sha256: sha256("old"), manual: true } }).map(s => s.id).join(",");
    if (st2 !== "f#b") { console.error("self-test: manual exception handling wrong", st2); fail++; }
    // QA HR19 r4 M2/M3: the pinned manual list is enforced in both directions
    const pin = { "f#a": { text: "x", sha256: sha256("x") } };
    const okEx = { "f#a": { sha256: sha256("x"), manual: true } };
    if (manualProblems(all, okEx, pin).length) { console.error("self-test: valid pinned manual entry reported"); fail++; }
    if (!manualProblems(all, {}, pin).some(p => p.id === "f#a")) { console.error("self-test: deleted manual entry passed (M2)"); fail++; }
    if (!manualProblems(all, { ...okEx, "f#b": { sha256: sha256("y"), manual: true } }, pin).some(p => p.id === "f#b")) { console.error("self-test: bogus manual entry on a clean entry passed (M3)"); fail++; }
    if (!manualProblems(all, { "f#a": { sha256: sha256("other"), manual: true } }, pin).length) { console.error("self-test: edited manual entry passed"); fail++; }
  }
  // T12–T14 (QA HR19 r3 plants) and clean controls for the open-clause rule
  for (const s of ["No, because she may pool her separate claim if.", "The automobile exception may still justify the search if probable cause is",
    "No, because federal procedural law determines whether the second claim is.", "Note the forum-split only if", "It depends on whether.",
    "Join the corporation as a party because documents cannot otherwise be.", "Yes, so prejudice from the newly announced theory cannot be.", "No, the judge must allow it to return a verdict despite",
    // QA HR19 r5 N3, N8, N9, N12, N13, N15, N17
    "No, because the first action decided whether the claim was.", "Only a party who.", "No, because the decision rests on the court's.",
    "Yes, because the parties to the first action are.", "The appeal is barred after ten days despite cause.", "The duty runs to whoever the claim.",
    "No, because the remedy is as broad as whether the claim is."])
    if (!classify("quiz.options", s, vocab).some(r => r.startsWith("open-clause") || r.startsWith("dangling-word"))) { console.error("self-test: missed open clause", s); fail++; }
  for (const s of ["No, because the exception is narrower than it is.", "Yes, because the condition is met if the claim is timely.",
    "The rule applies whether or not the claim is timely.", "Yes, the sale is complete as it is.", "No, the answer turns on what the rule is.",
    "Admit it regardless of how convenient the other path would be", "Yes, the duty runs to the client, whoever the client is.",
    "No, the exemption is exactly as broad as the statute is.", "Yes, because professions are lives in being.", "Deny relief despite the timely objection.",
    "No, the answer turns on what the rule was.", "The privilege belongs to the client, whoever the client is.", "The rule applies however long the delay is.",
    "Yes, the rights stay as they were.", "No, the decision is the court's.", "It depends on who.", "No; trees are not a purpose, only people are",
    "No, because the government may rebut only the victim's reputation, never the accused's", "Unsigned lists are valid if the handwriting looks like the testator's", "Deny relief despite good cause shown.", "The appeal is barred despite good cause."])
    if (classify("quiz.options", s, vocab).some(r => r.startsWith("open-clause"))) { console.error("self-test: false open-clause hit", s); fail++; }
  const opts = ["The condition is void as a matter of constitutional law", "Correct in civil cases only"];
  if (!optionEchoCut("The condition is void as a matter of constitut fails on these facts. Dead-hand rules differ.", opts)) { console.error("self-test: missed option echo cut"); fail++; }
  if (optionEchoCut("The condition is void as a matter of constitutional law fails on these facts.", opts)) { console.error("self-test: false hit on full option echo"); fail++; }
  if (fail) process.exit(1);
  console.log(`ok check-truncated-text self-test (${bad.length} planted cuts caught, ${good.length} clean lines pass, option-echo cut, fragment-before-pad, dangling-before-pad (T10), option dangling verbs, open if/is/whether/modal-be clauses (T12–T14) and was/are, bare who, whoever + noun, preposition + possessive, despite cause (QA r5 N3–N17) caught, stale exceptions detected, pinned manual list enforced (M2/M3))`);
}

// pathToFileURL: a plain "file://" + argv[1] never matches when the path has a space ("02 tools" -> %20)
if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  if (process.argv.includes("--self-test")) { selfTest(); process.exit(0); }
  const di = process.argv.indexOf("--dir");
  const dir = di > 0 ? path.resolve(process.argv[di + 1] || "") : root;
  const label = di > 0 ? ` [${path.relative(root, dir) || dir}]` : "";
  if (!fs.existsSync(path.join(siteDir(dir), "subjects.json"))) {
    if (process.argv.includes("--if-present")) { console.log(`check-truncated-text${label}: skipped, no subjects.json there (private bank not checked out)`); process.exit(0); }
    console.error(`check-truncated-text${label}: no subjects.json in ${dir}`); process.exit(2);
  }
  const all = loadCorpus(dir);
  const sample = isSampleTree(dir);
  const findings = scan(all, sample ? {} : loadExceptions(dir));
  if (process.argv.includes("--json")) { console.log(JSON.stringify({ entries: all.length, findings }, null, 1)); process.exit(0); }
  const live = findings.filter(f => !f.excepted);
  const exceptions = sample ? {} : loadExceptions(dir);
  if (sample) console.log(`  public sample tree: bank exception list not enforced here (run with --dir .lds-content for the real bank)`);
  const stale = staleExceptions(all, findings, exceptions);
  for (const s of stale) console.log(`  STALE exception ${s.id}: ${s.why}`);
  const manualBad = sample ? [] : manualProblems(all, exceptions);
  for (const s of manualBad) console.log(`  MANUAL exception ${s.id}: ${s.why}`);
  const byReason = {};
  for (const f of live) for (const r of f.reasons) { const k = r.split(":")[0]; byReason[k] = (byReason[k] || 0) + 1; }
  for (const f of live.slice(0, 200)) console.log(`  ${f.id} [${f.reasons.join(",")}] …${f.tail}`);
  const flaggedIds = new Set(findings.map(f => f.id));
  const staleIds = new Set(stale.map(s => s.id));
  const manual = Object.entries(exceptions).filter(([id, ex]) => ex.manual && !flaggedIds.has(id) && !staleIds.has(id)).length;
  console.log(`check-truncated-text${label}: ${all.length} entries scanned, ${live.length} truncated/unfinished, ${findings.length - live.length + manual} reviewed exceptions (${findings.length - live.length} flagged + ${manual} manual; ${Object.keys(exceptions).length} in file, ${stale.length} stale, manual list ${manualBad.length ? "BROKEN" : "pinned ok"})`, JSON.stringify(byReason));
  process.exit(live.length || stale.length || manualBad.length ? 1 : 0);
}
