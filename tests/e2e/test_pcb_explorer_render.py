"""Browser registration and resource behavior for CAD-rendered board faces."""

import json
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from playwright.sync_api import expect


PAGE = "/pcb-explorer/"
READY = '#pcbx[data-state="ready"]'
RENDERED = '#pcbx[data-view="rendered"]'
IMAGE = '.pcbx-render image[data-kind="fit"]:not([visibility="hidden"])'
MANIFEST = Path(__file__).resolve().parents[2] / "docs/assets/pcb-explorer/manifest.json"


def open_board(page, board="", rev="", face="F", view=""):
    address = PAGE
    if board:
        address += f"#board={board}&rev={rev}"
        if face == "B":
            address += "&side=back"
        if view:
            address += f"&view={view}"
    page.goto(address)
    page.wait_for_selector(READY)
    page.wait_for_function("window.elPcbExplorer.state().loaded")


def shown_image(page):
    page.wait_for_selector(RENDERED)
    image = page.locator(IMAGE)
    expect(image).to_have_count(1)
    expect(page.locator('[data-pcbx="render-caption"]')).to_contain_text("Rendered from CAD · not a photograph")
    return image


def resources(page):
    requests = []

    def record(request):
        path = urlsplit(request.url).path
        if "/renders/" in path and path.endswith((".avif", ".webp")):
            requests.append(path)

    page.on("request", record)
    return requests


