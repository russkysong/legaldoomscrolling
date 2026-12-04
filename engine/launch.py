#!/usr/bin/env python3
"""Localhost trial app launcher for Legaldoomscrolling Write.

Runs a private local web app at http://127.0.0.1:23171. The public Pages site is
the landing page; this launcher is the polished browser trial + full local UI.
If 23171 is already taken, the launcher binds an OS-assigned port and opens that.

Usage:
    python launch.py          # opens http://127.0.0.1:23171
    python mcp_server.py      # optional stdio MCP server for agents
"""

from __future__ import annotations

import http.server
import json
import mimetypes
import os
import socketserver
import webbrowser
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

import core
import private_outlines
from irac_engine import AREA_TOPICS, AREAS_OF_LAW, MODEL_NAME, check_model_ready

# IANA 23054–23271 is unassigned, and 32768 is where Linux ephemeral ports begin.
PREFERRED_PORT = 23171
BOUND_PORT = PREFERRED_PORT

# Ordered IRREAC / IRAC display sections (label is UI-facing).
IRREAC_SECTIONS: list[tuple[str, str]] = [
    ("issue", "Issue"),
    ("rule_statement", "Rule Statement"),
    ("rule_exploration", "Rule Exploration"),
    ("application", "Application"),
    ("conclusion", "Conclusion"),
]

# Short canned hypos for one-click trial (synthetic; not commercial bar material).
SAMPLE_HYPOS: list[dict[str, str]] = [
    {
        "id": "contracts_offer",
        "label": "Contracts · Offer & Acceptance",
        "area": "Contracts",
        "facts": (
            "On Monday, Alice emailed Bob: 'I will sell you my 2020 bicycle for $200, "
            "cash only, if you accept by Friday.' Bob replied Tuesday: 'I accept. I will "
            "pay by check.' Alice did not respond. On Wednesday, Bob sent another email: "
            "'Actually, I will pay cash as you requested.' Alice then sold the bicycle to "
            "Carol on Thursday for $250. Bob sued Alice for breach of contract."
        ),
    },
    {
        "id": "torts_negligence",
        "label": "Torts · Negligence",
        "area": "Torts",
        "facts": (
            "Dana, a delivery driver, was texting while driving through a residential "
            "street at dusk. She failed to notice a stop sign and struck pedestrian Eli, "
            "who was crossing in a marked crosswalk. Eli suffered a broken leg and missed "
            "six weeks of work. Dana's employer had a written policy forbidding phone use "
            "while driving. Eli sues Dana for negligence."
        ),
    },
    {
        "id": "conlaw_speech",
        "label": "Constitutional Law · Speech",
        "area": "Constitutional Law",
        "facts": (
            "A public university banned all student flyers criticizing university "
            "administrators from campus bulletin boards, while allowing flyers promoting "
            "university events. Student group Free Speech Now sued, claiming the ban "
            "violates the First Amendment."
        ),
    },
]


def analysis_sections(data: dict[str, Any]) -> list[dict[str, str]]:
    """Pure helper: ordered labeled IRREAC sections for trial display/tests.

    Returns only sections with non-empty text. Does not call the LLM.
    """
    sections: list[dict[str, str]] = []
    for key, label in IRREAC_SECTIONS:
        text = str(data.get(key) or "").strip()
        if text:
            sections.append({"key": key, "label": label, "text": text})
    return sections


def required_analysis_fields_present(data: dict[str, Any]) -> bool:
    """True when generate success payload has the required IRREAC fields filled."""
    return all(str(data.get(k) or "").strip() for k in (
        "issue", "rule_statement", "application", "conclusion",
    ))


def grade_feedback_fields_present(data: dict[str, Any]) -> bool:
    """True when grade success payload has overall grade + section scores."""
    if not str(data.get("overall_grade") or "").strip():
        return False
    if not str(data.get("key_insight") or "").strip():
        return False
    for key in ("issue", "rule", "application", "conclusion"):
        section = data.get(key) or {}
        if not isinstance(section, dict):
            return False
        if not str(section.get("score") or "").strip():
            return False
    return True


def classify_result_kind(data: Any) -> str:
    """Pure helper: which trial renderer a success payload should use.

    Mirrors the client ``render()`` discrimination. Grade feedback and generate
    analysis both expose ``issue`` / ``application`` keys — feedback uses nested
    section objects with ``score``, analysis uses plain strings. Order matters:
    feedback must win before analysis, or the UI shows ``[object Object]``.
    """
    if isinstance(data, str):
        return "text"
    if not isinstance(data, dict):
        return "json"

    # Hypo generator wraps text as {"text": "..."}.
    if "text" in data and not any(k in data for k in ("issue", "correct_letter", "coverage_score")):
        return "text"

    issue = data.get("issue")
    # Grade / essay-style feedback: nested section dicts + overall grade.
    if "overall_grade" in data and isinstance(issue, dict) and "score" in issue:
        return "feedback"
    if "overall_grade" in data and "key_insight" in data and isinstance(issue, dict):
        return "feedback"

    if "coverage_score" in data:
        return "issue_spot"
    if "correct_letter" in data:
        return "mbe"

    # Generate analysis: string IRREAC fields.
    if isinstance(issue, str) and "application" in data:
        return "analysis"
    if isinstance(data.get("rule_statement"), str) and "conclusion" in data:
        return "analysis"

    if "text" in data:
        return "text"
    return "json"


