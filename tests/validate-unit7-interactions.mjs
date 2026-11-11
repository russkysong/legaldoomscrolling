#!/usr/bin/env node
import fs from "node:fs";
import { JSDOM } from "jsdom";

const html = fs.readFileSync(new URL("../exports/civpro-unit-7-outline.html", import.meta.url), "utf8");
const dom = new JSDOM(html, {
  runScripts: "dangerously",
  beforeParse(window) {
    window.scrollTo = () => {};
  },
});
const { document } = dom.window;

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

function click(selector) {
  const element = document.querySelector(selector);
  assert(element, `Missing control: ${selector}`);
  element.click();
  return element;
}

const expected = {
  23: { posts: 12, quiz: 40 },
  24: { posts: 17, quiz: 50 },
  25: { posts: 18, quiz: 50 },
};

assert(document.querySelectorAll(".post").length === 47, "All-chapters feed should render 47 posts");

for (const [chapter, counts] of Object.entries(expected)) {
  click(`#chapter-filter [data-chapter="${chapter}"]`);
  assert(document.querySelectorAll(".post").length === counts.posts, `Chapter ${chapter} post count is wrong`);
  assert(
    [...document.querySelectorAll(".post")].every((post) => post.dataset.chapter === chapter),
    `Chapter ${chapter} feed contains a post from another chapter`,
  );

  click('[data-view="quiz"]');
  assert(!document.getElementById("quiz-view").hidden, `Chapter ${chapter} quiz did not open`);
  assert(document.getElementById("quiz-summary").textContent.includes(`${counts.quiz} questions`), `Chapter ${chapter} quiz count is wrong`);
  assert(document.querySelectorAll("#quiz-options .quiz-option").length === 4, `Chapter ${chapter} quiz needs four options`);

  const question = document.getElementById("quiz-question").textContent;
  click("#quiz-options .quiz-option");
  assert(!document.getElementById("quiz-feedback").hidden, `Chapter ${chapter} answer feedback stayed hidden`);
  assert(!document.getElementById("quiz-explanation").hidden, `Chapter ${chapter} explanation stayed hidden`);
  click("#quiz-next");
  assert(document.getElementById("quiz-question").textContent !== question, `Chapter ${chapter} next question did not advance`);
  click('[data-view="feed"]');
}

click('#chapter-filter [data-chapter=""]');
const expand = document.querySelector(".post-expand");
if (expand) {
  expand.click();
  assert(document.querySelector('.post-expand[aria-expanded="true"]'), "Long-post expansion did not open");
}
const comments = document.querySelector(".comment-toggle");
if (comments) {
  comments.click();
  assert(document.querySelector(".post-comments"), "Post comments did not open");
}

dom.window.close();
console.log("Unit 7 interaction check passed");
