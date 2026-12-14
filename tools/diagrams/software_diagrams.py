#!/usr/bin/env python3
"""Draw the Software page's two diagrams as SVG files.

    python tools/diagrams/software_diagrams.py              # into docs/assets/site/diagrams/
    python tools/diagrams/software_diagrams.py --out DIR    # anywhere else, e.g. to preview

Each diagram is drawn three times, for the widths the page shows it at:
phone (the browser swaps it in at 640 px and below), medium (641-1100 px)
and wide (above 1100 px, and the file "Open full size" links to).

The facts drawn here (step names, marks, rungs) are copied from the page,
docs/software/index.html: change them there and here together.

An SVG shown through <img> cannot load the page's web fonts, so the site's
own IBM Plex WOFF2 files are cut down to the characters each drawing uses
and embedded. That needs fontTools and brotli (requirements.txt here).
"""
import argparse
import base64
import html
import io
import pathlib

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parents[2]
FONT_DIR = ROOT / "docs" / "assets" / "site" / "fonts"
OUT_DIR = ROOT / "docs" / "assets" / "site" / "diagrams"

# Tokens from docs/assets/site/site.css (the Engineered Lighting design system).
FIELD, PANEL = "#000000", "#0A0A0A"
FG0, FG1, FG2, FG3 = "#FFFFFF", "#EDEDED", "#A1A1A1", "#8F8F8F"
EDGE = "#FFFFFF"            # drawn at 16% opacity: the site's hairline
LINE = FG3                  # arrows: 6.4:1 on black

FACES = {
    "sans": ("IBMPlexSans-Regular.woff2", "Plex", 400),
    "medium": ("IBMPlexSans-Medium.woff2", "Plex", 500),
    "mono": ("IBMPlexMono-Regular.woff2", "PlexMono", 400),
}
FALLBACK = {"Plex": "ui-sans-serif, system-ui, sans-serif", "PlexMono": "ui-monospace, monospace"}

# ---------------------------------------------------------------- facts

MARK_WORD = {"works": "Works today", "partly": "Partly built", "not": "Not built yet"}

# The eight steps of "How it works" and their marks.
STEPS = [
    ("01", "See the room", "works"),
    ("02", "Spot people and things", "partly"),
    ("03", "Follow each person", "partly"),
    ("04", "Understand what each needs", "partly"),
    ("05", "Plan the light", "partly"),
    ("06", "Change the lights", "partly"),
    ("07", "Check the result", "not"),
    ("08", "Learn from you", "partly"),
]

# The parts of the loop (sheet A14's three rows), each with its mark and the
# rung of "The build ladder" that builds it.
PERCEPTION = [
    ("Sense", "partly", "metering: rung 7"),
    ("Detect and align", "partly", "rungs 1 + 2"),
    ("Tracks", "not", "rung 3"),
    ("Person bundles", "not", "rung 5"),
    ("Need", "not", "N2 + rung 6"),
]
LIGHT = [
    ("Measure light", "not", "rung 7"),
    ("Light model", "partly", "rung 8"),
    ("Coordinator", "partly", "rung 9"),
    ("Actuation", "partly", "rung 11"),
    ("Verify", "not", "rung 10"),
]
RECORD = [
    ("Record and replay", "partly", "R + rung 0"),
    ("A small gold set", "not", "N1 + rung 4"),
    ("Correction attribution", "partly", "rung 12"),
]

# ---------------------------------------------------------------- variants
# W is the drawing's width in px. Type sizes are chosen so that no word
# renders below 13 px at a 390 px phone (phone, shown at 328 px) or a 1440 px
# window (wide, shown at 1268 px). Medium fills the widths in between.

VARIANTS = {
    "phone": dict(W=340, M=0, layout="columns", title=16, lh=21, word=14, label=14, tag=14,
                  pad=12, gap_loop=40, gap_parts=24, row_gap=36),
    "medium": dict(W=760, M=0, layout="rows", title=16, lh=21, word=13, label=11, tag=12,
                   pad=12, gap_loop=40, gap_parts=24, row_gap=64),
    "wide": dict(W=1080, M=32, layout="rows", title=17, lh=23, word=14, label=12, tag=13,
                 pad=16, gap_loop=56, gap_parts=40, row_gap=72),
}
TRACK = 0.12   # mono uppercase labels: letter-spacing in em


# ---------------------------------------------------------------- drawing kit

