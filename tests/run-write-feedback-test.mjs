#!/usr/bin/env node
import assert from "node:assert/strict";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const { onRequest } = await import(
  pathToFileURL(path.join(root, "functions/api/write-feedback.js")).href
);

const COMPLETE_IRAC = {
  summary: "Named the parties and applied the withheld schedule to disclosure.",
  strengths: ["Named the parties"],
  improvements: ["State the UPAA split as elements."],
  sections: {
    issue: { score: "Good", comment: "Named whether the agreement binds." },
    rule: { score: "Needs Work", comment: "State voluntariness and disclosure." },
    application: { score: "Good", comment: "Used the withheld schedule." },
    conclusion: { score: "Good", comment: "Unenforceable on these facts." },
  },
  letter: "B",
};

const COMPLETE_MPT = {
  summary: "Stayed inside the Linden library and advised Oak.",
  strengths: ["Four-month clock"],
  improvements: ["Name the sections."],
  sections: {
    task: { score: "Good", comment: "Answered modification power only." },
    library: { score: "Needs Work", comment: "Name the sections." },
    application: { score: "Good", comment: "Four months is not six." },
    conclusion: { score: "Good", comment: "Advise filing in Oak." },
  },
  letter: "B+",
};

function familyBody() {
  return {
    prompt: "Is the agreement enforceable?",
    facts: "Dana withheld the financial schedule.",
    model: "The UPAA requires voluntariness and fair disclosure.",
    answer: "The agreement is unenforceable because the schedule was withheld.",
    area: "Family Law",
    kind: "essay",
  };
}

function mptBody() {
  return {
    prompt: "Advise whether Linden may modify.",
    facts: "Noah has lived in Linden four months. Owen still lives in Oak.",
    model: "Linden is not the home state. Advise Oak or declination.",
    answer: "Linden lacks home-state jurisdiction because Noah has lived there only four months.",
    area: "MPT",
    kind: "mpt",
    library: "Linden Stat. 12-201 home state; 12-204 exclusive modification.",
  };
}

function gradeRequest(body, ip) {
  return new Request("https://legaldoomscrolling.pages.dev/api/write-feedback", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Origin: "https://legaldoomscrolling.pages.dev",
      "CF-Connecting-IP": ip,
    },
    body: JSON.stringify(body),
  });
}

async function gradeWithMock(aiResult, { body = familyBody(), ip = "203.0.113.1" } = {}) {
  const env = {
    AI: {
      async run() {
        return typeof aiResult === "function" ? aiResult() : aiResult;
      },
    },
  };
  return onRequest({ request: gradeRequest(body, ip), env });
}

async function readJson(res) {
  return JSON.parse(await res.text());
}

const complete = await gradeWithMock({ response: COMPLETE_IRAC }, { ip: "203.0.113.10" });
assert.equal(complete.status, 200, "complete IRAC should be accepted");
const completeBody = await readJson(complete);
assert.equal(completeBody.letter, "B");
assert.match(completeBody.summary, /withheld schedule/);
assert.equal(completeBody.sections.issue.score, "Good");
assert.ok(!completeBody.error);

const completeMpt = await gradeWithMock(
  { response: COMPLETE_MPT },
  { body: mptBody(), ip: "203.0.113.11" }
);
assert.equal(completeMpt.status, 200, "complete MPT should be accepted");
assert.equal((await readJson(completeMpt)).letter, "B+");

const incomplete = await gradeWithMock(
  {
    response: {
      summary: "Looks fine.",
      letter: "B",
      strengths: [],
      improvements: [],
    },
  },
  { ip: "203.0.113.12" }
);
assert.equal(incomplete.status, 502, "letter without sections is incomplete");
const incompleteBody = await readJson(incomplete);
assert.ok(incompleteBody.error);
assert.equal(incompleteBody.letter, undefined);
assert.equal(incompleteBody.summary, undefined);
assert.doesNotMatch(JSON.stringify(incompleteBody), /Feedback generated from the pre-written model answer/);

const missingComment = await gradeWithMock(
  {
    response: {
      ...COMPLETE_IRAC,
      sections: {
        ...COMPLETE_IRAC.sections,
        conclusion: { score: "Good", comment: "" },
      },
    },
  },
  { ip: "203.0.113.13" }
);
assert.equal(missingComment.status, 502, "empty section comment is incomplete");
assert.ok((await readJson(missingComment)).error);

