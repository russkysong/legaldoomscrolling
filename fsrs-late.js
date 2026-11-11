"use strict";
/* Load ts-fsrs + bridge after first paint / idle — app.js already falls back without LDSFsrs. */
(function () {
  function inject(src, onload) {
    var s = document.createElement("script");
    s.src = src;
    if (onload) s.onload = onload;
    document.head.appendChild(s);
  }
  function go() {
    if (globalThis.LDSFsrs) return;
    inject("fsrs.umd.min.js?v=2", function () {
      inject("fsrs-bridge.min.js?v=2");
    });
  }
  if (typeof requestIdleCallback === "function") {
    requestIdleCallback(go, { timeout: 2500 });
  } else if (document.readyState === "complete") {
    setTimeout(go, 0);
  } else {
    window.addEventListener("load", function () { setTimeout(go, 0); });
  }
})();
