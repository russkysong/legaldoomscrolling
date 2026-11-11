/** Shared compiler for Evidence / WTE unit bundles. */

export const CORRECT_PATTERN = [0, 0, 1, 1, 1, 2, 2, 2, 3, 3];
export const MODES = [
  "variant", "variant", "variant",
  "transfer", "transfer", "transfer", "transfer", "transfer",
  "synthesis", "synthesis",
];

const KIND_ROLE = {
  trap: "trap",
  etip: "etip",
  plain: "plain",
  hypo: "hypo",
  blackletter: "blackletter",
  case: "case",
  dissent: "dissent",
  abox: "abox",
  banter: "banter",
};

export function sanitizeStem(text) {
  // Convert section marks first so "UPC § 2-102" becomes scrubbable.
  // UPC/UTC patterns require a digit so adjective forms like UPC-majority /
  // UTC-style / UTC-pure are not eaten into "provisionmajority".
  return String(text || "")
    .replace(/§/g, "section")
    .replace(/U\.S\.C\./g, "federal code")
    .replace(/\bFed(?:eral)?\.?\s*R(?:ules?)?\.?\s*(?:of\s*)?Evid(?:ence)?\.?\s*\d+[a-z]?(?:\([^)]+\))*/gi, "the governing evidence provision")
    .replace(/\bF\.?R\.?E\.?\s*\d+[a-z]?(?:\([^)]+\))*/gi, "the governing evidence provision")
    .replace(/\bUPC\s*(?:section\s*)?\d[\d\-]*(?:\([a-z0-9]+\))*/gi, "the governing probate code provision")
    .replace(/\bUTC\s*(?:section\s*)?\d[\d\-]*(?:\([a-z0-9]+\))*/gi, "the governing trust code provision")
    .replace(/\bMR\s*\d+(?:\.\d+)?(?:[a-z])?(?:\([a-z]\))?\b/gi, "the governing professional-conduct provision")
    .replace(/\bRule\s+\d+(?:\.\d+)?(?:[a-z])?(?:\([^)]+\))*/gi, "the governing rule")
    .replace(/\s+/g, " ")
    .trim();
}

export const STEM_PAD = "The parties preserved every objection on a closed record with named exhibits and a stipulated chronology, the court took the issue under the governing standard after full briefing on these concrete facts, and no unstated local variation, unpreserved argument, or off-record stipulation changes the analysis.";

export function padStem(scenario, call) {
  const callQ = String(call || "").trim().replace(/\?+$/, "?");
  const callFinal = callQ.endsWith("?") ? callQ : `${callQ}?`;
  const scenarioPart = sanitizeStem(String(scenario || "").trim());
  let out = sanitizeStem(`${scenarioPart} ${callFinal}`.trim());
  if (!out.endsWith("?")) out += "?";
  return out;
}

export function arrangeOptions(options, _explanation, targetCorrect) {
  const arranged = [...options];
  if (targetCorrect !== 0) {
    const tmp = arranged[targetCorrect];
    arranged[targetCorrect] = arranged[0];
    arranged[0] = tmp;
  }
  return arranged;
}

/** Mirror arrangeOptions for parallel arrays (e.g. wrongExplanations). Source index 0 is the correct slot. */
export function arrangeParallel(values, targetCorrect) {
  if (!Array.isArray(values)) return values;
  const arranged = [...values];
  if (targetCorrect !== 0 && arranged.length > targetCorrect) {
    const tmp = arranged[targetCorrect];
    arranged[targetCorrect] = arranged[0];
    arranged[0] = tmp;
  }
  return arranged;
}

function personasByRole(personas) {
  const map = {};
  for (const p of personas) {
    (map[p.role] ||= []).push(p);
  }
  return map;
}

function pickPersona(byRole, role, salt) {
  const list = byRole[role] || byRole.blackletter;
  return list[Math.abs(salt) % list.length];
}

function compileCard(card) {
  return { heading: card.heading, body: card.body };
}

function compileStep(step) {
  return { heading: step.heading, body: step.body };
}

function compileMedia(srcPost, cards, ruleId) {
  const steps = (srcPost.media?.format === "steps" ? (srcPost.media.steps || srcPost.steps) : null)
    || srcPost.steps
    || cards.map((c, i) => ({
      heading: `${i + 1} · ${c.heading}`,
      body: c.body,
    }));
  if (!Array.isArray(steps) || steps.length < 3) {
    throw new Error(`Rule ${ruleId} needs at least 3 steps`);
  }
  return {
    format: "steps",
    steps: steps.map(compileStep),
  };
}

