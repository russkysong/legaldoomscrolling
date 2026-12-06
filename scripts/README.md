# Legaldoomscrolling scripts

| Folder | Purpose |
| --- | --- |
| `build/` | Public site build, minify, content pull, apply/export helpers |
| `check/` | Lint, regression gates, quiz/truncation checks |
| `devtools/` | Owner eval and truncation-repair |
| `lib/` | Shared helpers |
| `data/` | Private overlay data (often gitignored) |

The site lives in `public/` (served as-is). `build/build-public.mjs` copies it to `dist/` and `build/minify-assets.mjs` writes the minified assets there; `dist/` is the Pages output directory.
