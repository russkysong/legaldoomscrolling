# Legaldoomscrolling

Bar-exam study in the browser: a scrolling feed of rules and case briefs, quick
quizzes, FSRS spaced review, and IRAC / MPT writing practice with AI feedback.

**Live:** https://legaldoomscrolling.pages.dev/ · [About and local setup](https://legaldoomscrolling.pages.dev/about/)

## What's in the app

| Tab | What it does |
|---|---|
| Dashboard | Pick a subject. Guest progress lasts for the browser session (Learn progress stays on this browser); an optional PIN account saves everything, encrypted, on this browser |
| Feed | Rules and case briefs in a scrolling feed; quiz results schedule rules back in with FSRS |
| Recall | Closed-book rule recall: answer, check against the rule text, mark Got it |
| Learn | Teach a topic's rules, then closed-book recall with spaced repetition before the quiz |
| Quiz | Quick quizzes: multiple choice, or a written self-grade for subjects marked `quizType: "written"` (Family Law and MPT in the hosted bank; the sample subjects are all multiple choice) |
| Write | IRAC and MPT practice with AI feedback (hosted Workers AI, or the local Ollama engine) |
| About | Overview and local setup |

Subjects: Professional Responsibility, Civil Procedure, Evidence, Constitutional
Criminal Procedure, Wills, Trusts & Estates, Family Law, MPT.

## Layout

| Path | Role |
|---|---|
| `public/` | The site, served as-is: `index.html`, `app.js`, `styles.css`, `about/`, icons, `_headers`, `robots.txt`, `sitemap.xml`, `404.html` |
| `public/subjects.json`, `public/subjects/`, `public/learn-filled-rules.json` | Made-up sample subjects (the hosted site overlays the real question bank) |
| `functions/api/` | Hosted Write endpoints (Cloudflare Pages Functions, Workers AI) |
| `engine/` | Local Ollama writing engine (see [engine/README.md](engine/README.md)) |
| `scripts/`, `tests/` | Build, overlay, lint, regression gate, tests |
| `wrangler.jsonc` | Cloudflare Pages config (output directory, AI and KV bindings) |

## Local writing engine

Requires Python 3 and [Ollama](https://ollama.com/download). macOS and Linux use `bash setup.sh`. Windows uses the same script from Git Bash; it activates `.venv/Scripts` when that layout exists, and `.venv/bin` otherwise.

```bash
cd engine
bash setup.sh
source .venv/bin/activate   # Windows Git Bash: source .venv/Scripts/activate
python launch.py   # opens http://127.0.0.1:23171
```

Local mode never falls back to hosted AI.

## Build

```bash
npm install
npm run build    # copies public/ to dist/ and writes the minified *.min.js / styles.min.css
npm run preview  # build, then serve dist/ locally with Wrangler
```

`dist/` is generated and gitignored. `public/index.html` loads the minified
files, so open the site from `dist/` (not from `public/`). The `.min.*` files
are never committed.

## Tests

```bash
npm test            # full test set
npm run gate        # tests + bundle lint
```

## Deploy

Hosting is Cloudflare Pages (`wrangler.jsonc`). Deploys are direct uploads of
`dist/`, not a Git-connected build:

```bash
npm run deploy      # scripts/build/deploy-pages.sh
```

It pulls the private question bank (`scripts/build/pull-content.sh`, needs a
Codeberg token with access to it: `CODEBERG_TOKEN`, or the one git's credential
helper has saved for codeberg.org), runs the truncation check on that bank,
builds `dist/`, and runs `wrangler pages deploy dist`. To deploy this tree with
the sample subjects only, run `npm run build` and then
`npx wrangler pages deploy dist --project-name <your-project>`.

Pages settings for a manual setup: build command `npm ci && npm run build`,
build output directory `dist`.

## License

Everything in this repository is [MIT](LICENSE). The `engine/` directory
carries its own [MIT license](engine/LICENSE).

The question bank behind the hosted site is not in this repository. This tree
ships made-up sample subjects on the same paths (`subjects/`, `subjects.json`,
`learn-filled-rules.json`) and empty reviewed-exception lists under `scripts/`,
so a build from it works with the sample. The
hosted build overlays the real files from a private repository at build time
(`scripts/build/pull-content.sh`, listed by its `OVERLAY.manifest`).
