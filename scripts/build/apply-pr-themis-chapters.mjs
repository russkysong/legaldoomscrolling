#!/usr/bin/env node
/**
 * Remap PR rules to Themis chapters 1–11 and merge expansion content.
 * Usage: node scripts/build/apply-pr-themis-chapters.mjs [--remap-only | --expand-only | --all]
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { expansion } from "./data/pr-themis-expansion.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(__dirname, "..", "..");
const prPath = path.join(root, "public", "subjects/pr.json");

const CHAPTER_BY_RULE = Object.fromEntries(
  Object.entries({
    1: ["mr-sources", "mr-admission", "informed-consent", "mpre-exam-map"],
    2: ["mr-8.1-bar", "mr-8.4-misconduct", "mr-8.5-choice", "mr-5.5-upl", "mr-5.1-2-supervision", "mr-5.3-nonlawyer", "mr-5.4-independence"],
    3: ["mr-8.3-reporting", "mr-6.2-appointments", "mr-6.1-pro-bono", "mr-6.3-legal-services", "mr-6.4-law-reform", "mr-6.5-political"],
    4: ["mr-formation", "mr-1.2-authority", "mr-1.2d-crime-fraud", "mr-1.14-diminished", "mr-1.16a-mandatory", "mr-1.16b-permissive", "mr-7.1-communications", "mr-7.2-advertising", "mr-7.3-solicitation", "mr-7.4-other-clients", "mr-7.5-firm-names"],
    5: ["mr-1.5a-reasonable", "mr-1.5-advance", "mr-1.5c-contingent", "mr-1.5e-splitting", "mr-1.15-safekeeping", "mr-1.8h-limiting"],
    6: ["distinction", "mrpc-1.6a", "scope-1.6", "acp-def", "acp-elements", "third-party", "underlying-facts", "client-holds", "duration", "acp-exceptions", "crime-fraud", "fre-502", "work-product", "mrpc-1.6b", "harm-exception", "self-defense", "hypo-disclosure", "use-disadvantage", "prospective", "former", "safeguarding", "implied-auth", "candor-trumps", "financial-fraud", "court-order", "housekeeping", "entity-client", "joint-clients", "prospective-harm"],
    7: ["conflicts-concurrent", "conflicts-consent", "direct-adversity", "material-limitation", "economic-adversity", "nonconsentable", "own-interest", "former-client-conflict", "substantially-related", "former-firm", "imputation", "screening-lateral", "personal-interest-exception", "biz-transaction", "client-gifts", "media-rights", "financial-assistance", "third-party-payment", "aggregate-settlement", "proprietary-interest", "sexual-relations", "govt-lawyer", "third-party-neutral", "lawyer-witness"],
    8: ["mr-1.1-competence", "mr-1.3-diligence", "mr-1.4-communication", "mr-malpractice"],
    9: ["mr-3.1-frivolous", "mr-3.3-candor-law", "mr-3.3-false-evidence", "mr-3.3-crim-perjury", "mr-3.4-evidence", "mr-3.4-trial", "mr-3.5-impartiality", "mr-3.6-publicity", "mr-4.2-represented", "mr-4.3-unrepresented", "mr-negotiator", "mr-4.1-truthfulness", "mr-4.4-third-persons"],
    10: ["mr-1.0c-firm", "mr-1.17-sale", "mr-5.6-restrictions", "mr-5.7-law-related", "mr-2.1-advisor", "mr-2.3-evaluator", "mr-2.4-neutral", "mr-3.8-prosecutor", "mr-3.9-nonadjudicative"],
    11: ["cjc-independence", "cjc-disqualification", "cjc-ex-parte", "cjc-extrajudicial", "cjc-gifts", "cjc-reporting", "cjc-character-witness", "cjc-practice-law"],
  }).flatMap(([ch, ids]) => ids.map(id => [id, Number(ch)]))
);

const mode = process.argv.includes("--expand-only") ? "expand"
  : process.argv.includes("--remap-only") ? "remap" : "all";

const db = JSON.parse(fs.readFileSync(prPath, "utf8"));
let remapped = 0;

if (mode !== "expand") {
  for (const rule of db.rules) {
    const ch = CHAPTER_BY_RULE[rule.id];
    if (!ch) {
      console.error(`No chapter for rule ${rule.id}`);
      process.exit(1);
    }
    if (rule.unit !== ch) remapped++;
    rule.unit = ch;
  }
  db.meta.topic = "MPRE — Themis chapters (11)";
  db.meta.version = "2026-07-21-v36-themis-chapters";
}

if (mode !== "remap") {
  const existingRules = new Set(db.rules.map(r => r.id));
  const existingPosts = new Set(db.posts.map(p => p.id));
  const existingQuiz = new Set(db.quiz.map(q => q.id));
  let order = Math.max(...db.posts.map(p => p.createdOrder), 0);

  for (const rule of expansion.rules) {
    if (existingRules.has(rule.id)) {
      console.error(`Rule already exists: ${rule.id}`);
      process.exit(1);
    }
    const ch = CHAPTER_BY_RULE[rule.id];
    if (!ch) {
      console.error(`No chapter for new rule ${rule.id}`);
      process.exit(1);
    }
    db.rules.push({ ...rule, unit: ch });
    existingRules.add(rule.id);
  }

  for (const post of expansion.posts) {
    if (existingPosts.has(post.id)) {
      console.error(`Post already exists: ${post.id}`);
      process.exit(1);
    }
    order += 1;
    db.posts.push({ ...post, createdOrder: order });
    existingPosts.add(post.id);
  }

  for (const q of expansion.quiz) {
    if (existingQuiz.has(q.id)) {
      console.error(`Quiz already exists: ${q.id}`);
      process.exit(1);
    }
    db.quiz.push(q);
    existingQuiz.add(q.id);
  }
}

fs.writeFileSync(prPath, JSON.stringify(db, null, 2) + "\n");
console.log(JSON.stringify({
  mode,
  rules: db.rules.length,
  posts: db.posts.length,
  quiz: db.quiz.length,
  remapped,
}, null, 2));
