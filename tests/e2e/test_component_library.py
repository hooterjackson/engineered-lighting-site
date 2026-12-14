"""The component library section: docs/component-library/ and its assets.

The first half needs no browser: the file manifest, the generated tokens, the
planned captures, the fixed anchors every page promises, the custom properties
its usage blocks name, the mocked demos, and the privacy rules for a public
page about a private home. The second half loads the built pages: they load
cleanly at a phone and a desktop width, their deep links land, their images
load, the demos keep their commit rules, and nothing leaves the site.
"""
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[2]
DOCS = REPO / "docs"
SECTION = DOCS / "component-library"
ASSETS = DOCS / "assets" / "component-library"
SITE = REPO / "site"
TOOLS = REPO / "tools" / "component-library"

VERSION = "Library 2026.12.12 · revision 7"
ORDER = ["anatomy", "states", "behaviour", "motion", "copy", "accessibility", "usage", "changes"]
GROUPS = {
    "Foundations": ["foundations"],
    "Controls": ["button", "segmented", "switch", "slider", "choices", "text-field"],
    "Feedback and navigation": ["status", "notices", "navigation"],
    "Scan and graph": ["scan-label", "scan-aim", "scan-sensing", "scan-camera", "graph"],
    "Fixture controls": ["scan-fixture", "el1-fixture", "hue-scan-fixture"],
    "Tray and details": ["tray", "view-menu", "rows", "fixture-row", "detail", "device-blocks", "chat"],
    "Composed": ["composed"],
}
COMPONENTS = [slug for slugs in GROUPS.values() for slug in slugs]
PAGES = ["index"] + COMPONENTS + ["tokens", "changelog"]
DEMOS = {"slider", "switch", "segmented", "button", "choices", "text-field", "receipt", "pulse", "markers"}
EXPLORATIONS = {"el1-fixture", "hue-scan-fixture"}

DEMO_PAGES = {"button": ["button"], "segmented": ["segmented"], "switch": ["switch"], "slider": ["slider"],
              "choices": ["choices"], "text-field": ["text-field"], "status": ["receipt"],
              "scan-sensing": ["markers", "pulse"]}
SENDING = "Sending…"


def url(slug):
    return "/component-library/" if slug == "index" else "/component-library/%s/" % slug


def anchors(slug):
    return [a for a in ORDER if not (slug == "composed" and a == "usage")]