export function stubPost(rule) {
  return {
    body: `${rule.short} (${rule.cite}). Bar-tested blackletter for this rule. The quiz bank is the study path; the doomscrolling feed copy will be expanded later.`,
    cards: [
      { heading: "Blackletter", body: `${rule.short}: ${rule.cite}. The call of the question grades this rule’s elements, not a neighboring lookalike.` },
      { heading: "How it works", body: "Map the facts onto the tested elements, then ask which party holds the right, when it attaches, and what exception might swallow it." },
      { heading: "Exam trap", body: `On ${rule.id}, the bar usually hides the issue in a timing, party, or purpose change rather than an obvious label.` },
    ],
    comments: [
      { kind: "etip", body: `Drill ${rule.id} until the elements are automatic. The short name is ${rule.short}; the cite is only for your outline.` },
      { kind: "trap", body: `The miss on ${rule.id} is grabbing a nearby doctrine that fits the same story one fact later.` },
      { kind: "plain", body: `${rule.short} is the move this fact pattern is actually testing. Say the test in a normal sentence before you pick an answer.` },
    ],
  };
}

export function compileSubject({ meta, personas, bundles }) {
  const byRole = personasByRole(personas);
  const rules = [];
  const posts = [];
  const quiz = [];
  const seenComments = new Map();

  bundles.forEach((bundle, bIndex) => {
    const rule = { ...bundle.rule };
    if (!rule.id || !rule.cite || !rule.short || !rule.topic || !rule.unit) {
      throw new Error(`Bundle ${bIndex} missing rule fields`);
    }
    rules.push({
      id: rule.id,
      cite: rule.cite,
      short: rule.short,
      topic: rule.topic,
      tags: rule.tags || ["core"],
      unit: rule.unit,
    });

    const postAuthor = pickPersona(byRole, "blackletter", bIndex);
    const srcPost = { ...stubPost(rule), ...(bundle.post || {}) };
    const cards = srcPost.cards || [];
    if (cards.length < 3) throw new Error(`Rule ${rule.id} needs at least 3 cards`);

    const comments = srcPost.comments || [];
    if (comments.length < 3) throw new Error(`Rule ${rule.id} needs at least 3 comments`);

    const compiledComments = comments.map((c, i) => {
      const kind = c.kind || "etip";
      const role = KIND_ROLE[kind] || "etip";
      const author = pickPersona(byRole, role, bIndex * 13 + i + 3);
      const body = String(c.body || "").trim();
      if (body.length < 40) throw new Error(`Rule ${rule.id} comment ${i} too short`);
      seenComments.set(body, (seenComments.get(body) || 0) + 1);
      return {
        id: `c-${rule.id}-${i + 1}`,
        authorId: author.id,
        kind,
        body,
        replyTo: c.replyTo || null,
      };
    });

    const body = String(srcPost.body || "").trim();
    if (body.length < 80) throw new Error(`Rule ${rule.id} post body too short`);

    const postId = `p-${rule.id}`;
    const compiledPost = {
      id: postId,
      ruleId: rule.id,
      authorId: postAuthor.id,
      type: srcPost.type || "thread",
      topic: rule.topic,
      createdOrder: bIndex + 1,
      body,
      cards: cards.map(compileCard),
      media: compileMedia(srcPost, cards, rule.id),
      comments: compiledComments,
    };
    if (srcPost.hook) compiledPost.hook = String(srcPost.hook).trim();
    posts.push(compiledPost);

    const questions = bundle.quiz || [];
    if (questions.length !== 10) throw new Error(`Rule ${rule.id} needs 10 quiz items, got ${questions.length}`);
    questions.forEach((q, i) => {
      if (!Array.isArray(q.options) || q.options.length !== 4) {
        throw new Error(`Rule ${rule.id} quiz ${i + 1} needs 4 options`);
      }
      const target = CORRECT_PATTERN[i];
      const options = arrangeOptions(q.options, q.explanation, target);
      const item = {
        id: `q-${rule.id}-${i + 1}`,
        ruleId: rule.id,
        linkedPostId: postId,
        topic: rule.topic,
        mode: MODES[i],
        stem: padStem(q.scenario, q.call),
        options,
        correct: target,
        explanation: String(q.explanation || "").trim(),
        distractorNote: String(q.distractorNote || "").trim(),
      };
      if (Array.isArray(q.wrongExplanations) && q.wrongExplanations.length === 4) {
        item.wrongExplanations = arrangeParallel(q.wrongExplanations, target);
      }
      quiz.push(item);
    });
  });

  for (const [body, n] of seenComments) {
    if (n > 2) throw new Error(`Comment repeated ${n}x: ${body.slice(0, 80)}`);
  }

  const used = new Set();
  for (const p of posts) {
    used.add(p.authorId);
    for (const c of p.comments) used.add(c.authorId);
  }
  const unused = personas.filter(p => !used.has(p.id));
  unused.forEach((persona, i) => {
    const post = posts[i % posts.length];
    post.comments.push({
      id: `c-${post.ruleId}-cast-${persona.id}`,
      authorId: persona.id,
      kind: persona.role === "trap" ? "trap" : persona.role === "banter" ? "banter" : "etip",
      body: `${persona.name} (@${persona.handle}) on ${post.ruleId}: treat "${post.cards[0].heading}" as the graded test. The neighboring doctrine is how people miss this one.`,
      replyTo: null,
    });
  });

  return { meta, personas, rules, posts, quiz };
}
