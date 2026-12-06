import { padStem, sanitizeStem, arrangeOptions, CORRECT_PATTERN, compileSubject, STEM_PAD } from "../scripts/lib/subject-bundle.mjs";
import { personas } from "../scripts/data/evidence/personas.mjs";
import assert from "node:assert/strict";

assert.equal(CORRECT_PATTERN.length, 10);
assert.match(sanitizeStem("Admit under Rule 403 and FRE 401."), /governing/);
assert.doesNotMatch(sanitizeStem("Admit under Rule 403."), /Rule 403/);
assert.doesNotMatch(sanitizeStem("See UPC § 2-102 and 28 U.S.C. 1332."), /§|U\.S\.C\./);
assert.match(sanitizeStem("What is the UPC-majority result"), /UPC-majority/);
assert.doesNotMatch(sanitizeStem("What is the UPC-majority result"), /provisionmajority|the the governing/);
assert.match(sanitizeStem("best UTC-style analysis"), /UTC-style/);
assert.doesNotMatch(sanitizeStem("best UTC-style analysis"), /provisionstyle|best the governing/);
assert.match(sanitizeStem("is UTC-pure and"), /UTC-pure/);
assert.doesNotMatch(sanitizeStem("is UTC-pure and"), /provisionpure/);
assert.match(sanitizeStem("See UPC § 2-102"), /governing probate/);

const stem = padStem("A.", "What result");
assert.ok(stem.endsWith("?"));
assert.doesNotMatch(stem, /The parties preserved every objection/);
assert.equal(stem.includes(STEM_PAD), false);
assert.ok(stem.length < 300);
assert.doesNotMatch(stem, /Rule \d/);
assert.match(stem, /A\. What result\?$/);
assert.doesNotMatch(stem, /result The parties/);

const options = arrangeOptions(
  ["Correct because preponderance", "Wrong because clear and convincing", "Wrong because privilege", "Wrong because hearsay"],
  "The correct standard is preponderance of the evidence.",
  2,
);
assert.equal(options[2], "Correct because preponderance");

const heuristicTrap = arrangeOptions(
  [
    "No; a reasonable jury could find the speaker",
    "Yes; the judge must find connecting facts by clear and convincing evidence",
    "Yes; the judge always weighs credibility to the end",
    "No; voice identification is never enough",
  ],
  "Conditional relevance is a sufficiency screen for the jury, not the judge's own belief. Clear and convincing evidence is the wrong standard.",
  0,
);
assert.equal(heuristicTrap[0], "No; a reasonable jury could find the speaker");

const quizItem = () => ({
  scenario: "A closed record with named parties and a concrete exhibit.",
  call: "What is the best ruling",
  options: [
    "Admit because preponderance of the evidence supports the connecting fact",
    "Exclude because clear and convincing is required",
    "Exclude because privilege always applies",
    "Admit only if the accused testifies first",
  ],
  explanation: "The correct standard is preponderance of the evidence on this connecting fact.",
  distractorNote: "Privilege and testimony requirements are not this screen.",
});
const compiled = compileSubject({
  meta: { subject: "t" },
  personas,
  bundles: [{
    rule: { id: "ev-test-density", cite: "FRE 401", short: "Test density", topic: "relevance", tags: ["core"], unit: 1 },
    post: {
      body: "Logical relevance is a tendency screen on a fact of consequence, not a sufficiency ruling at the close of the evidence.",
      cards: [
        { heading: "Blackletter", body: "Any tendency on a consequential fact." },
        { heading: "How it works", body: "Name the fact, then ask whether the exhibit moves it." },
        { heading: "Exam trap", body: "Weak is not the same as irrelevant." },
        { heading: "Brick not a wall", body: "One email can be relevant even if it would never support a verdict by itself." },
      ],
      comments: [
        { kind: "trap", body: "Do not exclude a brick because it is not a wall; sufficiency waits." },
        { kind: "etip", body: "Write the consequential fact in one clause before arguing tendency." },
        { kind: "plain", body: "If the story is even a little more believable with the exhibit, it is relevant." },
        { kind: "hypo", body: "A matching serial on a pawn ticket can be a relevance brick without proving the whole case." },
        { kind: "banter", body: "I objected that the clip was weak and learned that weak is a 403 word, not a 401 word." },
        { kind: "case", body: "Tendency screens; persuasion is for closing argument and the sufficiency motion." },
      ],
    },
    quiz: Array.from({ length: 10 }, quizItem),
  }],
});
const post = compiled.posts[0];
const authored = post.comments.filter(c => !String(c.id).includes("-cast-"));
assert.equal(post.cards.length, 4);
assert.equal(post.media.format, "steps");
assert.equal(post.media.steps.length, 4);
assert.equal(authored.length, 6);

console.log("subject-bundle unit tests passed");

