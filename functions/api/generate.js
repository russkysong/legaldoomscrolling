/**
 * POST /api/generate — hosted IRAC/CRAC/CREAC/IRREAC JSON generation.
 * Pre-written bank models remain the default grade reference; this endpoint
 * is for practice generate and optional alternate references.
 */

import {
  GENERATE_SYSTEM,
  WORKERS_AI_MODEL,
  FORMAT_INSTRUCTIONS,
  buildGenerateUserPrompt,
} from "../lib/prompts.js";

const PRODUCTION_ORIGIN = "https://legaldoomscrolling.pages.dev";
const ALLOWED_ORIGINS = new Set([PRODUCTION_ORIGIN]);
const RATE_WINDOW_MS = 60_000;
const RATE_LIMIT = 10;
const RATE_KEY_PREFIX = "lds-gen:";
const MAX_BODY_BYTES = 100_000;
const MAX_TOTAL_CHARS = 50_000;
const REQUIRED = ["issue", "rule_statement", "application", "conclusion"];
const memoryRateBuckets = new Map();

function originAllowed(request) {
  const origin = request.headers.get("Origin");
  if (!origin) return true;
  return ALLOWED_ORIGINS.has(origin);
}

function corsHeaders(request) {
  const origin = request.headers.get("Origin") || "";
  const allow = ALLOWED_ORIGINS.has(origin) ? origin : PRODUCTION_ORIGIN;
  return {
    "Access-Control-Allow-Origin": allow,
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Max-Age": "86400",
    Vary: "Origin",
  };
}

function json(data, status, request) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8", ...corsHeaders(request) },
  });
}

function clientIp(request) {
  return (
    request.headers.get("CF-Connecting-IP") ||
    request.headers.get("x-forwarded-for")?.split(",")[0]?.trim() ||
    "unknown"
  );
}

function rateLimitError(request, retryAfter) {
  return new Response(JSON.stringify({ error: "Too many requests. Try again in a minute." }), {
    status: 429,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Retry-After": String(retryAfter),
      ...corsHeaders(request),
    },
  });
}

function memoryRateLimitResponse(key, now, request) {
  const current = memoryRateBuckets.get(key);
  if (!current || now - current.windowStart >= RATE_WINDOW_MS) {
    memoryRateBuckets.set(key, { windowStart: now, count: 1 });
    return null;
  }
  current.count += 1;
  if (current.count <= RATE_LIMIT) return null;
  const retryAfter = Math.max(1, Math.ceil((RATE_WINDOW_MS - (now - current.windowStart)) / 1000));
  return rateLimitError(request, retryAfter);
}

async function rateLimitResponse(request, env) {
  const now = Date.now();
  const key = clientIp(request);
  if (!env.RATE_LIMIT) return memoryRateLimitResponse(key, now, request);
  const windowId = Math.floor(now / RATE_WINDOW_MS);
  const kvKey = `${RATE_KEY_PREFIX}${key}:${windowId}`;
  const retryAfter = Math.max(1, Math.ceil(((windowId + 1) * RATE_WINDOW_MS - now) / 1000));
  try {
    const current = Number.parseInt((await env.RATE_LIMIT.get(kvKey)) ?? "0", 10) || 0;
    if (current >= RATE_LIMIT) return rateLimitError(request, retryAfter);
    await env.RATE_LIMIT.put(kvKey, String(current + 1), { expirationTtl: 120 });
  } catch (err) {
    console.error("generate_rate_limit_kv", err);
    return memoryRateLimitResponse(key, now, request);
  }
  return null;
}

function extractJson(text) {
  if (!text || typeof text !== "string") return null;
  let s = text.trim();
  const fence = s.match(/```(?:json)?\s*([\s\S]*?)```/i);
  if (fence) s = fence[1].trim();
  const start = s.indexOf("{");
  const end = s.lastIndexOf("}");
  if (start >= 0 && end > start) s = s.slice(start, end + 1);
  try {
    return JSON.parse(s);
  } catch {
    return null;
  }
}

function parseWorkersAiJson(result) {
  if (result && typeof result === "object") {
    if (result.issue || result.rule_statement || result.summary) return result;
    if (typeof result.response === "object" && result.response !== null) return result.response;
  }
  const text =
    (typeof result === "string" && result) ||
    (typeof result?.response === "string" && result.response) ||
    (typeof result?.result?.response === "string" && result.result.response) ||
    (Array.isArray(result?.choices) && result.choices[0]?.message?.content) ||
    "";
  return extractJson(text);
}