_HTML_TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Legaldoomscrolling Write App</title>
<meta name="description" content="Browser trial of Legaldoomscrolling Write — generate IRREAC analysis and grade practice answers locally." />
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Lora:ital,wght@0,400;0,500;0,600;0,700;1,400&family=Poppins:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet" />
<style>
  :root {
    --bg: #0f0e0d;
    --bg-raised: #1a1917;
    --bg-inset: #242320;
    --border: #2e2c27;
    --border-strong: #3d3a33;
    --text: #e8e4da;
    --muted: #9e998f;
    --dim: #6e6b63;
    --accent: #c9a84c;
    --accent-dim: #8a7340;
    --accent-soft: rgba(201, 168, 76, 0.14);
    --accent-ink: #1a1508;
    --ok: #7d9c6e;
    --ok-soft: rgba(125, 156, 110, 0.14);
    --danger: #d47a72;
    --danger-soft: rgba(140, 29, 24, 0.18);
    --font-display: "Lora", Georgia, serif;
    --font-ui: "Poppins", system-ui, sans-serif;
    --font-mono: "IBM Plex Mono", ui-monospace, monospace;
    --r-sm: 6px;
    --r-md: 10px;
    --r-lg: 14px;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html { scroll-behavior: smooth; }
  body {
    background: var(--bg);
    color: var(--text);
    font-family: var(--font-ui);
    -webkit-font-smoothing: antialiased;
    line-height: 1.5;
    font-size: 14px;
    min-height: 100dvh;
  }
  button, input, select, textarea { font: inherit; color: inherit; }
  button:focus-visible, input:focus-visible, select:focus-visible, textarea:focus-visible {
    outline: 2px solid var(--accent);
    outline-offset: 2px;
  }
  a { color: var(--accent); text-decoration: none; }
  a:hover { color: #dcc078; }
  h1, h2, h3 { font-family: var(--font-display); text-wrap: balance; }

  .app {
    min-height: 100dvh;
    display: grid;
    grid-template-rows: auto auto 1fr;
  }

  /* Top bar */
  .topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    padding: 14px 22px;
    border-bottom: 1px solid var(--border);
    background: rgba(15, 14, 13, 0.95);
    backdrop-filter: blur(10px);
    position: sticky;
    top: 0;
    z-index: 30;
  }
  .brand-block { display: flex; align-items: center; gap: 12px; min-width: 0; }
  .logo {
    font-family: var(--font-display);
    font-size: 18px;
    font-weight: 700;
    font-style: italic;
    white-space: nowrap;
  }
  .logo .accent { color: var(--accent); font-style: normal; }
  .trial-badge {
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--accent);
    border: 1px solid rgba(201,168,76,0.35);
    background: var(--accent-soft);
    border-radius: 999px;
    padding: 4px 9px;
    white-space: nowrap;
  }
  .top-actions {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
    justify-content: flex-end;
  }
  .status-pill {
    border: 1px solid var(--border);
    background: var(--bg-inset);
    border-radius: var(--r-md);
    padding: 7px 11px;
    color: var(--muted);
    font-size: 12px;
    max-width: 280px;
  }
  .status-pill strong { color: var(--text); font-weight: 600; }
  .status-pill.ready { border-color: rgba(125,156,110,0.45); }
  .status-pill.ready strong { color: var(--ok); }
  .status-pill.down { border-color: rgba(212,122,114,0.4); }
  .status-pill.down strong { color: var(--danger); }
  .cta-install {
    background: var(--accent);
    color: var(--accent-ink) !important;
    font-weight: 700;
    font-size: 12.5px;
    padding: 8px 14px;
    border-radius: var(--r-md);
    white-space: nowrap;
  }
  .cta-install:hover { filter: brightness(1.06); color: var(--accent-ink) !important; }

  /* Mode rail */
  .mode-rail {
    display: flex;
    flex-wrap: nowrap;
    gap: 6px;
    padding: 12px 22px;
    border-bottom: 1px solid var(--border);
    background: var(--bg-raised);
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
    scrollbar-width: thin;
  }
  .tab {
    border: 1px solid transparent;
    background: transparent;
    color: var(--muted);
    padding: 8px 12px;
    border-radius: 999px;
    cursor: pointer;
    font-weight: 500;
    font-size: 13px;
    transition: background .15s, color .15s, border-color .15s;
    flex: 0 0 auto;
    white-space: nowrap;
  }
  .tab:hover { color: var(--text); background: var(--bg-inset); }
  .tab[aria-selected="true"] {
    border-color: rgba(201,168,76,0.45);
    background: var(--accent-soft);
    color: var(--accent);
    font-weight: 600;
  }

  /* Main workspace */
  main {
    padding: 20px 22px 40px;
    background:
      radial-gradient(ellipse 70% 40% at 80% 0%, rgba(201,168,76,0.06), transparent 55%),
      var(--bg);
  }
  .workspace { max-width: 1200px; margin: 0 auto; }
  .banner {
    border: 1px solid rgba(201,168,76,0.25);
    background: linear-gradient(135deg, var(--accent-soft), transparent 70%);
    border-radius: var(--r-lg);
    padding: 12px 16px;
    margin-bottom: 18px;
    display: flex;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
    align-items: center;
  }
  .banner p {
    color: var(--muted);
    font-size: 13px;
    max-width: 70ch;
  }
  .banner strong { color: var(--text); font-weight: 600; }
  .banner-meta {
    font-family: var(--font-mono);
    font-size: 11px;
    color: var(--dim);
  }
  .model-help {
    display: none;
    border: 1px solid rgba(212,122,114,0.4);
    background: var(--danger-soft);
    border-radius: var(--r-lg);
    padding: 14px 16px;
    margin-bottom: 16px;
  }
  .model-help.visible { display: block; }
  .model-help h2 {
    font-family: var(--font-display);
    font-size: 15px;
    font-weight: 600;
    color: #f0b0aa;
    margin-bottom: 6px;
  }
  .model-help p { color: var(--muted); font-size: 13px; margin-bottom: 8px; max-width: 62ch; }
  .model-help ol {
    margin: 0 0 0 1.2em;
    color: var(--text);
    font-size: 13px;
    font-family: var(--font-mono);
    line-height: 1.6;
  }
  .model-help code {
    font-family: var(--font-mono);
    font-size: 12px;
    background: var(--bg-inset);
    padding: 1px 5px;
    border-radius: 4px;
  }
  .topline { margin-bottom: 14px; }
  h1 {
    font-size: clamp(24px, 3vw, 32px);
    font-weight: 600;
    letter-spacing: -0.02em;
  }
  h1 span { color: var(--accent); font-style: italic; }

  .panel {
    display: none;
    grid-template-columns: minmax(280px, 400px) minmax(0, 1fr);
    gap: 16px;
    align-items: start;
  }
  .panel.active { display: grid; }

  form.card, .output {
    border: 1px solid var(--border);
    background: var(--bg-raised);
    border-radius: var(--r-lg);
    padding: 16px;
    min-width: 0;
  }
  form.card {
    position: sticky;
    top: 86px;
    display: grid;
    gap: 12px;
  }
  .form-title {
    font-family: var(--font-display);
    font-size: 15px;
    font-weight: 600;
  }
  .grid-2 {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
  }
  label {
    display: grid;
    gap: 6px;
    color: var(--muted);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
  }
  select, input[type="text"], textarea {
    width: 100%;
    border: 1px solid var(--border);
    background: var(--bg-inset);
    color: var(--text);
    border-radius: var(--r-md);
    padding: 10px 11px;
    font-weight: 400;
    text-transform: none;
    letter-spacing: 0;
    font-size: 13.5px;
  }
  select:hover, input:hover, textarea:hover { border-color: var(--border-strong); }
  textarea {
    min-height: 140px;
    resize: vertical;
    line-height: 1.5;
    font-family: var(--font-display);
  }
  .tall textarea { min-height: 190px; }

  .samples { display: flex; flex-wrap: wrap; gap: 6px; }
  .sample-btn {
    border: 1px solid var(--border);
    background: var(--bg-inset);
    color: var(--muted);
    border-radius: 999px;
    padding: 6px 11px;
    font-size: 12px;
    cursor: pointer;
  }
  .sample-btn:hover {
    border-color: rgba(201,168,76,0.45);
    color: var(--accent);
    background: var(--accent-soft);
  }
  .actions {
    display: flex;
    gap: 10px;
    align-items: center;
    flex-wrap: wrap;
  }
  .primary {
    border: 0;
    background: var(--accent);
    color: var(--accent-ink);
    border-radius: var(--r-md);
    padding: 10px 15px;
    font-weight: 700;
    cursor: pointer;
  }
  .primary:hover { filter: brightness(1.06); }
  .primary:disabled { opacity: 0.55; cursor: wait; filter: none; }
  .hint { color: var(--dim); font-size: 12px; }

  .output { min-height: 480px; overflow: auto; }
  .output-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 14px;
    padding-bottom: 12px;
    border-bottom: 1px solid var(--border);
  }
  .output-head h3 {
    font-size: 15px;
    font-weight: 600;
  }
  .output-head .chip {
    font-family: var(--font-mono);
    font-size: 10px;
    color: var(--accent);
    border: 1px solid rgba(201,168,76,0.3);
    background: var(--accent-soft);
    border-radius: 999px;
    padding: 3px 9px;
    font-weight: 500;
    letter-spacing: 0.05em;
    text-transform: uppercase;
  }

  .empty {
    color: var(--muted);
    border: 1px dashed var(--border);
    border-radius: var(--r-lg);
    padding: 32px 20px;
    text-align: center;
    background: rgba(26,25,23,0.45);
  }
  .empty strong {
    display: block;
    color: var(--text);
    font-family: var(--font-display);
    font-size: 16px;
    font-weight: 600;
    margin-bottom: 6px;
  }
  .empty ol {
    text-align: left;
    max-width: 32ch;
    margin: 14px auto 0;
    color: var(--dim);
    font-size: 13px;
  }
  .empty li { margin: 4px 0 4px 1.1em; }

  .loading { display: grid; gap: 10px; padding: 12px 0; }
  .loading-bar {
    height: 10px;
    border-radius: 999px;
    background: linear-gradient(90deg, var(--bg-inset), var(--accent-soft), var(--bg-inset));
    background-size: 200% 100%;
    animation: shimmer 1.2s ease-in-out infinite;
  }
  .loading-bar.w80 { width: 80%; }
  .loading-bar.w60 { width: 60%; }
  .loading-bar.w90 { width: 90%; }
  .loading-msg {
    color: var(--muted);
    font-size: 13px;
    text-align: center;
    margin-top: 6px;
  }
  @keyframes shimmer {
    0% { background-position: 100% 0; }
    100% { background-position: -100% 0; }
  }
  @media (prefers-reduced-motion: reduce) {
    .loading-bar { animation: none; background: var(--bg-inset); }
  }

  .error {
    color: var(--danger);
    border: 1px solid rgba(212,122,114,0.35);
    background: var(--danger-soft);
    border-radius: var(--r-lg);
    padding: 14px 16px;
    white-space: pre-wrap;
    font-size: 13.5px;
  }
  .error strong {
    display: block;
    color: #f0b0aa;
    margin-bottom: 6px;
  }

  /* Bluebook sections */
  .bb-row {
    display: grid;
    grid-template-columns: 40px 1fr;
    gap: 12px;
    padding: 12px 0;
    border-bottom: 1px solid rgba(46,44,39,0.75);
  }
  .bb-row:last-child { border-bottom: 0; }
  .bb-badge {
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 500;
    width: 34px;
    height: 34px;
    border-radius: var(--r-sm);
    display: flex;
    align-items: center;
    justify-content: center;
    background: var(--accent);
    color: var(--accent-ink);
    flex-shrink: 0;
  }
  .bb-badge.r2 { background: var(--ok); color: #0f140c; }
  .bb-row h3 {
    font-family: var(--font-ui);
    font-size: 11px;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--accent);
    font-weight: 600;
    margin: 0 0 6px;
  }
  .bb-row p, .bb-row li {
    margin: 0;
    white-space: pre-wrap;
    color: var(--text);
    font-family: var(--font-display);
    font-size: 14px;
    line-height: 1.55;
  }
  .score {
    display: inline-block;
    border: 1px solid var(--border);
    background: var(--bg);
    border-radius: 999px;
    padding: 2px 8px;
    margin-left: 6px;
    color: var(--accent);
    font-size: 11px;
    font-weight: 600;
    font-family: var(--font-ui);
    vertical-align: middle;
  }
  .tips { margin: 6px 0 0 18px; padding: 0; color: var(--muted); }
  .tips li { margin: 4px 0; font-family: var(--font-display); }
  .choices { display: grid; gap: 8px; margin-top: 10px; }
  .choice {
    border: 1px solid var(--border);
    border-radius: var(--r-md);
    padding: 12px;
    background: var(--bg-inset);
  }
  .choice.correct {
    border-color: rgba(125,156,110,0.55);
    background: var(--ok-soft);
  }
  .choice p { margin-top: 6px; color: var(--muted); font-size: 12.5px; font-family: var(--font-ui); }
  pre.json {
    background: #0c0b0a;
    color: #c9c4ba;
    border: 1px solid var(--border);
    border-radius: var(--r-md);
    padding: 14px;
    overflow: auto;
    white-space: pre-wrap;
    font-family: var(--font-mono);
    font-size: 12px;
  }
  .privacy-foot {
    margin-top: 18px;
    color: var(--dim);
    font-size: 11.5px;
    max-width: 70ch;
  }

  @media (max-width: 900px) {
    .panel.active { display: block; }
    form.card { position: static; margin-bottom: 14px; }
    .grid-2 { grid-template-columns: 1fr; }
    .topbar {
      flex-direction: column;
      align-items: stretch;
      padding: 12px 14px;
      gap: 10px;
    }
    .brand-block { justify-content: space-between; }
    .top-actions {
      width: 100%;
      justify-content: stretch;
      flex-direction: column;
      align-items: stretch;
    }
    .status-pill { max-width: none; }
    .cta-install { text-align: center; }
    .mode-rail {
      padding: 10px 12px;
      flex-wrap: nowrap;
    }
    main { padding: 14px 12px 32px; }
    .output { min-height: 320px; }
    textarea { font-size: 16px; } /* avoid iOS zoom */
  }