class Face:
    def __init__(self, key):
        file, self.family, self.weight = FACES[key]
        self.path = FONT_DIR / file
        tt = TTFont(self.path)
        self.cmap = tt.getBestCmap()
        self.hmtx = tt["hmtx"]
        self.upem = tt["head"].unitsPerEm
        self.cap = tt["OS/2"].sCapHeight / self.upem
        self.used = set()

    def width(self, s, size, track=0.0):
        self.used.update(s)
        units = sum(self.hmtx[self.cmap.get(ord(c), self.cmap[ord("?")])][0] for c in s)
        return units * size / self.upem + track * size * max(len(s) - 1, 0)

    def font_face(self):
        font = TTFont(self.path)
        opts = subset.Options()
        opts.flavor = "woff2"
        opts.name_IDs = ["*"]           # keep the licence and copyright names
        opts.notdef_outline = True
        sub = subset.Subsetter(opts)
        sub.populate(text="".join(sorted(self.used | {" "})))
        sub.subset(font)
        buf = io.BytesIO()
        font.flavor = "woff2"
        font.save(buf)
        data = base64.b64encode(buf.getvalue()).decode("ascii")
        return (f'@font-face{{font-family:"{self.family}";font-weight:{self.weight};'
                f'src:url(data:font/woff2;base64,{data}) format("woff2")}}')


