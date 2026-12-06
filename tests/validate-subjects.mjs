#!/usr/bin/env node
/**
 * Validates subject JSON: persona count, authorId integrity, avatar files, zero orphans (v15).
 */
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";
import crypto from "crypto";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const newAvatarSets = JSON.parse(
  fs.readFileSync(path.join(root, "tests/new-persona-avatars.json"), "utf8")
);

/** Active 5+5 pack — faces must be unique across subjects (path + bytes). */
const PACK_HANDLES = new Set([
  "MBENightShift",
  "rulemachine",
  "IssueSpotted",
  "outlineOrBust",
  "FREInTheWild",
  "PropensityPolice",
  "WrongAnswerEnergy",
  "HearsayHazard",
  "PoisonFruit",
  "LapseAlert",
]);

function load(rel) {
  return JSON.parse(fs.readFileSync(path.join(root, "public", rel), "utf8"));
}

const subjectIndex = load("subjects.json").subjects;
const allowedUnits = {
  civpro: [1, 2, 3, 4, 5, 6, 7],
  pr: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
  evidence: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21],
  wte: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23],
  family: [1, 2, 3, 4, 5, 6, 7],
  mpt: [1],
  crimpro: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19],
};
const requiredIds = ["pr", "civpro", "evidence", "crimpro", "wte", "family", "mpt"];

let ok = true;
for (const id of requiredIds) {
  const subject = subjectIndex.find(s => s.id === id);
  if (!subject) {
    console.log(`FAIL subjects.json missing ${id}`);
    ok = false;
    continue;
  }
  if (!subject.file || !fs.existsSync(path.join(root, "public", subject.file))) {
    console.log(`FAIL ${id} file missing: ${subject.file}`);
    ok = false;
  }
  if (!subject.unitLabel) {
    console.log(`FAIL ${id} missing unitLabel`);
    ok = false;
  }
  if ("shorts" in subject) {
    console.log(`FAIL ${id} still has shorts catalog flag`);
    ok = false;
  }
}