</style>
</head>
<body>
<div class="app">
  <header class="topbar">
    <div class="brand-block">
      <div class="logo">IRAC<span class="accent"> Coach</span></div>
      <div class="trial-badge" id="trialBadge">Browser trial</div>
    </div>
    <div class="top-actions">
      <div class="status-pill" id="modelStatus"><strong>Model:</strong> checking…</div>
      <a class="cta-install" href="https://codeberg.org/russkysong/legaldoomscrolling" target="_blank" rel="noopener noreferrer">Install full local product →</a>
    </div>
  </header>

  <div class="mode-rail" role="tablist" aria-label="Practice modes">
    <button class="tab" type="button" data-tab="generate" aria-selected="true">Generate IRAC</button>
    <button class="tab" type="button" data-tab="practice" aria-selected="false">Practice &amp; Feedback</button>
    <button class="tab" type="button" data-tab="spot" aria-selected="false">Issue Spotting</button>
    <button class="tab" type="button" data-tab="mbe" aria-selected="false">MBE Practice</button>
    <button class="tab" type="button" data-tab="hypo" aria-selected="false">Hypo Generator</button>
    <button class="tab" type="button" data-tab="settings" aria-selected="false">Settings</button>
  </div>

  <main>
    <div class="workspace">
      <div class="banner">
        <p><strong>Local trial.</strong> Generate structured IRREAC or grade a draft. No outline upload here - install the full product for outlines, offline privacy, and better accuracy.</p>
        <div class="banner-meta">localhost:__PORT__</div>
      </div>

      <div class="model-help" id="modelHelp" role="status" aria-live="polite">
        <h2>Local model not ready</h2>
        <p>Generate and grade need the Ollama model <code>lds-write</code>. Start Ollama, then run setup from the repo root:</p>
        <ol>
          <li>ollama serve   # if Ollama is not already running</li>
          <li>bash setup.sh  # builds lds-write from the Modelfile</li>
          <li>Refresh this page - status should say ready</li>
        </ol>
        <p style="margin-top:10px;margin-bottom:0;">Still stuck? Run <code>ollama list</code> and confirm <code>lds-write</code> appears.</p>
      </div>

      <div class="topline">
        <h1 id="pageTitle">Generate <span>IRAC</span></h1>
      </div>

      <section class="panel active" id="panel-generate" aria-label="Generate IRAC">
        <form class="card" data-action="generate" data-endpoint="/api/generate" data-output="out-generate">
          <div class="form-title">Fact pattern</div>
          <div class="grid-2">
            <label>Area of law<select name="area" class="area-select"></select></label>
            <label>Format
              <select name="format_mode">
                <option>IRREAC</option><option>IRAC</option><option>CRAC</option><option>CREAC</option>
              </select>
            </label>
          </div>
          <div>
            <label style="margin-bottom:8px;">Sample hypo</label>
            <div class="samples" id="sampleHypos"></div>
          </div>
          <label class="tall">Your facts<textarea name="facts" id="facts-generate" required placeholder="Paste a hypo, or load a sample above…"></textarea></label>
          <div class="actions">
            <button class="primary" type="submit">Generate analysis</button>
            <span class="hint">Uses local Ollama · IRREAC by default</span>
          </div>
        </form>
        <div class="output" id="out-generate">
          <div class="empty">
            <strong>Generated analysis will appear here</strong>
            Load a sample hypo, then generate. You will see labeled sections:
            Issue, Rule Statement, Rule Exploration, Application, and Conclusion.
            <ol>
              <li>Pick a sample or paste facts</li>
              <li>Click Generate analysis</li>
              <li>Study the IRREAC bluebook</li>
            </ol>
          </div>
        </div>
      </section>

      <section class="panel" id="panel-practice" aria-label="Practice and Feedback">
        <form class="card" data-action="grade" data-endpoint="/api/grade" data-output="out-practice">
          <div class="form-title">Grade your answer</div>
          <div class="grid-2">
            <label>Area of law<select name="area" class="area-select"></select></label>
            <label>Format
              <select name="format_mode">
                <option>IRREAC</option><option>IRAC</option><option>CRAC</option><option>CREAC</option>
              </select>
            </label>
          </div>
          <div>
            <label style="margin-bottom:8px;">Sample hypo</label>
            <div class="samples samples-grade"></div>
          </div>
          <label>Fact pattern<textarea name="facts" class="facts-grade" required placeholder="Same hypo you answered…"></textarea></label>
          <label>Your answer<textarea name="student_answer" required placeholder="Write a short IRAC / IRREAC draft…"></textarea></label>
          <div class="actions">
            <button class="primary" type="submit">Grade answer</button>
            <span class="hint">Section scores vs a fresh model answer</span>
          </div>
        </form>
        <div class="output" id="out-practice">
          <div class="empty">
            <strong>Feedback will appear here</strong>
            Strengths, gaps, overall grade, and a key insight for each section.
          </div>
        </div>
      </section>

      <section class="panel" id="panel-spot" aria-label="Issue Spotting">
        <form class="card" data-action="issue-spot" data-endpoint="/api/issue-spot" data-output="out-spot">
          <div class="form-title">Issue spotting drill</div>
          <label>Area of law<select name="area" class="area-select"></select></label>
          <label>Fact pattern<textarea name="facts" required></textarea></label>
          <label>Issues you spotted<textarea name="student_issues" required placeholder="One issue per line…"></textarea></label>
          <div class="actions"><button class="primary" type="submit">Score issues</button></div>
        </form>
        <div class="output" id="out-spot"><div class="empty"><strong>Issue coverage will appear here</strong></div></div>
      </section>

      <section class="panel" id="panel-mbe" aria-label="MBE Practice">
        <form class="card" data-action="mbe" data-endpoint="/api/mbe" data-output="out-mbe">
          <div class="form-title">MBE-style question</div>
          <div class="grid-2">
            <label>Area of law<select name="area" class="area-select"></select></label>
            <label>Difficulty
              <select name="difficulty"><option>Medium</option><option>Easy</option><option>Hard</option></select>
            </label>
          </div>
          <div class="actions"><button class="primary" type="submit">Generate question</button></div>
        </form>
        <div class="output" id="out-mbe"><div class="empty"><strong>MBE question will appear here</strong></div></div>
      </section>

      <section class="panel" id="panel-hypo" aria-label="Hypo Generator">
        <form class="card" data-action="hypo" data-endpoint="/api/hypo" data-output="out-hypo">
          <div class="form-title">Fresh fact pattern</div>
          <div class="grid-2">
            <label>Area of law<select name="area" class="area-select"></select></label>
            <label>Complexity
              <select name="complexity"><option>Multi-issue</option><option>Single issue</option><option>Comprehensive</option></select>
            </label>
          </div>
          <label>Topic<input name="topic" type="text" placeholder="e.g. mailbox rule" /></label>
          <label style="display:flex;align-items:center;gap:8px;text-transform:none;letter-spacing:0;font-weight:500;color:var(--muted);">
            <input name="include_call" type="checkbox" checked style="width:auto;" /> Include call of the question
          </label>
          <div class="actions"><button class="primary" type="submit">Generate hypo</button></div>
        </form>
        <div class="output" id="out-hypo"><div class="empty"><strong>Fact pattern will appear here</strong></div></div>
      </section>

      <section class="panel" id="panel-settings" aria-label="Settings">
        <form class="card">
          <div class="form-title">Engine</div>
          <label>Model name<input type="text" value="__MODEL_NAME__" readonly /></label>
          <label>MCP command<input type="text" value="python mcp_server.py" readonly /></label>
        </form>
        <div class="output">
          <div class="bb-row">
            <div class="bb-badge">i</div>
            <div>
              <h3>Status</h3>
              <p id="settingsStatus">Checking local model…</p>
            </div>
          </div>
          <div class="bb-row">
            <div class="bb-badge">§</div>
            <div>
              <h3>Privacy</h3>
              <p>Local browser requests stay on this Python process. No commercial outline upload in this trial. Full install can use your own outlines privately.</p>
            </div>
          </div>
          <div class="bb-row">
            <div class="bb-badge">→</div>
            <div>
              <h3>Full product</h3>
              <p>Install from Codeberg for offline privacy, outline support, and the complete practice suite.</p>
            </div>
          </div>
        </div>
      </section>

      <p class="privacy-foot">Facts and answers stay on this machine in local mode. This trial does not accept commercial outline uploads.</p>
    </div>
  </main>