class Drawing:
    def __init__(self, v):
        self.v = v
        self.W = v["W"]
        self.faces = {k: Face(k) for k in FACES}
        self.parts = []

    # -- text
    def style(self, role):
        v = self.v
        return {
            "title": ("medium", v["title"], 0.0, FG0, v["lh"]),
            "word": ("sans", v["word"], 0.0, FG1, round(v["word"] * 1.4)),
            "quiet": ("sans", v["word"], 0.0, FG2, round(v["word"] * 1.4)),
            "label": ("mono", v["label"], TRACK, FG1, round(v["label"] * 1.6)),
            "num": ("mono", v["label"], TRACK, FG3, round(v["label"] * 1.6)),
            "tag": ("mono", v["tag"], 0.02, FG1, round(v["tag"] * 1.5)),
        }[role]

    def measure(self, s, role):
        face, size, track, _, _ = self.style(role)
        return self.faces[face].width(s, size, track)

    def wrap(self, s, role, maxw):
        lines, cur = [], ""
        for word in s.split(" "):
            trial = f"{cur} {word}".strip()
            if cur and self.measure(trial, role) > maxw:
                lines.append(cur)
                cur = word
            else:
                cur = trial
        lines.append(cur)
        return lines

    def baseline(self, top, role):
        face, size, _, _, lh = self.style(role)
        return top + (lh + self.faces[face].cap * size) / 2

    def text(self, x, top, s, role, anchor="start", fill=None):
        """One line of text whose line box starts at `top`. Returns its width."""
        face, size, track, colour, _ = self.style(role)
        f = self.faces[face]
        w = f.width(s, size, track)
        ls = f' letter-spacing="{track * size:.2f}"' if track else ""
        a = "" if anchor == "start" else f' text-anchor="{anchor}"'
        self.parts.append(
            f'<text x="{x:.1f}" y="{self.baseline(top, role):.1f}" font-family="{f.family}" '
            f'font-weight="{f.weight}" font-size="{size}"{ls} fill="{fill or colour}"{a}>'
            f'{html.escape(s)}</text>')
        return w

    def lines(self, x, top, lines, role, fill=None):
        lh = self.style(role)[4]
        for i, s in enumerate(lines):
            self.text(x, top + i * lh, s, role, fill=fill)
        return len(lines) * lh

    # -- shapes
    def card(self, x, y, w, h):
        self.parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
                          f'fill="{PANEL}" stroke="{EDGE}" stroke-opacity="0.16"/>')

    def mark(self, cx, cy, state, r=5):
        if state == "works":
            self.parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{FG0}"/>')
        elif state == "partly":
            self.parts.append(
                f'<path d="M{cx:.1f} {cy - r:.1f}A{r} {r} 0 0 0 {cx:.1f} {cy + r:.1f}Z" fill="{FG0}"/>'
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r - 0.6}" fill="none" stroke="{FG0}" stroke-width="1.2"/>')
        else:
            self.parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r - 0.6}" fill="none" '
                              f'stroke="{FG2}" stroke-width="1.2"/>')

    def mark_word(self, x, top, state):
        """Glyph plus its word, as the page's marks read. Returns the width."""
        role = "word" if state != "not" else "quiet"
        lh = self.style(role)[4]
        self.mark(x + 5, top + lh / 2, state)
        return 18 + self.text(x + 18, top, MARK_WORD[state], role)

    def tag_lines(self, s, maxw=None):
        if maxw is None or self.measure(s, "tag") + 14 <= maxw:
            return [s]
        return self.wrap(s, "tag", maxw - 14)

    def tag_size(self, s, maxw=None):
        lines = self.tag_lines(s, maxw)
        return max(self.measure(t, "tag") for t in lines) + 14, len(lines) * self.style("tag")[4] + 4

    def tag(self, x, top, s, maxw=None):
        """A rung tag: mono text in a hairline box, wrapped if it is wider
        than maxw. Returns (width, height)."""
        w, h = self.tag_size(s, maxw)
        self.parts.append(f'<rect x="{x:.1f}" y="{top:.1f}" width="{w:.1f}" height="{h}" fill="none" '
                          f'stroke="{EDGE}" stroke-opacity="0.32"/>')
        self.lines(x + 7, top + 2, self.tag_lines(s, maxw), "tag")
        return w, h

    def arrow(self, *pts, label=None):
        d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        self.parts.append(f'<polyline points="{d}" fill="none" stroke="{LINE}" stroke-width="1.5" '
                          f'stroke-linejoin="round" marker-end="url(#head)"/>')

    def label(self, x, top, head, desc, maxw):
        """A row heading: mono uppercase head, then a plain description,
        on one line if it fits and on two if not. Returns its height."""
        hw = self.text(x, top, head.upper(), "label")
        if not desc:
            return self.style("label")[4]
        gap = 12
        if hw + gap + self.measure(desc, "quiet") <= maxw:
            off = (self.style("label")[4] - self.style("quiet")[4]) / 2
            self.text(x + hw + gap, top + off, desc, "quiet")
            return max(self.style("label")[4], self.style("quiet")[4])
        below = self.wrap(desc, "quiet", maxw)
        return self.style("label")[4] + 2 + self.lines(x, top + self.style("label")[4] + 2, below, "quiet")

    def legend(self, top, with_tag=False):
        """The page's key, in one line or more: the three marks, and the rung tag."""
        items = [(s, None) for s in ("works", "partly", "not")]
        if with_tag:
            items.append(("tag", "the rung that builds it"))
        x, y, row_h = 0.0, top, self.style("word")[4] + 6
        for kind, words in items:
            if kind == "tag":
                w = self.measure("rung 3", "tag") + 14 + 10 + self.measure(words, "quiet")
            else:
                w = 18 + self.measure(MARK_WORD[kind], "word")
            if x and x + w > self.W:
                x, y = 0.0, y + row_h
            if kind == "tag":
                tw, th = self.tag(x, y + (row_h - 6 - self.style("tag")[4] - 4) / 2 + 3, "rung 3")
                self.text(x + tw + 10, y + 3, words, "quiet")
            else:
                self.mark_word(x, y + 3, kind)
            x += w + 28
        return y + row_h - top

    # -- output
    def svg(self, height, title, desc):
        v = self.v
        M, W = v["M"], self.W
        fonts = "".join(self.faces[k].font_face() for k in FACES if self.faces[k].used)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W + 2 * M} {height + 2 * M:.0f}" '
            f'width="{W + 2 * M}" height="{height + 2 * M:.0f}" role="img" aria-labelledby="t d">\n'
            f'<title id="t">{html.escape(title)}</title>\n<desc id="d">{html.escape(desc)}</desc>\n'
            f'<style>{fonts}</style>\n'
            f'<defs><marker id="head" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" '
            f'markerHeight="9" markerUnits="userSpaceOnUse" orient="auto">'
            f'<path d="M0,1 L10,5 L0,9 Z" fill="{LINE}"/></marker></defs>\n'
            f'<rect width="100%" height="100%" fill="{FIELD}"/>\n'
            f'<g transform="translate({M} {M})">\n' + "\n".join(self.parts) + "\n</g>\n</svg>\n")


# ---------------------------------------------------------------- the loop

LOOP_TITLE = "The loop"
LOOP_DESC = ("The eight steps in one loop. Perception, steps 1 to 4: see the room (works today), "
             "spot people and things, follow each person, understand what each needs (each partly "
             "built). Light, steps 5 to 8: plan the light, change the lights (partly built), check "
             "the result (not built yet), learn from you (partly built). Then back to step 1, the "
             "camera seeing the room in its new light.")


