# Website Integration Guide

The public IRAC Coach website already lives at **https://iraccoach.pages.dev/**.
This repository is the **local engine / MCP backend** behind that site. It is not a hosted Streamlit app.

## What the website should communicate

1. **Product**: IRAC Coach is a local-first legal-writing practice engine.
2. **Privacy first**: fact patterns, drafts, and outlines stay on the user's machine; the engine runs locally.
3. **Optional agent connector**: users who want Cursor/Codex integration can run `python mcp_server.py` locally. The host agent will see anything the user sends to a tool.
4. **Install flow**:
   - Download/clone `https://codeberg.org/russkysong/IRAC-coach`
   - Run `bash setup.sh` (prepares the Python environment and engine)
   - Run `python launch.py` to open the local status page at http://localhost:23171
   - Optionally run `python mcp_server.py` for agent integration

## Local app launcher idea

`launch.py` is a minimal localhost status page. It is **not** the primary UI. The website is the primary UI. The local page exists to:

- Confirm the engine is running.
- Show the MCP command and programmatic usage snippet.
- Restate the privacy modes.

The website can link directly to `http://localhost:23171` with a note that the page only works when the local engine is running.

## MCP connector warning

If the website mentions the MCP connector, include this exact warning:

> **MCP/Cursor/Codex mode**: the host agent (Cursor, Codex, etc.) can see the fact patterns, student answers, and generated responses you send to it. Commercial outlines are **not** injected by default. Only data you explicitly pass to a tool is visible to the agent.

## Repository-to-website mapping

| Public website | Repository |
|---|---|
| Landing page, feature copy, install instructions | `README.md`, `AGENTS.md`, `docs/website-integration.md` |
| Local engine status page | `launch.py` (http://localhost:23171) |
| Agent tool interface | `mcp_server.py` (stdio MCP) |
| Engine prompts and schemas | `irac_engine.py`, `models.py` |
| Built-in rule outlines | `default_outlines/*.txt` |

## Redirect

`index.html` in this repo is a redirect to the public site. Do not replace it with a full static landing page — that is the website's job.

## Deploy (canonical URL)

Public marketing site: **https://iraccoach.pages.dev/**  
Online practice (Workers AI): **https://iraccoach.pages.dev/online.html** — see [`docs/ONLINE.md`](ONLINE.md).  
Cloudflare project name: **`iraccoach`** (not `irac-coach` or `irac-maker`).

```bash
wrangler pages deploy cf-pages-dist --project-name=iraccoach
```

Pages Functions under `functions/` ship with that deploy (`/api/generate`, `/api/grade`). Enable Workers AI on the account.
Legacy project redirects (both should 301 to the canonical host):

```bash
wrangler pages deploy cf-pages-legacy-redirect --project-name=irac-coach
wrangler pages deploy cf-pages-legacy-redirect --project-name=irac-maker
```
