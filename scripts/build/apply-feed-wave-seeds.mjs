#!/usr/bin/env node
/**
 * Feed-wave seeds for Evidence / CrimPro / WTE / Family.
 * - archetype + energy pills on personas
 * - preserve authored post bodies, cards and formats
 * - comment ≤280
 * - denser mixed-archetype comment threads on diaries
 * NO memes/GIFs/scrapes/NCBE dumps.
 */
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const TARGETS = ["evidence", "crimpro", "wte", "family"];
const COMMENT_CAP = 280;

const ARCHETYPES = [
  { id: "just_passed", energy: "just-passed", pill: "PASSED", voice: "Fresh pass energy — concrete checklist beats vibes." },
  { id: "retaker", energy: "retaker", pill: "RETAKER", voice: "Second-pass discipline — name the miss, then the fix." },
  { id: "working_parent", energy: "working-parent", pill: "PARENT", voice: "Forty-minute blocks. One rule, one hypo, done." },
  { id: "3L_rep", energy: "3L", pill: "3L", voice: "Clinic/rep voice — procedure before slogans." },
  { id: "tutor_goat", energy: "goat", pill: "GOAT", voice: "Tutor cadence — blackletter, then the trap, then the drill." },
  { id: "gunner_1L", energy: "gunner", pill: "GUNNER", voice: "1L gunner — outline-first, cite-curious, slightly too loud." },
  { id: "biglaw_associate", energy: "biglaw", pill: "BIGLAW", voice: "Associate voice — issue, rule, ask. No fluff." },
  { id: "disability_access", energy: "access", pill: "ACCESS", voice: "Access-first — accommodations, pacing, plain language." },
];

const AVATAR_POOL = [
  "avatars/biglaw-assoc.jpg",
  "avatars/podcast-host.jpg",
  "avatars/confused-1L.jpg",
  "avatars/privilege-paul.jpg",
  "avatars/bar-prep-influencer.jpg",
  "avatars/outline-ork.jpg",
  "avatars/reply-guy.jpg",
  "avatars/practitioner.jpg",
  "avatars/waiver-wally.jpg",
  "avatars/docket-leaks.jpg",
  "avatars/bar-anxiety.jpg",
  "avatars/meme-brief.jpg",
];

