#!/usr/bin/env node
/**
 * Build a self-contained Civil Procedure Unit 5 outline + quiz HTML export.
 * Run from project root: node scripts/build/build-civpro-unit5-export.mjs
 */
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(__dirname, "..", "..");
const outPath = path.join(root, "exports", "civpro-unit-5-outline.html");

const CHAPTERS = [
  {
    id: 17,
    title: "Rule 11 Sanctions",
    ruleIds: ["cp-rule11-certify", "cp-rule11-safeharbor", "cp-26g-certification"],
  },
  {
    id: 18,
    title: "Pre-Answer Motions",
    ruleIds: [
      "cp-answer",
      "cp-affirmative-defenses",
      "cp-12ef",
      "cp-12c-jop",
      "cp-default",
      "cp-voluntary-dismissal",
    ],
  },
  {
    id: 19,
    title: "Scope of Discovery",
    ruleIds: [
      "cp-discovery-scope",
      "cp-discovery-privilege",
      "cp-work-product",
      "cp-expert-discovery",
      "cp-protective-orders",
      "cp-supplement-26e",
      "cp-clawback",
    ],
  },
];

const EXPECTED_RULE_IDS = CHAPTERS.flatMap((chapter) => chapter.ruleIds);

function deepClone(value) {
  return JSON.parse(JSON.stringify(value));
}

function loadCivpro() {
  return JSON.parse(fs.readFileSync(path.join(root, "public", "subjects", "civpro.json"), "utf8"));
}

function assertUnit5Allowlist(db) {
  const unit5Ids = db.rules.filter((rule) => rule.unit === 5).map((rule) => rule.id).sort();
  const expected = [...EXPECTED_RULE_IDS].sort();
  if (JSON.stringify(unit5Ids) !== JSON.stringify(expected)) {
    throw new Error(
      `Unit 5 rule set mismatch.\nExpected: ${expected.join(", ")}\nFound: ${unit5Ids.join(", ")}`
    );
  }
}

function chapterByRuleId() {
  const map = new Map();
  for (const chapter of CHAPTERS) {
    for (const ruleId of chapter.ruleIds) map.set(ruleId, chapter.id);
  }
  return map;
}

function embedMedia(media) {
  if (!media || media.format !== "steps") return null;
  return deepClone(media);
}

function collectExportData(db) {
  const ruleChapter = chapterByRuleId();
  const ruleIdSet = new Set(EXPECTED_RULE_IDS);

  const rules = EXPECTED_RULE_IDS.map((id) => {
    const rule = db.rules.find((item) => item.id === id);
    if (!rule) throw new Error(`Missing rule ${id}`);
    return { ...deepClone(rule), chapter: ruleChapter.get(id) };
  });

  const posts = [];
  for (const post of db.posts) {
    if (!ruleIdSet.has(post.ruleId)) continue;
    const cloned = deepClone(post);
    cloned.chapter = ruleChapter.get(post.ruleId);
    cloned.media = embedMedia(post.media);
    posts.push(cloned);
  }

  const quiz = db.quiz
    .filter((question) => ruleIdSet.has(question.ruleId))
    .map((question) => ({
      ...deepClone(question),
      chapter: ruleChapter.get(question.ruleId),
    }));

  const personaIds = new Set();
  for (const post of posts) {
    personaIds.add(post.authorId);
    for (const comment of post.comments || []) personaIds.add(comment.authorId);
  }
  const personas = db.personas.filter((persona) => personaIds.has(persona.id)).map(deepClone);

  return {
    title: "Civil Procedure — Unit 5 Outline",
    chapters: CHAPTERS.map((chapter) => ({
      id: chapter.id,
      title: chapter.title,
      ruleIds: [...chapter.ruleIds],
    })),
    personas,
    rules,
    posts,
    quiz,
  };
}