</div>

<script>
const AREAS = __AREAS__;
const TOPICS = __TOPICS__;
const SAMPLE_HYPOS = __SAMPLE_HYPOS__;
const titles = {
  generate: "Generate IRAC",
  practice: "Practice & Feedback",
  spot: "Issue Spotting",
  mbe: "MBE Practice",
  hypo: "Hypo Generator",
  settings: "Settings"
};
const titleHtml = {
  generate: 'Generate <span>IRAC</span>',
  practice: 'Practice &amp; <span>Feedback</span>',
  spot: 'Issue <span>Spotting</span>',
  mbe: 'MBE <span>Practice</span>',
  hypo: 'Hypo <span>Generator</span>',
  settings: '<span>Settings</span>'
};

const SECTION_META = [
  { key: "issue", label: "Issue", badge: "I" },
  { key: "rule_statement", label: "Rule Statement", badge: "R1" },
  { key: "rule_exploration", label: "Rule Exploration", badge: "R2", badgeClass: "r2" },
  { key: "application", label: "Application", badge: "A" },
  { key: "conclusion", label: "Conclusion", badge: "C" }
];

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, ch => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[ch]));
}

function fillAreas() {
  document.querySelectorAll(".area-select").forEach(select => {
    select.innerHTML = AREAS.map(area => `<option>${escapeHtml(area)}</option>`).join("");
  });
}