for (const subject of subjectIndex) {
  const rel = subject.file;
  if (!fs.existsSync(path.join(root, "public", rel))) {
    console.log(`FAIL missing subject file ${rel}`);
    ok = false;
    continue;
  }
  const db = load(rel);
  const ids = new Set(db.personas.map(p => p.id));
  const handles = Object.fromEntries(db.personas.map(p => [p.id, p.handle]));
  const used = new Set();

  console.log(`${rel}: personas=${db.personas.length}`);
  if (db.personas.length < 8) { console.log("FAIL: need >= 8 personas"); ok = false; }

  for (const p of db.posts) {
    if (!ids.has(p.authorId)) { console.log(`FAIL post ${p.id} author ${p.authorId}`); ok = false; }
    used.add(p.authorId);
    for (const c of p.comments || []) {
      if (!ids.has(c.authorId)) { console.log(`FAIL comment ${c.id} author ${c.authorId}`); ok = false; }
      used.add(c.authorId);
    }
    const media = p.media;
    if (media) {
      if (media.format === "image" || media.format === "video") {
        console.log(`FAIL post ${p.id} uses removed media.format ${media.format}`); ok = false;
      } else if (media.format === "steps") {
        if (!Array.isArray(media.steps) || !media.steps.length) {
          console.log(`FAIL post ${p.id} media.steps empty`); ok = false;
        } else {
          media.steps.forEach((s, i) => {
            if (!s.heading && !s.body) { console.log(`FAIL post ${p.id} step ${i} needs heading or body`); ok = false; }
            if (s.src || s.image) { console.log(`FAIL post ${p.id} step ${i} has image src`); ok = false; }
          });
        }
      } else {
        console.log(`FAIL post ${p.id} unknown media.format ${media.format}`); ok = false;
      }
    }
    for (const c of p.cards || []) {
      if (c.image || c.src) {
        console.log(`FAIL post ${p.id} card has image src`); ok = false;
      }
    }
  }

  const unused = [...ids].filter(id => !used.has(id));
  if (unused.length) {
    console.log("FAIL unused personas:", unused.map(id => `${id} (@${handles[id]})`).join(", "));
    ok = false;
  }

  for (const p of db.personas) {
    if (!p.avatar?.src) continue;
    const ap = path.join(root, "public", p.avatar.src);
    if (!fs.existsSync(ap)) { console.log(`FAIL missing avatar ${p.id} ${p.avatar.src}`); ok = false; }
  }

  // avatar uniqueness: one face per display handle within a subject cast
  {
    const seenSrc = new Map();
    for (const p of db.personas) {
      const src = p.avatar?.src;
      if (!src) continue;
      if (seenSrc.has(src)) {
        console.log(`FAIL shared avatar ${src} for @${seenSrc.get(src)} and @${p.handle}`);
        ok = false;
      } else {
        seenSrc.set(src, p.handle);
      }
      if (/privilege-patty|prof-blackletter|dean-/i.test(src) || /privilege-patty|prof-blackletter|(^|-)prof-|(^|-)dean-/i.test(p.id)) {
        console.log(`FAIL hygiene id/avatar ${p.id} ${src}`);
        ok = false;
      }
    }
  }

  // unit/weight integrity (per-subject allowed units)
  const subjUnits = allowedUnits[subject.id] || subject.units;
  if (subjUnits) {
    for (const r of db.rules) {
      if (!subjUnits.includes(r.unit)) { console.log(`FAIL rule ${r.id} bad unit ${r.unit}`); ok = false; }
      if (r.weight !== undefined && ![1, 2, 3].includes(r.weight)) { console.log(`FAIL rule ${r.id} bad weight ${r.weight}`); ok = false; }
    }
    const ruleIds = new Set(db.rules.map(r => r.id));
    for (const p of db.posts) if (!ruleIds.has(p.ruleId)) { console.log(`FAIL post ${p.id} unknown rule ${p.ruleId}`); ok = false; }
    for (const q of db.quiz) if (!ruleIds.has(q.ruleId)) { console.log(`FAIL quiz ${q.id} unknown rule ${q.ruleId}`); ok = false; }
  }

  if (subject.layout) {
    const dbIds = new Set(db.rules.map(r => r.id));
    const placed = new Set();
    const blocks = [...(subject.layout.course || []), ...(subject.layout.bar || [])];
    if (!blocks.length) { console.log(`FAIL ${subject.id} layout has no blocks`); ok = false; }
    for (const b of blocks) {
      if (!b.id || !b.label || !Array.isArray(b.rules) || !b.rules.length) {
        console.log(`FAIL ${subject.id} layout block missing id/label/rules`); ok = false; continue;
      }
      for (const rid of b.rules) {
        if (!dbIds.has(rid)) { console.log(`FAIL ${subject.id} layout unknown rule ${rid}`); ok = false; }
        if (placed.has(rid)) { console.log(`FAIL ${subject.id} layout duplicate rule ${rid}`); ok = false; }
        placed.add(rid);
      }
    }
    for (const id of dbIds) {
      if (!placed.has(id)) { console.log(`FAIL ${subject.id} rule ${id} missing from layout`); ok = false; }
    }
    console.log(`${rel}: layout course=${(subject.layout.course || []).length} bar=${(subject.layout.bar || []).length} rules=${placed.size}`);
  }

  // content naturalness: no mail-merge phrases, no mass-duplicated comments
  const BANNED = [
    "In plain English:", "Pin this.", "review five rules tonight",
    "call of the question cues this topic", "Common miss: applying",
    "exam scores the checklist", "High-five", "main character energy",
    "If it has a Rule number, assume yes.",
    "Pin this and add it to tonight's outline.",
    "save this / sound on energy only",
    "POV: you finally", "Came here to say",
    "TODO: write this comment by hand before shipping.",
  ];
  const bodyCount = new Map();
  for (const p of db.posts) {
    for (const text of [p.body, ...(p.comments || []).map(c => c.body)]) {
      const normalized = String(text || "").toLowerCase().replaceAll("’", "'");
      const hit = BANNED.find(b => normalized.includes(b.toLowerCase()));
      if (hit) { console.log(`FAIL post ${p.id} banned phrase "${hit}"`); ok = false; }
    }
    for (const c of p.comments || []) bodyCount.set(c.body, (bodyCount.get(c.body) || 0) + 1);
  }
  for (const [body, n] of bodyCount) {
    if (n > 2) { console.log(`FAIL comment body repeated ${n}x: "${String(body).slice(0, 60)}"`); ok = false; }
  }

  // quiz bank: integrity + bar-exam style lint
  const ruleIds = new Set(db.rules.map(r => r.id));
  const postIds = new Set(db.posts.map(p => p.id));
  const qIds = new Set();
  const perRule = {};
  const MODES = ["variant", "transfer", "synthesis"];
  const perRuleMode = {};
  const CITE_RE = /MR ?\d|Rule \d|§|U\.S\.C\./;
  const STEM_GARBAGE_RE = /provision(?:majority|style|pure)\b|\bthe the governing\b|\bbest the governing\b/;
  // Rank/cite scrub leftovers that must not ship in options
  const OPTION_PAD_RE = /on these record facts|given the briefing on these issues|as framed by the parties|under the governing procedural standard|on the concrete procedural record|considering preserved objections carefully|in light of docket chronology shown|\u00a0|\.{13,}$/;
  const written = subject.quizType === "written";
  if (written) {
    for (const q of db.quiz) {
      if (qIds.has(q.id)) { console.log(`FAIL quiz dup id ${q.id}`); ok = false; }
      qIds.add(q.id);
      perRule[q.ruleId] = (perRule[q.ruleId] || 0) + 1;
      if (!ruleIds.has(q.ruleId)) { console.log(`FAIL quiz ${q.id} unknown rule ${q.ruleId}`); ok = false; }
      if (!postIds.has(q.linkedPostId)) { console.log(`FAIL quiz ${q.id} unknown post ${q.linkedPostId}`); ok = false; }
      if (q.options) { console.log(`FAIL quiz ${q.id} written item must not ship options`); ok = false; }
      if (q.correct !== undefined) { console.log(`FAIL quiz ${q.id} written item must not ship correct`); ok = false; }
      if (!q.prompt || !q.facts || !q.model) { console.log(`FAIL quiz ${q.id} needs prompt, facts, and model`); ok = false; }
      if (subject.id === "mpt") {
        if (q.kind !== "mpt") { console.log(`FAIL quiz ${q.id} mpt item needs kind mpt`); ok = false; }
        if (!q.library) { console.log(`FAIL quiz ${q.id} mpt item needs library`); ok = false; }
      }
    }
    for (const r of db.rules) {
      const n = perRule[r.id] || 0;
      if (n < 1) { console.log(`FAIL rule ${r.id} has ${n} written prompts, need at least 1`); ok = false; }
    }
  } else {
    let longestCorrect = 0;
    for (const q of db.quiz) {
      // shuffled options mean letter references never match the screen;
      // uppercase (A)-(D) only; skip rule subparts like 26(a)(1)(C) / 12(h)(1)(B)
      if ([q.explanation, q.distractorNote].some(text =>
        /\b(?:[Oo]ption|[Aa]nswer|[Cc]hoice|[Ss]elect)\s*\([A-D]\)|(?<![0-9)])\([A-D]\)\s+(?:is|was|are|were)\b/
          .test(String(text || ""))
      )) {
        console.log(`FAIL quiz ${q.id} letter reference in explanation/distractorNote`); ok = false;
      }
      if (Array.isArray(q.options)) {
        for (const [i, option] of q.options.entries()) {
          if (typeof option === "string" && OPTION_PAD_RE.test(option)) {
            console.log(`FAIL quiz ${q.id} option[${i}] stock pad / NBSP / long trailing dots`); ok = false;
          }
        }
      }
      if (typeof q.stem === "string" && /\.\?\s*$/.test(q.stem)) {
        console.log(`FAIL quiz ${q.id} stem has broken call ".?"`); ok = false;
      }
      const correctOption = Array.isArray(q.options) ? q.options[q.correct] : null;
      if (typeof correctOption === "string" &&
          q.options.every((option, i) => i === q.correct ||
            (typeof option === "string" && option.length < correctOption.length))) {
        longestCorrect++;
      }
    }
    if (db.quiz.length && longestCorrect / db.quiz.length > 0.4) {
      console.log(`FAIL ${rel}: correct option is strictly longest in ${longestCorrect}/${db.quiz.length} questions (>40% — length tell)`);
      ok = false;
    }
    for (const q of db.quiz) {
      if (qIds.has(q.id)) { console.log(`FAIL quiz dup id ${q.id}`); ok = false; }
      qIds.add(q.id);
      perRule[q.ruleId] = (perRule[q.ruleId] || 0) + 1;
      if (!MODES.includes(q.mode)) {
        console.log(`FAIL quiz ${q.id} invalid mode ${String(q.mode)}`); ok = false;
      }
      const modes = perRuleMode[q.ruleId] || (perRuleMode[q.ruleId] = {});
      modes[q.mode] = (modes[q.mode] || 0) + 1;
      if (!ruleIds.has(q.ruleId)) { console.log(`FAIL quiz ${q.id} unknown rule ${q.ruleId}`); ok = false; }
      if (!postIds.has(q.linkedPostId)) { console.log(`FAIL quiz ${q.id} unknown post ${q.linkedPostId}`); ok = false; }
      if (!Array.isArray(q.options) || q.options.length !== 4) { console.log(`FAIL quiz ${q.id} needs 4 options`); ok = false; }
      if (!Number.isInteger(q.correct) || q.correct < 0 || q.correct > 3) { console.log(`FAIL quiz ${q.id} bad correct ${q.correct}`); ok = false; }
      const qualitySubject = subject.id === "evidence" || subject.id === "wte" || subject.id === "crimpro";
      if (!qualitySubject && q.stem.length < 300) { console.log(`FAIL quiz ${q.id} stem too short (${q.stem.length} < 300)`); ok = false; }
      if (!q.stem.trim().endsWith("?")) { console.log(`FAIL quiz ${q.id} stem missing call of the question`); ok = false; }
      if (CITE_RE.test(q.stem)) { console.log(`FAIL quiz ${q.id} rule citation in stem`); ok = false; }
      if (STEM_GARBAGE_RE.test(q.stem)) { console.log(`FAIL quiz ${q.id} stem garbage (sanitizeStem hyphen leftover)`); ok = false; }
      const padN = (String(q.stem).match(/The parties preserved every objection/g) || []).length;
      if (qualitySubject && padN > 0) { console.log(`FAIL quiz ${q.id} STEM_PAD leftover (${padN}x)`); ok = false; }
      if (!qualitySubject && padN > 1) { console.log(`FAIL quiz ${q.id} STEM_PAD overuse (${padN}x)`); ok = false; }
    }
    for (const r of db.rules) {
      const n = perRule[r.id] || 0;
      if (n !== 10) { console.log(`FAIL rule ${r.id} has ${n} questions, need exactly 10`); ok = false; }
      const modes = perRuleMode[r.id] || {};
      for (const [mode, expected] of [["variant", 3], ["transfer", 5], ["synthesis", 2]]) {
        if ((modes[mode] || 0) !== expected) {
          console.log(`FAIL rule ${r.id} has ${modes[mode] || 0} ${mode} questions, need ${expected}`); ok = false;
        }
      }
    }
  }
  console.log(`${rel}: quiz=${db.quiz.length} rules-with-questions=${Object.keys(perRule).length}`);

  const subjectKey = subject.id;
  const newAvatars = new Set(newAvatarSets[subjectKey] || []);
  const newPersonas = db.personas.filter(p => newAvatars.has(p.avatar?.src));
  const newUnused = newPersonas.filter(p => !used.has(p.id));
  if (newUnused.length) {
    console.log("FAIL new personas not referenced:", newUnused.map(p => p.id).join(", "));
    ok = false;
  }
  console.log(`${rel}: new personas referenced=${newPersonas.length - newUnused.length}/${newPersonas.length}`);

  // steps coverage: every unit + every rule topic, text cards only
  if (subject.mediaRequired !== false && (subjectKey === "pr" || subjectKey === "civpro")) {
    const ruleUnit = Object.fromEntries(db.rules.map(r => [r.id, r.unit]));
    const stepPosts = db.posts.filter(p => p.media?.format === "steps");
    const unitsWithSteps = new Set();
    for (const p of stepPosts) {
      const u = ruleUnit[p.ruleId];
      if (u != null) unitsWithSteps.add(u);
    }
    for (const u of subjUnits) {
      if (!unitsWithSteps.has(u)) {
        console.log(`FAIL ${subjectKey} unit ${u} has no steps post`);
        ok = false;
      }
    }
    if (stepPosts.length <= 3) {
      console.log(`FAIL ${subjectKey} needs substantial steps coverage (>3 posts), got ${stepPosts.length}`);
      ok = false;
    }
    const ruleTopics = new Set(db.rules.map(r => r.topic).filter(Boolean));
    const stepTopics = new Set(stepPosts.map(p => p.topic).filter(Boolean));
    for (const t of ruleTopics) {
      if (!stepTopics.has(t)) {
        console.log(`FAIL ${subjectKey} topic "${t}" has no steps post`);
        ok = false;
      }
    }
    console.log(`${rel}: steps posts=${stepPosts.length} units=${[...unitsWithSteps].sort().join(",")} topics=${stepTopics.size}/${ruleTopics.size}`);
  }
}


