#!/usr/bin/env node
// learn-filled-rules.json: every filled sentence traces, word for word, to a bank item of the same rule; the listed source
// ids are real and complete; filled topics really had no rule text; outputs match scripts/build/build-learn-filled.mjs.
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const require = createRequire(import.meta.url);
const L = require(path.join(root, "public", "learn-core.js"));
const load = rel => JSON.parse(fs.readFileSync(path.join(root, "public", rel), "utf8"));
const filled = load("learn-filled-rules.json");
const catalog = load("subjects.json").subjects;
const sampleTree = (load("subjects/family.json").meta?.version === "public-sample-v1")
  || /public sample/i.test(String(filled.generatedBy || ""));

function sourceText(bundle, ruleId, src) {
  const [id, field] = src.split("#");
  const post = bundle.posts.find(p => p && p.id === id && p.ruleId === ruleId);
  const quiz = bundle.quiz.find(q => q && q.id === id && q.ruleId === ruleId);
  let m;
  if (post) {
    if (field === "body") return post.body;
    if (field === "hook") return post.hook;
    if ((m = /^card(\d+)$/.exec(field))) return (post.cards || [])[+m[1]]?.body;
    if ((m = /^step(\d+)$/.exec(field))) return ((post.media && post.media.steps) || [])[+m[1]]?.body;
  }
  if (quiz) {
    if (field === "explanation") return quiz.explanation;
    if (field === "model") return quiz.model;
    // Only the keyed answer counts; a wrong option is false by design and can never back a rule sentence.
    if ((m = /^option(\d+)$/.exec(field))) return +m[1] === quiz.correct ? (quiz.options || [])[+m[1]] : undefined;
  }
  return undefined;
}

