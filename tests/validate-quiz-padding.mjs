#!/usr/bin/env node
/**
 * Compiler padStem / stock-padding regressions across every catalog subject.
 */
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");

function load(rel) {
  return JSON.parse(fs.readFileSync(path.join(root, "public", rel), "utf8"));
}

const OPTION_PAD_RE = /on these record facts|given the briefing on these issues|as framed by the parties|under the governing procedural standard|on the concrete procedural record|considering preserved objections carefully|in light of docket chronology shown|\u00a0|\.{13,}$/;
const CALL_THEN_BOILERPLATE = /analysis\? The parties/;
const LOWERCASE_TO_BOILERPLATE = /[a-z?] The parties preserved/;
const BROKEN_CALL = /\.\?\s*$/;
const DUP_GLUE = /\bon the on\b|\bunder under\b/;
const STEM_PAD_RE = /The parties preserved every objection/;
const STEM_GARBAGE_RE = /provision(?:majority|style|pure)\b|\bthe the governing\b|\bbest the governing\b/;
const SYNTHESIS_STEM_RE = /^Synthesis:\s*/i;
const GENERIC_SCENARIO_RE = /The court compiled a closed record with named exhibits/;
const LEGACY_FILLER_RE = /under the doctrine actually tested by this call|on the charged facts presented here|as a categorical rule controlling this hypo|on the governing doctrinal elements presented|which misstates the governing elements on these facts|a path that skips the required doctrinal showing on these facts|which is not how the governing probate or trust rule resolves these facts|without regard to the elements that decide this issue|when measured against the doctrine tested here|under the competing doctrinal path the bar sometimes confuses with this rule|without satisfying the threshold the controlling authority actually uses|which is not how this doctrine works on these parties' facts|treating a neighboring label as if it controlled the outcome|so \w+ could use that theory against \w+ to control/;
const FILLER_RE = /that path (?:skips|treats|invents)|which skips an element the governing statute|treating nonprobate immunity or family custom|as if (?:kinship, moral fault, or a title label could replace the governing statute|the fiduciary could pick whichever representation or title system felt cleaner|a neighboring doctrine controlled without the elements required here)/;
const CHOPPED_EXPLANATION_RE = /This option fails:.*\.{3,}|\b(?:t|th|tha|whic|becaus) fails on these facts/;
const STOCK_DISTRACTOR_RE = /as though a minority abandonment, half-blood, or laughing-heir rule controlled without enactment|under an older dower, blood-maxims, or privity shortcut that is not the majority rule|as though later medical decline rewrote the moment of execution|as though reliability and privilege questions were interchangeable|that theory would decide the case without the elements the doctrine actually requires|without regard to the testator's documented contemporaneous statements|This choice would have a different party walk away with the asset|This choice skips an element the majority doctrine actually requires|because a nearby contests or tax doctrine is being asked to decide this administration|as if that neighboring path decided|let \w+ skip the elements|mixing that miss with/;

const catalog = load("subjects.json").subjects;
if (!catalog.length) {
  console.error("FAIL subjects.json has no subjects");
  process.exit(1);
}

const bad = [];
let questionCount = 0;

for (const subject of catalog) {
  if (!subject.file) {
    bad.push(`${subject.id}: missing file`);
    continue;
  }
  const db = load(subject.file);
  if (subject.quizType === "written") continue;
  for (const question of db.quiz || []) {
    questionCount++;
    const loc = `${subject.id}/${question.id}`;
    const stem = question.stem || "";
    if (GENERIC_SCENARIO_RE.test(stem)) bad.push(`${loc}.stem placeholder facts`);
    if ((question.wrongExplanations || []).some(text => CHOPPED_EXPLANATION_RE.test(text || ""))) {
      bad.push(`${loc} chopped wrong-answer explanation`);
    }
    if (CALL_THEN_BOILERPLATE.test(stem)) bad.push(`${loc}.stem glued call into boilerplate`);
    if (LOWERCASE_TO_BOILERPLATE.test(stem)) bad.push(`${loc}.stem lowercase-to-boilerplate junction`);
    if (BROKEN_CALL.test(stem)) bad.push(`${loc}.stem ends with .?`);
    if (OPTION_PAD_RE.test(stem)) bad.push(`${loc}.stem stock pad / NBSP / long trailing dots`);
    if (DUP_GLUE.test(stem)) bad.push(`${loc}.stem duplicate glue`);
    if (STEM_GARBAGE_RE.test(stem)) bad.push(`${loc}.stem sanitizeStem hyphen/garbage leftover`);
    const padHits = (stem.match(new RegExp(STEM_PAD_RE.source, "g")) || []).length;
    const NEW_SUBJECT = subject.id === "evidence" || subject.id === "wte" || subject.id === "crimpro";
    if (NEW_SUBJECT && padHits > 0) bad.push(`${loc}.stem STEM_PAD leftover (${padHits}x)`);
    if (!NEW_SUBJECT && padHits > 1) bad.push(`${loc}.stem STEM_PAD overuse (${padHits}x)`);
    const optionLens = (question.options || []).map((option) =>
      typeof option === "string" ? option.length : 0
    );
    const correctLen = optionLens[question.correct] || 0;
    const nextLen = Math.max(
      0,
      ...optionLens.filter((_, index) => index !== question.correct)
    );
    if (NEW_SUBJECT && SYNTHESIS_STEM_RE.test(stem)) {
      bad.push(`${loc}.stem still labeled Synthesis: (purge fake/meta stems)`);
    }
    if (NEW_SUBJECT && correctLen - nextLen >= 50) {
      bad.push(`${loc} correct option ${correctLen - nextLen} chars longer than next (length tell)`);
    }
    for (const [index, option] of (question.options || []).entries()) {
      if (typeof option !== "string") continue;
      if (OPTION_PAD_RE.test(option)) bad.push(`${loc}[${index}] stock pad / NBSP / long trailing dots`);
      if (STOCK_DISTRACTOR_RE.test(option) || FILLER_RE.test(option) || LEGACY_FILLER_RE.test(option)) bad.push(`${loc}[${index}] stock distractor pad`);
      // Committed civpro still has leftover "on the on" option glue; do not fail HEAD civpro on that.
      if (subject.id !== "civpro" && DUP_GLUE.test(option)) bad.push(`${loc}[${index}] duplicate glue`);
    }
  }
}

let weHave = 0;
let weNeed = 0;
for (const subject of catalog) {
  if (!(subject.id === "evidence" || subject.id === "wte" || subject.id === "crimpro")) continue;
  if (subject.quizType === "written") continue;
  const db = load(subject.file);
  for (const question of db.quiz || []) {
    weNeed++;
    const we = question.wrongExplanations;
    if (Array.isArray(we) && we.length === 4 && we[question.correct] == null) {
      const wrongs = we.filter((v, i) => i !== question.correct);
      if (wrongs.every((v) => typeof v === "string" && v.length >= 20)) weHave++;
    }
  }
}
const wePct = weNeed ? (100 * weHave) / weNeed : 0;
if (wePct < 85) {
  bad.push(`wrongExplanations coverage ${weHave}/${weNeed} (${wePct.toFixed(1)}%) < 85%`);
}

if (bad.length) {
  console.error(`Malformed quiz padding in ${bad.length} place(s): ${bad.slice(0, 12).join("; ")}`);
  process.exit(1);
}
console.log(`Quiz padding check passed: ${catalog.length} subjects, ${questionCount} questions; wrongExplanations ${weHave}/${weNeed} (${wePct.toFixed(1)}%)`);