const CSS = "\n    :root {\n      color-scheme: light;\n      --bg: #f4f6f8;\n      --paper: #ffffff;\n      --ink: #18212b;\n      --muted: #5f6f7f;\n      --line: #dbe2e8;\n      --blue: #1769aa;\n      --blue-dark: #0e4f85;\n      --blue-soft: #e8f3fb;\n      --green: #19724a;\n      --green-soft: #e8f7ef;\n      --red: #a33a36;\n      --red-soft: #fbeceb;\n      --amber: #aa6b12;\n      --radius: 14px;\n      --shadow: 0 10px 30px rgba(35, 55, 72, .08);\n    }\n    * { box-sizing: border-box; }\n    html { scroll-behavior: smooth; }\n    body { margin: 0; background: var(--bg); color: var(--ink); font-family: -apple-system, BlinkMacSystemFont, \"Segoe UI\", sans-serif; line-height: 1.55; }\n    button { font: inherit; }\n    button, a { -webkit-tap-highlight-color: transparent; }\n    button:focus-visible, a:focus-visible { outline: 3px solid rgba(23, 105, 170, .35); outline-offset: 3px; }\n    [hidden] { display: none !important; }\n    .masthead { position: sticky; top: 0; z-index: 30; background: rgba(255,255,255,.96); border-bottom: 1px solid var(--line); backdrop-filter: blur(12px); }\n    .masthead-inner { max-width: 1180px; margin: 0 auto; min-height: 70px; padding: 10px 24px; display: flex; align-items: center; gap: 24px; }\n    .brand { display: flex; align-items: center; min-width: 0; gap: 11px; }\n    .brand-mark { width: 34px; height: 34px; display: grid; place-items: center; border-radius: 9px; color: white; background: var(--blue); font-weight: 850; box-shadow: inset 0 -5px 12px rgba(0,0,0,.12); }\n    .brand-copy { min-width: 0; }\n    .brand-copy strong { display: block; font-size: 17px; line-height: 1.15; letter-spacing: -.01em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }\n    .brand-copy .desktop-title { display: inline; color: inherit; font-size: inherit; }\n    .brand-copy .mobile-title { display: none; color: inherit; font-size: inherit; }\n    .brand-subtitle { display: block; color: var(--muted); font-size: 12px; }\n    .view-tabs { display: flex; gap: 6px; margin-left: auto; padding: 4px; background: #edf1f4; border-radius: 11px; }\n    .view-tab, .chapter-button { border: 0; cursor: pointer; color: var(--muted); background: transparent; }\n    .view-tab { min-width: 82px; padding: 8px 14px; border-radius: 8px; font-weight: 750; }\n    .view-tab.active { color: white; background: var(--blue); }\n    .chapter-strip { display: none; }\n    .page-shell { max-width: 1180px; margin: 0 auto; padding: 26px 24px 72px; display: grid; grid-template-columns: 270px minmax(0, 690px); gap: 28px; justify-content: center; }\n    .outline { position: sticky; top: 96px; align-self: start; background: var(--paper); border: 1px solid var(--line); border-radius: var(--radius); box-shadow: var(--shadow); overflow: hidden; }\n    .outline-head { padding: 19px 18px 15px; border-bottom: 1px solid var(--line); }\n    .outline-head p { margin: 0 0 5px; color: var(--blue); font-size: 12px; font-weight: 800; text-transform: uppercase; letter-spacing: .08em; }\n    .outline-head h1 { margin: 0; font-size: 22px; line-height: 1.12; letter-spacing: -.025em; }\n    .outline-nav { display: grid; padding: 8px; }\n    .chapter-button { width: 100%; padding: 12px 11px; border-radius: 9px; text-align: left; display: grid; grid-template-columns: 34px 1fr; gap: 8px; align-items: start; }\n    .chapter-button:hover { background: #f5f8fa; color: var(--ink); }\n    .chapter-button.active { color: var(--blue-dark); background: var(--blue-soft); }\n    .chapter-number { font-weight: 850; }\n    .chapter-name { font-weight: 720; }\n    .chapter-count { grid-column: 2; margin-top: -3px; color: var(--muted); font-size: 11px; }\n    .content { min-width: 0; }\n    .view-heading { margin: 0 0 17px; display: flex; align-items: end; justify-content: space-between; gap: 16px; }\n    .view-heading h2 { margin: 0; font-size: 25px; letter-spacing: -.025em; }\n    .view-heading p { margin: 2px 0 0; color: var(--muted); font-size: 13px; }\n    .feed-list { display: grid; gap: 16px; }\n    .post, .quiz-card { background: var(--paper); border: 1px solid var(--line); border-radius: var(--radius); box-shadow: var(--shadow); }\n    .post { overflow: hidden; }\n    .post-main { padding: 20px; }\n    .post-head { display: flex; align-items: center; gap: 11px; margin-bottom: 14px; }\n    .avatar { flex: 0 0 auto; width: 42px; height: 42px; border-radius: 50%; display: grid; place-items: center; color: white; font-size: 13px; font-weight: 850; box-shadow: inset 0 -4px 10px rgba(0,0,0,.14); }\n    .post-author { min-width: 0; }\n    .post-author strong { display: block; font-size: 14px; }\n    .post-author span { display: block; color: var(--muted); font-size: 12px; }\n    .rule-pill { margin-left: auto; max-width: 45%; padding: 5px 8px; border-radius: 999px; color: var(--blue-dark); background: var(--blue-soft); font-size: 11px; font-weight: 750; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }\n    .post-body { margin: 0; font-size: 15px; white-space: pre-line; }\n    .post-expand, .comment-toggle { margin-top: 10px; padding: 0; border: 0; color: var(--blue); background: transparent; cursor: pointer; font-weight: 750; }\n    .study-grid { display: grid; gap: 9px; margin-top: 16px; }\n    .study-step { padding: 13px 14px; border-left: 3px solid var(--blue); border-radius: 8px; background: #f5f8fb; }\n    .study-step strong { display: block; margin-bottom: 3px; font-size: 13px; }\n    .study-step p { margin: 0; color: #40505f; font-size: 13px; }\n    .post-media { margin: 16px -20px -20px; border-top: 1px solid var(--line); background: #eef3f6; }\n    .post-media img { display: block; width: 100%; height: auto; max-height: 720px; object-fit: contain; }\n    .post-comments { padding: 0 20px 18px; border-top: 1px solid var(--line); background: #fbfcfd; }\n    .comment { display: grid; grid-template-columns: 30px 1fr; gap: 9px; padding-top: 14px; }\n    .comment .avatar { width: 30px; height: 30px; font-size: 10px; }\n    .comment p { margin: 2px 0 0; color: #42515f; font-size: 13px; }\n    .comment strong { font-size: 12px; }\n    .empty { padding: 42px 24px; text-align: center; color: var(--muted); background: white; border: 1px solid var(--line); border-radius: var(--radius); }\n    .quiz-card { padding: 24px; }\n    .quiz-meta { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-bottom: 14px; color: var(--muted); font-size: 12px; font-weight: 700; }\n    .quiz-meta span { padding: 5px 8px; border-radius: 999px; background: #f0f3f5; }\n    #quiz-question { margin: 0 0 19px; font-size: 19px; line-height: 1.48; letter-spacing: -.012em; }\n    #quiz-options { display: grid; gap: 10px; }\n    .quiz-option { width: 100%; padding: 13px 14px; border: 1px solid #cfd8df; border-radius: 10px; color: var(--ink); background: white; cursor: pointer; text-align: left; }\n    .quiz-option:hover:not(:disabled) { border-color: var(--blue); background: #f7fbfe; }\n    .quiz-option:disabled { cursor: default; opacity: 1; }\n    .quiz-option.correct { border-color: var(--green); background: var(--green-soft); }\n    .quiz-option.wrong { border-color: var(--red); background: var(--red-soft); }\n    .quiz-result { margin-top: 16px; padding: 13px 14px; border-radius: 10px; font-weight: 800; }\n    .quiz-result.good { color: var(--green); background: var(--green-soft); }\n    .quiz-result.bad { color: var(--red); background: var(--red-soft); }\n    .quiz-explanation { margin-top: 12px; padding: 15px; border: 1px solid var(--line); border-radius: 10px; background: #f8fafb; }\n    .quiz-explanation p { margin: 0; }\n    .quiz-explanation p + p { margin-top: 9px; color: var(--muted); font-size: 13px; }\n    .quiz-next { margin-top: 16px; padding: 10px 17px; border: 0; border-radius: 9px; color: white; background: var(--blue); cursor: pointer; font-weight: 800; }\n    .quiz-next:hover { background: var(--blue-dark); }\n    .footer-note { margin-top: 24px; color: var(--muted); font-size: 12px; text-align: center; }\n    @media (max-width: 820px) {\n      .masthead-inner { padding: 9px 14px; }\n      .brand-copy strong { font-size: 15px; }\n      .brand-copy .desktop-title { display: none; }\n      .brand-copy .mobile-title { display: inline; }\n      .brand-subtitle { display: none; }\n      .view-tab { min-width: 67px; padding-inline: 11px; }\n      .page-shell { display: block; padding: 16px 12px 56px; }\n      .outline { position: static; margin-bottom: 14px; box-shadow: none; }\n      .outline-head { display: none; }\n      .outline-nav { display: flex; gap: 6px; overflow-x: auto; padding: 8px; scrollbar-width: none; }\n      .outline-nav::-webkit-scrollbar { display: none; }\n      .chapter-button { flex: 0 0 auto; width: auto; grid-template-columns: auto auto; padding: 9px 11px; white-space: nowrap; }\n      .chapter-count { display: none; }\n      .view-heading { padding-inline: 4px; }\n      .post-main, .quiz-card { padding: 17px; }\n      .post-media { margin: 15px -17px -17px; }\n      .post-comments { padding-inline: 17px; }\n      .rule-pill { display: none; }\n      #quiz-question { font-size: 17px; }\n    }\n    @media (prefers-reduced-motion: reduce) {\n      html { scroll-behavior: auto; }\n      *, *::before, *::after { transition-duration: .01ms !important; animation-duration: .01ms !important; }\n    }\n  ";
const APP_JS = "    \"use strict\";\n    (function () {\n      var DATA = JSON.parse(document.getElementById(\"unit5-data\").textContent);\n      var personas = Object.fromEntries(DATA.personas.map(function (persona) { return [persona.id, persona]; }));\n      var rules = Object.fromEntries(DATA.rules.map(function (rule) { return [rule.id, rule]; }));\n      var chapters = Object.fromEntries(DATA.chapters.map(function (chapter) { return [chapter.id, chapter]; }));\n      var state = { chapter: null, view: \"feed\", expandedPosts: new Set(), expandedComments: new Set(), deck: [], index: 0, lastId: null };\n\n      function escapeHtml(value) {\n        return String(value == null ? \"\" : value).replace(/[&<>\"']/g, function (character) {\n          return ({ \"&\": \"&amp;\", \"<\": \"&lt;\", \">\": \"&gt;\", '\"': \"&quot;\", \"'\": \"&#39;\" })[character];\n        });\n      }\n\n      function chapterText() {\n        return state.chapter ? \"Chapter \" + state.chapter + \" — \" + chapters[state.chapter].title : \"All three chapters\";\n      }\n\n      function postMedia(media) {\n        if (!media) return \"\";\n        if (media.format === \"image\" && media.src) {\n          return '<figure class=\"post-media\"><img src=\"' + escapeHtml(media.src) + '\" alt=\"' + escapeHtml(media.alt || \"Unit 5 study graphic\") + '\"></figure>';\n        }\n        if (media.format === \"steps\" && Array.isArray(media.steps)) {\n          return '<div class=\"study-grid\">' + media.steps.map(function (step) {\n            return '<div class=\"study-step\"><strong>' + escapeHtml(step.heading || \"Step\") + '</strong><p>' + escapeHtml(step.body || \"\") + '</p></div>';\n          }).join(\"\") + '</div>';\n        }\n        return \"\";\n      }\n\n      function postCards(cards) {\n        if (!Array.isArray(cards) || !cards.length) return \"\";\n        return '<div class=\"study-grid\">' + cards.map(function (card) {\n          return '<div class=\"study-step\"><strong>' + escapeHtml(card.heading || \"Key point\") + '</strong><p>' + escapeHtml(card.body || \"\") + '</p></div>';\n        }).join(\"\") + '</div>';\n      }\n\n      function avatar(persona) {\n        var initials = persona && persona.avatar ? persona.avatar.initials : \"CP\";\n        var color = persona && persona.avatar ? persona.avatar.color : \"#1769aa\";\n        return '<span class=\"avatar\" style=\"background:' + escapeHtml(color) + '\">' + escapeHtml(initials) + '</span>';\n      }\n\n      function postComments(post) {\n        var comments = post.comments || [];\n        if (!comments.length) return \"\";\n        var open = state.expandedComments.has(post.id);\n        var body = open ? '<div class=\"post-comments\">' + comments.map(function (comment) {\n          var person = personas[comment.authorId] || {};\n          return '<div class=\"comment\">' + avatar(person) + '<div><strong>' + escapeHtml(person.handle ? \"@\" + person.handle : person.name || \"Classmate\") + '</strong><p>' + escapeHtml(comment.body) + '</p></div></div>';\n        }).join(\"\") + '</div>' : \"\";\n        return '<div class=\"post-main\" style=\"padding-top:0\"><button class=\"comment-toggle\" type=\"button\" data-comments=\"' + escapeHtml(post.id) + '\" aria-expanded=\"' + String(open) + '\">' + (open ? \"Hide discussion\" : \"View discussion · \" + comments.length) + '</button></div>' + body;\n      }\n\n      function postNode(post) {\n        var person = personas[post.authorId] || {};\n        var rule = rules[post.ruleId];\n        var expanded = state.expandedPosts.has(post.id);\n        var longBody = post.body && post.body.length > 390;\n        var body = post.body || \"\";\n        if (longBody && !expanded) body = body.slice(0, 387).replace(/\\s+\\S*$/, \"\") + \"…\";\n        var expandButton = longBody ? '<button class=\"post-expand\" type=\"button\" data-expand=\"' + escapeHtml(post.id) + '\" aria-expanded=\"' + String(expanded) + '\">' + (expanded ? \"Show less\" : \"Continue reading\") + '</button>' : \"\";\n        return '<article class=\"post\" data-post=\"' + escapeHtml(post.id) + '\" data-chapter=\"' + rule.chapter + '\">' +\n          '<div class=\"post-main\"><header class=\"post-head\">' + avatar(person) + '<div class=\"post-author\"><strong>' + escapeHtml(person.name || \"Civil Procedure\") + '</strong><span>' + escapeHtml(person.handle ? \"@\" + person.handle : \"Unit 5\") + '</span></div><span class=\"rule-pill\">' + escapeHtml(rule.cite || rule.short) + '</span></header>' +\n          '<p class=\"post-body\">' + escapeHtml(body) + '</p>' + expandButton + postCards(post.cards) + postMedia(post.media) + '</div>' + postComments(post) + '</article>';\n      }\n\n      function renderFeed() {\n        var pool = DATA.posts.filter(function (post) { return !state.chapter || post.chapter === state.chapter; });\n        document.getElementById(\"feed-summary\").textContent = chapterText() + \" · \" + pool.length + \" posts\";\n        document.getElementById(\"feed-list\").innerHTML = pool.length ? pool.map(postNode).join(\"\") : '<div class=\"empty\">No posts in this chapter.</div>';\n      }\n\n      function shuffle(items) {\n        var copy = items.slice();\n        for (var index = copy.length - 1; index > 0; index -= 1) {\n          var other = Math.floor(Math.random() * (index + 1));\n          var value = copy[index]; copy[index] = copy[other]; copy[other] = value;\n        }\n        return copy;\n      }\n\n      function buildQuizDeck() {\n        var pool = DATA.quiz.filter(function (question) { return !state.chapter || question.chapter === state.chapter; });\n        state.deck = shuffle(pool);\n        if (state.lastId && state.deck.length > 1 && state.deck[0].id === state.lastId) {\n          var first = state.deck[0]; state.deck[0] = state.deck[1]; state.deck[1] = first;\n        }\n        state.index = 0;\n        document.getElementById(\"quiz-summary\").textContent = chapterText() + \" · \" + pool.length + \" questions\";\n      }\n\n      function renderQuestion() {\n        if (!state.deck.length || state.index >= state.deck.length) buildQuizDeck();\n        var question = state.deck[state.index];\n        var card = document.getElementById(\"quiz-card\");\n        if (!question) {\n          card.innerHTML = '<div class=\"empty\">No quiz questions in this chapter.</div>';\n          return;\n        }\n        var rule = rules[question.ruleId];\n        document.getElementById(\"quiz-meta\").innerHTML = '<span>Chapter ' + rule.chapter + '</span><span>' + escapeHtml(rule.short) + '</span>';\n        document.getElementById(\"quiz-question\").textContent = question.stem;\n        document.getElementById(\"quiz-options\").innerHTML = question.options.map(function (option, index) {\n          return '<button class=\"quiz-option\" type=\"button\" data-option=\"' + index + '\">' + escapeHtml(option) + '</button>';\n        }).join(\"\");\n        document.getElementById(\"quiz-feedback\").hidden = true;\n        document.getElementById(\"quiz-feedback\").className = \"quiz-result\";\n        document.getElementById(\"quiz-explanation\").hidden = true;\n        document.getElementById(\"quiz-explanation\").innerHTML = \"\";\n        document.getElementById(\"quiz-next\").hidden = true;\n      }\n\n      function answerQuestion(index) {\n        var question = state.deck[state.index];\n        var correct = index === question.correct;\n        document.querySelectorAll(\"#quiz-options .quiz-option\").forEach(function (button, buttonIndex) {\n          button.disabled = true;\n          if (buttonIndex === question.correct) button.classList.add(\"correct\");\n          else if (buttonIndex === index) button.classList.add(\"wrong\");\n        });\n        var feedback = document.getElementById(\"quiz-feedback\");\n        feedback.textContent = correct ? \"Correct — that is the governing result.\" : \"Not quite — review the rule and distinction below.\";\n        feedback.className = \"quiz-result \" + (correct ? \"good\" : \"bad\");\n        feedback.hidden = false;\n        var explanation = document.getElementById(\"quiz-explanation\");\n        explanation.innerHTML = '<p><strong>Explanation.</strong> ' + escapeHtml(question.explanation || \"\") + '</p>' + (question.distractorNote ? '<p><strong>Why the alternatives miss.</strong> ' + escapeHtml(question.distractorNote) + '</p>' : \"\");\n        explanation.hidden = false;\n        document.getElementById(\"quiz-next\").hidden = false;\n        state.lastId = question.id;\n      }\n\n      function nextQuestion() {\n        state.index += 1;\n        if (state.index >= state.deck.length) buildQuizDeck();\n        renderQuestion();\n      }\n\n      function setView(view) {\n        state.view = view;\n        document.getElementById(\"feed-view\").hidden = view !== \"feed\";\n        document.getElementById(\"quiz-view\").hidden = view !== \"quiz\";\n        document.querySelectorAll(\"[data-view]\").forEach(function (button) { button.classList.toggle(\"active\", button.dataset.view === view); });\n        if (view === \"quiz\") {\n          buildQuizDeck();\n          renderQuestion();\n        }\n        window.scrollTo(0, 0);\n      }\n\n      function setChapter(rawChapter) {\n        state.chapter = rawChapter ? Number(rawChapter) : null;\n        document.querySelectorAll(\"#chapter-filter [data-chapter]\").forEach(function (button) {\n          button.classList.toggle(\"active\", (button.dataset.chapter ? Number(button.dataset.chapter) : null) === state.chapter);\n        });\n        renderFeed();\n        if (state.view === \"quiz\") { buildQuizDeck(); renderQuestion(); }\n      }\n\n      document.getElementById(\"chapter-filter\").addEventListener(\"click\", function (event) {\n        var button = event.target.closest(\"[data-chapter]\");\n        if (button) setChapter(button.dataset.chapter);\n      });\n      document.querySelector(\".view-tabs\").addEventListener(\"click\", function (event) {\n        var button = event.target.closest(\"[data-view]\");\n        if (button) setView(button.dataset.view);\n      });\n      document.getElementById(\"feed-list\").addEventListener(\"click\", function (event) {\n        var expand = event.target.closest(\"[data-expand]\");\n        var comments = event.target.closest(\"[data-comments]\");\n        if (expand) {\n          if (state.expandedPosts.has(expand.dataset.expand)) state.expandedPosts.delete(expand.dataset.expand);\n          else state.expandedPosts.add(expand.dataset.expand);\n          renderFeed();\n        } else if (comments) {\n          if (state.expandedComments.has(comments.dataset.comments)) state.expandedComments.delete(comments.dataset.comments);\n          else state.expandedComments.add(comments.dataset.comments);\n          renderFeed();\n        }\n      });\n      document.getElementById(\"quiz-options\").addEventListener(\"click\", function (event) {\n        var button = event.target.closest(\"[data-option]\");\n        if (button && !button.disabled) answerQuestion(Number(button.dataset.option));\n      });\n      document.getElementById(\"quiz-next\").addEventListener(\"click\", nextQuestion);\n\n      renderFeed();\n    })();\n  ";