function completionTruncated(result) {
  const reason = result?.finish_reason || result?.done_reason || result?.response?.finish_reason || "";
  return String(reason).toLowerCase() === "length";
}

function generateIssues(parsed) {
  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) return ["object"];
  const issues = REQUIRED.filter((key) => typeof parsed[key] !== "string" || !parsed[key].trim());
  if (parsed.rule_exploration !== undefined && typeof parsed.rule_exploration !== "string") {
    issues.push("rule_exploration");
  }
  if (parsed.tips !== undefined && (!Array.isArray(parsed.tips) || parsed.tips.some(tip => typeof tip !== "string"))) {
    issues.push("tips");
  }
  return issues;
}

export async function onRequest(context) {
  const { request, env } = context;
  if (request.method === "OPTIONS") {
    if (!originAllowed(request)) return new Response(null, { status: 403 });
    return new Response(null, { status: 204, headers: corsHeaders(request) });
  }
  if (request.method !== "POST") return json({ error: "POST only" }, 405, request);
  if (!originAllowed(request)) return json({ error: "Forbidden" }, 403, request);
  if (!env.AI) return json({ error: "Workers AI binding missing" }, 500, request);

  const limited = await rateLimitResponse(request, env);
  if (limited) return limited;

  const declaredLength = Number(request.headers.get("content-length"));
  if (Number.isFinite(declaredLength) && declaredLength > MAX_BODY_BYTES) {
    return json({ error: "Request body is too large." }, 413, request);
  }

  let body;
  try {
    body = await request.json();
  } catch {
    return json({ error: "Invalid JSON body" }, 400, request);
  }

  const facts = String(body.facts || "").trim();
  const area = String(body.area || "Family Law").trim() || "Family Law";
  const formatRaw = String(body.format || body.format_mode || "IRREAC").trim().toUpperCase();
  const formatMode = FORMAT_INSTRUCTIONS[formatRaw] ? formatRaw : "IRREAC";
  const prompt = String(body.prompt || "").trim();

  if (!facts) return json({ error: "facts are required" }, 400, request);
  if (facts.length + area.length + prompt.length > MAX_TOTAL_CHARS) {
    return json({ error: "Request body is too large." }, 413, request);
  }

  const userFacts = prompt ? `${facts}\n\nCall of the question: ${prompt}` : facts;

  try {
    const result = await env.AI.run(WORKERS_AI_MODEL, {
      messages: [
        { role: "system", content: GENERATE_SYSTEM },
        { role: "user", content: buildGenerateUserPrompt({ facts: userFacts, area, formatMode }) },
      ],
      max_tokens: 2000,
      temperature: 0.2,
      response_format: { type: "json_object" },
    });

    const parsed = parseWorkersAiJson(result);
    if (completionTruncated(result)) {
      console.error("write_generate_truncated");
      return json({ error: "Incomplete generation. Try again." }, 502, request);
    }
    if (generateIssues(parsed).length) {
      console.error("write_generate_incomplete");
      return json({ error: "Incomplete generation. Try again." }, 502, request);
    }

    const prose = [
      "Issue: " + String(parsed.issue).trim(),
      "Rule: " + String(parsed.rule_statement).trim(),
      parsed.rule_exploration ? "Exploration: " + String(parsed.rule_exploration).trim() : "",
      "Application: " + String(parsed.application).trim(),
      "Conclusion: " + String(parsed.conclusion).trim(),
    ]
      .filter(Boolean)
      .join("\n\n");

    return json(
      {
        issue: String(parsed.issue).trim(),
        rule_statement: String(parsed.rule_statement).trim(),
        rule_exploration: String(parsed.rule_exploration || "").trim(),
        application: String(parsed.application).trim(),
        conclusion: String(parsed.conclusion).trim(),
        tips: Array.isArray(parsed.tips) ? parsed.tips.map(String) : [],
        prose,
        format: formatMode,
        area,
        backend: "workers_ai",
      },
      200,
      request
    );
  } catch (err) {
    console.error("write_generate_ai", err);
    return json({ error: "Workers AI request failed" }, 502, request);
  }
}