# C12, pentagon and wrap emitter centres are spot-checked against IPC-D-356.
# The flex tail and ribbon are pinned native lands, and pan coordinates are from
# the Gerber and drilling receipts converted to y down about (50, 50).
@pytest.mark.parametrize(
    "board,rev,face,ref,x,y,both,open_hole",
    [
        ("c12", "light-v0.2", "F", "J1", 82.37, 125.25, False, False),
        ("c12", "light-v0.2", "B", "J8", 132.45, 102.475, False, False),
        ("z7-pentagon", "r1", "F", "J1", 148.4122, 102.4738, False, False),
        ("z7-pentagon", "r1", "B", "LED2", 163.2737, 115.1915, False, False),
        ("upper-flex", "w65-r1", "F", "J62", 143.64, 47.10, True, True),
        ("upper-flex", "w65-r1", "B", "J62", 143.64, 47.10, True, True),
        ("upper-flex", "v0.3", "F", "J62", 143.640107, 47.20, True, True),
        ("upper-flex", "v0.3", "B", "J100", 167.984278, 6.75, False, False),
        ("gimbal-flex", "v0.2", "F", "J1", 23.0, 20.95, False, False),
        ("radial-wrap", "r2", "F", "D877", 205.1710, 64.2036, False, False),
        ("radial-wrap", "r2", "B", "J100", 185.50, 31.75, False, False),
        ("pan-rotor", "r2", "F", "T10", 87.0, 50.0, False, False),
        ("pan-rotor", "r2", "B", "J2", 80.8, 55.625, False, False),
        ("pan-stator", "r2", "F", "J1", 58.125, 79.85, False, False),
        ("pan-stator", "r2", "F", "A1", 77.2, 55.1, True, True),
        ("pan-stator", "r2", "B", "A1", 77.2, 55.1, True, True),
        ("pan-stator", "r2", "B", "H1", 71.2132, 28.7868, True, True),
    ],
)
def test_rendered_landmark_registration(page, board, rev, face, ref, x, y, both, open_hole):
    open_board(page, board, rev, face)
    image = shown_image(page)
    expect(image).to_have_attribute("data-face", face)
    assert image.get_attribute("preserveAspectRatio") == "none"
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    revision = next(r for family in manifest["families"] for b in family["boards"] if b["id"] == board
                    for r in b["revisions"] if r["id"] == rev)
    render = revision["render"]["front" if face == "F" else "back"]
    assert [float(image.get_attribute(attr)) for attr in ("x", "y", "width", "height")] == render["box"]
    assert render["gate"]["maxResidualMm"] <= 0.10
    assert render["gate"]["maxResidualPx"] <= 0.50
    # Check the browser's raster element against its world transform, including the back mirror.
    assert image.evaluate("""image => {
        const e = window.elPcbExplorer;
        const b = image.getBBox(), r = image.getBoundingClientRect();
        const a = e.toScreen(b.x, b.y), z = e.toScreen(b.x + b.width, b.y + b.height);
        return Math.abs(r.left - Math.min(a.x, z.x)) <= 1 && Math.abs(r.right - Math.max(a.x, z.x)) <= 1
            && Math.abs(r.top - a.y) <= 1 && Math.abs(r.bottom - z.y) <= 1;
    }""")
    # Sample the actual displayed encoding. Pads and tracks land on board pixels,
    # while the centre of an open drill stays transparent. The ID-pass gate above
    # checks the pad centroid, since the lit colours vary with material and shadow.
    alpha, density = image.evaluate("""async (image, [x, y]) => {
        const raster = new Image();
        raster.src = image.href.baseVal;
        await raster.decode();
        const b = image.getBBox();
        const px = Math.floor((x - b.x) / b.width * raster.naturalWidth);
        const py = Math.floor((y - b.y) / b.height * raster.naturalHeight);
        const canvas = document.createElement('canvas');
        canvas.width = canvas.height = 1;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(raster, px, py, 1, 1, 0, 0, 1, 1);
        return [ctx.getImageData(0, 0, 1, 1).data[3], Math.min(raster.naturalWidth / b.width, raster.naturalHeight / b.height)];
    }""", [x, y])
    if open_hole:
        feature = page.evaluate("ref => window.elPcbExplorer.feature(ref)", ref)
        pad = min(feature["pads"], key=lambda p: (p["xy"][0] - x) ** 2 + (p["xy"][1] - y) ** 2)
        assert render["gate"]["holes"] > 0
        # Fit-tier antialiasing can cover drills smaller than two display pixels.
        if min(pad["drill"]) * density >= 2:
            assert alpha < 100
    else:
        assert alpha > 160

    page.evaluate("([x, y]) => window.elPcbExplorer.fit([x - 4, y - 4, 8, 8])", [x, y])
    page.evaluate("() => new Promise(resolve => requestAnimationFrame(resolve))")
    point = page.evaluate("([x, y]) => window.elPcbExplorer.toScreen(x, y)", [x, y])
    assert page.evaluate("([x, y]) => window.elPcbExplorer.hitTest(x, y, 0)", [x, y]) == ref
    page.mouse.move(point["x"], point["y"])
    hover = page.locator(f'.pcbx-mark.is-hover[data-id="{ref}"]')
    expect(hover).to_have_count(1)
    assert hover.evaluate("""(mark, p) => [...mark.querySelectorAll('.pcbx-mark__pad,.pcbx-mark__shape')].some(node => {
        const local = new DOMPoint(p.x, p.y).matrixTransform(node.getScreenCTM().inverse());
        return node.isPointInFill(local) || node.isPointInStroke(local);
    })""", point)
    page.mouse.click(point["x"], point["y"])
    expect(page.locator(f'.pcbx-mark.is-pinned[data-id="{ref}"]')).to_have_count(1)
    other = "Back" if face == "F" else "Front"
    button = page.get_by_role("button", name=other, exact=True)
    if button.count():
        button.click()
        on_other_face = page.evaluate("([x, y]) => window.elPcbExplorer.hitTest(x, y, 0)", [x, y])
        assert (on_other_face == ref) == both


def test_initial_drawing_and_lazy_faces(page):
    requests = resources(page)
    open_board(page)
    page.wait_for_load_state("networkidle")
    assert requests == []
    page.get_by_role("button", name="Rendered", exact=True).click()
    shown_image(page)
    assert len(requests) == 1 and "/c12/light-v0.2/renders/front/" in requests[0]
    page.get_by_role("button", name="Back", exact=True).click()
    image = shown_image(page)
    expect(image).to_have_attribute("data-face", "B")
    assert len(requests) == 2 and "/c12/light-v0.2/renders/back/" in requests[1]
    page.get_by_role("button", name="Drawing", exact=True).click()
    page.locator('.pcbx-board[data-board="upper-flex"]').click()
    page.wait_for_function("window.elPcbExplorer.state().loaded && window.elPcbExplorer.state().board === 'upper-flex'")
    page.wait_for_load_state("networkidle")
    assert len(requests) == 2 and "view=drawing" in page.url
    expect(page.locator('[data-pcbx="render-caption"]')).to_be_hidden()