// Cross-subject pack uniqueness: each pack @handle gets a distinct avatar path AND bytes
{
  const bySrc = new Map(); // src -> [{subject, handle}]
  const bySha = new Map(); // sha12 -> [{subject, handle, src}]
  for (const subject of subjectIndex) {
    const rel = subject.file;
    if (!fs.existsSync(path.join(root, "public", rel))) continue;
    const db = load(rel);
    for (const p of db.personas || []) {
      if (!PACK_HANDLES.has(p.handle)) continue;
      const src = p.avatar?.src;
      if (!src) {
        console.log(`FAIL pack @${p.handle} (${subject.id}) missing avatar.src`);
        ok = false;
        continue;
      }
      const ap = path.join(root, "public", src);
      if (!fs.existsSync(ap)) {
        console.log(`FAIL pack @${p.handle} missing file ${src}`);
        ok = false;
        continue;
      }
      const sha = crypto.createHash("sha256").update(fs.readFileSync(ap)).digest("hex").slice(0, 12);
      if (!bySrc.has(src)) bySrc.set(src, []);
      bySrc.get(src).push({ subject: subject.id, handle: p.handle });
      if (!bySha.has(sha)) bySha.set(sha, []);
      bySha.get(sha).push({ subject: subject.id, handle: p.handle, src });
    }
  }
  for (const [src, owners] of bySrc) {
    if (owners.length > 1) {
      const label = owners.map(o => `${o.subject}/@${o.handle}`).join(", ");
      console.log(`FAIL pack shared avatar path ${src}: ${label}`);
      ok = false;
    }
  }
  for (const [sha, owners] of bySha) {
    if (owners.length > 1) {
      const label = owners.map(o => `${o.subject}/@${o.handle} (${o.src})`).join(", ");
      console.log(`FAIL pack shared avatar bytes sha=${sha}: ${label}`);
      ok = false;
    }
  }
  const found = new Set();
  for (const owners of bySrc.values()) for (const o of owners) found.add(o.handle);
  for (const h of PACK_HANDLES) {
    if (!found.has(h)) {
      console.log(`FAIL pack handle @${h} not found in any subject`);
      ok = false;
    }
  }
  console.log(`pack avatars: ${found.size}/${PACK_HANDLES.size} handles, ${bySrc.size} unique paths, ${bySha.size} unique hashes`);
}

if (!ok) process.exit(1);
console.log("ALL SUBJECT VALIDATION PASSED");
