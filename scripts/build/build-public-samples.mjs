#!/usr/bin/env node
/**
 * Build minimal fictional sample subject banks for the public MIT tree.
 * Real densified banks live in legaldoomscrolling-content and overlay at deploy.
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "..");

const PAD =
  " The parties preserved every objection and the record states every named fact without contradiction on this call.";

function stem(base) {
  let s = base.trim();
  if (!s.endsWith("?")) s += "?";
  while (s.length < 300) s = s.slice(0, -1) + PAD + "?";
  return s;
}

function quizSet(ruleId, linkedPostId, topic, quality) {
  const modes = [
    ...Array(3).fill("variant"),
    ...Array(5).fill("transfer"),
    ...Array(2).fill("synthesis"),
  ];
  return modes.map((mode, i) => {
    const n = i + 1;
    const base =
      `Sample hypo ${n} for ${topic}: River City shopkeeper Dana Chen sues Westport visitor Omar Ruiz in federal court after a warehouse scuffle. ` +
      `The complaint names the parties, the forum, and the dollar amount; the judge asks only the narrow sample question for mode ${mode}. ` +
      `Which ruling best matches the sample blackletter on these facts`;
    const options = [
      "Apply the sample blackletter to the named parties and forum facts",
      "Ignore citizenship and decide only on fairness labels",
      "Treat a neighboring doctrine as if it controlled without elements",
      "Dismiss because the dollar figure was written in words not digits",
    ];
    // Keep correct option from always being longest (length-tell guard).
    if (n % 3 === 0) {
      options[1] =
        "Ignore citizenship and decide only on fairness labels even when the record already fixes every party's home state and the filing date";
    }
    const wrongExplanations = [
      null,
      "Fairness labels do not replace the sample blackletter elements on these named facts.",
      "A neighboring doctrine is not the call; apply the posted sample rule instead.",
      "Formatting of the dollar figure is not a sample jurisdictional element here.",
    ];
    wrongExplanations[0] = undefined;
    return {
      id: `q-${ruleId}-${n}`,
      ruleId,
      linkedPostId,
      topic,
      mode,
      stem: quality ? `${base}?` : stem(base),
      options,
      correct: 0,
      explanation:
        "The sample bank trains the interface only. Pick the option that applies the posted blackletter to the named facts.",
      distractorNote:
        "Fairness labels, neighboring doctrines, and formatting quibbles are sample traps.",
      wrongExplanations: [null, wrongExplanations[1], wrongExplanations[2], wrongExplanations[3]],
    };
  });
}

function comments(authorIds) {
  const kinds = ["trap", "etip", "plain", "hypo", "banter", "case"];
  return authorIds.map((authorId, i) => ({
    id: `c${i + 1}`,
    authorId,
    kind: kinds[i % kinds.length],
    body: `Sample comment ${i + 1} from ${authorId}: keep the call narrow and name the element before arguing outcome.`,
  }));
}

function makeSubject({
  id,
  subject,
  topic,
  ruleId,
  cite,
  short,
  unit,
  personas,
  withSteps = false,
}) {
  const quality = id === "evidence" || id === "wte" || id === "crimpro";
  const mainAuthor = personas[0].id;
  const otherAuthors = personas.slice(1).map((p) => p.id);

  const singlePost = {
    id: `p-${ruleId}`,
    ruleId,
    authorId: mainAuthor,
    type: "single",
    topic,
    createdOrder: 1,
    body: `${short}. This is a public sample card for ${subject}; the hosted bank overlays denser material at build time. ` +
      `Sample padding keeps the body long enough for see-more collapse in the feed smoke test: ` +
      `River City facts, Westport parties, and a closed record so the interface can exercise expand without shipping densified doctrine. ` +
      `Repeat the sample sentence so length exceeds the BODY_LIMIT used by run-feed-launch: ` +
      `the public tree is a stub, the private overlay restores the densified bank at deploy.`,
    cards: null,
    comments: comments(otherAuthors.slice(0, 6)),
  };

  const threadPost = {
    id: `p-${ruleId}-thread`,
    ruleId,
    authorId: personas[1].id,
    type: "thread",
    topic,
    createdOrder: 2,
    body: `${short} (sample thread lead).`,
    cards: [
      { heading: "Blackletter", body: /[.!?]$/.test(short) ? short : `${short}.` },
      { heading: "How it works", body: "Name the element, then apply it to the sample parties." },
      { heading: "Exam trap", body: "Do not swap in a neighboring doctrine." },
      { heading: "Sample close", body: "One clean rule statement beats a long outline dump." },
    ],
    comments: comments([personas[2].id, personas[3].id, personas[4].id, personas[5].id, personas[6].id, personas[7].id]),
  };

  const posts = [threadPost, singlePost];
  if (withSteps) {
    posts.push({
      id: id === "civpro" ? "img-diversity-steps" : `p-${ruleId}-steps`,
      ruleId,
      authorId: personas[2].id,
      type: "single",
      topic,
      createdOrder: 3,
      feedKind: "steps",
      hook: "Sample steps",
      body: "Sample steps card for the public tree.",
      media: {
        format: "steps",
        steps: [
          { heading: "1 · Spot the issue", body: "Read the call and name the sample doctrine." },
          { heading: "2 · Apply elements", body: "Walk each element against the named facts." },
          { heading: "3 · Close cleanly", body: "State the ruling in one sentence." },
        ],
      },
      cards: null,
      comments: comments([personas[3].id, personas[4].id, personas[5].id, personas[0].id, personas[1].id, personas[6].id]),
    });
  }

  // Ensure every persona is referenced (posts + comments).
  const used = new Set();
  for (const p of posts) {
    used.add(p.authorId);
    for (const c of p.comments || []) used.add(c.authorId);
  }
  for (const p of personas) {
    if (used.has(p.id)) continue;
    posts[0].comments.push({
      id: `c-extra-${p.id}`,
      authorId: p.id,
      kind: "plain",
      body: `Sample presence comment so @${p.handle} is referenced in the public stub.`,
    });
    used.add(p.id);
  }

  return {
    meta: {
      topic: `${subject} — public sample`,
      subject,
      version: "public-sample-v1",
    },
    personas,
    rules: [
      {
        id: ruleId,
        cite,
        short,
        topic,
        tags: ["sample", "core"],
        unit,
        weight: 2,
      },
    ],
    posts,
    quiz: quizSet(ruleId, singlePost.id, topic, quality),
  };
}

function persona(id, handle, role, src, color) {
  return {
    id,
    handle,
    name: `@${handle}`,
    role,
    bio: `Public sample persona @${handle}.`,
    avatar: { initials: handle.slice(0, 2).toUpperCase(), color, src },
    archetype: "sample",
    energy: "sample",
    shelfLabel: `More from @${handle}`,
  };
}

// Pack handles must appear with unique avatar paths/bytes across the tree.
const pack = {
  IssueSpotted: "avatars/fam-malik.jpg",
  HearsayHazard: "avatars/cast-victor.jpg",
  MBENightShift: "avatars/bar-anxiety.jpg",
  rulemachine: "avatars/rulemachine.jpg",
  outlineOrBust: "avatars/outline-ork.jpg",
  FREInTheWild: "avatars/cites.jpg",
  PropensityPolice: "avatars/examiner-trap.jpg",
  WrongAnswerEnergy: "avatars/confused-1L.jpg",
  PoisonFruit: "avatars/dissent.jpg",
  LapseAlert: "avatars/gunner.jpg",
};

const subjects = {
  civpro: makeSubject({
    id: "civpro",
    subject: "Civil Procedure",
    topic: "diversity",
    ruleId: "sample-diversity",
    cite: "Sample § 1332",
    short: "Sample diversity needs complete diversity plus the amount in controversy",
    unit: 1,
    withSteps: true,
    personas: [
      persona("issue-spotted", "IssueSpotted", "blackletter", pack.IssueSpotted, "#4A69BD"),
      persona("cp-trap", "HearsayHazard", "trap", pack.HearsayHazard, "#C0392B"),
      persona("cp-gunner", "SampleCivGunner", "etip", "avatars/cp-outline.jpg", "#C77C0E"),
      persona("cp-hypo", "SampleCivHypo", "hypo", "avatars/cp-forum-shopper.jpg", "#138D75"),
      persona("cp-1l", "SampleCiv1L", "plain", "avatars/cp-meme.jpg", "#7F8C8D"),
      persona("cp-clerk", "SampleCivClerk", "case", "avatars/cp-clerk.jpg", "#2C3E50"),
      persona("cp-panic", "SampleCivPanic", "banter", "avatars/cp-bar-panic.jpg", "#8E44AD"),
      persona("cp-removal", "SampleCivRemoval", "etip", "avatars/cp-removal-bro.jpg", "#16A085"),
    ],
  }),
  pr: makeSubject({
    id: "pr",
    subject: "Professional Responsibility",
    topic: "confidentiality",
    ruleId: "sample-confidentiality",
    cite: "Sample MR 1.6",
    short: "Sample confidentiality: do not reveal information relating to the representation",
    unit: 1,
    withSteps: true,
    personas: [
      persona("mbe-night", "MBENightShift", "blackletter", pack.MBENightShift, "#6ea8fe"),
      persona("rule-machine", "rulemachine", "trap", pack.rulemachine, "#e74c3c"),
      persona("pr-outline", "outlineOrBust", "etip", pack.outlineOrBust, "#f39c12"),
      persona("pr-podcast", "SamplePrHost", "plain", "avatars/podcast-host.jpg", "#1abc9c"),
      persona("pr-biglaw", "SamplePrAssoc", "case", "avatars/biglaw-assoc.jpg", "#34495e"),
      persona("pr-influencer", "SamplePrInf", "banter", "avatars/bar-prep-influencer.jpg", "#9b59b6"),
      persona("pr-reply", "SamplePrReply", "hypo", "avatars/reply-guy.jpg", "#27ae60"),
      persona("pr-docket", "SamplePrDocket", "etip", "avatars/docket-leaks.jpg", "#2980b9"),
    ],
  }),
  evidence: makeSubject({
    id: "evidence",
    subject: "Evidence",
    topic: "relevance",
    ruleId: "sample-relevance",
    cite: "Sample FRE 401",
    short: "Sample relevance: any tendency to make a consequential fact more or less probable",
    unit: 1,
    personas: [
      persona("fre-wild", "FREInTheWild", "blackletter", pack.FREInTheWild, "#c47a6a"),
      persona("propensity", "PropensityPolice", "trap", pack.PropensityPolice, "#c0392b"),
      persona("ev-hypo", "SampleEvHypo", "hypo", "avatars/hypo.jpg", "#16a085"),
      persona("ev-plain", "SampleEvPlain", "plain", "avatars/plain.jpg", "#7f8c8d"),
      persona("ev-pract", "SampleEvPract", "case", "avatars/practitioner.jpg", "#2c3e50"),
      persona("ev-meme", "SampleEvMeme", "banter", "avatars/meme-brief.jpg", "#8e44ad"),
      persona("ev-cast1", "SampleEvCast1", "etip", "avatars/cast-andre.jpg", "#2980b9"),
      persona("ev-cast2", "SampleEvCast2", "etip", "avatars/cast-devon.jpg", "#27ae60"),
    ],
  }),
  crimpro: makeSubject({
    id: "crimpro",
    subject: "Constitutional Criminal Procedure",
    topic: "custody",
    ruleId: "sample-custody",
    cite: "Sample Fifth Amendment",
    short: "Sample custody: whether a reasonable person would feel free to leave",
    unit: 1,
    personas: [
      persona("wrong-answer", "WrongAnswerEnergy", "trap", pack.WrongAnswerEnergy, "#e67e22"),
      persona("poison", "PoisonFruit", "blackletter", pack.PoisonFruit, "#c0392b"),
      persona("cr-cast1", "SampleCrCast1", "hypo", "avatars/cast-eli.jpg", "#16a085"),
      persona("cr-cast2", "SampleCrCast2", "plain", "avatars/cast-james.jpg", "#7f8c8d"),
      persona("cr-cast3", "SampleCrCast3", "case", "avatars/cast-kai.jpg", "#2c3e50"),
      persona("cr-cast4", "SampleCrCast4", "banter", "avatars/cast-leo.jpg", "#8e44ad"),
      persona("cr-cast5", "SampleCrCast5", "etip", "avatars/cast-marcus.jpg", "#2980b9"),
      persona("cr-cast6", "SampleCrCast6", "etip", "avatars/cast-noah.jpg", "#27ae60"),
    ],
  }),
  wte: makeSubject({
    id: "wte",
    subject: "Wills, Trusts & Estates",
    topic: "execution",
    ruleId: "sample-execution",
    cite: "Sample UPC 2-502",
    short: "Sample will execution: writing, signature, and attestation formalities",
    unit: 1,
    personas: [
      persona("lapse", "LapseAlert", "blackletter", pack.LapseAlert, "#27ae60"),
      persona("wte-cast1", "SampleWte1", "trap", "avatars/cast-ryan.jpg", "#c0392b"),
      persona("wte-cast2", "SampleWte2", "hypo", "avatars/cast-tomas.jpg", "#16a085"),
      persona("wte-cast3", "SampleWte3", "plain", "avatars/cast-wes.jpg", "#7f8c8d"),
      persona("wte-frank", "SampleWteFrank", "case", "avatars/compliance-frank.jpg", "#2c3e50"),
      persona("wte-priv", "SampleWtePriv", "banter", "avatars/privilege-paul.jpg", "#8e44ad"),
      persona("wte-waiver", "SampleWteWaiver", "etip", "avatars/waiver-wally.jpg", "#2980b9"),
      persona("wte-influ", "SampleWteInflu", "etip", "avatars/cp-reply-guy.jpg", "#27ae60"),
    ],
  }),
  family: makeSubject({
    id: "family",
    subject: "Family Law",
    topic: "marriage",
    ruleId: "sample-marriage",
    cite: "Sample marriage basics",
    short: "Sample marriage formation needs license and solemnization unless a valid exception applies",
    unit: 1,
    personas: [
      persona("fam-malik", "SampleFamMalik", "blackletter", "avatars/fam-malik.jpg", "#e67e22"),
      persona("fam-kenji", "SampleFamKenji", "trap", "avatars/fam-kenji.jpg", "#c0392b"),
      persona("fam-omar", "SampleFamOmar", "hypo", "avatars/fam-omar.jpg", "#16a085"),
      persona("fam-arjun", "SampleFamArjun", "plain", "avatars/fam-arjun.jpg", "#7f8c8d"),
      persona("fam-luis", "SampleFamLuis", "case", "avatars/fam-luis.jpg", "#2c3e50"),
      persona("fam-wei", "SampleFamWei", "banter", "avatars/fam-wei.jpg", "#8e44ad"),
      persona("fam-ibrahim", "SampleFamIbrahim", "etip", "avatars/fam-ibrahim.jpg", "#2980b9"),
      persona("fam-diego", "SampleFamDiego", "etip", "avatars/fam-diego.jpg", "#27ae60"),
    ],
  }),
  mpt: makeSubject({
    id: "mpt",
    subject: "MPT",
    topic: "closed-universe",
    ruleId: "sample-mpt-universe",
    cite: "Sample MPT closed universe",
    short: "Sample MPT: use only the library; do not import outside law",
    unit: 1,
    personas: [
      persona("mpt-kwame", "SampleMptKwame", "blackletter", "avatars/mpt-kwame.jpg", "#e67e22"),
      persona("mpt-minjun", "SampleMptMinjun", "trap", "avatars/mpt-minjun.jpg", "#c0392b"),
      persona("mpt-rafael", "SampleMptRafael", "hypo", "avatars/mpt-rafael.jpg", "#16a085"),
      persona("mpt-tarek", "SampleMptTarek", "plain", "avatars/mpt-tarek.jpg", "#7f8c8d"),
      persona("mpt-extra1", "SampleMptE1", "case", "avatars/cast-andre.jpg", "#2c3e50"),
      persona("mpt-extra2", "SampleMptE2", "banter", "avatars/cast-devon.jpg", "#8e44ad"),
      persona("mpt-extra3", "SampleMptE3", "etip", "avatars/cast-eli.jpg", "#2980b9"),
      persona("mpt-extra4", "SampleMptE4", "etip", "avatars/cast-james.jpg", "#27ae60"),
    ],
  }),
};

// Fix avatar collisions for non-pack extras that reused cast faces across subjects:
// evidence uses cast-andre/devon; mpt extras must differ.
subjects.mpt.personas[4].avatar.src = "avatars/cast-kai.jpg";
subjects.mpt.personas[5].avatar.src = "avatars/cast-leo.jpg";
subjects.mpt.personas[6].avatar.src = "avatars/cast-marcus.jpg";
subjects.mpt.personas[7].avatar.src = "avatars/cast-noah.jpg";

const catalog = {
  subjects: [
    {
      id: "pr",
      name: "Professional Responsibility",
      tag: "MPRE",
      blurb: "Public sample — confidentiality stub (full bank overlays at deploy)",
      file: "subjects/pr.json",
      accent: "#6ea8fe",
      emoji: "⚖️",
      unitLabel: "Ch ",
      mediaRequired: false,
    },
    {
      id: "civpro",
      name: "Civil Procedure",
      tag: "MBE",
      blurb: "Public sample — diversity stub (full bank overlays at deploy)",
      file: "subjects/civpro.json",
      accent: "#e0ad4c",
      emoji: "🏛️",
      unitLabel: "Unit ",
      mediaRequired: false,
    },
    {
      id: "evidence",
      name: "Evidence",
      tag: "MBE",
      blurb: "Public sample — relevance stub (full bank overlays at deploy)",
      file: "subjects/evidence.json",
      accent: "#c47a6a",
      emoji: "🔎",
      unitLabel: "Ch ",
      layout: {
        courseLabel: "Course",
        barLabel: "Bar prep",
        course: [
          {
            id: "sample-relevance-block",
            label: "Relevance sample",
            rules: ["sample-relevance"],
          },
        ],
        bar: [],
      },
    },
    {
      id: "crimpro",
      name: "Constitutional Criminal Procedure",
      tag: "MBE",
      blurb: "Public sample — custody stub (full bank overlays at deploy)",
      file: "subjects/crimpro.json",
      accent: "#9b6bff",
      emoji: "🚓",
      unitLabel: "Ch ",
    },
    {
      id: "wte",
      name: "Wills, Trusts & Estates",
      tag: "MEE",
      blurb: "Public sample — execution stub (full bank overlays at deploy)",
      file: "subjects/wte.json",
      accent: "#5orangered",
      emoji: "📜",
      unitLabel: "Unit ",
    },
    {
      id: "family",
      name: "Family Law",
      tag: "MEE",
      blurb: "Public sample — marriage stub (full bank overlays at deploy)",
      file: "subjects/family.json",
      accent: "#e67e22",
      emoji: "🏠",
      unitLabel: "Unit ",
    },
    {
      id: "mpt",
      name: "MPT",
      tag: "MPT",
      blurb: "Public sample — closed-universe stub (full bank overlays at deploy)",
      file: "subjects/mpt.json",
      accent: "#1abc9c",
      emoji: "📁",
      unitLabel: "Task ",
    },
  ],
};

// Fix accidental bad color on wte
catalog.subjects.find((s) => s.id === "wte").accent = "#e74c3c";

for (const s of catalog.subjects) {
  if (s.layout) continue;
  const ruleId = subjects[s.id].rules[0].id;
  s.layout = {
    courseLabel: "Course",
    barLabel: "Bar prep",
    course: [{ id: `sample-${s.id}`, label: `${s.name} sample`, rules: [ruleId] }],
    bar: [],
  };
}

fs.writeFileSync(path.join(root, "public", "subjects.json"), JSON.stringify(catalog, null, 2) + "\n");
for (const [id, db] of Object.entries(subjects)) {
  fs.writeFileSync(path.join(root, "public", "subjects", `${id}.json`), JSON.stringify(db, null, 2) + "\n");
}

const learnFilled = {
  generatedBy: "public sample (the full file is added at build time)",
  subjects: {},
  unfilled: {},
};
fs.writeFileSync(
  path.join(root, "public", "learn-filled-rules.json"),
  JSON.stringify(learnFilled) + "\n"
);

console.log(
  "public samples written:",
  Object.keys(subjects).join(", "),
  `| pack handles ${Object.keys(pack).length}`
);
