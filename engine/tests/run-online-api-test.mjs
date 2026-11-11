#!/usr/bin/env node
/**
 * Offline unit tests for hosted /api/grade and /api/generate (mocked Workers AI).
 * Does not call live Cloudflare.
 */
import assert from "node:assert/strict";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const { onRequest: grade } = await import(
  pathToFileURL(path.join(root, "functions/api/grade.js")).href
);
const { onRequest: generate } = await import(
  pathToFileURL(path.join(root, "functions/api/generate.js")).href
);

const COMPLETE_IRAC = {
  summary: "Named the parties and applied the offer-acceptance facts.",
  strengths: ["Named the parties"],
  improvements: ["State consideration as an element."],
  sections: {
    issue: { score: "Good", comment: "Asked whether a contract formed." },
    rule: { score: "Needs Work", comment: "State offer, acceptance, consideration." },
    application: { score: "Good", comment: "Used the email exchange." },
    conclusion: { score: "Good", comment: "Contract formed; nonpayment is breach." },
  },
  letter: "B",
};

const COMPLETE_GENERATE = {
  issue: "Whether a contract formed when Buyer offered $500 and Seller accepted.",
  rule_statement: "A contract requires offer, acceptance, and consideration.",
  rule_exploration: "Email acceptance can form a bargain.",
  application: "Element 1 Offer: $500 bicycle email.\nElement 2 Acceptance: Seller replied I accept.",
  conclusion: "Yes. Confidence: High.",
  tips: ["Do not skip consideration."],
};

function req(urlPath, body, origin = "https://iraccoach.pages.dev") {
  return new Request(`https://iraccoach.pages.dev${urlPath}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Origin: origin,
      "CF-Connecting-IP": "203.0.113.50",
    },
    body: JSON.stringify(body),
  });
}

async function withMock(handler, aiResult, body, urlPath) {
  const env = {
    AI: {
      async run() {
        return typeof aiResult === "function" ? aiResult() : aiResult;
      },
    },
  };
  return handler({ request: req(urlPath, body), env });
}

{
  const res = await withMock(
    generate,
    { response: COMPLETE_GENERATE },
    { facts: "Buyer offered $500. Seller accepted.", area: "Contracts", format: "IRREAC" },
    "/api/generate"
  );
  assert.equal(res.status, 200);
  const data = await res.json();
  assert.equal(data.backend, "workers_ai");
  assert.match(data.rule_statement, /consideration/i);
}

{
  const res = await withMock(
    grade,
    { response: COMPLETE_IRAC },
    {
      facts: "Buyer offered $500. Seller accepted.",
      model: "Offer + acceptance + consideration forms a contract.",
      answer: "There is a contract because Seller accepted the email offer.",
      area: "Contracts",
      kind: "essay",
    },
    "/api/grade"
  );
  assert.equal(res.status, 200);
  const data = await res.json();
  assert.equal(data.letter, "B");
  assert.equal(data.sections.application.score, "Good");
}

{
  const res = await withMock(
    grade,
    { response: { summary: "x", letter: "B", sections: {} } },
    {
      facts: "f",
      model: "m",
      answer: "a",
      area: "Contracts",
    },
    "/api/grade"
  );
  assert.equal(res.status, 502);
}

{
  const res = await grade({
    request: req("/api/grade", { facts: "f", model: "m", answer: "a" }, "https://evil.example"),
    env: { AI: { async run() { return COMPLETE_IRAC; } } },
  });
  assert.equal(res.status, 403);
}

console.log("online API unit tests passed");
