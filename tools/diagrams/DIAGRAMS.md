# Diagrams

The Software page (`docs/software/index.html`) shows two drawings, and
`software_diagrams.py` in this folder draws both:

| Drawing | Where on the page | What it says |
|---|---|---|
| The loop | top of "How it works" | The eight steps form one loop, and each step's mark says how much of it runs today. |
| The parts | top of "The build ladder" | The parts that run the loop, and the rung that builds each. |

Each one is written at three widths into `docs/assets/site/diagrams/`:
`software-<name>-phone.svg`, `-medium.svg` and `-wide.svg`. The page's
`<picture>` uses phone at 640 px and below, medium up to 1100 px, and wide
above that. The "Open full size" link opens the wide one. The type sizes are
set so no word renders smaller than 13 px on a 390 px phone or in a 1440 px
window.

## Regenerate

From the repo root:

```bash
python -m venv .venv-diagrams
.venv-diagrams/Scripts/python -m pip install -r tools/diagrams/requirements.txt   # bin/python on macOS and Linux
.venv-diagrams/Scripts/python tools/diagrams/software_diagrams.py
```

The script prints each file's size in px. If a height changes, copy it to the
`width` and `height` of that file's `<source>` or `<img>` in
`docs/software/index.html`, so the page keeps the right space while it loads.
Then check:

```bash
python -m mkdocs build --strict
python -m pytest tests/e2e/test_software_diagrams.py tests/e2e/test_front_pages.py
```

Add `--out DIR` to write the files somewhere else, for example to preview them.

## What to change, and where

- **Facts.** The step names, marks and rungs are copied from the page. When a
  step or rung changes there, change `STEPS`, `PERCEPTION`, `LIGHT` or `RECORD`
  in the script too, then update the figure's `alt` text on the page.
- **Look.** The colours are the tokens at the top of
  `docs/assets/site/site.css`: black ground, `#0A0A0A` panels, hairline
  edges, white and `#A1A1A1` type, and the page's three marks (solid = works
  today, half = partly built, ring = not built yet). Radius is 0 and there are
  no shadows.
- **Fonts.** An SVG shown through `<img>` cannot load the page's web fonts.
  The script cuts the site's own IBM Plex WOFF2 files
  (`docs/assets/site/fonts/`, SIL Open Font License) down to the characters
  each drawing uses and embeds them. That is why it needs fontTools and brotli.

## Rules

These drawings are public. They show no photos, people, scans of the den,
place names, hostnames, IP addresses, ports or Home Assistant entities.
`tests/e2e/test_software_diagrams.py` checks the files for embedded images,
outside links and the strings the site never publishes.

## History

Until 13 December 2026 the page showed four PNG exports of the private
architecture sheets: the Simple view, the A14 build ladder, the title block
and key, and sheet A1. Nothing in this repo drew them. They were replaced by
these two drawings and remain in git history.
