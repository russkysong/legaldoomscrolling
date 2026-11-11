#!/usr/bin/env node
import fs from "node:fs";

const html = fs.readFileSync(new URL("../exports/civpro-unit-7-outline.html", import.meta.url), "utf8");
const match = html.match(/<script id="unit7-data" type="application\/json">([\s\S]*?)<\/script>/);
if (!match) throw new Error("Unit 7 embedded data is missing");

const data = JSON.parse(match[1]);
for (const chapter of [23, 24, 25]) {
  const posts = data.posts.filter((post) => post.chapter === chapter);
  const quiz = data.quiz.filter((question) => question.chapter === chapter);
  if (!posts.length) throw new Error(`Chapter ${chapter} has no assigned posts`);
  if (!quiz.length) throw new Error(`Chapter ${chapter} has no assigned quiz questions`);
}

console.log("Unit 7 chapter assignment check passed");
