"""The four-page front: Home, Vision, Hardware and Software (docs/index.html,
docs/{vision,hardware,software}/index.html, shared assets in docs/assets/site/).

These are standalone static pages, so the checks here are the ones Material
used to give for free: they load cleanly at every width, with and without
reduced motion, and they keep their honesty and privacy rules.
"""
import json
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
SITE = ROOT / "site"
SITE_ASSETS = DOCS / "assets" / "site"
SCREENS = ROOT / "test-artifacts" / "screens"

WIDTHS = (390, 768, 1440, 1920)
NAV = ["Vision", "Hardware", "Software"]
MARKS = {"Works today", "Partly built", "Not built yet"}
# (name, path, current nav tab, how to tell the page has finished building)
PAGES = (
    ("home", "/", None, "home"),
    ("vision", "/vision/", "Vision", None),
    ("hardware", "/hardware/", "Hardware", '#pcbx[data-state="ready"]'),
    ("software", "/software/", "Software", None),
)


def _collect_errors(page):
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    return errors


def _wait_built(page, ready):
    if ready == "home":
        # With the opening on, its hint reads "Scroll" once the room scan is in;
        # Skip intro then lands on the overview. Either way the wordmark ends up
        # drawn and shown in its slot above the three doors.
        if page.evaluate("document.documentElement.dataset.intro === 'on'"):
            page.wait_for_function(
                "document.querySelector('.opening__hint').textContent === 'Scroll'", timeout=60000)
            page.locator(".skip-pill").click()
            page.wait_for_function("Math.abs(document.getElementById('den').getBoundingClientRect().top) < 2")
        page.wait_for_function(
            "document.querySelector('.wordmark path') && document.querySelector('.wordmark').style.opacity === '1'",
            timeout=30000)
    elif ready:
        page.wait_for_selector(ready, timeout=20000)


@pytest.mark.parametrize("motion", ["no-preference", "reduce"])
@pytest.mark.parametrize("name,path,current,ready", PAGES, ids=[p[0] for p in PAGES])
def test_front_page_loads_cleanly_at_every_width(page, name, path, current, ready, motion):
    SCREENS.mkdir(parents=True, exist_ok=True)
    page.emulate_media(reduced_motion=motion)
    errors = _collect_errors(page)
    for width in WIDTHS:
        page.set_viewport_size({"width": width, "height": 900 if width > 400 else 844})
        page.goto(path)
        _wait_built(page, ready)
        assert page.locator("h1").count() == 1, f"{path}: one h1 per page"
        nav = page.locator('nav[aria-label="Site"] a')
        assert nav.all_text_contents() == NAV, f"{path}: nav order"
        on = page.locator('nav[aria-label="Site"] a[aria-current="page"]')
        assert on.all_text_contents() == ([current] if current else []), f"{path}: current tab"
        overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        assert overflow <= 1, f"{path} at {width}px: page scrolls sideways by {overflow}px"
        page.wait_for_timeout(250)
        page.screenshot(path=str(SCREENS / f"front-{name}-{width}-{motion}.png"))
    assert errors == [], f"{path} ({motion}): console errors {errors}"


def test_notebook_chapter_urls_are_intact(page):
    chapters = sorted(p.stem for p in DOCS.glob("*.md"))
    assert "index" not in chapters, "docs/index.md would collide with the front page"
    for slug in chapters:
        res = page.request.get(f"/{slug}/")
        assert res.status == 200, f"/{slug}/ is gone"
        assert 'class="md-content"' in res.text(), f"/{slug}/ is no longer a Material page"
    notebook = page.request.get("/notebook/").text()
    for slug in chapters:
        if slug != "notebook":
            assert f'href="../{slug}/"' in notebook, f"/notebook/ no longer lists {slug}"


# ---------------------------------------------------------------- Home

def test_home_skips_the_opening_for_intro_0_and_reduced_motion(page):
    page.goto("/?intro=0")
    assert page.evaluate("document.documentElement.dataset.intro") == "off"
    assert not page.locator("#opening").is_visible()
    page.emulate_media(reduced_motion="reduce")
    page.goto("/")
    assert page.evaluate("document.documentElement.dataset.intro") == "off"
    assert not page.locator("#opening").is_visible()


