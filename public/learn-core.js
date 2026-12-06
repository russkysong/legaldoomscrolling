(function (global) {
  "use strict";
  /* Learn tab core: lesson extraction from shipped bundle content, spaced-repetition scheduling, and the
     Ready-for-quiz gate. Pure functions only (no DOM, no storage), so tests/run-learn-core-test.mjs can load it in node.
     Lesson text is taken verbatim from cards and steps already in the subject bundle; nothing here writes law.
     Heading rules and the Blackletter-first order are carried over from the Recall mode on wip/mac-2026-10-11 (22d5094). */

  /* ---------- lesson extraction ---------- */
  const SKIP_HEADING = /^(exam trap|cold-call)\b/i;        // Recall (22d5094): traps are not part of the rule text
  const BRIEF_HEADING = /^(hold|apply|watch)$/i;          // Recall (22d5094): one-word case-brief prompts
  const HOW_HEADING = /^how it works\b/i;
  const TRAP_HEADING = /\btrap\b/i;
  const ORDER_HEADING = /^issue order\b/i;
  const NEVER_SHOW = /^cold-call\b/i;
  const MIN_HOW_WORDS = 8;                                 // Recall (22d5094): RECALL_MIN_HOW_WORDS

  function wordCount(s) { return String(s || "").trim().split(/\s+/).filter(Boolean).length; }
  function clean(s) { return String(s == null ? "" : s).trim(); }
  /** "2 · How it works" -> "How it works" (Recall's recallHeadingTail). */
  function headingTail(heading) {
    const s = clean(heading);
    const cut = s.lastIndexOf("·");
    return (cut >= 0 ? s.slice(cut + 1) : s).trim();
  }
  /** Recall's recallLines: the lines worth memorizing from a card or step list (no traps, no brief prompts). */
  function recallLines(items) {
    return (items || []).filter(c => {
      if (!c || !clean(c.body)) return false;
      const tail = headingTail(c.heading);
      if (SKIP_HEADING.test(tail) || BRIEF_HEADING.test(tail)) return false;
      if (HOW_HEADING.test(tail) && wordCount(c.body) < MIN_HOW_WORDS) return false;
      return true;
    }).map(c => ({ heading: headingTail(c.heading), body: clean(c.body) }));
  }

  const ABBREV = new Set(["v", "vs", "e.g", "i.e", "cf", "no", "nos", "inc", "co", "corp", "mr", "ms", "mrs", "dr", "jr", "sr", "st",
    "u.s", "art", "fed", "r", "civ", "crim", "evid", "p", "pp", "id", "ibid", "ch", "sec", "cl", "amend", "const", "etc", "al", "seq"]);
  /** Split a blackletter statement into its sentences, in order, without changing a character of any sentence. */
  function splitElements(text) {
    const s = clean(text);
    if (!s) return [];
    const out = [];
    let start = 0;
    for (let i = 0; i < s.length; i++) {
      const ch = s[i];
      if (ch !== "." && ch !== ";" && ch !== "?" && ch !== "!") continue;
      if (!/\s/.test(s[i + 1] || "")) continue;
      let j = i + 1;
      while (j < s.length && /\s/.test(s[j])) j++;
      if (j >= s.length) break;
      if (!/[A-Z(“"'‘]/.test(s[j])) continue;
      if (ch === ".") {
        const before = s.slice(start, i);
        const word = (before.match(/([A-Za-z.]+)$/) || [])[1] || "";
        if (ABBREV.has(word.toLowerCase())) continue;
        if (/^[A-Z]$/.test(word) || /(^|\.)[A-Z]$/.test(word)) continue; // initials such as "U.S." or "J."
      }
      out.push(s.slice(start, i + 1).trim());
      start = j;
      i = j - 1;
    }
    const tail = s.slice(start).trim();
    if (tail) out.push(tail);
    return out.filter(Boolean);
  }
  /** "A → B → C." into ordered steps; text otherwise untouched. */
  function splitOrder(text) {
    const s = clean(text);
    if (!/→/.test(s)) return [s];
    return s.split(/\s*→\s*/).map(x => x.trim()).filter(Boolean);
  }
  function firstSentence(text) { return splitElements(text)[0] || ""; }

  function postSections(post) {
    const seen = new Set();
    const list = [];
    const add = c => {
      if (!c || !clean(c.body)) return;
      const tail = headingTail(c.heading);
      const key = tail.toLowerCase();
      if (seen.has(key)) return;
      seen.add(key);
      list.push({ heading: tail, body: clean(c.body) });
    };
    (post.cards || []).forEach(add);
    ((post.media && post.media.steps) || []).forEach(add);
    return list;
  }

  /** One lesson item per post that teaches a rule; null when the post carries no rule text. */
  function lessonItem(post) {
    if (!post) return null;
    const sections = postSections(post);
    const title = clean(post.hook) || firstSentence(post.body) || "";
    const bl = sections.find(c => c.heading === "Blackletter");
    if (bl) {
      const how = sections.find(c => HOW_HEADING.test(c.heading));
      const traps = sections.filter(c => TRAP_HEADING.test(c.heading)).map(c => c.body);
      const order = sections.find(c => ORDER_HEADING.test(c.heading));
      const extra = sections.filter(c => c !== bl && c !== how && c !== order && !TRAP_HEADING.test(c.heading) && !NEVER_SHOW.test(c.heading));
      return {
        id: post.id, ruleId: post.ruleId, title, source: "blackletter",
        rule: bl.body,
        elements: splitElements(bl.body).map(text => ({ label: "", text })),
        how: how ? how.body : "",
        order: order ? splitOrder(order.body) : [],
        traps,
        extra
      };
    }
    let lines = recallLines(post.cards);
    let source = "cards";
    if (!lines.length) { lines = recallLines(post.media && post.media.steps); source = "steps"; }
    if (!lines.length) return null;
    const how = lines.find(c => HOW_HEADING.test(c.heading));
    const elems = lines.filter(c => c !== how);
    const traps = sections.filter(c => TRAP_HEADING.test(c.heading)).map(c => c.body);
    return {
      id: post.id, ruleId: post.ruleId, title, source,
      rule: elems.map(c => c.body).join("\n\n"),
      elements: elems.map(c => ({ label: c.heading, text: c.body })),
      how: how ? how.body : "",
      order: [],
      traps,
      extra: []
    };
  }

  /** Lesson item for a topic with no rule card, from learn-filled-rules.json: bank sentences, each with its source ids. */
  function filledItem(entry, ruleId) {
    const sentences = ((entry && entry.sentences) || []).filter(x => x && clean(x.text));
    if (!sentences.length) return null;
    return {
      id: "filled:" + ruleId, ruleId, title: "", source: "filled",
      rule: sentences.map(x => clean(x.text)).join(" "),
      elements: sentences.map(x => ({ label: "", text: clean(x.text), sources: (x.sources || []).slice() })),
      how: "", order: [], traps: [], extra: []
    };
  }
  /** Lesson for one topic (a rule id in the bundle): its rule-teaching posts in feed order, duplicates dropped.
      `filled` (optional) maps rule id -> learn-filled-rules.json entry, used only when the bundle has no rule text. */
  function topicLesson(bundle, ruleId, filled) {
    const posts = ((bundle && bundle.posts) || []).filter(p => p && p.ruleId === ruleId)
      .slice().sort((a, b) => (a.createdOrder || 0) - (b.createdOrder || 0));
    const items = [];
    const seen = new Set();
    for (const p of posts) {
      const item = lessonItem(p);
      if (!item) continue;
      const key = item.rule.replace(/\s+/g, " ").toLowerCase();
      if (seen.has(key)) continue;
      seen.add(key);
      items.push(item);
    }
    if (!items.length && filled && filled[ruleId]) {
      const item = filledItem(filled[ruleId], ruleId);
      if (item) items.push(item);
    }
    return items;
  }
  /** Topics in a bundle with no rule text at all (reported, never filled in). */
  function topicsWithoutLesson(bundle, filled) {
    return ((bundle && bundle.rules) || []).filter(r => r && !topicLesson(bundle, r.id, filled).length).map(r => r.id);
  }

  /* ---------- spaced repetition ----------
     SM-2 style scheduler (P. A. Wozniak, "Optimization of learning", 1990: https://super-memory.com/english/ol/sm2.htm)
     with the four Anki answer buttons (https://docs.ankiweb.net/studying.html#learning). Starting ease, minimum ease and the
     first two intervals are SM-2's; the hard multiplier and easy bonus follow Anki's defaults
     (https://docs.ankiweb.net/deck-options.html#advanced). */
  const GRADES = ["again", "hard", "good", "easy"];
  const DAY_MS = 24 * 60 * 60 * 1000;
  const AGAIN_MS = 10 * 60 * 1000;   // Anki default relearning step (deck-options.html#relearning-steps)
  const START_EASE = 2.5;
  const MIN_EASE = 1.3;
  const HARD_MULT = 1.2;
  const EASY_BONUS = 1.3;
  const FIRST_DAYS = 1;
  const SECOND_DAYS = 6;
  const EASY_FIRST_DAYS = 4;          // Anki default easy interval (deck-options.html#easy-interval)
  const EASE_STEP = 0.15;
  const HARD_EASE_STEP = 0.15;
  const AGAIN_EASE_STEP = 0.2;

  function freshCard() { return { reps: 0, lapses: 0, ease: START_EASE, interval: 0, due: 0, last: null, at: 0, views: 0 }; }
  function reviveCard(raw) {
    const c = freshCard();
    if (!raw || typeof raw !== "object") return c;
    for (const k of ["reps", "lapses", "ease", "interval", "due", "at", "views"]) {
      const v = Number(raw[k]);
      if (Number.isFinite(v) && v >= 0) c[k] = v;
    }
    if (c.ease < MIN_EASE) c.ease = MIN_EASE;
    c.last = GRADES.includes(raw.last) ? raw.last : null;
    return c;
  }
  /** Returns a new card state; never mutates `card`. */
  function schedule(card, grade, now) {
    if (!GRADES.includes(grade)) throw new Error("unknown grade " + grade);
    const t = Number.isFinite(now) ? now : Date.now();
    const c = reviveCard(card);
    c.views += 1;
    c.at = t;
    c.last = grade;
    if (grade === "again") {
      c.lapses += c.reps > 0 ? 1 : 0;
      c.reps = 0;
      c.interval = 0;
      c.ease = Math.max(MIN_EASE, c.ease - AGAIN_EASE_STEP);
      c.due = t + AGAIN_MS;
      return c;
    }
    let days;
    if (grade === "hard") {
      days = c.reps === 0 ? FIRST_DAYS : Math.max(FIRST_DAYS, Math.round(c.interval * HARD_MULT));
      c.ease = Math.max(MIN_EASE, c.ease - HARD_EASE_STEP);
    } else if (grade === "good") {
      days = c.reps === 0 ? FIRST_DAYS : c.reps === 1 ? SECOND_DAYS : Math.round(c.interval * c.ease);
    } else {
      days = c.reps === 0 ? EASY_FIRST_DAYS : Math.round(Math.max(c.interval, FIRST_DAYS) * c.ease * EASY_BONUS);
      c.ease = c.ease + EASE_STEP;
    }
    if (c.reps > 0 && grade !== "hard") days = Math.max(days, c.interval + 1);
    c.reps += 1;
    c.interval = days;
    c.due = t + days * DAY_MS;
    return c;
  }
  function isDue(card, now) {
    const c = card ? reviveCard(card) : null;
    if (!c || !c.views) return true;
    return c.due <= (Number.isFinite(now) ? now : Date.now());
  }
  /** "Recalled correctly" = the latest self-grade was Good or Easy. */
  function recalledCorrectly(card) {
    return !!card && (card.last === "good" || card.last === "easy");
  }
  /** Short label for the interval a grade would give, for the grade buttons. */
  function previewLabel(card, grade, now) {
    const t = Number.isFinite(now) ? now : Date.now();
    const next = schedule(card, grade, t);
    const ms = next.due - t;
    if (ms < 60 * 60 * 1000) return Math.max(1, Math.round(ms / 60000)) + "m";
    if (ms < DAY_MS) return Math.round(ms / 3600000) + "h";
    const d = Math.round(ms / DAY_MS);
    return d < 30 ? d + "d" : Math.round(d / 30) + "mo";
  }
  /** Which element to hide on a cloze prompt: rotates with each review so every element gets hidden in turn. */
  function hiddenElementIndex(card, count) {
    if (!count) return -1;
    const c = reviveCard(card);
    return c.views % count;
  }
  /** Study order for a topic: items not yet recalled correctly first (feed order), then due items, soonest first. */
  function studyQueue(items, cards, now) {
    const t = Number.isFinite(now) ? now : Date.now();
    const map = cards || {};
    const open = [], due = [];
    for (const it of items || []) {
      const card = map[it.id];
      if (!recalledCorrectly(card)) open.push(it.id);
      else if (isDue(card, t)) due.push(it.id);
    }
    due.sort((a, b) => reviveCard(map[a]).due - reviveCard(map[b]).due);
    return open.concat(due);
  }

  /* ---------- Ready-for-quiz gate ---------- */
  function gateStatus(items, cards) {
    const map = cards || {};
    const ids = (items || []).map(it => it.id);
    const correct = ids.filter(id => recalledCorrectly(map[id]));
    const remaining = ids.filter(id => !recalledCorrectly(map[id]));
    return { total: ids.length, correct: correct.length, remaining, ready: ids.length > 0 && remaining.length === 0 };
  }

  const api = {
    headingTail, recallLines, splitElements, splitOrder, firstSentence, lessonItem, filledItem, topicLesson, topicsWithoutLesson,
    GRADES, freshCard, reviveCard, schedule, isDue, recalledCorrectly, previewLabel, hiddenElementIndex, studyQueue, gateStatus
  };
  if (typeof module === "object" && module.exports) module.exports = api;
  global.LDSLearn = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
