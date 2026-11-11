# Online IRAC Coach (Cloudflare Workers AI)

Hosted generate + Write-shaped grade on **https://iraccoach.pages.dev/**.
Local Ollama remains the private offline engine.

## What shipped

| Surface | Path |
|---|---|
| Practice UI | `/online.html` |
| Generate | `POST /api/generate` |
| Grade (Write contract) | `POST /api/grade` |
| Prompts | `functions/lib/prompts.js` (Rule ≠ Holding; Case Brief bridge) |
| AI binding | `wrangler.toml` → `AI` |

Model: `@cf/meta/llama-3.3-70b-instruct-fp8-fast` (same class as Legaldoomscrolling Write today).

## Deploy

```bash
npx wrangler pages deploy cf-pages-dist --project-name=iraccoach
```

Pages Functions in `functions/` deploy with the project. Confirm Workers AI is enabled on the account and the Pages project has the `AI` binding (declared in `wrangler.toml`).

## API sketch

**Generate**

```bash
curl -s https://iraccoach.pages.dev/api/generate \
  -H 'content-type: application/json' \
  -d '{"facts":"Buyer offers $500. Seller accepts.","area":"Contracts","format":"IRREAC"}'
```

**Grade** (same body shape as Legaldoomscrolling `/api/write-feedback`)

```bash
curl -s https://iraccoach.pages.dev/api/grade \
  -H 'content-type: application/json' \
  -d '{"facts":"...","model":"...","answer":"...","area":"Contracts","kind":"essay"}'
```

Success → `{ summary, strengths, improvements, sections, letter }`.  
Incomplete / truncated / unparseable → **502** (no letter).

CORS allows `https://iraccoach.pages.dev` and `https://legaldoomscrolling.pages.dev` (Write hook later).

## Later: Legaldoomscrolling Write

Do **not** auto-fallback from local IRAC Coach to this API.

When wiring Write:

1. Keep the same request/response contract as `/api/grade` / current `/api/write-feedback`.
2. Either point Write at these prompts in-repo, or proxy/copy `functions/lib/prompts.js` into Legaldoomscrolling.
3. Prefer promoting shared prompt text once, not two drifting copies forever.

## Privacy

- Online path sends facts/drafts to Cloudflare Workers AI.
- Offline path (`python launch.py` + Ollama) must never silently call this API or Workers AI.
- Commercial outlines stay local; online generate does not inject outlines.

## Tests

```bash
node tests/run-online-api-test.mjs
```

Mocked Workers AI only — no live network.
