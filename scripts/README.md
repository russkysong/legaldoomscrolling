# Legaldoomscrolling scripts

| Folder | Purpose |
| --- | --- |
| `build/` | Public site build, minify, content pull, apply/export helpers |
| `check/` | Lint, regression gates, quiz/truncation checks |
| `devtools/` | Owner eval and truncation-repair |
| `lib/` | Shared helpers |
| `data/` | Private overlay data (often gitignored) |

The repo root holds the Cloudflare Pages site assets (`index.html`, `app.js`, …). Do not move those without updating deploy paths.