def loop_card(d, x, y, w, h, step):
    n, name, state = step
    p = d.v["pad"]
    d.card(x, y, w, h)
    top = y + p
    d.text(x + p, top, n, "num")
    top += d.style("num")[4] + 4
    top += d.lines(x + p, top, d.wrap(name, "title", w - 2 * p), "title")
    d.mark_word(x + p, y + h - p - d.style("word")[4], state)


def loop_card_height(d, w):
    p = d.v["pad"]
    most = max(len(d.wrap(name, "title", w - 2 * p)) for _, name, _ in STEPS)
    return p + d.style("num")[4] + 4 + most * d.style("title")[4] + 12 + d.style("word")[4] + p


def draw_loop(v):
    d = Drawing(v)
    W, gap, rg = d.W, v["gap_loop"], v["row_gap"]
    if v["layout"] == "rows":
        cw = (W - 3 * gap) / 4
        ch = loop_card_height(d, cw)
        y = d.label(0, 0, "Perception", "steps 1 to 4: who is where, and what each person needs", W) + 16
        y1, y2 = y, y + ch + rg
        xs = [i * (cw + gap) for i in range(4)]
        for i in range(4):
            loop_card(d, xs[i], y1, cw, ch, STEPS[i])
            loop_card(d, xs[3 - i], y2, cw, ch, STEPS[4 + i])
        for i in range(3):   # along the top, then back along the bottom
            d.arrow((xs[i] + cw + 8, y1 + ch / 2), (xs[i + 1] - 8, y1 + ch / 2))
            d.arrow((xs[3 - i] - 8, y2 + ch / 2), (xs[2 - i] + cw + 8, y2 + ch / 2))
        right, left = xs[3] + cw / 2, xs[0] + cw / 2
        d.arrow((right, y1 + ch + 8), (right, y2 - 8))
        d.arrow((left, y2 - 8), (left, y1 + ch + 8))
        d.text(left + 14, y1 + ch + rg / 2 - d.style("quiet")[4] / 2, "back to step 1", "quiet")
        y = y2 + ch + 16
        y += d.label(0, y, "Light", "steps 5 to 8: give each person that light, check it, learn", W)
    else:
        cw = (W - gap) / 2
        ch = loop_card_height(d, cw)
        top = d.style("label")[4] + 10
        d.label(0, 0, "Perception", None, cw)
        d.label(cw + gap, 0, "Light", None, cw)
        ys = [top + r * (ch + rg) for r in range(4)]
        xl, xr = 0, cw + gap
        for r in range(4):
            loop_card(d, xl, ys[r], cw, ch, STEPS[r])
            loop_card(d, xr, ys[r], cw, ch, STEPS[7 - r])
        for r in range(3):   # down the left, then up the right
            d.arrow((xl + cw / 2, ys[r] + ch + 8), (xl + cw / 2, ys[r + 1] - 8))
            d.arrow((xr + cw / 2, ys[r + 1] - 8), (xr + cw / 2, ys[r] + ch + 8))
        d.arrow((xl + cw + 6, ys[3] + ch / 2), (xr - 6, ys[3] + ch / 2))
        d.arrow((xr - 6, ys[0] + ch / 2), (xl + cw + 6, ys[0] + ch / 2))
        y = ys[3] + ch
    y += 28
    y += d.legend(y)
    return d.svg(y, LOOP_TITLE, LOOP_DESC)


# ---------------------------------------------------------------- the parts

PARTS_TITLE = "The parts"
PARTS_DESC = ("The parts that run the loop, each with its mark and the rung that builds it. "
              "Perception, left to right: sense, detect and align, tracks, person bundles, need. "
              "Person state for each person goes to the coordinator. Light, left to right: measure "
              "light, light model, coordinator, actuation, verify. Underneath, the record: record "
              "and replay, a small gold set, correction attribution.")


def parts_card_rows(d, w, part):
    """Box card for the wide and medium drawings: name with its mark at the
    top right, the rung tag under the name. Returns its height."""
    p = d.v["pad"]
    name_lines = d.wrap(part[0], "title", w - 2 * p - 18)
    return p + len(name_lines) * d.style("title")[4] + 10 + d.tag_size(part[2], w - 2 * p)[1] + p


def draw_parts_card_rows(d, x, y, w, h, part):
    name, state, rung = part
    p = d.v["pad"]
    d.card(x, y, w, h)
    lines = d.wrap(name, "title", w - 2 * p - 18)
    d.lines(x + p, y + p, lines, "title")
    d.mark(x + w - p - 5, y + p + d.style("title")[4] / 2, state)
    d.tag(x + p, y + h - p - d.tag_size(rung, w - 2 * p)[1], rung, w - 2 * p)


