# Legaldoomscrolling Write design system

Shared tokens for the public landing (`cf-pages-dist/`) and the local trial app (`launch.py`). Dark editorial casebook + highlighter accent. No light theme.

## Metaphor

Casebook pages, highlighter marks, margin notes. IRREAC section badges (I, R1, R2, A, C) act as marginalia. R2 uses the “ok” green because Rule Exploration is the grade booster.

## Tokens

```css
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

  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 24px;
  --space-6: 32px;
  --space-7: 48px;
}
```

## Type

| Role | Family | Notes |
|---|---|---|
| Display / legal body | Lora | Headlines, analysis prose in the bluebook panel |
| UI chrome | Poppins | Nav, buttons, labels, form chrome |
| Badges / code | IBM Plex Mono | I/R1/R2 badges, install blocks |

Body line length: max ~65ch. Headings: `text-wrap: balance`.

## Radii

Buttons and tags may use pill (999px). Cards and panels: 10–14px only. Never 24px+ “bubble” cards.

## Components

- **Accent CTA**: `--accent` fill, `--accent-ink` text, no paired soft shadow + heavy border.
- **Ghost CTA**: 1px `--border`, hover `--border-strong` / `--text`.
- **IRREAC badge**: mono, small, amber fill; R2 uses `--ok` fill.
- **Status ready**: border/tint with `--ok`. Status down: `--danger`.
- **Empty / loading / error**: dashed empty, shimmer bars, danger soft panel.

## Do not

- Emoji trust strips on marketing
- Left colored stripes on cards
- Three equal feature cards as the only modes layout
- AI purple accents
- Outline file upload in the trial shell
- Em dash as decoration in UI chrome