function mountSamples() {
  const html = SAMPLE_HYPOS.map(s =>
    `<button type="button" class="sample-btn" data-sample="${escapeHtml(s.id)}">${escapeHtml(s.label)}</button>`
  ).join("");
  document.querySelectorAll(".samples").forEach(el => { el.innerHTML = html; });
  document.querySelectorAll(".sample-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      const sample = SAMPLE_HYPOS.find(s => s.id === btn.dataset.sample);
      if (!sample) return;
      const panel = btn.closest(".panel");
      const facts = panel?.querySelector('textarea[name="facts"]');
      const area = panel?.querySelector("select.area-select");
      if (facts) facts.value = sample.facts;
      if (area) area.value = sample.area;
    });
  });
}

function setTab(name) {
  document.querySelectorAll(".tab").forEach(btn => {
    btn.setAttribute("aria-selected", String(btn.dataset.tab === name));
  });
  document.querySelectorAll(".panel").forEach(panel => panel.classList.remove("active"));
  document.getElementById(`panel-${name}`).classList.add("active");
  document.getElementById("pageTitle").innerHTML = titleHtml[name] || titles[name];
}

async function refreshStatus() {
  const pill = document.getElementById("modelStatus");
  const help = document.getElementById("modelHelp");
  try {
    const response = await fetch("/status");
    const data = await response.json();
    const ready = !!data.model_ready;
    const text = ready ? `${data.model_name} ready` : `${data.model_name} not detected`;
    pill.className = "status-pill " + (ready ? "ready" : "down");
    pill.innerHTML = `<strong>Model:</strong> ${escapeHtml(text)}`;
    document.getElementById("settingsStatus").textContent = ready
      ? `${data.model_name} is ready for generate and grade.`
      : `${data.model_name} not detected. Run setup.sh / start Ollama, then retry.`;
    if (help) help.classList.toggle("visible", !ready);
  } catch {
    pill.className = "status-pill down";
    pill.innerHTML = "<strong>Model:</strong> status unavailable";
    document.getElementById("settingsStatus").textContent = "Status unavailable.";
    if (help) help.classList.add("visible");
  }
}