const emptyModel = await gradeWithMock({ response: {} }, { ip: "203.0.113.14" });
assert.equal(emptyModel.status, 502, "empty model JSON is incomplete");
const emptyBody = await readJson(emptyModel);
assert.ok(emptyBody.error);
assert.equal(emptyBody.letter, undefined);

const unparseable = await gradeWithMock({ response: "not json" }, { ip: "203.0.113.15" });
assert.equal(unparseable.status, 502, "unparseable model output is a failure");
const unparseableBody = await readJson(unparseable);
assert.ok(unparseableBody.error);
assert.equal(unparseableBody.letter, undefined);
assert.equal(unparseableBody.summary, undefined);

const truncated = await gradeWithMock(
  { response: COMPLETE_IRAC, finish_reason: "length" },
  { ip: "203.0.113.16" }
);
assert.equal(truncated.status, 502, "length-stopped completion is incomplete");
assert.ok((await readJson(truncated)).error);

const failingLetter = await gradeWithMock(
  { response: { ...COMPLETE_IRAC, letter: "C" } },
  { ip: "203.0.113.17" }
);
assert.equal(failingLetter.status, 200, "a complete failing letter is still a valid grade");
assert.equal((await readJson(failingLetter)).letter, "C");

const mptMissingTask = await gradeWithMock(
  {
    response: {
      ...COMPLETE_MPT,
      sections: {
        library: COMPLETE_MPT.sections.library,
        application: COMPLETE_MPT.sections.application,
        conclusion: COMPLETE_MPT.sections.conclusion,
      },
    },
  },
  { body: mptBody(), ip: "203.0.113.18" }
);
assert.equal(mptMissingTask.status, 502, "MPT missing task is incomplete");

const nestedChoiceTrunc = await gradeWithMock(
  {
    choices: [
      {
        finish_reason: "length",
        message: { content: JSON.stringify(COMPLETE_IRAC) },
      },
    ],
  },
  { ip: "203.0.113.19" }
);
assert.equal(nestedChoiceTrunc.status, 502, "choices[0] length-stop is truncated");
assert.ok((await readJson(nestedChoiceTrunc)).error);

const nestedResultTrunc = await gradeWithMock(
  {
    result: { finish_reason: "length", response: JSON.stringify(COMPLETE_IRAC) },
  },
  { ip: "203.0.113.20" }
);
assert.equal(nestedResultTrunc.status, 502, "result.finish_reason length-stop is truncated");
assert.ok((await readJson(nestedResultTrunc)).error);

const objectSummary = await gradeWithMock(
  {
    response: {
      ...COMPLETE_IRAC,
      summary: { text: "Named the parties and applied the withheld schedule." },
    },
  },
  { ip: "203.0.113.21" }
);
assert.equal(objectSummary.status, 502, "object summary is not a complete grade");
const objectSummaryBody = await readJson(objectSummary);
assert.ok(objectSummaryBody.error);
assert.doesNotMatch(JSON.stringify(objectSummaryBody), /\[object Object\]/);

const objectComment = await gradeWithMock(
  {
    response: {
      ...COMPLETE_IRAC,
      sections: {
        ...COMPLETE_IRAC.sections,
        application: { score: "Good", comment: { text: "Used the withheld schedule." } },
      },
    },
  },
  { ip: "203.0.113.22" }
);
assert.equal(objectComment.status, 502, "object section comment is not a complete grade");

const malformedLists = await gradeWithMock(
  {
    response: {
      ...COMPLETE_IRAC,
      strengths: "malformed list",
      improvements: "also malformed",
    },
  },
  { ip: "203.0.113.23" }
);
assert.equal(malformedLists.status, 502, "non-array strengths/improvements are invalid");

const emptyLists = await gradeWithMock(
  { response: { ...COMPLETE_IRAC, strengths: [], improvements: [] } },
  { ip: "203.0.113.24" }
);
assert.equal(emptyLists.status, 200, "empty string arrays remain valid");
assert.deepEqual((await readJson(emptyLists)).strengths, []);

console.log("WRITE FEEDBACK API OK");