def test_home_deep_link_lands_on_the_den(page):
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto("/#den")
    page.wait_for_function("Math.abs(document.getElementById('den').getBoundingClientRect().top) < 2",
                           timeout=20000)


def test_home_doors(page):
    page.goto("/?intro=0")
    doors = page.locator("#doors > a.door")
    assert doors.count() == 3
    assert [doors.nth(i).get_attribute("href") for i in range(3)] == ["vision/", "hardware/", "software/"]
    assert page.locator("#doors .door__label").all_text_contents() == NAV
    # Each door is a name, a headline, one sentence and its button: no extras.
    for i in range(3):
        door = doors.nth(i)
        assert door.locator(".door__headline").count() == 1 and door.locator(".door__desc").count() == 1
        assert door.locator(".door__open").count() == 1
    assert page.locator(".door__path, .door__facts").count() == 0


def test_home_is_the_doors_and_nothing_else(page):
    # The overview is the wordmark and the three doors on black, then the footer:
    # no section after the doors, and no den scene behind them.
    page.goto("/?intro=0")
    assert page.locator("#overview > section").count() == 1
    assert page.locator("#overview > section").first.get_attribute("id") == "den"
    assert page.locator("canvas").count() == 0, "nothing draws behind the doors"
    assert page.locator("#idea, .hud, .den__scene").count() == 0


def test_home_shows_the_load_error_copy_when_scans_are_unpublished(page):
    manifest = json.loads((SITE_ASSETS / "large-assets.json").read_text(encoding="utf-8"))
    for c in manifest["clouds"].values():
        c["present"] = False
    page.route("**/assets/site/large-assets.json",
               lambda route: route.fulfill(status=200, content_type="application/json", body=json.dumps(manifest)))
    requested = []
    page.on("request", lambda r: requested.append(r.url) if r.url.endswith(".bin") else None)
    errors = _collect_errors(page)
    page.goto("/")
    page.wait_for_function(
        "document.querySelector('.opening__hint').textContent === 'Scan unavailable · scroll for the overview'",
        timeout=20000)
    assert requested == [], f"unpublished scans were requested: {requested}"
    assert errors == []


# ---------------------------------------------------------------- Vision

def test_vision_films_load_lazily(page):
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto("/vision/")
    films = page.locator("video[data-film]")
    assert films.count() == 4
    assert all(films.nth(i).get_attribute("preload") in ("none", "auto") for i in range(4))
    page.wait_for_function("document.querySelector('video[data-film=carpet]').getAttribute('src')")
    assert page.locator('video[data-film="wood"]').get_attribute("src") is None, "far film loaded early"
    page.locator("#film-wood").scroll_into_view_if_needed()
    page.wait_for_function("document.querySelector('video[data-film=wood]').getAttribute('src')")


def test_vision_reduced_motion_never_autoplays(page):
    page.emulate_media(reduced_motion="reduce")
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto("/vision/")
    page.wait_for_timeout(1200)
    assert page.evaluate("[...document.querySelectorAll('video[data-film]')].every(v => v.paused)")


def test_vision_sweep_flips_text_on_lit_fields(page):
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto("/vision/")
    page.evaluate("window.scrollTo(0, document.getElementById('flows').getBoundingClientRect().top + scrollY - 60)")
    page.wait_for_function("document.querySelectorAll('[data-lit]').length > 0", timeout=5000)
    nested = page.evaluate("[...document.querySelectorAll('[data-lit]')].filter(el => el.parentElement.closest('[data-lit]')).length")
    assert nested == 0, "an element and its ancestor were both inverted"
    pre = page.evaluate("[...document.querySelectorAll('[data-lit] pre')].map(p => p.style.filter)")
    assert all("invert" in f for f in pre), "code blocks must cancel the flip and stay dark"


# ---------------------------------------------------------------- Hardware