def parts_row(d, y, parts, gap):
    n = len(parts)
    cw = (d.W - (n - 1) * gap) / n
    ch = max(parts_card_rows(d, cw, part) for part in parts)
    xs = [i * (cw + gap) for i in range(n)]
    for x, part in zip(xs, parts):
        draw_parts_card_rows(d, x, y, cw, ch, part)
    return xs, cw, ch


def draw_parts(v):
    d = Drawing(v)
    W, gap, rg = d.W, v["gap_parts"], v["row_gap"]
    if v["layout"] == "rows":
        y = d.label(0, 0, "Perception", "who is where, and what each person needs", W) + 14
        xs, cw, ch = parts_row(d, y, PERCEPTION, gap)
        for i in range(4):
            d.arrow((xs[i] + cw + 6, y + ch / 2), (xs[i + 1] - 6, y + ch / 2))
        need_x, coord_x = xs[4] + cw / 2, xs[2] + cw / 2
        bend = y + ch + 30
        y = bend + 26
        y += d.label(0, y, "Light", "measure, predict, choose, set, check", coord_x - 24) + 14
        d.arrow((need_x, bend - 30 + 6), (need_x, bend), (coord_x, bend), (coord_x, y - 6))
        d.text(coord_x + 14, bend - 6 - d.style("quiet")[4], "person state, for each person", "quiet")
        xs, cw, ch = parts_row(d, y, LIGHT, gap)
        for i in range(4):
            d.arrow((xs[i] + cw + 6, y + ch / 2), (xs[i + 1] - 6, y + ch / 2))
        y += ch + 36
        y += d.label(0, y, "Underneath", "the record the rungs are tested and replayed on", W) + 14
        _, _, ch = parts_row(d, y, RECORD, gap)
        y += ch
    else:
        lane = W - 10                   # the person-state line runs down the right edge
        cw = W - 34
        p = v["pad"]

        def row_card(y, part):
            name, state, rung = part
            tw = d.measure(rung, "tag") + 14
            room = cw - 2 * p - 18 - 12 - tw
            one_line = d.measure(name, "title") <= room
            h = p + d.style("title")[4] + p if one_line else p + d.style("title")[4] + 8 + d.style("tag")[4] + 4 + p
            d.card(0, y, cw, h)
            d.mark(p + 5, y + p + d.style("title")[4] / 2, state)
            d.text(p + 18, y + p, name, "title")
            if one_line:
                d.tag(cw - p - tw, y + p + (d.style("title")[4] - d.style("tag")[4] - 4) / 2, rung)
            else:
                d.tag(p + 18, y + p + d.style("title")[4] + 8, rung)
            return h

        def column(y, parts, arrows=True, step=22):
            tops, hs = [], []
            for i, part in enumerate(parts):
                tops.append(y)
                hs.append(row_card(y, part))
                y += hs[-1] + step
                if arrows and i < len(parts) - 1:
                    d.arrow((cw / 2, y - step + 4), (cw / 2, y - 4))
            return tops, hs, y - step

        y = d.label(0, 0, "Perception", "who is where, and what each person needs", W) + 12
        tops, hs, y = column(y, PERCEPTION)
        need_mid = tops[4] + hs[4] / 2
        y += 12
        y += d.lines(0, y, d.wrap("Person state, for each person, goes to the coordinator.",
                                  "quiet", cw), "quiet") + 20
        y += d.label(0, y, "Light", "measure, predict, choose, set, check", cw) + 12
        tops, hs, y = column(y, LIGHT)
        coord_mid = tops[2] + hs[2] / 2
        d.arrow((cw + 4, need_mid), (lane, need_mid), (lane, coord_mid), (cw + 6, coord_mid))
        y += 30
        y += d.label(0, y, "Underneath", "the record the rungs are tested and replayed on", W) + 12
        _, _, y = column(y, RECORD, arrows=False, step=10)
    y += 28
    y += d.legend(y, with_tag=True)
    return d.svg(y, PARTS_TITLE, PARTS_DESC)


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=pathlib.Path, default=OUT_DIR)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for name, draw in (("loop", draw_loop), ("parts", draw_parts)):
        for key, v in VARIANTS.items():
            path = args.out / f"software-{name}-{key}.svg"
            svg = draw(v)
            path.write_text(svg, encoding="utf-8", newline="\n")
            size = svg.split('viewBox="0 0 ', 1)[1].split('"', 1)[0].replace(" ", " x ")
            print(f"{path.name}  {size} px  {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
