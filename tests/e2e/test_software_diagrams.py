"""The Software page's two drawings, drawn by tools/diagrams/software_diagrams.py.

Each drawing comes at three widths; the page's <picture> picks one. These
tests check that the right one loads, that its words are readable without
zooming on a 390 px phone and in a 1440 px window, and that the files carry
nothing private.
"""
import pathlib
import re

import pytest

DIAGRAMS = pathlib.Path(__file__).resolve().parents[2] / "docs" / "assets" / "site" / "diagrams"
NAMES = ("loop", "parts")
SVGS = sorted(DIAGRAMS.glob("software-*.svg"))
MIN_PX = 13


def smallest_font(svg_text):
    return min(float(s) for s in re.findall(r'font-size="([\d.]+)"', svg_text))


def view_width(svg_text):
    return float(re.search(r'viewBox="0 0 ([\d.]+) ', svg_text).group(1))


@pytest.mark.parametrize("width, variant", [(390, "phone"), (900, "medium"), (1440, "wide")])
def test_each_window_gets_its_own_drawing(page, width, variant):
    page.set_viewport_size({"width": width, "height": 900})
    page.goto("/software/")
    imgs = page.locator("figure.diagram picture img")
    assert imgs.count() == len(NAMES)
    for img, name in zip(imgs.all(), NAMES):
        img.scroll_into_view_if_needed()
        img.evaluate("img => img.complete || new Promise(r => img.onload = img.onerror = r)")
        shown = img.evaluate("""img => {
            const cs = getComputedStyle(img);
            return {src: img.currentSrc, natural: img.naturalWidth, alt: img.alt,
                    content: img.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight)};
        }""")
        assert shown["src"].endswith(f"/software-{name}-{variant}.svg"), shown["src"]
        assert shown["natural"] > 0, f"{name}: the drawing did not load"
        assert len(shown["alt"]) > 100, f"{name}: the alt text should carry what the drawing says"
        if variant != "medium":
            svg = (DIAGRAMS / f"software-{name}-{variant}.svg").read_text(encoding="utf-8")
            px = smallest_font(svg) * shown["content"] / view_width(svg)
            assert px >= MIN_PX, f"{name} at {width}: smallest words render at {px:.1f} px"


def test_open_full_size_links_work(page):
    page.goto("/software/")
    links = page.locator("figure.diagram figcaption a")
    assert links.all_text_contents() == ["Open full size"] * len(NAMES)
    for href in links.evaluate_all("els => els.map(a => a.href)"):
        assert href.endswith("-wide.svg")
        assert page.request.get(href).status == 200, href


def test_every_drawing_is_on_the_page_and_every_file_is_used():
    page_html = (DIAGRAMS.parents[2] / "software" / "index.html").read_text(encoding="utf-8")
    used = set(re.findall(r"assets/site/diagrams/([\w.-]+)", page_html))
    assert used == {p.name for p in DIAGRAMS.iterdir()}, "a drawing is missing or unused"


@pytest.mark.parametrize("svg", SVGS, ids=[p.name for p in SVGS])
def test_drawings_carry_nothing_private(svg):
    text = svg.read_text(encoding="utf-8")
    assert "<image" not in text, "no photos or scans in the drawings"
    urls = set(re.findall(r"https?://[^\s\"')]+", text))
    assert urls <= {"http://www.w3.org/2000/svg"}, f"outside links: {urls}"
    for place in ("Echo Park", "Los Angeles"):
        assert place not in text
    assert not re.search(r"\b\d{1,3}(\.\d{1,3}){3}\b", text), "an IP address"
    assert not re.search(r"\.ts\.net|\.local\b|tailscale|homeassistant", text, re.I), "a hostname"
    assert not re.search(r"\b(light|switch|sensor|binary_sensor|camera|media_player)\.[a-z0-9_]+", text), \
        "a Home Assistant entity id"