# The privacy rules for a public page about a private home. The generic rules are
# here. The rules that would have to spell out private names (people, places, and the
# names of the owner's private tools and records) are not kept in this repository:
# CL_PRIVATE_RULES names a JSON file of them, or holds that JSON itself (a CI secret),
# {"rules": [{"kind", "pattern", "binary", "catches": [samples]}]}. Without it they are
# skipped, and test_private_rules_catch_their_samples says so.
FORBIDDEN = [
    ("user path", r"(?i)[A-Za-z]:[\\/]+Users[\\/]"), ("user path", r"/Users/"), ("user path", r"/home/[a-z][a-z0-9_-]*/"),
    ("user path", r"(?i)AppData[\\/]"), ("user path", r"(?i)%USERPROFILE%"),
    ("local host", r"(?i)localhost"), ("local host", r"127\.0\.0\.1"), ("local host", r"\b0\.0\.0\.0\b"),
    ("local host", r"\[::1\]"),
    ("port URL", r"https?://[^/\s\"'<>]+:\d{2,5}"),
    ("tailnet", r"\b100\.\d{1,3}\.\d{1,3}\.\d{1,3}\b"), ("tailnet", r"(?i)\.ts\.net\b"), ("tailnet", r"(?i)tailnet"),
    ("HA entity id", r"\b(?:light|switch|sensor|binary_sensor|select|input_[a-z]+|number|scene|script|automation|camera"
                     r"|media_player|climate|cover|fan|lock|button|device_tracker|person|zone|remote|siren|vacuum"
                     r"|update|event|text|timer|counter|group|alarm_control_panel|weather)\.[a-z0-9]+_[a-z0-9_]+"),
    ("HA entity id", r"\b(?:binary_sensor|input_(?:boolean|number|select|text|datetime|button)|media_player"
                     r"|device_tracker|alarm_control_panel)\.[a-z0-9_]+"),
    ("HA device id", r"(?<![0-9A-Fa-f])[0-9a-f]{32}(?![0-9A-Fa-f])"),
    ("HA URL", r"(?i)homeassistant\.local"), ("HA URL", r"(?i)nabu\.casa"), ("HA URL", r":8123\b"),
    ("HA URL", r"/api/(?:states|services|events|websocket|config)\b"), ("HA URL", r"/lovelace\b"),
    ("HA URL", r"/auth/token\b"),
    ("token", r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"), ("token", r"\bBearer\s+[A-Za-z0-9._~+/-]{16,}"),
    ("credential", r"(?i)\b(?:api[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret|auth[_-]?token"
                   r"|password|passwd)\b\s*[\"']?\s*[:=]\s*[\"']?[A-Za-z0-9]"),
    ("token", r"\bgh[pousr]_[A-Za-z0-9]{20,}"), ("token", r"\bsk-[A-Za-z0-9_-]{20,}"),
    ("key", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    ("claude.ai link", r"(?i)claude\.ai"),
    ("private log", r"Traceback \(most recent call last\)"),
    ("worktree path", r"(?i)worktrees?\b"),
]
# Images and fonts are read as Latin-1; only patterns long and specific enough
# never to turn up by chance in compressed bytes apply to them.
BINARY_SAFE = {"local host", "port URL", "claude.ai link", "key", "private log", "HA URL", "worktree path"}
BAD_NAMES = re.compile(r"(?i)\.(?:log|bak|tmp|tar|tgz|gz|zip|7z|rar|sqlite|db|har|ply|glb|psd)$|backup|^\.env|credentials")


def load_private_rules():
    """The rules kept outside the repository: [(kind, pattern, binary, samples)], or [] when
    CL_PRIVATE_RULES is not set."""
    given = os.environ.get("CL_PRIVATE_RULES", "").strip()
    if not given:
        return []
    data = json.loads(given if given.startswith("{") else pathlib.Path(given).read_text(encoding="utf-8"))
    return [(r["kind"], r["pattern"], bool(r.get("binary")), list(r.get("catches", []))) for r in data["rules"]]


PRIVATE_RULES = load_private_rules()
TEXT = {".md", ".py", ".json", ".css", ".js", ".html", ".txt", ".svg", ".xml", ".yml", ".csv", ""}
# The placeholder make_placeholders.py draws: a 1 px edge round a flat ground.
PLACEHOLDER_GROUND, PLACEHOLDER_EDGE = (15, 13, 11), (40, 38, 34)


def section_files():
    for root in (SECTION, ASSETS):
        yield from (p for p in sorted(root.rglob("*")) if p.is_file())


def source(slug):
    return (SECTION / (slug + ".md")).read_text(encoding="utf-8")


def captures():
    return json.loads((ASSETS / "captures.json").read_text(encoding="utf-8"))


def webp_size(path):
    data = path.read_bytes()[:32]
    assert data[:4] == b"RIFF" and data[8:12] == b"WEBP", "%s is not a WebP" % path.name
    kind = data[12:16]
    if kind == b"VP8L":
        bits = int.from_bytes(data[21:25], "little")
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if kind == b"VP8 ":
        return int.from_bytes(data[26:28], "little") & 0x3FFF, int.from_bytes(data[28:30], "little") & 0x3FFF
    if kind == b"VP8X":
        return int.from_bytes(data[24:27], "little") + 1, int.from_bytes(data[27:30], "little") + 1
    raise AssertionError("%s: unknown WebP chunk %r" % (path.name, kind))


def webp_chunks(blob):
    out, at = [], 12
    while at + 8 <= len(blob):
        size = int.from_bytes(blob[at + 4:at + 8], "little")
        out.append(blob[at:at + 4])
        at += 8 + size + (size & 1)
    return out


def is_placeholder(path):
    """True for the tile make_placeholders.py draws: a 1 px edge round a flat ground."""
    from PIL import Image
    with Image.open(path) as im:
        im = im.convert("RGB")
        w, h = im.size
        grid = [im.getpixel((2 + x * (w - 4) // 24, 2 + y * (h - 4) // 24)) for x in range(24) for y in range(24)]
        flat = sum(1 for p in grid if p == PLACEHOLDER_GROUND) / len(grid)
        return im.getpixel((0, 0)) == PLACEHOLDER_EDGE and im.getpixel((w - 1, h - 1)) == PLACEHOLDER_EDGE and flat > 0.9


def scan(label, text, binary=False):
    hits = []
    for kind, pattern in FORBIDDEN:
        if binary and kind not in BINARY_SAFE:
            continue
        m = re.search(pattern, text)
        if m:
            hits.append("%s: %s /%s/ matched %r" % (label, kind, pattern, m.group(0)))
    for kind, pattern, binary_safe, _ in PRIVATE_RULES:
        if binary and not binary_safe:
            continue
        if re.search(pattern, text):
            hits.append("%s: %s (a private rule)" % (label, kind))
    return hits


# ---------------------------------------------------------------- data

def test_manifest_matches_the_files_exactly():
    manifest = json.loads((ASSETS / "manifest.json").read_text(encoding="utf-8"))
    listed = {f["path"]: f for f in manifest["files"]}
    on_disk = {p.relative_to(DOCS).as_posix(): p for p in section_files() if p.name != "manifest.json"
               or p.parent != ASSETS}
    assert sorted(listed) == sorted(on_disk), "manifest.json and the files differ: run build_manifest.py"
    assert manifest["count"] == len(listed)
    for rel, entry in listed.items():
        blob = on_disk[rel].read_bytes()
        assert len(blob) == entry["bytes"], rel
        assert hashlib.sha256(blob).hexdigest() == entry["sha256"], rel
        assert entry["origin"] in {"authored", "generated", "capture", "font", "placeholder"}, rel


def test_generated_files_are_current():
    for tool in ("build_tokens.py", "build_manifest.py"):
        result = subprocess.run([sys.executable, str(TOOLS / tool), "check"],
                                capture_output=True, text=True, cwd=str(REPO))
        assert result.returncode == 0, tool + ": " + result.stdout + result.stderr


def test_public_tokens_hold_only_names_values_types_and_uses():
    data = json.loads((ASSETS / "tokens.json").read_text(encoding="utf-8"))
    assert set(data) == {"name", "library", "date", "about", "groups"}
    names = set()
    for group in data["groups"]:
        assert set(group) == {"id", "title", "description", "tokens"}
        for tok in group["tokens"]:
            assert set(tok) == {"name", "type", "value", "description"}, tok["name"]
            assert tok["name"] not in names, "duplicate token %s" % tok["name"]
            names.add(tok["name"])
    css = (ASSETS / "tokens.css").read_text(encoding="utf-8")
    md = source("tokens")
    for name in names:
        anchor = "den-" + "-".join(re.sub(r"(?<=[a-z0-9])([A-Z])", r"-\1", p).lower() for p in name.split("."))
        assert 'id="%s"' % anchor in md, "no anchor for %s" % name
    assert css.count("--den-") > 200


def test_captures_are_planned_drawn_and_used_once():
    entries = captures()
    keys = [(c["slug"], c["name"]) for c in entries]
    assert len(keys) == len(set(keys)), "a capture is listed twice"
    by_slug = {}
    for c in entries:
        assert set(c) == {"slug", "name", "file", "board", "section", "alt", "width", "height", "status"}
        assert c["file"] == "assets/component-library/captures/%s/%s.webp" % (c["slug"], c["name"])
        assert c["slug"] in COMPONENTS, c["slug"]
        assert c["alt"] and len(c["alt"]) > 20, c["file"]
        assert c["status"] in {"placeholder", "captured"}, c["file"]
        path = DOCS / c["file"]
        assert path.is_file(), c["file"]
        assert webp_size(path) == (c["width"], c["height"]), c["file"]
        by_slug.setdefault(c["slug"], []).append(c)
    stray = sorted(p.relative_to(DOCS).as_posix() for p in (ASSETS / "captures").rglob("*")
                   if p.is_file() and p.relative_to(DOCS).as_posix() not in {c["file"] for c in entries})
    assert not stray, "captures not in captures.json: %s" % stray
    for slug in COMPONENTS:
        mine = by_slug.get(slug, [])
        assert 2 <= len(mine) <= 6, "%s plans %d captures" % (slug, len(mine))
        text = source(slug)
        used = re.findall(r"\]\(\.\./(assets/component-library/captures/[^)]+)\)", text)
        assert sorted(used) == sorted(c["file"] for c in mine), slug
        for c in mine:
            assert "![%s](../%s)" % (c["alt"], c["file"]) in text, "%s: alt text differs" % c["file"]


def test_pages_keep_their_fixed_anchors():
    for slug in COMPONENTS:
        text = source(slug)
        assert len(re.findall(r"^# ", text, re.M)) == 1, slug
        assert '<p class="cl-version">%s</p>' % VERSION in text, slug
        ids = [i for i in re.findall(r"^## .*\{ #([a-z0-9-]+) \}$", text, re.M) if i in ORDER]
        assert ids == [o for o in ORDER if o in ids], "%s: sections out of order" % slug
        required = [o for o in ORDER if o != "usage"] if slug == "composed" else ORDER
        assert set(required) <= set(ids), "%s lacks %s" % (slug, set(required) - set(ids))
    for slug in EXPLORATIONS:
        assert "exploration" in source(slug).split("## Anatomy")[0].lower(), slug


def test_nav_order_and_index_cover_every_slug():
    pages = (SECTION / ".pages").read_text(encoding="utf-8")
    order = re.findall(r"^\s*- ([a-z0-9-]+)\.md$", pages, re.M)
    assert order == PAGES
    for group in GROUPS:
        assert "  - %s:" % group in pages, group
    root = (DOCS / ".pages").read_text(encoding="utf-8").splitlines()
    entries = [l.strip() for l in root if l.strip().startswith("- ")]
    # Where the section sits in the notebook nav is the site shell's call (its own
    # tests own "..." and the tab order); the library only needs to be in it.
    assert "- component-library" in entries, "the library is in the site nav"
    index = source("index")
    for slug in COMPONENTS + ["tokens", "changelog"]:
        assert "](%s.md)" % slug in index, "the index does not link %s" % slug


def test_usage_blocks_name_real_custom_properties():
    css = (ASSETS / "tokens.css").read_text(encoding="utf-8")
    defined = set(re.findall(r"(--den-[a-z0-9-]+):", css))
    for p in sorted(SECTION.glob("*.md")):
        for name in set(re.findall(r"var\((--den-[a-z0-9-]+)", p.read_text(encoding="utf-8"))):
            assert name in defined, "%s uses %s, which tokens.css does not define" % (p.name, name)


def test_demos_are_known_mocked_and_have_a_fallback():
    seen = set()
    for slug in PAGES:
        text = source(slug)
        for block in re.findall(r'<div class="cl-demo" data-demo="[^"]+".*?</div>', text, re.S):
            name = re.search(r'data-demo="([^"]+)"', block).group(1)
            assert name in DEMOS, "%s: unknown demo %s" % (slug, name)
            assert 'class="cl-demo__fallback"' in block, name
            assert "Mocked: nothing leaves this page" in block, name
            seen.add(name)
    assert seen == DEMOS, "demos without a mount: %s" % (DEMOS - seen)


def test_captures_and_their_status_agree():
    """A capture marked captured is never still the placeholder tile, and a
    capture still marked placeholder is the tile (the manifest labels it so)."""
    pytest.importorskip("PIL")
    wrong = []
    for c in captures():
        tile = is_placeholder(DOCS / c["file"])
        if c["status"] == "captured" and tile:
            wrong.append("%s is marked captured but is still the placeholder" % c["file"])
        if c["status"] == "placeholder" and not tile:
            wrong.append("%s is a real capture still marked placeholder" % c["file"])
    assert not wrong, wrong


def test_pulse_stills_are_listed_used_and_clean():
    """The pulse player's stills live in assets/component-library/pulse/: each one the
    sensing page names exists, each file there is named, the manifest calls them captures,
    and each is a plain WebP the privacy scan below reads like any other image."""
    folder = ASSETS / "pulse"
    on_disk = sorted(p.name for p in folder.glob("*") if p.is_file()) if folder.is_dir() else []
    text = source("scan-sensing")
    named = []
    for attr in ("data-frames", "data-still"):
        for value in re.findall(r'data-demo="pulse"[^>]*?%s="([^"]*)"' % attr, text):
            named += [v.strip() for v in value.split(",") if v.strip()]
    for ref in named:
        assert ref.startswith("../../assets/component-library/pulse/"), ref
    assert sorted({r.rsplit("/", 1)[1] for r in named}) == on_disk, "pulse stills and the page disagree"
    manifest = {f["path"]: f for f in json.loads((ASSETS / "manifest.json").read_text(encoding="utf-8"))["files"]}
    for name in on_disk:
        entry = manifest.get("assets/component-library/pulse/" + name)
        assert entry and entry["origin"] == "capture", name
        assert name.endswith(".webp") and not BAD_NAMES.search(name), name
        webp_size(folder / name)


def test_redaction_notes_name_planned_captures():
    """tools/component-library/redact.json says what each capture must mask before it is taken."""
    notes = json.loads((TOOLS / "redact.json").read_text(encoding="utf-8"))
    planned = {c["slug"] + "/" + c["name"] for c in captures()}
    assert set(notes["kinds"]) == {"scan", "person", "camera picture", "entity ids"}
    for key, kinds in notes["captures"].items():
        assert key in planned, "redact.json names %s, which captures.json does not plan" % key
        assert kinds and set(kinds) <= set(notes["kinds"]), key
    for c in captures():
        if c["slug"] in ("device-blocks", "detail"):
            assert "entity ids" in notes["captures"].get(c["slug"] + "/" + c["name"], []), c["file"]


def test_privacy_patterns_catch_what_they_should():
    samples = {"C:\\Users\\someone\\x": "user path", "/Users/someone/x": "user path",
               "http://localhost:8000/": "local host", "http://example.test:8080/": "port URL",
               "100.101.102.103": "tailnet", "box.tail1234.ts.net": "tailnet",
               "light.example_lamp": "HA entity id", "binary_sensor.example": "HA entity id",
               "https://claude.ai/x": "claude.ai link", "a/worktrees/b": "worktree path"}
    for text, kind in samples.items():
        assert any(k == kind and re.search(p, text) for k, p in FORBIDDEN), "no %s pattern catches %r" % (kind, text)
    for text in ("light, then a lamp", "a sensor reading", "Studio"):
        assert not scan("sample", text), text


def test_private_rules_catch_their_samples():
    """The rules kept outside the repository load, compile, and each catches its own samples.
    Failures name the kind only, never the pattern or the sample."""
    if not PRIVATE_RULES:
        pytest.skip("CL_PRIVATE_RULES is not set: the rules that name private things are not applied")
    for kind, pattern, _, samples in PRIVATE_RULES:
        rx = re.compile(pattern)
        assert samples, "a private %s rule has no sample" % kind
        assert all(rx.search(s) for s in samples), "a private %s rule misses one of its samples" % kind
    assert not scan("sample", "Victoria Den: light, then a lamp, then the sofa at 10:31"), "a rule fires on plain words"


def test_nothing_private_is_published():
    """Every file of the section, in docs/ and in the built site: text against
    every rule, images and fonts against the rules that cannot fire by chance,
    file names, image metadata, and the section's search index entries."""
    roots = [SECTION, ASSETS, SITE / "component-library", SITE / "assets" / "component-library"]
    files = [p for root in roots if root.is_dir() for p in sorted(root.rglob("*")) if p.is_file()]
    for single in (DOCS / "js" / "component-library.js", DOCS / "stylesheets" / "component-library.css",
                   DOCS / "stylesheets" / "component-library-demos.css", SITE / "js" / "component-library.js",
                   SITE / "stylesheets" / "component-library.css", SITE / "stylesheets" / "component-library-demos.css"):
        if single.is_file():
            files.append(single)
    files += sorted(p for p in TOOLS.glob("*") if p.is_file())
    hits = []
    for path in files:
        rel = path.relative_to(REPO).as_posix()
        hits += scan("file name", rel.split("/", 1)[1])
        if BAD_NAMES.search(path.name):
            hits.append("%s: a log, archive, backup, scan or prototype file" % rel)
        blob = path.read_bytes()
        if path.suffix in TEXT or path.name.startswith("."):
            hits += scan(rel, blob.decode("utf-8", errors="ignore"))
            continue
        hits += scan(rel, blob.decode("latin-1"), binary=True)
        if path.suffix == ".webp":
            meta = [c for c in webp_chunks(blob) if c in (b"EXIF", b"XMP ")]
            if meta:
                hits.append("%s carries %s metadata" % (rel, meta))
    index = SITE / "search" / "search_index.json"
    if index.is_file():
        for doc in json.loads(index.read_text(encoding="utf-8"))["docs"]:
            if doc["location"].startswith("component-library/"):
                hits += scan("search index " + doc["location"], doc["title"] + "\n" + doc["text"])
    assert not hits, "\n".join(hits[:30])


@pytest.mark.skipif(not (SITE / "component-library" / "index.html").exists(), reason="run mkdocs build first")
def test_built_pages_keep_their_anchors():
    for slug in COMPONENTS:
        html = (SITE / "component-library" / slug / "index.html").read_text(encoding="utf-8")
        for anchor in anchors(slug):
            assert 'id="%s"' % anchor in html, "%s lost #%s" % (slug, anchor)


# ---------------------------------------------------------------- browser

def _collect(page):
    """Console errors, page errors, failed or 4xx/5xx responses, and every URL requested."""
    seen = {"errors": [], "bad": [], "requests": []}
    # A demo that cannot start leaves its fallback and says so with console.warn.
    page.on("console", lambda m: seen["errors"].append(m.text) if m.type == "error" or (
        m.type == "warning" and m.text.startswith("component-library demo")) else None)
    page.on("pageerror", lambda e: seen["errors"].append(str(e)))
    page.on("request", lambda r: seen["requests"].append(r.url))
    page.on("response", lambda r: seen["bad"].append("%d %s" % (r.status, r.url)) if r.status >= 400 else None)
    # Leaving a page cancels its in-flight fetches (the search index, a demo's data).
    # A cancel is not a missing file, and 4xx/5xx responses are still caught above.
    page.on("requestfailed", lambda r: seen["bad"].append("failed %s" % r.url)
            if r.failure != "net::ERR_ABORTED" else None)
    return seen


def _size(page, width):
    page.set_viewport_size({"width": width, "height": 844 if width < 500 else 900})


SNAP = """name => {
  const d = document.querySelector('.cl-demo[data-demo="' + name + '"]');
  const ins = [...d.querySelectorAll('.dl-line__in:not(.dl-out)')].map(i => ({
    words: (i.querySelector('.dl-line__words') || {}).textContent || null,
    check: !!i.querySelector('.dl-line__slot .dl-check-draw'),
    action: (i.querySelector('.dl-inline') || {}).textContent || null,
  }));
  const said = d.querySelector('[data-announcer="polite"]');
  return {line: ins[0] || null, said: said ? said.textContent : null};
}"""
SAID = """([name, text]) => {
  const s = document.querySelector('.cl-demo[data-demo="' + name + '"] [data-announcer="polite"]');
  return s && s.textContent === text;
}"""
WORDS = """([name, pattern]) => {
  const w = document.querySelector('.cl-demo[data-demo="' + name + '"] .dl-line__in:not(.dl-out) .dl-line__words');
  return !!w && new RegExp(pattern).test(w.textContent);
}"""
UNDO_OFFERED = """name => {
  const i = document.querySelector('.cl-demo[data-demo="' + name + '"] .dl-line__in:not(.dl-out)');
  return !!i && /^Confirmed/.test((i.querySelector('.dl-line__words') || {}).textContent || '')
    && (i.querySelector('.dl-inline') || {}).textContent === 'Undo';
}"""
TRACK = """sel => {
  const t = document.querySelector(sel);
  t.scrollIntoView({block: 'center'});
  const r = t.getBoundingClientRect();
  return {left: r.left, width: r.width, cy: r.top + r.height / 2, grip: window.innerWidth < 760 ? 20 : 16};
}"""
MOUNTS = "ds => ds.map(d => [d.dataset.demo, d.dataset.state || '', d.hasAttribute('data-frames')])"


def _snap(page, name):
    return page.evaluate(SNAP, name)


def _words(page, name):
    line = _snap(page, name)["line"]
    return line["words"] if line else None


def _wait_said(page, name, text, timeout=5000):
    page.wait_for_function(SAID, arg=[name, text], timeout=timeout)


def _wait_words(page, name, pattern, timeout=5000):
    """The status line swaps its words over 120 ms, so later lines are waited for."""
    page.wait_for_function(WORDS, arg=[name, pattern], timeout=timeout)


def _x(track, fraction):
    """The pointer x that puts the grip at this fraction of the track."""
    return track["left"] + 2 + track["grip"] / 2 + fraction * (track["width"] - 4 - track["grip"])


def test_section_pages_fit_phone_and_desktop(page):
    seen = _collect(page)
    for width in (390, 1280):
        _size(page, width)
        for slug in PAGES:
            page.goto(url(slug))
            assert page.locator("article h1").count() == 1, url(slug)
            overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            assert overflow <= 1, "%s at %dpx scrolls sideways by %dpx" % (url(slug), width, overflow)
            for name, state, frames in page.eval_on_selector_all(".cl-demo[data-demo]", MOUNTS):
                if name != "pulse" or frames:   # the pulse keeps its fallback until it has stills
                    assert state == "ready", "%s: the %s demo did not mount" % (url(slug), name)
    assert seen["errors"] == [], seen["errors"]
    allowed = _outside_allowed()
    assert [b for b in seen["bad"] if not allowed(b.split(" ", 1)[1])] == [], seen["bad"]


DEEP_LINK = """id => {
  const el = document.getElementById(id);
  if (!el) return null;
  const header = document.querySelector('.md-header');
  const max = document.documentElement.scrollHeight - window.innerHeight;
  return {tag: el.tagName, top: el.getBoundingClientRect().top,
          margin: parseFloat(getComputedStyle(el).scrollMarginTop) || 0,
          header: header ? header.getBoundingClientRect().bottom : 0,
          atEnd: window.scrollY >= max - 1, height: window.innerHeight};
}"""


@pytest.mark.parametrize("width", [1280, 390])
def test_deep_links_land_on_their_heading(page, width):
    """/component-library/<slug>/#states and friends: the id is the section's h2,
    and a fresh load scrolls it to the top, clear of the header (or as far as
    the page goes, for a last section shorter than the window). The phone pass
    samples #states and #changes on every page."""
    seen = _collect(page)
    _size(page, width)
    for slug in COMPONENTS:
        for anchor in anchors(slug) if width > 500 else ["states", "changes"]:
            page.goto("about:blank")   # a fresh load each time, not a hash change on the open page
            page.goto(url(slug) + "#" + anchor)
            page.evaluate("document.fonts.ready.then(() => true)")
            page.wait_for_timeout(100)
            r = page.evaluate(DEEP_LINK, anchor)
            assert r and r["tag"] == "H2", "%s#%s is not a section heading" % (slug, anchor)
            on_top = abs(r["top"] - r["margin"]) <= 3
            at_end = r["atEnd"] and r["header"] - 1 <= r["top"] < r["height"] - 20
            assert on_top or at_end, "%s#%s at %dpx lands at %.0f px" % (slug, anchor, width, r["top"])
            assert r["top"] >= r["header"] - 1, "%s#%s is under the header" % (slug, anchor)
    assert seen["errors"] == [], seen["errors"]


def test_token_deep_links_land_in_view(page):
    data = json.loads((ASSETS / "tokens.json").read_text(encoding="utf-8"))
    _size(page, 1280)
    for group in data["groups"]:
        name = group["tokens"][-1]["name"]
        anchor = "den-" + "-".join(re.sub(r"(?<=[a-z0-9])([A-Z])", r"-\1", p).lower() for p in name.split("."))
        page.goto("about:blank")
        page.goto("/component-library/tokens/#" + anchor)
        box = page.evaluate("""id => { const el = document.getElementById(id); if (!el) return null;
            const b = el.getBoundingClientRect();
            return {top: b.top, bottom: b.bottom, header: document.querySelector('.md-header').getBoundingClientRect().bottom,
                    height: window.innerHeight}; }""", anchor)
        assert box, "no row for %s" % name
        assert box["top"] >= box["header"] - 1 and box["bottom"] <= box["height"], "%s lands out of view" % name


IMAGES = """async () => {
  const list = [...document.images];
  list.forEach(i => { i.loading = 'eager'; });
  await Promise.all(list.map(i => i.complete && i.naturalWidth ? null
    : new Promise(r => { i.onload = i.onerror = r; setTimeout(r, 8000); })));
  const GROUND = [15, 13, 11], EDGE = [40, 38, 34];
  const eq = (a, b) => a[0] === b[0] && a[1] === b[1] && a[2] === b[2];
  return list.map(i => {
    const u = new URL(i.currentSrc || i.src);
    let placeholder = null;
    if (i.naturalWidth && u.pathname.includes('/assets/component-library/captures/')) {
      const c = document.createElement('canvas');
      c.width = i.naturalWidth; c.height = i.naturalHeight;
      const g = c.getContext('2d', {willReadFrequently: true});
      g.drawImage(i, 0, 0);
      const px = (x, y) => Array.from(g.getImageData(x, y, 1, 1).data.slice(0, 3));
      let flat = 0;
      for (let y = 0; y < 24; y++) for (let x = 0; x < 24; x++)
        if (eq(px(2 + Math.floor(x * (c.width - 4) / 24), 2 + Math.floor(y * (c.height - 4) / 24)), GROUND)) flat++;
      placeholder = eq(px(0, 0), EDGE) && eq(px(c.width - 1, c.height - 1), EDGE) && flat / 576 > 0.9;
    }
    return {path: u.pathname, width: i.naturalWidth, height: i.naturalHeight, alt: i.getAttribute('alt'),
            article: !!i.closest('article'), placeholder};
  });
}"""


def _page_images(page):
    by_file = {c["file"]: c for c in captures()}
    _size(page, 1280)
    for slug in PAGES:
        page.goto(url(slug))
        for img in page.evaluate(IMAGES):
            m = re.search(r"/(assets/component-library/captures/.+)$", img["path"])
            yield slug, img, (by_file.get(m.group(1)) if m else None), (m.group(1) if m else None)


def test_every_image_loads(page):
    seen = _collect(page)
    shown = []
    for slug, img, entry, rel in _page_images(page):
        assert img["width"] > 0, "%s: %s did not load" % (slug, img["path"])
        if img["article"]:
            assert (img["alt"] or "").strip(), "%s: %s has no alt text" % (slug, img["path"])
        if rel:
            assert entry, "%s shows %s, which captures.json does not plan" % (slug, rel)
            assert entry["slug"] == slug, "%s shows %s's capture %s" % (slug, entry["slug"], rel)
            assert (img["width"], img["height"]) == (entry["width"], entry["height"]), rel
            shown.append(rel)
    assert sorted(shown) == sorted(c["file"] for c in captures()), "every planned capture is shown once"
    allowed = _outside_allowed()
    assert seen["errors"] == [], seen["errors"]
    assert [b for b in seen["bad"] if not allowed(b.split(" ", 1)[1])] == [], seen["bad"]


@pytest.mark.skipif(not any(c["status"] == "captured" for c in captures()),
                    reason="every capture is still a placeholder")
def test_no_page_shows_a_placeholder_for_a_captured_image(page):
    for slug, img, entry, rel in _page_images(page):
        if entry and entry["status"] == "captured":
            assert not img["placeholder"], "%s: %s is marked captured but is still the placeholder" % (slug, rel)


@pytest.mark.parametrize("width", [1280, 390])
def test_slider_commits_on_release_cancels_on_escape_and_commits_keys(page, width):
    seen = _collect(page)
    _size(page, width)
    page.goto("/component-library/slider/")
    demo = '.cl-demo[data-demo="slider"]'
    assert page.get_attribute(demo, "data-state") == "ready"
    value = lambda: page.eval_on_selector(demo + " .dl-sl__input", "i => Number(i.value)")
    start = value()
    # A drag previews and sends nothing; the release sends; the mock confirms.
    track = page.evaluate(TRACK, demo + " .dl-sl")
    page.mouse.move(_x(track, (start - 1) / 99), track["cy"])
    page.mouse.down()
    for k in range(1, 7):
        page.mouse.move(_x(track, (start - 1) / 99 + k * 0.05), track["cy"])
    assert value() > start + 20, "the drag does not preview"
    assert _words(page, "slider") is None, "a drag sent before the release"
    page.mouse.up()
    assert _words(page, "slider") == SENDING, "the release did not send"
    committed = value()
    _wait_said(page, "slider", "Confirmed %d%%" % committed)
    _wait_words(page, "slider", r"^Confirmed \d\d:\d\d$")
    # Escape during a drag puts the confirmed value back and sends nothing.
    track = page.evaluate(TRACK, demo + " .dl-sl")
    page.mouse.move(_x(track, (committed - 1) / 99), track["cy"])
    page.mouse.down()
    page.mouse.move(_x(track, 0.15), track["cy"], steps=4)
    assert value() < committed - 10
    page.keyboard.press("Escape")
    _wait_said(page, "slider", "Cancelled, nothing sent")
    assert value() == committed
    page.mouse.up()
    page.wait_for_timeout(150)
    assert _words(page, "slider") != SENDING, "a cancelled drag sent on release"
    assert value() == committed
    # A key previews at once; its release sends.
    page.focus(demo + " .dl-sl__input")
    page.keyboard.down("ArrowLeft")
    assert value() == committed - 1
    assert _words(page, "slider") != SENDING, "a held key sent before key up"
    page.keyboard.up("ArrowLeft")
    _wait_words(page, "slider", "^" + SENDING + "$", timeout=500)   # key up sends
    _wait_said(page, "slider", "Confirmed %d%%" % (committed - 1))
    page.keyboard.press("Shift+ArrowRight")
    _wait_said(page, "slider", "Confirmed %d%%" % (committed + 9))
    assert seen["errors"] == [], seen["errors"]


@pytest.mark.parametrize("width", [1280, 390])
def test_switch_shows_pending_then_confirmed(page, width):
    seen = _collect(page)
    _size(page, width)
    page.goto("/component-library/switch/")
    switch = '.cl-demo[data-demo="switch"] .dl-switch:not(.dl-switch--virtual)'
    state = lambda: page.eval_on_selector(switch, "b => [b.getAttribute('aria-checked'), b.dataset.confirmed]")
    page.click(switch)
    assert state() == ["true", "off"], "the knob asks at once; the track waits for the room"
    assert _words(page, "switch") == "Turning on\u2026"
    page.wait_for_function("sel => { const b = document.querySelector(sel); "
                           "return b.hasAttribute('data-glyph') && b.dataset.confirmed === 'off'; }",
                           arg=switch, timeout=3000)
    page.wait_for_function("sel => document.querySelector(sel).dataset.confirmed === 'on'", arg=switch, timeout=5000)
    _wait_words(page, "switch", r"^Confirmed \d\d:\d\d$")
    snap = _snap(page, "switch")
    assert re.match(r"^Confirmed \d\d:\d\d$", snap["line"]["words"]) and snap["line"]["check"], snap
    assert re.match(r"^Rear right on, confirmed \d\d:\d\d\.$", snap["said"]), snap["said"]
    assert seen["errors"] == [], seen["errors"]


@pytest.mark.parametrize("width", [1280, 390])
def test_receipt_undo_restores(page, width):
    seen = _collect(page)
    _size(page, width)
    page.goto("/component-library/status/")
    demo = '.cl-demo[data-demo="receipt"]'
    value = lambda: page.eval_on_selector(demo + " .dl-sl__input", "i => Number(i.value)")
    before = value()
    track = page.evaluate(TRACK, demo + " .dl-sl")
    page.mouse.move(_x(track, (before - 1) / 99), track["cy"])
    page.mouse.down()
    page.mouse.move(_x(track, 0.75), track["cy"], steps=4)
    page.mouse.up()
    assert value() != before
    assert _words(page, "receipt") == SENDING
    page.wait_for_function(UNDO_OFFERED, arg="receipt", timeout=5000)
    _wait_words(page, "receipt", r"^Confirmed \d\d:\d\d$")
    page.click(demo + " .dl-inline")
    _wait_said(page, "receipt", "Restored %d%%" % before)
    _wait_words(page, "receipt", r"^Restored \d\d:\d\d$")
    assert value() == before
    snap = _snap(page, "receipt")
    assert re.match(r"^Restored \d\d:\d\d$", snap["line"]["words"]) and not snap["line"]["action"], snap
    assert seen["errors"] == [], seen["errors"]


def _frame(i):
    hue = ["#2497ff", "#3da8ff", "#ff8924", "#ffe3a0"][i]
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="320" height="200"><rect width="320" height="200"/>'
            '<circle cx="160" cy="100" r="%d" fill="none" stroke="%s" stroke-width="6"/></svg>' % (30 + i * 20, hue))


def _pulse_page(page):
    """Open the sensing page with stills in the pulse player: the published ones
    once they exist, until then four test frames served only to this browser."""
    published = re.search(r'data-demo="pulse"[^>]*data-frames=', page.request.get("/component-library/scan-sensing/").text())
    if not published:
        page.route("**/component-library/scan-sensing/cl-test-f*.svg", lambda route: route.fulfill(
            content_type="image/svg+xml", body=_frame(int(re.search(r"cl-test-f(\d)\.svg$", route.request.url).group(1)))))

        def mount_stills(route):
            response = route.fetch()
            route.fulfill(response=response, body=response.text().replace(
                'data-demo="pulse"', 'data-demo="pulse" data-frames="cl-test-f0.svg,cl-test-f1.svg,cl-test-f2.svg,'
                'cl-test-f3.svg" data-times="0,300,600,900" data-end="1200" data-still="cl-test-f2.svg"'))
        page.route("**/component-library/scan-sensing/", mount_stills)
    page.goto("/component-library/scan-sensing/")
    demo = '.cl-demo[data-demo="pulse"]'
    frames = [f.strip() for f in page.get_attribute(demo, "data-frames").split(",")]
    return page.get_attribute(demo, "data-still") or frames[len(frames) // 2]


@pytest.mark.parametrize("motion", ["reduce", "no-preference"])
def test_reduced_motion_shows_one_pulse_still(page, motion):
    seen = _collect(page)
    page.emulate_media(reduced_motion=motion)
    _size(page, 1280)
    still = _pulse_page(page)
    demo = '.cl-demo[data-demo="pulse"]'
    assert page.get_attribute(demo, "data-state") == "ready"
    page.locator(demo + " .dl-player").scroll_into_view_if_needed()
    box = page.locator(demo + " .dl-player").bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    shown = []
    for _ in range(30):
        shown.append(page.eval_on_selector_all(demo + " .dl-player img.is-shown", "els => els.map(i => i.getAttribute('src'))"))
        page.wait_for_timeout(50)
    page.focus(demo + " .dl-player")
    page.keyboard.press("Enter")
    for _ in range(20):
        shown.append(page.eval_on_selector_all(demo + " .dl-player img.is-shown", "els => els.map(i => i.getAttribute('src'))"))
        page.wait_for_timeout(50)
    if motion == "reduce":
        assert all(s == [still] for s in shown), "reduced motion must hold one still: %s" % shown
    else:
        assert len({src for s in shown for src in s}) >= 3, "hover should step through the stills"
    assert seen["errors"] == [], seen["errors"]


def test_demos_fall_back_without_javascript(context, base_url):
    ctx = context.browser.new_context(java_script_enabled=False, base_url=base_url)
    p = ctx.new_page()
    for slug, names in DEMO_PAGES.items():
        p.goto(url(slug))
        for name in names:
            demo = p.locator('.cl-demo[data-demo="%s"]' % name)
            assert demo.locator(".cl-demo__fallback").is_visible(), "%s: no fallback sentence" % name
            assert demo.locator(".cl-demo__note").text_content() == "Mocked: nothing leaves this page"
            assert demo.locator(".dl-stage").count() == 0
    ctx.close()


def _outside_allowed():
    """The site-wide stylesheet imports IBM Plex from Google Fonts on every
    Material page. That import is not the section's; while extra.css makes it,
    it (and the font files it names) are the only outside requests allowed."""
    css = (DOCS / "stylesheets" / "extra.css").read_text(encoding="utf-8")
    imports = re.findall(r"@import\s+url\([\"']?(https://[^\"')]+)[\"']?\)", css)
    fonts = any(u.startswith("https://fonts.googleapis.com/") for u in imports)
    return lambda u: u in imports or (fonts and u.startswith("https://fonts.gstatic.com/"))


def test_every_request_stays_on_the_site(page, base_url):
    seen = _collect(page)
    _size(page, 1280)
    for slug in PAGES:
        page.goto(url(slug), wait_until="networkidle")
        page.evaluate(IMAGES)
    page.goto("/component-library/switch/")
    page.click('.cl-demo[data-demo="switch"] .dl-switch:not(.dl-switch--virtual)')
    page.wait_for_timeout(900)
    allowed = _outside_allowed()
    outside = sorted({u for u in seen["requests"]
                      if not u.startswith(base_url + "/") and not u.startswith(("data:", "blob:")) and not allowed(u)})
    assert outside == [], "requests leave the site: %s" % outside


def test_pages_work_with_the_internet_refused(page, base_url):
    seen = _collect(page)
    refused = []

    def refuse(route):
        refused.append(route.request.url)
        route.abort()
    page.route(lambda u: not u.startswith(base_url + "/"), refuse)
    _size(page, 1280)
    for slug in PAGES:
        page.goto(url(slug))
        for name, state, frames in page.eval_on_selector_all(".cl-demo[data-demo]", MOUNTS):
            if name != "pulse" or frames:
                assert state == "ready", "%s: the %s demo did not mount offline" % (slug, name)
    page.goto("/component-library/switch/")
    switch = '.cl-demo[data-demo="switch"] .dl-switch:not(.dl-switch--virtual)'
    page.click(switch)
    page.wait_for_function("sel => document.querySelector(sel).dataset.confirmed === 'on'", arg=switch, timeout=5000)
    allowed = _outside_allowed()
    assert all(allowed(u) for u in refused), "outside requests: %s" % sorted(set(refused))
    # The refused font import is the only thing that may complain.
    assert [e for e in seen["errors"] if "net::ERR_FAILED" not in e] == [], seen["errors"]