def test_drawing_link_and_rendered_layers(page):
    requests = resources(page)
    open_board(page, "z7-pentagon", "r1", "B", "drawing")
    page.wait_for_load_state("networkidle")
    assert requests == []
    page.get_by_role("button", name="Rendered", exact=True).click()
    expect(shown_image(page)).to_have_attribute("data-face", "B")
    assert len(requests) == 1 and "/z7-pentagon/r1/renders/back/" in requests[0]
    page.locator('[data-pcbx="layers-pop"] summary').click()
    checkbox = page.locator('[data-pcbx="layers"] input[value="B_Cu"]')
    expect(checkbox).not_to_be_checked()
    checkbox.check()
    page.wait_for_function("window.elPcbExplorer.layerLoaded('B_Cu')")
    expect(page.locator('.pcbx-layer[data-layer="B_Cu"]')).to_be_visible()
    expect(page.locator(IMAGE)).to_be_visible()
    checkbox.uncheck()
    expect(page.locator('.pcbx-layer[data-layer="B_Cu"]')).to_be_hidden()


def test_render_error_restores_drawing(page):
    page.route("**/renders/front/*", lambda route: route.fulfill(status=404, body="Missing image"))
    open_board(page, "c12", "light-v0.2")
    expect(page.locator('[data-pcbx="live"]')).to_contain_text("could not be loaded. Showing the drawing")
    expect(page.get_by_role("button", name="Drawing", exact=True)).to_have_attribute("aria-pressed", "true")
    expect(page.locator(".pcbx-substrate")).to_be_visible()
    expect(page.locator('[data-pcbx="render-caption"]')).to_be_hidden()
    expect(page.locator('[data-pcbx="render-source"]')).to_be_hidden()


def test_phone_uses_webp_when_avif_is_unavailable(page):
    page.set_viewport_size({"width": 390, "height": 844})
    page.add_init_script("""{
        const BrowserImage = window.Image;
        window.Image = class extends BrowserImage {
            set src(value) {
                if (value.startsWith('data:image/avif')) queueMicrotask(() => this.dispatchEvent(new Event('error')));
                else super.src = value;
            }
        };
    }""")
    requests = resources(page)
    open_board(page, "c12", "light-v0.2")
    image = shown_image(page)
    expect(image).to_have_attribute("data-tier", "phone")
    assert len(requests) == 1 and requests[0].endswith("/front/phone.webp")
    page.get_by_text("How this image was made", exact=True).click()
    receipt = page.locator('[data-pcbx="render-facts"]')
    expect(receipt).to_contain_text("Blender")
    expect(receipt).to_contain_text("cbb8d9fc060c7f2b3e6b27b096a5728e789e816102ddba393c69e91020144abb")
    assert page.evaluate("document.documentElement.scrollWidth") <= 390


def test_zoom_requests_only_visible_tiles(page):
    requests = resources(page)
    open_board(page, "radial-wrap", "r2")
    shown_image(page)
    page.wait_for_load_state("networkidle")
    assert not any("/zoom-" in path for path in requests)
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    front = next(b for family in manifest["families"] for b in family["boards"] if b["id"] == "radial-wrap")["revisions"][0]["render"]["front"]
    if not front.get("zoom"):
        pytest.skip("This revision has no detail tiles")
    page.evaluate("window.elPcbExplorer.fit([201.17, 60.20, 8, 8])")
    page.wait_for_selector('.pcbx-render image[data-kind="tile"]:not([visibility="hidden"])', state="attached")
    page.wait_for_load_state("networkidle")
    tile_requests = [path for path in requests if "/zoom-" in path]
    assert 0 < len(tile_requests) < len(front["zoom"]["tiles"])
    assert page.locator('.pcbx-render image[data-kind="tile"]').evaluate_all("""images => {
        const stage = document.querySelector('.pcbx-svg').getBoundingClientRect();
        return images.every(image => {
            const box = image.getBoundingClientRect();
            return box.left < stage.right && box.right > stage.left && box.top < stage.bottom && box.bottom > stage.top;
        });
    }""")