function payloadFromForm(form) {
  const data = Object.fromEntries(new FormData(form).entries());
  form.querySelectorAll('input[type="checkbox"]').forEach(input => {
    data[input.name] = input.checked;
  });
  return data;
}

function wrapOutput(inner, chip) {
  return `<div class="output-head"><h3>Bluebook</h3><span class="chip">${escapeHtml(chip)}</span></div>${inner}`;
}

function renderLoading(msg) {
  return `<div class="loading">
    <div class="loading-bar"></div>
    <div class="loading-bar w80"></div>
    <div class="loading-bar w60"></div>
    <div class="loading-bar w90"></div>
    <p class="loading-msg">${escapeHtml(msg || "Working with local model…")}</p>
  </div>`;
}

function renderText(text) {
  return wrapOutput(`<div class="bb-row"><div class="bb-badge">H</div><div><h3>Hypo</h3><p>${escapeHtml(text)}</p></div></div>`, "Hypo");
}

function renderAnalysis(data) {
  const rows = SECTION_META
    .map(meta => {
      const value = data[meta.key];
      if (!value) return "";
      const cls = meta.badgeClass ? ` ${meta.badgeClass}` : "";
      return `<div class="bb-row">
        <div class="bb-badge${cls}">${meta.badge}</div>
        <div>
          <h3>${meta.label}</h3>
          <p>${escapeHtml(value)}</p>
        </div>
      </div>`;
    })
    .join("");
  const tips = Array.isArray(data.tips) && data.tips.length
    ? `<div class="bb-row">
        <div class="bb-badge">★</div>
        <div>
          <h3>Tips</h3>
          <ul class="tips">${data.tips.map(t => `<li>${escapeHtml(t)}</li>`).join("")}</ul>
        </div>
      </div>`
    : "";
  return wrapOutput(rows + tips, "IRREAC");
}

function renderFeedback(data) {
  const sections = ["issue", "rule", "application", "conclusion"].map(key => {
    const item = data[key] || {};
    const badge = key[0].toUpperCase();
    return `<div class="bb-row">
      <div class="bb-badge">${badge}</div>
      <div>
        <h3>${key}<span class="score">${escapeHtml(item.score || "")}</span></h3>
        <p><strong>Strengths:</strong> ${escapeHtml(item.strengths || "")}</p>
        <p style="margin-top:6px;"><strong>Gaps:</strong> ${escapeHtml(item.gaps || "")}</p>
      </div>
    </div>`;
  }).join("");
  const overall = `<div class="bb-row">
    <div class="bb-badge r2">Σ</div>
    <div>
      <h3>Overall <span class="score">${escapeHtml(data.overall_grade || "")}</span></h3>
      <p>${escapeHtml(data.overall_feedback || "")}</p>
      <p style="margin-top:8px;"><strong>Key insight:</strong> ${escapeHtml(data.key_insight || "")}</p>
    </div>
  </div>`;
  return wrapOutput(sections + overall, "Feedback");
}

function renderIssueList(label, items, badge) {
  const body = (items || []).map(item => {
    if (typeof item === "string") return `<li>${escapeHtml(item)}</li>`;
    return `<li><strong>${escapeHtml(item.name)}</strong>: ${escapeHtml(item.rationale)}</li>`;
  }).join("") || "<li>None</li>";
  return `<div class="bb-row">
    <div class="bb-badge">${badge}</div>
    <div>
      <h3>${label}</h3>
      <ul class="tips">${body}</ul>
    </div>
  </div>`;
}

function renderIssueSpot(data) {
  const head = `<div class="bb-row">
    <div class="bb-badge r2">Σ</div>
    <div>
      <h3>Coverage <span class="score">${escapeHtml(data.coverage_score || "")}</span></h3>
      <p>${escapeHtml(data.overall_feedback || "")}</p>
    </div>
  </div>`;
  return wrapOutput(
    head
      + renderIssueList("Caught", data.student_caught, "+")
      + renderIssueList("Missed", data.student_missed, "−")
      + renderIssueList("Extra", data.student_extra, "?"),
    "Issues"
  );
}

function renderMbe(data) {
  const choices = (data.choices || []).map(choice => {
    const correct = choice.letter === data.correct_letter ? " correct" : "";
    const explanation = data.explanations?.[choice.letter] || "";
    return `<div class="choice${correct}">
      <strong>${escapeHtml(choice.letter)}.</strong> ${escapeHtml(choice.text)}
      <p>${escapeHtml(explanation)}</p>
    </div>`;
  }).join("");
  const q = `<div class="bb-row">
    <div class="bb-badge">Q</div>
    <div>
      <h3>Question</h3>
      <p>${escapeHtml(data.facts)}</p>
      <p style="margin-top:10px;"><strong>${escapeHtml(data.call_of_question)}</strong></p>
    </div>
  </div><div class="choices">${choices}</div>`;
  return wrapOutput(q, "MBE");
}

/**
 * Discriminate success payloads for the trial UI.
 * Grade feedback and generate analysis both have issue/application keys —
 * feedback uses nested {score, strengths, gaps}; analysis uses strings.
 * Feedback MUST be checked before analysis (see classify_result_kind in Python).
 */