function load(rel) {
  return JSON.parse(fs.readFileSync(path.join(root, "public", rel), "utf8"));
}
function save(rel, data) {
  fs.writeFileSync(path.join(root, "public", rel), JSON.stringify(data, null, 2) + "\n");
}
// Sentence-safe clip: keep whole sentences that fit the budget, never a half sentence with a "." glued on
// (that produced feed copy like "...not the." — guarded by scripts/check/check-truncated-text.mjs).
const ABBREV_TAIL = /\b(?:v|vs|U\.S|e\.g|i\.e|cf|Co|Corp|Inc|No|S\.A|Fed|Civ|Crim|Evid|R|P)\.$/;
function sentenceEnds(s) {
  return [...s.matchAll(/[.!?]["'\u201d\u2019)]*(?=\s+[A-Z0-9\u201c"'\u2018(]|$)/g)]
    .map(m => m.index + m[0].length)
    .filter(e => !ABBREV_TAIL.test(s.slice(0, e)));
}
function truncate(text, lim) {
  const s = String(text || "").trim();
  if (s.length <= lim) return s;
  const fit = sentenceEnds(s).filter(e => e <= lim);
  return fit.length ? s.slice(0, fit[fit.length - 1]).trim() : s;
}
function hash(str) {
  let h = 2166136261;
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}
function pick(arr, seed) {
  return arr[hash(String(seed)) % arr.length];
}

function ensurePersonaArchetypes(db, subjectId) {
  const n = db.personas.length;
  // Round-robin assign so all 8 archetypes appear when possible
  db.personas.forEach((p, i) => {
    const arch = ARCHETYPES[i % ARCHETYPES.length];
    p.archetype = arch.id;
    p.energy = arch.energy;
    p.voice = arch.voice;
    // diversify avatars when missing or duplicated heavily
    if (!p.avatar) p.avatar = { initials: (p.name || "X").slice(0, 2).toUpperCase(), color: "#3B6FE0" };
    if (p.avatar.src && i >= 4) {
      const want = AVATAR_POOL[(i + hash(subjectId + p.id)) % AVATAR_POOL.length];
      if (fs.existsSync(path.join(root, "public", want))) p.avatar.src = want;
    }
    // never invent src for nickname-only personas
    // lightly annotate bio once
    if (p.bio && !/energy|archetype|voice/i.test(p.bio)) {
      p.bio = truncate(`${p.bio} ${arch.pill} voice.`, 180);
    } else if (!p.bio) {
      p.bio = `${arch.pill} · ${arch.voice}`;
    }
  });
  // Guarantee every archetype has at least one persona when n >= 8
  if (n >= 8) {
    const seen = new Set(db.personas.map(p => p.archetype));
    ARCHETYPES.forEach((arch, idx) => {
      if (seen.has(arch.id)) return;
      const p = db.personas[idx % n];
      p.archetype = arch.id;
      p.energy = arch.energy;
      p.voice = arch.voice;
    });
  }
}

function classifyPosts(db) {
  // Feed presentation must not overwrite authored teaching content or card sets.
  db.posts.forEach(p => {
    // Cap comments; densify diary threads with mixed archetypes
    const comments = Array.isArray(p.comments) ? p.comments : [];
    comments.forEach(c => {
      if (c && c.body) c.body = truncate(c.body, COMMENT_CAP);
    });
    if (p.type === "diary" && comments.length < 4) {
      const extras = mixDiaryComments(db, p, 4 - comments.length);
      p.comments = comments.concat(extras);
    } else {
      p.comments = comments;
    }
  });
}

function mixDiaryComments(db, post, need) {
  const out = [];
  const kinds = ["empathy", "strategy", "banter", "etip", "calibration"];
  for (let i = 0; i < need; i++) {
    const persona = db.personas[(hash(post.id + ":c:" + i)) % db.personas.length];
    const kind = kinds[i % kinds.length];
    const cite = (db.rules.find(r => r.id === post.ruleId) || {}).short || "this rule";
    const lines = {
      empathy: `Same miss on ${cite}. I wrote the trap on a sticky and it finally stuck.`,
      strategy: `Do one hypo on ${cite} before you scroll past. Forty seconds beats rereading the outline.`,
      banter: `This is the card that haunted my practice MBE. Glad someone said it out loud.`,
      etip: `Name the element you skipped, then re-quiz. ${cite} clears faster that way.`,
      calibration: `If your accuracy on ${cite} is under 80%, pin it and drill 10 before bed.`,
    };
    out.push({
      id: `c-wave-${post.id}-${i}`,
      authorId: persona.id,
      kind,
      body: truncate(lines[kind], COMMENT_CAP),
      replyTo: i === 0 ? null : out[0].id,
    });
  }
  return out;
}

function touchAuthorShelfMentions(db) {
  // Ensure every persona is used (validator) — already true; add a shelf hint field unused by validator
  db.personas.forEach(p => {
    p.shelfLabel = `More from @${p.handle}`;
  });
}

function runSubject(id) {
  const rel = `subjects/${id}.json`;
  const db = load(rel);
  ensurePersonaArchetypes(db, id);
  classifyPosts(db);
  touchAuthorShelfMentions(db);
  // stats
  const types = {};
  db.posts.forEach(p => { types[p.type] = (types[p.type] || 0) + 1; });
  const arch = {};
  db.personas.forEach(p => { arch[p.archetype] = (arch[p.archetype] || 0) + 1; });
  save(rel, db);
  console.log(`${id}: posts=${db.posts.length} types=${JSON.stringify(types)} archetypes=${JSON.stringify(arch)}`);
}

for (const id of TARGETS) runSubject(id);
console.log("FEED WAVE SEEDS OK");