function escapeAttr(value) {
  return String(value).replace(/&/g, "&amp;").replace(/"/g, "&quot;");
}

function chapterButtons(data) {
  const all = `<button class="chapter-button active" type="button" data-chapter="">
          <span class="chapter-number">All</span><span class="chapter-name">Unit 5</span><span class="chapter-count">${data.rules.length} rules</span>
        </button>`;
  const rest = data.chapters
    .map(
      (chapter) => `<button class="chapter-button" type="button" data-chapter="${chapter.id}">
          <span class="chapter-number">${chapter.id}</span><span class="chapter-name">${escapeAttr(chapter.title)}</span><span class="chapter-count">Chapter ${chapter.id} — ${escapeAttr(chapter.title)}</span>
        </button>`
    )
    .join("\n        ");
  return `${all}\n        ${rest}`;
}

export function buildExport() {
  const db = loadCivpro();
  assertUnit5Allowlist(db);
  const data = collectExportData(db);
  const json = JSON.stringify(data).replace(/</g, "\\u003c");

  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <title>Civil Procedure — Unit 5 Outline</title>
  <meta name="description" content="A self-contained Legaldoomscrolling outline and quiz for Civil Procedure Unit 5.">
  <style>${CSS}
  </style>
</head>
<body>
  <header class="masthead">
    <div class="masthead-inner">
      <div class="brand">
        <span class="brand-mark" aria-hidden="true">§</span>
        <div class="brand-copy">
          <strong><span class="desktop-title">Civil Procedure — Unit 5 Outline</span><span class="mobile-title">Unit 5 Outline</span></strong>
          <span class="brand-subtitle">Legaldoomscrolling · Chapters 17–19</span>
        </div>
      </div>
      <nav class="view-tabs" aria-label="Views">
        <button class="view-tab active" type="button" data-view="feed">Feed</button>
        <button class="view-tab" type="button" data-view="quiz">Quiz</button>
      </nav>
    </div>
  </header>

  <div class="page-shell">
    <aside class="outline" aria-label="Unit 5 chapters">
      <div class="outline-head">
        <p>Unit 5</p>
        <h1>Sanctions, Motions &amp; Discovery</h1>
      </div>
      <nav class="outline-nav" id="chapter-filter">
        ${chapterButtons(data)}
      </nav>
    </aside>

    <main class="content">
      <section id="feed-view" aria-labelledby="feed-title">
        <div class="view-heading">
          <div><h2 id="feed-title">Unit 5 feed</h2><p id="feed-summary"></p></div>
        </div>
        <div class="feed-list" id="feed-list"></div>
      </section>

      <section id="quiz-view" aria-labelledby="quiz-title" hidden>
        <div class="view-heading">
          <div><h2 id="quiz-title">Unit 5 quiz</h2><p id="quiz-summary"></p></div>
        </div>
        <article class="quiz-card" id="quiz-card">
          <div class="quiz-meta" id="quiz-meta"></div>
          <h3 id="quiz-question"></h3>
          <div id="quiz-options"></div>
          <div class="quiz-result" id="quiz-feedback" role="status" hidden></div>
          <div class="quiz-explanation" id="quiz-explanation" hidden></div>
          <button class="quiz-next" id="quiz-next" type="button" hidden>Next question</button>
        </article>
      </section>
      <p class="footer-note">Offline Unit 5 study export · Feed and quiz only</p>
    </main>
  </div>

  <script id="unit5-data" type="application/json">${json}</script>
  <script>${APP_JS}
  </script>
</body>
</html>
`;
}

function main() {
  const html = buildExport();
  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  fs.writeFileSync(outPath, html);
  const data = JSON.parse(html.match(/<script id="unit5-data" type="application\/json">([\s\S]*?)<\/script>/)[1]);
  console.log(outPath);
  console.log(`${data.rules.length} rules, ${data.posts.length} posts, ${data.quiz.length} quiz`);
}

const isDirectRun = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isDirectRun) main();