function classifyResultKind(data) {
  if (typeof data === "string") return "text";
  if (!data || typeof data !== "object") return "json";
  if ("text" in data && !("issue" in data) && !("correct_letter" in data) && !("coverage_score" in data)) {
    return "text";
  }
  const issue = data.issue;
  if ("overall_grade" in data && issue && typeof issue === "object" && "score" in issue) {
    return "feedback";
  }
  if ("overall_grade" in data && "key_insight" in data && issue && typeof issue === "object") {
    return "feedback";
  }
  if ("coverage_score" in data) return "issue_spot";
  if ("correct_letter" in data) return "mbe";
  if (typeof issue === "string" && "application" in data) return "analysis";
  if (typeof data.rule_statement === "string" && "conclusion" in data) return "analysis";
  if ("text" in data) return "text";
  return "json";
}

function render(data) {
  const kind = classifyResultKind(data);
  if (kind === "text") return renderText(typeof data === "string" ? data : (data.text || data));
  if (kind === "feedback") return renderFeedback(data);
  if (kind === "issue_spot") return renderIssueSpot(data);
  if (kind === "mbe") return renderMbe(data);
  if (kind === "analysis") return renderAnalysis(data);
  return wrapOutput(`<pre class="json">${escapeHtml(JSON.stringify(data, null, 2))}</pre>`, "JSON");
}

async function submitForm(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const button = form.querySelector("button.primary") || form.querySelector("button");
  const output = document.getElementById(form.dataset.output);
  const action = form.dataset.action;
  button.disabled = true;
  const loadingMsg = action === "generate"
    ? "Generating IRREAC analysis…"
    : action === "grade"
      ? "Grading against a model answer…"
      : "Working with local model…";
  output.innerHTML = renderLoading(loadingMsg);
  try {
    const response = await fetch(`/api/${action}`, {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(payloadFromForm(form))
    });
    const data = await response.json();
    if (!response.ok) {
      const msg = data.error || `Request failed (${response.status})`;
      throw new Error(msg);
    }
    output.innerHTML = render(data);
  } catch (error) {
    const hint = /Ollama|model|connect|not detected|Engine request/i.test(error.message)
      ? "\n\nTip: run setup.sh, start Ollama, confirm the model is pulled, then retry."
      : "";
    output.innerHTML = `<div class="error"><strong>Could not complete request</strong>${escapeHtml(error.message)}${hint}</div>`;
  } finally {
    button.disabled = false;
  }
}