const evidenceBank = JSON.parse((await import('node:fs')).readFileSync(new URL('../public/subjects/evidence.json', import.meta.url), 'utf8'));
if (evidenceBank.meta?.version === "public-sample-v1") {
  console.log("public sample tree: skipping densified bank outcome regressions");
  process.exit(0);
}

// FRE 613(b), effective Dec. 1, 2024: promised later recall alone is insufficient.
// https://www.uscourts.gov/sites/default/files/2025-02/federal-rules-of-evidence-dec-1-2024.pdf (PDF p. 28)
const { bundles: evidenceU5 } = await import('../scripts/data/evidence/u05.mjs');
const priorStatements = evidenceU5.find(b => b.rule.id === 'ev-613-prior-statements');
for (const item of [priorStatements.quiz[1], evidenceBank.quiz.find(q => q.id === 'q-ev-613-prior-statements-2')]) {
  const keyed = item.options[item.correct ?? 0];
  assert.match(keyed, /Defer admission until Wes and plaintiff have their opportunities, unless the court orders otherwise/);
  assert.match(item.explanation, /must wait until after the witness.*adverse party.*unless the court orders otherwise/);
  assert.match(item.explanation, /later recall alone does not satisfy/);
  assert.match(item.scenario ?? item.stem, /no order departing/);
  assert.doesNotMatch(item.explanation, /need not come first|does not demand|justice so requires/);
}
assert.match(priorStatements.post.cards[0].body, /801\(d\)\(2\)/);
const recallException = evidenceBank.quiz.find(q => q.id === 'q-ev-613-prior-statements-6');
assert.match(recallException.options[recallException.correct], /court may order departure/);
assert.match(recallException.explanation, /unless the court orders otherwise/);
const disclosure = evidenceBank.quiz.find(q => q.id === 'q-ev-613-prior-statements-1');
assert.match(disclosure.options[disclosure.correct], /without first showing.*opposing counsel on request/);
// Original UPAA § 6(b) permits only support needed to avoid waiver-caused aid eligibility.
const familyBank = JSON.parse((await import('node:fs')).readFileSync(new URL('../public/subjects/family.json', import.meta.url), 'utf8'));
for (const id of ['fam-q-prenup-2', 'fam-q-upaa-hardship-1']) {
  const model = familyBank.quiz.find(q => q.id === id).model;
  assert.match(model, /6\(b\)/);
  assert.match(model, /caus(?:es|ed by).*public-assistance eligibility|public-assistance eligibility caused by/);
  assert.match(model, /(?:only |extent )?(?:the )?(?:support )?necessary to avoid/);
  assert.doesNotMatch(model, /Enforce the spousal-support waiver under original UPAA on these facts|reassess spousal support under ordinary factors/);
}
console.log('FRE 613 sequencing and UPAA public-assistance regressions passed');

// Reviewed outcomes must survive rebuilding and answer-slot rearrangement.
const judgmentAppeal = evidenceBank.quiz.find(q => q.id === 'q-ev-803-22-judgment-5');
assert.match(judgmentAppeal.stem, /appeal.*pending/);
assert.match(judgmentAppeal.options[judgmentAppeal.correct], /^Admit/);
const representatives = evidenceBank.quiz.find(q => q.id === 'q-ev-615-sequestration-10');
assert.match(representatives.options[representatives.correct], /Only one.*second.*another exception/);
const wteBank = JSON.parse((await import('node:fs')).readFileSync(new URL('../public/subjects/wte.json', import.meta.url), 'utf8'));
const letter = wteBank.quiz.find(q => q.id === 'q-wte-will-substitutes-2');
assert.match(letter.stem, /handwrote and signed/);
assert.match(letter.options[letter.correct], /holographic.*harmless error/);
const slayerAppeal = wteBank.quiz.find(q => q.id === 'q-wte-slayer-10');
assert.match(slayerAppeal.options[slayerAppeal.correct], /appeal prevents conclusive effect.*civil slayer finding may proceed/);
const surcharge = wteBank.quiz.find(q => q.id === 'q-wte-accounting-removal-8');
assert.match(surcharge.options[surcharge.correct], /greater of.*\$25,000/);
console.log('Reviewed Evidence and WTE outcome regressions passed');
const prBank = JSON.parse((await import('node:fs')).readFileSync(new URL('../public/subjects/pr.json', import.meta.url), 'utf8'));
const reform = prBank.quiz.find(q => q.id === 'q-mr-6.4-law-reform-1');
assert.match(reform.options[reform.correct], /Disclose.*materially benefit.*without.*name the client/);
const misdirected = prBank.quiz.find(q => q.id === 'q-mr-4.4-third-persons-2');
assert.match(misdirected.options[misdirected.correct], /Promptly notify the sender/);
const familyAdvice = prBank.quiz.find(q => q.id === 'q-cjc-practice-law-3');
assert.match(familyAdvice.options[familyAdvice.correct], /unpaid advice.*permitted.*forum.*prohibited/);
console.log('Reviewed PR outcome regressions passed');