def test_hardware_opens_into_the_pcb_explorer(page):
    # /hardware/ hosts the explorer itself: its first screen is the board view,
    # with the Hardware tab lit and no legacy LIGHT viewer.
    page.set_viewport_size({"width": 1440, "height": 900})
    errors = _collect_errors(page)
    page.goto("/hardware/")
    page.wait_for_selector('#pcbx[data-state="ready"]', timeout=20000)
    assert page.locator("#el-pcb").count() == 0
    assert page.locator('nav[aria-label="Site"] a[aria-current="page"]').all_text_contents() == ["Hardware"]
    assert page.locator(".pcbx-board").count() >= 5, "the board catalog is filled"
    assert page.locator('[data-pcbx="canvas"] svg').count() >= 1
    assert page.locator(".pcbx-app").bounding_box()["y"] < 900, "the explorer starts on the first screen"
    # The explorer's hash links work here as on its own page.
    page.goto("/hardware/#board=z7-pentagon&rev=r1")
    page.wait_for_function(
        "document.querySelector('[data-pcbx=\"board-title\"]').textContent.includes('pentagon')", timeout=20000)
    assert errors == []


def test_pcb_explorer_deep_links_still_work(page):
    page.goto("/pcb-explorer/#board=z7-pentagon&rev=r1&side=F")
    page.wait_for_selector('#pcbx[data-state="ready"]', timeout=20000)
    page.wait_for_function(
        "document.querySelector('[data-pcbx=\"board-title\"]').textContent.includes('pentagon')", timeout=20000)


def _pcbx_hooks(html):
    app = re.search(r'<div class="pcbx-app" hidden>(.*?)\n  </div>\n', html, re.S)
    assert app, "no .pcbx-app block"
    return re.findall(r'data-pcbx="([a-z-]+)"', app.group(1))


def test_hardware_keeps_the_explorer_markup():
    # Hardware repeats the explorer page's app skeleton; explorer.js finds its
    # parts by data-pcbx, so the two must carry the same hooks in the same order.
    hardware = (DOCS / "hardware" / "index.html").read_text(encoding="utf-8")
    explorer = (DOCS / "pcb-explorer" / "index.html").read_text(encoding="utf-8")
    assert _pcbx_hooks(hardware) == _pcbx_hooks(explorer)
    for page_html in (hardware, explorer):
        assert 'id="pcbx" data-manifest="../assets/pcb-explorer/manifest.json"' in page_html


def test_hardware_links_every_chapter(page):
    page.goto("/hardware/")
    hrefs = page.eval_on_selector_all("#docs .runbook", "els => els.map(a => a.href)")
    for href in hrefs:
        assert page.request.get(href).status == 200, href
    linked = {h.rstrip("/").rsplit("/", 1)[-1] for h in hrefs}
    chapters = {p.stem for p in DOCS.glob("*.md")}
    assert chapters <= linked, f"Hardware does not link {sorted(chapters - linked)}"


# ---------------------------------------------------------------- Software

REPOS = [
    "https://github.com/hooterjackson/HomeApp",
    "https://github.com/hooterjackson/engineered-lighting-card",
    "https://github.com/hooterjackson/gimbal-bench",
    "https://github.com/hooterjackson/engineered-lighting-site",
]


def test_software_keeps_its_honesty_rules(page):
    page.goto("/software/")
    assert page.locator("main section.sw-sec").first.get_attribute("id") == "today", \
        "Running today must come first after the introduction"
    assert page.eval_on_selector_all(".repos a", "els => els.map(a => a.href)") == REPOS
    assert "Private" in page.locator(".repos li").nth(2).text_content()
    marks = set(page.locator(".mark").all_text_contents())
    assert marks <= MARKS, f"unexpected status words: {marks - MARKS}"
    assert page.locator(".step .mark").all_text_contents() == [
        "Works today"] + ["Partly built"] * 5 + ["Not built yet", "Partly built"]
    assert page.locator('[data-privacy="private"] img').count() == 0, "private drawing published"
    assert page.locator('a[href*="/software/architecture"]').count() == 0, "architecture page is not hosted"
    # One way to the design system, near the top: inside the introduction.
    ds = page.locator('.sw-intro a[href="../component-library/"]')
    assert ds.count() == 1
    assert page.request.get(ds.evaluate("a => a.href")).status == 200
    img = ds.locator("img")
    img.evaluate("img => img.complete || new Promise(r => img.onload = img.onerror = r)")
    assert img.evaluate("img => img.naturalWidth") > 0
    drawings = page.locator(".diagram img")
    assert drawings.count() >= 1
    for i in range(drawings.count()):
        drawings.nth(i).scroll_into_view_if_needed()
        drawings.nth(i).evaluate("img => img.complete || new Promise(r => img.onload = img.onerror = r)")
        assert drawings.nth(i).evaluate("img => img.naturalWidth") > 0, "a published drawing is missing"