fillAreas();
mountSamples();
refreshStatus();
document.querySelectorAll(".tab").forEach(btn => btn.addEventListener("click", () => setTab(btn.dataset.tab)));
document.querySelectorAll("form[data-action]").forEach(form => form.addEventListener("submit", submitForm));
</script>
</body>
</html>
"""

def render_page() -> str:
    """Fill the trial page, including the port this process actually bound."""
    return (
        _HTML_TEMPLATE
        .replace("__AREAS__", json.dumps(AREAS_OF_LAW))
        .replace("__TOPICS__", json.dumps(AREA_TOPICS))
        .replace("__MODEL_NAME__", MODEL_NAME)
        .replace("__SAMPLE_HYPOS__", json.dumps(SAMPLE_HYPOS))
        .replace("__PORT__", str(BOUND_PORT))
    )


def _to_jsonable(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump()
    return value


def _require(payload: dict[str, Any], field: str) -> str:
    value = str(payload.get(field, "")).strip()
    if not value:
        raise ValueError(f"Missing required field: {field}")
    return value


def study_root() -> Path | None:
    raw = os.environ.get("LEGALDOOMSCROLLING_ROOT", "").strip()
    if not raw:
        return None
    path = Path(raw).expanduser().resolve()
    return path if path.is_dir() else None


def study_file_for_path(url_path: str) -> Path | None:
    root = study_root()
    if root is None:
        return None
    raw_path = unquote(urlparse(url_path).path or "")
    if raw_path in {"/study", "/study/"}:
        rel = "index.html"
    elif raw_path.startswith("/study/"):
        rel = raw_path[len("/study/"):]
        if not rel or rel.endswith("/"):
            rel = f"{rel}index.html"
    else:
        return None
    if not rel or rel.startswith("/"):
        return None
    target = (root / rel).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        return None
    return target if target.is_file() else None


LOCAL_OUTLINE_SOURCE = "default"


def private_outline_payload(area: str = "", query: str = "") -> dict[str, Any]:
    """JSON for GET /api/private-outline — excerpts only, never the full file."""
    areas = private_outlines.available_areas()
    area = (area or "").strip()
    query = (query or "").strip()
    if not area:
        return {"areas": areas, "source": "private"}
    if not private_outlines.exists(area):
        return {
            "area": area,
            "exists": False,
            "areas": areas,
            "headings": [],
            "excerpt": "",
            "excerpt_chars": 0,
            "source": "private",
        }
    excerpt = private_outlines.excerpt_for(area, query) if query else ""
    return {
        "area": area,
        "exists": True,
        "areas": areas,
        "headings": private_outlines.headings(area),
        "excerpt": excerpt,
        "excerpt_chars": len(excerpt),
        "source": "private",
    }


def _dispatch_api(action: str, payload: dict[str, Any]) -> Any:
    area = str(payload.get("area") or "Contracts")

    # Local launcher only: the browser and Ollama are on this machine, so the
    # user's private outline may shape the model answer. MCP keeps "none".
    if action == "generate":
        return _to_jsonable(core.generate(
            _require(payload, "facts"),
            area,
            str(payload.get("format_mode") or "IRREAC"),
            outline_source=LOCAL_OUTLINE_SOURCE,
        ))
    if action == "grade":
        return _to_jsonable(core.grade(
            _require(payload, "facts"),
            area,
            _require(payload, "student_answer"),
            str(payload.get("format_mode") or "IRREAC"),
            outline_source=LOCAL_OUTLINE_SOURCE,
        ))
    if action == "write-feedback":
        # Write-shaped grade against a supplied model answer. Never call Workers AI.
        from evals.write_grade import GradeCompletionError, GradeRequestError

        student = str(
            payload.get("answer")
            or payload.get("student_answer")
            or payload.get("essay")
            or ""
        ).strip()
        reference = str(payload.get("model") or payload.get("reference") or "").strip()
        kind = str(payload.get("kind") or "essay").strip().lower()
        if kind in {"essay", "irac"}:
            kind = "irac"
        try:
            feedback = core.grade_against_reference(
                facts=_require(payload, "facts"),
                student_answer=student,
                reference=reference,
                area=area,
                prompt=str(payload.get("prompt") or ""),
                library=str(payload.get("library") or ""),
                kind=kind,
            )
        except (GradeRequestError, GradeCompletionError, ValueError) as exc:
            raise ValueError(str(exc) or "Incomplete feedback") from exc
        if isinstance(feedback, dict):
            feedback = {**feedback, "backend": "local"}
        return _to_jsonable(feedback)
    if action == "grade-essay":
        return _to_jsonable(core.grade_essay_core(
            _require(payload, "facts"),
            area,
            _require(payload, "essay"),
        ))
    if action == "issue-spot":
        return _to_jsonable(core.issue_spot(
            _require(payload, "facts"),
            area,
            _require(payload, "student_issues"),
        ))
    if action == "hypo":
        return {"text": core.hypo(
            area,
            str(payload.get("complexity") or "Multi-issue"),
            str(payload.get("topic") or ""),
            bool(payload.get("include_call", True)),
        )}
    if action == "mbe":
        return _to_jsonable(core.mbe(
            area,
            str(payload.get("difficulty") or "Medium"),
        ))

    raise ValueError(f"Unknown API action: {action}")


class _ReusableTCPServer(socketserver.TCPServer):
    allow_reuse_address = True


class _LauncherHandler(http.server.SimpleHTTPRequestHandler):
    def _send_json(self, payload: Any, status: int = 200, include_body: bool = True) -> None:
        body = json.dumps(payload).encode("utf-8")
        origin = self.headers.get("Origin") or ""
        allow_origins = {
            "https://legaldoomscrolling.pages.dev",
            f"http://127.0.0.1:{BOUND_PORT}",
            f"http://localhost:{BOUND_PORT}",
            f"http://127.0.0.1:{PREFERRED_PORT}",
            f"http://localhost:{PREFERRED_PORT}",
        }
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        if origin in allow_origins:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        if include_body:
            self.wfile.write(body)

    def do_OPTIONS(self) -> None:
        if not self.path.startswith("/api/"):
            self.send_error(404)
            return
        self._send_json({}, status=204, include_body=False)

    def _send_html(self, include_body: bool = True) -> None:
        body = render_page().encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; connect-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com",
        )
        self.end_headers()
        if include_body:
            self.wfile.write(body)

    def _serve_study(self, include_body: bool = True) -> bool:
        raw_path = unquote(urlparse(self.path).path or "")
        target = study_file_for_path(self.path)
        if target is None:
            if raw_path == "/study" or raw_path.startswith("/study/"):
                self.send_error(404)
                return True
            return False
        payload = target.read_bytes() if include_body else b""
        ctype, _ = mimetypes.guess_type(target.name)
        if not ctype:
            ctype = "application/octet-stream"
        if ctype.startswith("text/") or ctype in {"application/javascript", "application/json"}:
            ctype = f"{ctype}; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(target.stat().st_size if not include_body else len(payload)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if include_body:
            self.wfile.write(payload)
        return True

    def _serve_private_outline(self, include_body: bool = True) -> bool:
        parsed = urlparse(self.path)
        if parsed.path != "/api/private-outline":
            return False
        params = parse_qs(parsed.query or "")
        area = (params.get("area") or [""])[0]
        query = (params.get("q") or [""])[0]
        self._send_json(private_outline_payload(area, query), include_body=include_body)
        return True

    def do_GET(self) -> None:
        if self._serve_study():
            return
        if self._serve_private_outline():
            return
        if self.path == "/status" or self.path.startswith("/status?"):
            self._send_json({"model_name": MODEL_NAME, "model_ready": check_model_ready()})
            return
        if self.path in {"/", "/app", "/app/"}:
            self._send_html()
            return
        self.send_error(404)

    def do_HEAD(self) -> None:
        if self._serve_study(include_body=False):
            return
        if self._serve_private_outline(include_body=False):
            return
        if self.path == "/status" or self.path.startswith("/status?"):
            self._send_json({"model_name": MODEL_NAME, "model_ready": check_model_ready()}, include_body=False)
            return
        if self.path in {"/", "/app", "/app/"}:
            self._send_html(include_body=False)
            return
        self.send_error(404)

    def do_POST(self) -> None:
        if not self.path.startswith("/api/"):
            self.send_error(404)
            return

        length = int(self.headers.get("Content-Length") or "0")
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
            result = _dispatch_api(self.path.removeprefix("/api/"), payload)
        except ValueError as exc:
            self._send_json({"error": str(exc)}, status=400)
            return
        except Exception as exc:
            self._send_json({"error": f"Engine request failed: {exc}"}, status=500)
            return
        self._send_json(result)

    def log_message(self, fmt: str, *args: Any) -> None:
        pass


def _bind_server() -> _ReusableTCPServer:
    """Prefer PREFERRED_PORT. If it is taken, bind an OS-assigned port."""
    global BOUND_PORT
    try:
        return _ReusableTCPServer(("127.0.0.1", PREFERRED_PORT), _LauncherHandler)
    except OSError:
        server = _ReusableTCPServer(("127.0.0.1", 0), _LauncherHandler)
        BOUND_PORT = int(server.server_address[1])
        print(f"Port {PREFERRED_PORT} is in use. Opened {BOUND_PORT} instead.")
        return server


def main() -> None:
    with _bind_server() as httpd:
        url = f"http://127.0.0.1:{BOUND_PORT}"
        print(f"Legaldoomscrolling Write trial running at {url}")
        root = study_root()
        if root is not None:
            print(f"Study app at {url}/study/  ({root})")
        print("Press Ctrl-C to stop.")
        try:
            webbrowser.open(url)
        except Exception:
            pass
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down.")
            httpd.shutdown()


if __name__ == "__main__":
    main()
