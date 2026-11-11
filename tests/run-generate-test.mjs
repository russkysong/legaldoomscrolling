#!/usr/bin/env node
import assert from "node:assert/strict";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const { onRequest } = await import(
  pathToFileURL(path.join(root, "functions/api/generate.js")).href
);

const COMPLETE = {
  issue: "Whether a contract formed.",
  rule_statement: "Offer, acceptance, and consideration form a contract.",
  rule_exploration: "Email can accept.",
  application: "Buyer offered; Seller accepted.",
  conclusion: "Yes. Confidence: High.",
  tips: ["Do not skip consideration."],
};

let requestNumber = 0;
function req(body) {
  return new Request("https://legaldoomscrolling.pages.dev/api/generate", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Origin: "https://legaldoomscrolling.pages.dev",
      "CF-Connecting-IP": `203.0.113.${++requestNumber}`,
    },
    body: JSON.stringify(body),
  });
}

{
  const res = await onRequest({
    request: req({ facts: "Buyer offered $500. Seller accepted.", area: "Contracts" }),
    env: { AI: { async run() { return { response: COMPLETE }; } } },
  });
  assert.equal(res.status, 200);
  const data = await res.json();
  assert.equal(data.backend, "workers_ai");
  assert.match(data.prose, /Offer/);
}

{
  const res = await onRequest({
    request: req({ facts: "" }),
    env: { AI: { async run() { return COMPLETE; } } },
  });
  assert.equal(res.status, 400);
}

{
  const res = await onRequest({
    request: req({ facts: "x", area: "Contracts" }),
    env: { AI: { async run() { return { response: { issue: "only" } }; } } },
  });
  assert.equal(res.status, 502);
}

// Reject malformed model output before it becomes successful prose.
for (const key of ["issue", "rule_statement", "application", "conclusion"]) {
  for (const value of [{ bad: true }, ["text"], 42, true, null, "   "]) {
    const res = await onRequest({
      request: req({ facts: "Buyer offered $500. Seller accepted." }),
      env: { AI: { async run() { return { response: { ...COMPLETE, [key]: value } }; } } },
    });
    assert.equal(res.status, 502, `${key} must be a nonempty string`);
    assert.equal((await res.json()).prose, undefined);
  }
}
for (const invalid of [{ rule_exploration: {} }, { tips: "tip" }, { tips: [42] }]) {
  const res = await onRequest({
    request: req({ facts: "Buyer offered $500. Seller accepted." }),
    env: { AI: { async run() { return { response: { ...COMPLETE, ...invalid } }; } } },
  });
  assert.equal(res.status, 502, "optional fields must have their declared types");
}
{
  const { rule_exploration, tips, ...minimal } = COMPLETE;
  const res = await onRequest({
    request: req({ facts: "Buyer offered $500. Seller accepted." }),
    env: { AI: { async run() { return { response: minimal }; } } },
  });
  assert.equal(res.status, 200, "optional fields can be absent");
}
console.log("generate API unit tests passed");