# ---------------------------------------------------------------- navigation

def test_notebook_pages_share_the_front_nav(page):
    # Every Material page carries the front pages' three words as tabs, each
    # linking to its front page, with the page's own tab active.
    for path, active in (("/notebook/", "Hardware"), ("/03-build-the-gimbal/", "Hardware"),
                         ("/10-the-flex-circuits/", "Hardware"), ("/component-library/", "Software")):
        page.goto(path)
        tabs = page.locator(".md-tabs__link")
        assert [t.strip() for t in tabs.all_text_contents()] == NAV, path
        hrefs = [tabs.nth(i).evaluate("a => new URL(a.href).pathname") for i in range(3)]
        assert hrefs == ["/vision/", "/hardware/", "/software/"], path
        on = page.locator(".md-tabs__item--active .md-tabs__link")
        assert [t.strip() for t in on.all_text_contents()] == [active], path


def test_front_pages_link_back_home():
    # The wordmark goes Home: every front page's back link and Material's logo.
    for d in ("vision", "hardware", "software"):
        html = (DOCS / d / "index.html").read_text(encoding="utf-8")
        assert '<a href="../#den" class="back-link">' in html, d


# ---------------------------------------------------------------- guards

def test_front_pages_have_no_placeholders():
    front = [DOCS / "index.html"] + [DOCS / d / "index.html" for d in ("vision", "hardware", "software")]
    for p in front:
        text = p.read_text(encoding="utf-8")
        assert "data-slot" not in text, f"{p}: an empty image slot"
        words = re.sub(r"<[^>]+>", " ", text)  # visible copy, not attributes such as an input's placeholder
        # "Still to come" is honest status copy; a picture "to come" is a placeholder.
        assert not re.search(r"\b(screenshot|image|photo|picture|drawing|video)s? to come\b|coming soon|lorem ipsum",
                             words, re.I), f"{p}: placeholder copy"


def test_no_prototype_files_or_private_links_ship():
    assert SITE.is_dir()
    shipped = [p for p in SITE.rglob("*") if p.is_file()]
    bad = [p for p in shipped if p.name.endswith(".dc.html") or p.name in ("support.js", "image-slot.js")]
    assert bad == [], f"design prototypes in the build: {bad}"
    front = [SITE / "index.html"] + [SITE / d / "index.html" for d in ("vision", "hardware", "software")]
    front += [p for p in (SITE / "assets" / "site").rglob("*") if p.suffix in (".html", ".js", ".css", ".json")]
    for p in front:
        text = p.read_text(encoding="utf-8", errors="ignore")
        assert "claude.ai" not in text, f"{p} links claude.ai"
        # The owner's rule: the apartment's place name never appears on the site.
        for place in ("Echo Park", "Los Angeles"):
            assert place not in text, f"{p} names {place}"


def test_large_asset_manifest_matches_the_files():
    manifest = json.loads((SITE_ASSETS / "large-assets.json").read_text(encoding="utf-8"))
    entries = [(c["present"], part["path"], part["bytes"])
               for c in manifest["clouds"].values() for part in c["parts"]]
    assert "den" not in manifest, "the den scan is not published"
    for film in manifest["films"]:
        entries += [(film["present"], film["video"], None), (film["present"], film["poster"], None)]
    for present, rel, size in entries:
        f = SITE_ASSETS / rel
        assert f.exists() == present, f"{rel}: manifest says present={present}"
        if present and size is not None:
            assert f.stat().st_size == size, f"{rel}: {f.stat().st_size} bytes, manifest says {size}"
    # Every scan binary that ships is one the manifest lists.
    listed = {rel for _, rel, _ in entries}
    shipped = {p.relative_to(SITE_ASSETS).as_posix() for p in (SITE_ASSETS / "scans").rglob("*") if p.is_file()}
    assert shipped <= listed, f"unlisted scans ship: {sorted(shipped - listed)}"
    vision = (DOCS / "vision" / "index.html").read_text(encoding="utf-8")
    for film in manifest["films"]:
        assert f'"../assets/site/{film["video"]}"' in vision
