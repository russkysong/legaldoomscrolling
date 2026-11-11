"use strict";
/* Shared truncation / See more helpers (v16) — loaded before app.js; testable in Node via tests/run-expand-test.mjs */

function truncateAt(text, limit) {
  if (text.length <= limit) return text;
  let cut = text.lastIndexOf(" ", limit);
  if (cut < limit * 0.55) cut = limit;
  return text.slice(0, cut).trim();
}

function attachExpandable(parent, text, cls, limit) {
  const mk = (t, c) => { const e = document.createElement(t); if (c) e.className = c; return e; };
  const body = mk("div", "post-body" + (cls ? " " + cls : ""));
  // only truncate when a meaningful chunk stays hidden — a "See more" that reveals two words is noise
  if (text.length <= limit * 1.5) { body.textContent = text; parent.appendChild(body); return body; }
  const short = truncateAt(text, limit);
  body.classList.add("is-truncated");
  body.textContent = short + "…";
  const btn = mk("button", "see-more");
  btn.type = "button";
  btn.textContent = "See more";
  btn.onclick = () => {
    const open = body.classList.toggle("is-truncated");
    body.textContent = open ? short + "…" : text;
    btn.textContent = open ? "See more" : "Show less";
  };
  parent.append(body, btn);
  return body;
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { truncateAt, attachExpandable };
}