#!/usr/bin/env node
/** Build a self-contained Civil Procedure Unit 7 outline + quiz HTML export. */
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(__dirname, "..", "..");
const templatePath = path.join(root, "exports", "civpro-unit-6-outline.html");
const outPath = path.join(root, "exports", "civpro-unit-7-outline.html");

const CHAPTERS = [
  { id: 23, title: "Motions for New Trial", topics: ["newtrial"] },
  { id: 24, title: "Claim Preclusion", topics: ["claim-preclusion"] },
  { id: 25, title: "Collateral Estoppel", topics: ["issue-preclusion"] },
];

function clone(value) { return JSON.parse(JSON.stringify(value)); }

function embedMedia(media) {
  if (!media || media.format !== "steps") return null;
  return clone(media);
}

function buildData() {
  const db = JSON.parse(fs.readFileSync(path.join(root, "public", "subjects", "civpro.json"), "utf8"));
  const unitRules = db.rules.filter((rule) => rule.unit === 7);
  const ruleIds = new Set(unitRules.map((rule) => rule.id));
  const chapterForTopic = new Map([
    ["newtrial", 23], ["claim-preclusion", 24], ["issue-preclusion", 25],
  ]);
  const chapterForRule = (rule) => chapterForTopic.get(rule.topic);
  const rules = unitRules.map((rule) => ({ ...clone(rule), chapter: chapterForRule(rule) }));
  const posts = db.posts
    .filter((post) => ruleIds.has(post.ruleId))
    .map((post) => ({ ...clone(post), chapter: chapterForRule(db.rules.find((rule) => rule.id === post.ruleId)), media: embedMedia(post.media) }));
  const quiz = db.quiz
    .filter((question) => ruleIds.has(question.ruleId))
    .map((question) => ({ ...clone(question), chapter: chapterForRule(db.rules.find((rule) => rule.id === question.ruleId)) }));
  const personaIds = new Set(posts.flatMap((post) => [post.authorId, ...(post.comments || []).map((comment) => comment.authorId)]));
  return {
    title: "Civil Procedure — Unit 7 Outline",
    chapters: CHAPTERS.map((chapter) => ({ id: chapter.id, title: chapter.title, ruleIds: rules.filter((rule) => rule.chapter === chapter.id).map((rule) => rule.id) })),
    personas: db.personas.filter((persona) => personaIds.has(persona.id)).map(clone),
    rules, posts, quiz,
  };
}

function chapterButtons(data) {
  const all = `<button class="chapter-button active" type="button" data-chapter="">
          <span class="chapter-number">All</span><span class="chapter-name">Unit 7</span><span class="chapter-count">${data.rules.length} rules</span>
        </button>`;
  const rest = data.chapters.map((chapter) => `<button class="chapter-button" type="button" data-chapter="${chapter.id}">
          <span class="chapter-number">${chapter.id}</span><span class="chapter-name">${chapter.title}</span><span class="chapter-count">Chapter ${chapter.id} — ${chapter.title}</span>
        </button>`).join("\n        ");
  return `${all}\n        ${rest}`;
}

function main() {
  if (!fs.existsSync(templatePath)) throw new Error(`Missing template: ${templatePath}`);
  const template = fs.readFileSync(templatePath, "utf8");
  const exportData = buildData();
  const data = JSON.stringify(exportData).replace(/</g, "\\u003c");
  const html = template
    .replace(/Civil Procedure — Unit 6 Outline/g, "Civil Procedure — Unit 7 Outline")
    .replace(/Unit 6 Outline/g, "Unit 7 Outline")
    .replace(/Unit 6 feed/g, "Unit 7 feed")
    .replace(/Unit 6 quiz/g, "Unit 7 quiz")
    .replace(/Offline Unit 6 study export/g, "Offline Unit 7 study export")
    .replace(/A self-contained Legaldoomscrolling outline and quiz for Civil Procedure Unit 6\./g, "A self-contained Legaldoomscrolling outline and quiz for Civil Procedure Unit 7.")
    .replace(/Legaldoomscrolling · Chapters 20–22/g, "Legaldoomscrolling · Chapters 23–25")
    .replace(/aria-label="Unit 6 chapters"/g, 'aria-label="Unit 7 chapters"')
    .replace(/<p>Unit 6<\/p>\s*<h1>.*?<\/h1>/s, "<p>Unit 7</p>\n        <h1>New Trial, Claim &amp; Issue Preclusion</h1>")
    .replace(/<nav class="outline-nav" id="chapter-filter">[\s\S]*?<\/nav>/, `<nav class="outline-nav" id="chapter-filter">\n        ${chapterButtons(exportData)}\n      </nav>`)
    .replace(/id="unit6-data"/g, 'id="unit7-data"')
    .replace(/getElementById\("unit6-data"\)/g, 'getElementById("unit7-data")')
    .replace(/Unit 6 study graphic/g, "Unit 7 study graphic")
    .replace(/: "Unit 6"/g, ': "Unit 7"')
    .replace(/Chapter 20–22/g, "Chapters 23–25")
    .replace(/<script id="unit7-data" type="application\/json">[\s\S]*?<\/script>/, `<script id="unit7-data" type="application/json">${data}</script>`);
  fs.writeFileSync(outPath, html);
  console.log(`${outPath}\n${exportData.rules.length} rules, ${exportData.posts.length} posts, ${exportData.quiz.length} quiz`);
}

main();