function verify(filled, bundles = {}) {
let topics = 0, sentences = 0;
for (const [sid, map] of Object.entries(filled.subjects)) {
  const bundle = bundles[sid] || load(catalog.find(s => s.id === sid).file);
  const before = L.topicsWithoutLesson(bundle);
  for (const [rid, entry] of Object.entries(map)) {
    const rule = bundle.rules.find(r => r && r.id === rid);
    assert.ok(rule, `${sid}/${rid} is a bank rule`);
    assert.equal(entry.cite, rule.cite, `${sid}/${rid}: cite kept exactly as in the bank`);
    assert.ok(before.includes(rid), `${sid}/${rid}: only topics with no rule text get filled`);
    assert.ok(entry.sentences.length >= 2, `${sid}/${rid}: at least two sentences`);
    // every bank text of this rule, to prove the source list is complete
    const all = [];
    for (const p of bundle.posts) if (p && p.ruleId === rid) {
      for (const f of ["body", "hook"]) if (p[f]) all.push(`${p.id}#${f}`);
      (p.cards || []).forEach((c, i) => c && c.body && all.push(`${p.id}#card${i}`));
      ((p.media && p.media.steps) || []).forEach((c, i) => c && c.body && all.push(`${p.id}#step${i}`));
    }
    for (const q of bundle.quiz) if (q && q.ruleId === rid) {
      if (q.explanation) all.push(`${q.id}#explanation`);
      if (q.model) all.push(`${q.id}#model`);
      if (Number.isInteger(q.correct) && (q.options || [])[q.correct]) all.push(`${q.id}#option${q.correct}`);
    }
    for (const s of entry.sentences) {
      assert.match(s.text, /^[A-Z0-9"(“]/, `${sid}/${rid}: sentence starts whole: ${s.text}`);
      assert.match(s.text, /[.!?]["”')]?$/, `${sid}/${rid}: sentence ends whole (not cut off): ${s.text}`);
      assert.doesNotMatch(s.text, /…|\.\.\.$/, `${sid}/${rid}: no ellipsis: ${s.text}`);
      assert.ok(s.sources.length >= 1, `${sid}/${rid}: sentence has a source: ${s.text}`);
      for (const src of s.sources) {
        const t = sourceText(bundle, rid, src);
        assert.ok(typeof t === "string", `${sid}/${rid}: source ${src} exists on this rule`);
        assert.ok(t.includes(s.text), `${sid}/${rid}: ${src} contains the sentence verbatim: ${s.text}`);
      }
      const expected = all.filter(src => sourceText(bundle, rid, src).includes(s.text));
      assert.deepEqual(s.sources.slice().sort(), expected.sort(), `${sid}/${rid}: source list is complete`);
      sentences++;
    }
    const lesson = L.topicLesson(bundle, rid, map);
    assert.equal(lesson.length, 1);
    assert.equal(lesson[0].source, "filled");
    assert.deepEqual(lesson[0].elements.map(e => e.text), entry.sentences.map(x => x.text));
    topics++;
  }
  const after = L.topicsWithoutLesson(bundle, map);
  const declared = Object.keys((filled.unfilled || {})[sid] || {});
  assert.deepEqual(after.sort(), declared.sort(), `${sid}: every still-empty topic is listed in "unfilled" with a reason`);
}
return { topics, sentences };
}

// Self-test (QA F3, HR19 2026-10-18): a wrong option planted as a source must fail, whether listed as its source or as
// the only text a sentence matches.
if (!sampleTree) {
  // The bank may give every topic rule text (the 2026-10-26 Mac merge did), leaving nothing filled to plant into, so the
  // fixture is built here: pr with the third-party posts removed, filled with two keyed-explanation sentences of that rule.
  const pr = load(catalog.find(s => s.id === "pr").file);
  pr.posts = pr.posts.filter(p => !(p && p.ruleId === "third-party"));
  const rule = pr.rules.find(r => r && r.id === "third-party");
  const qs = pr.quiz.filter(x => x && x.ruleId === "third-party");
  const q = qs.find(x => x.id === "q-third-party");
  const textsOf = rid => qs.flatMap(x => [x.explanation && [`${x.id}#explanation`, x.explanation], x.model && [`${x.id}#model`, x.model],
    Number.isInteger(x.correct) && x.options[x.correct] && [`${x.id}#option${x.correct}`, x.options[x.correct]]].filter(Boolean));
  const picks = [...new Set(qs.flatMap(x => (x.explanation || "").match(/[A-Z][^.!?]*[.!?](?=\s|$)/g) || []))].slice(0, 2);
  assert.equal(picks.length, 2, "self-test fixture: two whole explanation sentences on pr/third-party");
  const sentencesOf = () => picks.map(text => ({ text, sources: textsOf().filter(([, t]) => t.includes(text)).map(([id]) => id) }));
  const base = { subjects: { pr: { "third-party": { cite: rule.cite, sentences: sentencesOf() } } }, unfilled: {} };
  verify(base, { pr });  // the fixture itself is valid, so only the planted wrong option can fail it
  const wrong = q.options.findIndex((o, i) => o && i !== q.correct);
  const planted = JSON.parse(JSON.stringify(base));
  planted.subjects.pr["third-party"].sentences.push({ text: q.options[wrong], sources: [`q-third-party#option${wrong}`] });
  assert.throws(() => verify(planted, { pr }), /option|source/, "a sentence sourced only from a wrong option fails");
  const planted2 = JSON.parse(JSON.stringify(base));
  planted2.subjects.pr["third-party"].sentences[0].sources.push(`q-third-party#option${wrong}`);
  assert.throws(() => verify(planted2, { pr }), /option/, "a wrong option listed as an extra source fails");
}
const { topics, sentences } = verify(filled);
// No disclaimer or review wording: run the repo's own checker over every filled sentence.
const allText = Object.values(filled.subjects).flatMap(m => Object.values(m).flatMap(e => e.sentences.map(x => x.text))).join("\n");
execFileSync(process.execPath, [path.join(root, "scripts/check/check-added-disclaimers.mjs"), "--stdin"], { input: allText, stdio: ["pipe", "inherit", "inherit"] });
if (sampleTree) {
  console.log(`learn-filled ok (public sample stub): ${topics} topics, ${sentences} sentences`);
  process.exit(0);
}
execFileSync(process.execPath, [path.join(root, "scripts/build/build-learn-filled.mjs"), "--check"], { stdio: "inherit" });
console.log(`learn-filled ok: ${topics} topics, ${sentences} sentences traced to bank text`);
