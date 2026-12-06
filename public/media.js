"use strict";
/**
 * Text-only study step cards (same mental model as thread cards).
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.LDSMedia = factory();
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  function esc(s) {
    return String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  }

  function mediaStepsNode(doc, steps, opts) {
    opts = opts || {};
    const attachExpandable = opts.attachExpandable;
    const cardLimit = opts.cardLimit != null ? opts.cardLimit : 200;
    const wrap = doc.createElement("div");
    wrap.className = "thread media-steps";
    const strip = doc.createElement("div");
    strip.className = "thread-strip";
    steps.forEach(s => {
      const card = doc.createElement("div");
      card.className = "thread-card media-step";
      if (s.heading) {
        const h = doc.createElement("h4");
        h.textContent = s.heading;
        card.appendChild(h);
      }
      const slot = doc.createElement("div");
      slot.className = "card-body-slot";
      card.appendChild(slot);
      if (typeof attachExpandable === "function") {
        attachExpandable(slot, s.body || "", "", cardLimit);
      } else {
        const p = doc.createElement("p");
        p.className = "post-body";
        p.textContent = s.body || "";
        slot.appendChild(p);
      }
      strip.appendChild(card);
    });
    const dots = doc.createElement("div");
    dots.className = "dots";
    steps.forEach((_, i) => {
      const d = doc.createElement("i");
      if (!i) d.className = "on";
      dots.appendChild(d);
    });
    if (typeof strip.addEventListener === "function") {
      strip.addEventListener("scroll", () => {
        const first = strip.firstChild;
        if (!first || !first.getBoundingClientRect) return;
        const w = first.getBoundingClientRect().width + 10;
        const idx = Math.round(strip.scrollLeft / w);
        [...dots.children].forEach((d, i) => d.classList.toggle("on", i === idx));
      }, { passive: true });
    }
    wrap.appendChild(strip);
    wrap.appendChild(dots);
    return wrap;
  }

  return { mediaStepsNode, esc };
});
