"""Data and browser checks for /pcb-explorer/.

What can silently go wrong here is the same thing as on Docs 9 and 10: a hotspot
that sits somewhere plausible but wrong. The landmark coordinates below are not
taken from the explorer's own exporter. The main board, the pentagon carrier and
the two wraps are checked against KiCad's own IPC-D-356 netlist export from each
pinned fabrication package (the build compares every pad; these are spot checks
in the browser). The W65 band, which has no IPC-D-356 file, is checked against the
slot row recorded in its native footprint data and against the wide-slot package's
counts (96 plated slots, a 30-contact tail).
"""

import hashlib
import json
import math
import os
import pathlib
import re
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[2]
DOCS = REPO / "docs"
OUT = DOCS / "assets" / "pcb-explorer"
SCREENS = REPO / "test-artifacts" / "screens"
PAGE = "/pcb-explorer/"
READY = '#pcbx[data-state="ready"]'

sys.path.insert(0, str(REPO / "tools" / "pcb"))

# board -> revision -> native SHA-256, from the hardware repository's files
PINS = {
    ("c12", "light-v0.2"): "cbb8d9fc060c7f2b3e6b27b096a5728e789e816102ddba393c69e91020144abb",
    ("c12", "arm-connector-candidate"): "80195efd4e08157d8bc64d08c70a84c45f8aff5d4f8d6fb31fbb2f623022d958",
    ("c12", "central-led-candidate"): "9c42ff8df4a3ef58ac7f16b248242f106f784dc73b5744aa6eeb2591ec120096",
    ("c12", "light-v0.1"): "c046202efa3896d59d12bf19f55ed48b3a6c77532aac199a3a1e9a993e449310",
    ("c12", "rev-a-draft"): "cd5db500e59666bc8449f44f983f647db3b5b72e6f8e42a830815e13d450e775",
    ("z7-pentagon", "r1"): "1e95455b88d3b06dc7cebcf7a312c08a546363f4893cd3640dd1f9be1c5ea80c",
    ("upper-flex", "w65-r1"): "d4bd0efcbf3225c4bc516916674af5af9ff790aebe1a3d35d7445d5a6d2c4983",
    ("upper-flex", "v0.3"): "0af25f8f72fb999db1bad16a8d59541a02c4eb95f838ada6dd6abadba8fe058d",
    ("upper-flex", "v0.2"): "a5acd2a0ca0a0134b26fcce2757d164a1250080bb73f65dd778f97ea8f821d2f",
    ("lower-flex", "w65-r1"): "84d55d8576175946d8b802c5bd98b033a711085b296c02cf78ed752da1009dcf",
    ("lower-flex", "v0.2"): "21db9dba94c6b4fd992e7c361f79d360b84270ea8c3a89099156e5972f7d6379",
    ("gimbal-flex", "v0.2"): "7136c5c343da3194c0ada81330edd99336b3078152bb8f1ce47f5da158f2287d",
    ("gimbal-flex", "v0.1"): "b777b9eb492a1968bc6caa11f8d45c4e4808b16b5edb01ee9a8412cb2e2a0ee0",
    ("pan-rotor", "r2"): "70c9c277320e309ec5f732deee589e9c700fb908d493ac3b809248105c52d2f6",
    ("pan-rotor", "r1"): "bb4b8f78c38ced3db3398f41c165ef126d6c75f19081a6183e82f60eb9425138",
    ("pan-stator", "r2"): "52bf10880fb6dea003bb65633717deeca5262e89321d40ab82b77aa7a75cd86a",
    ("pan-stator", "r1"): "84443807450034c05f0bb22afd92cd3a7f143e57a624f2b72228f25d691dd02d",
    ("radial-wrap", "r2"): "177e6ea48b8770a651eace0d91e73572cb473c14b58bafff078b3a2ad7f118d1",
    ("radial-wrap", "r1"): "2e67f7c1870fdf5f076ca882f696650854b523d60bbfea32415707bfe052e8f5",
}
STATUS = {
    ("c12", "light-v0.2"): "built",
    ("z7-pentagon", "r1"): "delivered",
    ("upper-flex", "w65-r1"): "fabricated", ("lower-flex", "w65-r1"): "fabricated",
    ("upper-flex", "v0.3"): "ordered", ("lower-flex", "v0.2"): "ordered", ("gimbal-flex", "v0.2"): "ordered",
    ("pan-rotor", "r2"): "design", ("pan-stator", "r2"): "design",
    ("radial-wrap", "r2"): "design", ("radial-wrap", "r1"): "design",
}
FAMILIES = ["Controller", "Downward light", "Flex interconnects", "Pan joint", "Radial LED wrap"]

# Landmarks: world mm -> the reference that must answer there.
# IPC-D-356 units are 0.0001 in with Y up; these are converted to KiCad mm, Y down.
C12_FRONT = {"J1": (82.37, 125.25)}                       # Doc 9's own landmark for J1 pad 1
C12_BACK = {"J8": (132.45, 102.475)}                       # D-356: J8-1 X+052146 Y-040344
PENT_FRONT = {"J1": (148.4122, 102.4738)}                  # D-356: J1-1 X+058430 Y-040344
PENT_BACK = {"LED2": (163.2737, 115.1915)}                 # D-356: LED2-1 X+064281 Y-045351
WRAP_R2 = {"D877": (205.1710, 64.2036)}                    # D-356: D877-1 X+080776 Y-025277
W65_UPPER = {"J62": (143.64, 47.1)}                        # slot row of the W65-R1 upper band


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


@pytest.fixture(scope="module")
def manifest():
    return json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))


def revisions(manifest):
    for fam in manifest["families"]:
        for b in fam["boards"]:
            for r in b["revisions"]:
                yield fam, b, r


def board_data(rev):
    return json.loads((OUT / rev["data"]).read_text(encoding="utf-8"))


# ------------------------------------------------------------------ data


def test_catalog_groups_boards_and_pins_every_revision(manifest):
    assert [f["label"] for f in manifest["families"]] == FAMILIES
    seen = {(b["id"], r["id"]): r for _, b, r in revisions(manifest)}
    assert set(seen) == set(PINS), "a revision was added or dropped without updating the pins"
    for key, rev in seen.items():
        assert rev["source"]["sha256"] == PINS[key], key
        assert not re.search(r"[A-Za-z]:[\\/]", rev["source"]["path"]), "a local path leaked into the manifest"
        if key in STATUS:
            assert rev["status"]["code"] == STATUS[key], key
        else:
            assert rev["status"]["code"] == "archive" and rev["archive"], key
        assert rev["status"]["label"] == manifest["status_codes"][rev["status"]["code"]]
        assert rev["status"]["detail"] and rev["status"]["evidence"], key


def test_wrap_labels_say_design_stage_and_the_3000k_target(manifest):
    revs = {(b["id"], r["id"]): r for _, b, r in revisions(manifest)}
    r2 = revs[("radial-wrap", "r2")]["status"]["detail"]
    assert "Nothing has been ordered or built" in r2
    assert "3000 K" in r2 and "1800, 2700 and 3500 K" in r2
    assert "measured" in r2, "R2 must not read as an optical result"
    assert "concept" in revs[("z7-pentagon", "r1")], "the transparent quote concept must be labelled"


def test_every_published_file_matches_its_hash(manifest):
    for _, b, r in revisions(manifest):
        if r["loader"] != "pcbx":
            continue
        assert sha256(OUT / r["data"]) == r["data_sha256"], r["data"]
        assert sha256(OUT / r["preview"]) == r["preview_sha256"], r["preview"]
        data = board_data(r)
        assert data["source"]["sha256"] == r["source"]["sha256"]
        base = (OUT / r["data"]).parent
        for layer in data["layers"]:
            path = base / layer["file"]
            assert path.is_file(), layer["file"]
            assert sha256(path) == layer["sha256"], layer["file"]
        for face, ids in data["default_layers"].items():
            assert face in data["sides"]
            assert set(ids) <= {l["id"] for l in data["layers"]}, (b["id"], r["id"], face)


def test_public_native_files_are_the_pinned_revisions():
    public = {
        "assets/pcb/light-v0.1/kicad/engineered-lighting-rev-a.kicad_pcb": PINS[("c12", "light-v0.2")],
        "assets/pcb/flex-v0.2/upper/kicad/led-upper-v0.3.kicad_pcb": PINS[("upper-flex", "v0.3")],
        "assets/pcb/flex-v0.2/lower/kicad/led-lower-v0.2.kicad_pcb": PINS[("lower-flex", "v0.2")],
        "assets/pcb/flex-v0.2/gimbal/kicad/gimbal-static-v0.2.kicad_pcb": PINS[("gimbal-flex", "v0.2")],
    }
    for rel, pin in public.items():
        assert sha256(DOCS / rel) == pin, rel


def test_every_pad_was_checked_against_kicads_own_export(manifest):
    revs = {(b["id"], r["id"]): r for _, b, r in revisions(manifest)}
    expect = {("c12", "light-v0.2"): 861, ("z7-pentagon", "r1"): 34, ("radial-wrap", "r2"): 4830, ("radial-wrap", "r1"): 4830}
    for key, pads in expect.items():
        cc = revs[key]["crosscheck"]
        assert cc["pads"] == pads, key
        assert cc["max_deviation_mm"] <= 0.003, key


def test_pan_cam_crosscheck_and_catalog(manifest):
    revs = {(b["id"], r["id"]): r for _, b, r in revisions(manifest)}
    rotor = revs[("pan-rotor", "r2")]
    stator = revs[("pan-stator", "r2")]
    for release, pads, holes, files in [(rotor, 12, 12, 12), (stator, 42, 36, 13)]:
        crosscheck = release["crosscheck"]
        assert (crosscheck["pads"], crosscheck["holes"]) == (pads, holes)
        assert crosscheck["max_mm"] <= 0.005
        source = release["source"]
        assert source["format"] == "Gerber and Excellon"
        assert len(source["files"]) == files
        data = board_data(release)
        assert data["frame"]["cam_to_world"]["y"] == "100 - Y_cam"
        assert data["frame"]["back"] == "matrix(-1 0 0 1 100 0)"
        assert "Nothing has been ordered or built" in release["status"]["detail"]
        assert not release.get("downloads")
    assert rotor["crosscheck"]["artwork"] == {
        "GTL": {"regions": 10, "area_mm2": 1530.369},
        "GBL": {"regions": 12, "area_mm2": 28.402},
        "GTS": {"regions": 1, "area_mm2": 2317.170},
        "GBS": {"regions": 12, "area_mm2": 18.980},
    }
    tracks = rotor["crosscheck"]["tracks"]
    assert [(t["radius_mm"], t["width_mm"]) for t in tracks] == [
        (27.2, .68), (28.22, .68), (29.24, .68), (30.26, .68), (31.28, .68),
        (32.3, .68), (33.32, .68), (34.34, .68), (35.55, 1.05), (37, 1.05),
    ]
    links = [(tuple(link["from"]), tuple(link["to"])) for link in manifest["links"] if link.get("to")]
    assert {(("c12", connector), ("pan-stator", "J1")) for connector in ("J9", "J12", "J13")} <= set(links)
    for source, destination in links:
        boards = {source[0], destination[0]}
        assert "gimbal-flex" not in boards or not boards & {"pan-rotor", "pan-stator"}


def test_feature_census_per_geometry_family(manifest):
    revs = {(b["id"], r["id"]): r for _, b, r in revisions(manifest)}
    wrap = board_data(revs[("radial-wrap", "r2")])
    fam = {}
    for f in wrap["features"]:
        fam[f["family"]] = fam.get(f["family"], 0) + 1
    assert fam["emitter_w"] == fam["emitter_n"] == fam["emitter_c"] == 576
    assert fam["ballast_w"] == 96 and fam["ballast_nc"] == 576
    assert fam["rail"] == 24 and fam["tail"] == 1
    assert [g["label"] for g in wrap["groups"]][:6] == ["Zone 4", "Zone 5", "Zone 6", "Zone 1", "Zone 2", "Zone 3"]
    sets = {}
    for f in wrap["features"]:
        if f.get("set"):
            sets.setdefault(f["set"], []).append(f["ref"])
    assert len(sets) == 672, "one string per ballast resistor"
    assert all(sum(1 for r in v if r.startswith("R")) == 1 for v in sets.values())

    # R2 staggers alternate columns by 2.775 mm (half the 5.55 mm row pitch); R1 does not.
    def phases(rev):
        ys = [p["xy"][1] for f in board_data(rev)["features"] if f["family"] == "emitter_w" for p in f["pads"] if p["n"] == "1"]
        y0 = min(ys)
        out = []
        for y in ys:
            r = (y - y0) % 5.55
            r = r - 5.55 if r > 5.5 else r
            if not any(abs(r - c) < 0.02 for c in out):   # one cluster per row phase
                out.append(r)
        return sorted(round(c, 3) for c in out)
    assert phases(revs[("radial-wrap", "r1")]) == [0.0]
    r2 = phases(revs[("radial-wrap", "r2")])
    assert len(r2) == 2 and abs(r2[1] - r2[0] - 2.775) < 0.01, r2

    pent = board_data(revs[("z7-pentagon", "r1")])
    ids = {f.get("ref") or f["id"]: f for f in pent["features"]}
    assert {f"LED{i}" for i in range(1, 6)} <= set(ids) and {f"H{i}" for i in range(1, 9)} <= set(ids)
    assert [p["net"] for p in ids["J1"]["pads"][:4]] == ["ZONE7_24V", "ZONE7_W", "ZONE7_N", "ZONE7_C"]
    assert ids["edge-inner"]["kind"] == "mechanical" and ids["tape-1"]["kind"] == "material"

    upper = board_data(revs[("upper-flex", "w65-r1")])
    slots = [p for f in upper["features"] for p in f.get("pads", []) if p.get("drill") and p["drill"][0] != p["drill"][1]]
    assert len(slots) == 96 and all(p["drill"] == [0.65, 0.8] and p["size"] == [1.3, 1.28] for p in slots)
    assert sum(1 for f in upper["features"] if f["family"] == "strip_end") == 24
    tail = next(f for f in upper["features"] if f.get("ref") == "J100")
    assert len(tail["pads"]) == 30
    assert any(f["family"] == "stiffener" and f["kind"] == "material" for f in upper["features"])

    gimbal = board_data(revs[("gimbal-flex", "v0.2")])
    assert list(gimbal["sides"]) == ["F"], "the arm ribbon has one physical copper layer"
    assert sum(1 for f in gimbal["features"] if f["family"] == "lane") == 10

    rotor = board_data(revs[("pan-rotor", "r2")])
    stator = board_data(revs[("pan-stator", "r2")])
    assert sum(f["family"] == "track" for f in rotor["features"]) == 10
    assert sum(f["family"] == "via" for f in rotor["features"]) == 12
    for family, count in {"connector": 2, "wiper": 20, "post": 4, "distribution": 10, "bypass": 4}.items():
        assert sum(f["family"] == family for f in stator["features"]) == count


def test_static_catalog_lists_every_revision(manifest):
    html = (DOCS / "pcb-explorer" / "index.html").read_text(encoding="utf-8")
    block = html.split("pcbx:catalog:start", 1)[1].split("pcbx:catalog:end", 1)[0]
    assert block.count('class="pcbx-static-board"') == 8
    for _, b, r in revisions(manifest):
        assert f'#board={b["id"]}&amp;rev={r["id"]}' in block, (b["id"], r["id"])
        assert r["status"]["label"] in block


def test_every_render_has_a_verified_asset_and_registration_receipt(manifest):
    import pcbx_render_manifest as render

    files = {}
    face_count = 0
    for _, board, rev in revisions(manifest):
        faces = render.load_revision(OUT, board["id"], rev, files, required=True)
        assert faces == rev["render"], (board["id"], rev["id"])
        assert len(faces) == len(rev["sides"])
        face_count += len(faces)
    assert face_count == 36
    committed = {p.relative_to(OUT).as_posix() for p in OUT.rglob("*") if p.is_file() and "renders" in p.parts}
    assert set(files) == committed, "an image or receipt bypassed the manifest"
    assert render.verify_total(files) <= render.TOTAL_BUDGET


def test_disclosure_scan_of_the_explorer_output():
    import pcbx_build
    rules = os.environ.get("PCBX_PRIVATE_RULES")
    site = REPO / "site"
    pcbx_build.scan_output(pathlib.Path(rules) if rules else None, site if site.is_dir() else None)
    assert not list(OUT.rglob("*.md")), "Markdown must never sit under docs/assets"
    assert (OUT / ".gitattributes").read_text(encoding="utf-8").count("* -text") == 1


# --------------------------------------------------------------- browser


def open_page(page, hash_part=""):
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(PAGE + hash_part)
    page.wait_for_selector(READY, timeout=30000)
    page.wait_for_function("window.elPcbExplorer && window.elPcbExplorer.state().loaded", timeout=30000)
    return errors


def load(page, board, rev=None):
    page.evaluate("([b, r]) => window.elPcbExplorer.select(b, r)", [board, rev])
    page.wait_for_function(
        "([b, r]) => { const s = window.elPcbExplorer.state(); return s.loaded && s.board === b && (!r || s.rev === r); }",
        arg=[board, rev], timeout=30000)


def st(page):
    return page.evaluate("window.elPcbExplorer.state()")


def screen(page, x, y):
    p = page.evaluate("([x, y]) => window.elPcbExplorer.toScreen(x, y)", [x, y])
    assert p, "no screen mapping"
    return p


def click_world(page, x, y):
    p = screen(page, x, y)
    box = page.locator('[data-pcbx="canvas"]').bounding_box()
    assert box["x"] <= p["x"] <= box["x"] + box["width"] and box["y"] <= p["y"] <= box["y"] + box["height"], \
        "the landmark is outside the visible canvas"
    page.mouse.click(p["x"], p["y"])


def zoom_around(page, x, y, span=12):
    page.evaluate("([x, y, s]) => window.elPcbExplorer.fit([x - s / 2, y - s / 2, s, s])", [x, y, span])
    page.wait_for_timeout(120)


def assert_landmarks(page, points, face="F"):
    for ref, (x, y) in points.items():
        page.evaluate("window.elPcbExplorer.pin('')")   # clicking a pinned part again would unpin it
        zoom_around(page, x, y)
        assert page.evaluate("([x, y]) => window.elPcbExplorer.hitTest(x, y, 0)", [x, y]) == ref, ref
        click_world(page, x, y)
        s = st(page)
        assert s["pinned"] == ref and s["face"] == face, (ref, s)
        back = page.evaluate("([x, y]) => { const p = window.elPcbExplorer.toScreen(x, y); return window.elPcbExplorer.toWorld(p.x, p.y); }", [x, y])
        assert abs(back["x"] - x) < 0.01 and abs(back["y"] - y) < 0.01, ref


def test_catalog_and_revision_selection(page):
    errors = open_page(page)
    assert st(page)["board"] == "c12" and st(page)["rev"] == "light-v0.2"
    labels = page.locator(".pcbx-fam__label").all_text_contents()
    assert labels == FAMILIES
    assert page.locator(".pcbx-board").count() == 8
    page.locator('.pcbx-board[data-board="radial-wrap"]').click()
    page.wait_for_function("window.elPcbExplorer.state().loaded && window.elPcbExplorer.state().board === 'radial-wrap'")
    assert "board=radial-wrap&rev=r2" in page.url
    assert page.locator('.pcbx-board[data-board="radial-wrap"]').get_attribute("aria-pressed") == "true"
    page.select_option('[data-pcbx="rev"]', "r1")
    page.wait_for_function("window.elPcbExplorer.state().rev === 'r1' && window.elPcbExplorer.state().loaded")
    assert "rev=r1" in page.url
    load(page, "c12", "light-v0.2")
    groups = page.eval_on_selector_all('[data-pcbx="rev"] optgroup', "gs => gs.map(g => [g.label, g.children.length])")
    assert groups == [["Current and proposed", 1], ["Archive", 4]]
    page.go_back()
    page.wait_for_function("window.elPcbExplorer.state().board === 'radial-wrap' && window.elPcbExplorer.state().loaded")
    assert errors == []


def test_status_labels_in_catalog_and_inspector(page):
    open_page(page)
    chips = page.eval_on_selector_all(".pcbx-board", "bs => bs.map(b => [b.dataset.board, b.querySelector('.pcbx-status').dataset.status])")
    assert dict(chips) == {"c12": "built", "z7-pentagon": "delivered", "upper-flex": "fabricated", "lower-flex": "fabricated",
                           "gimbal-flex": "ordered", "pan-rotor": "design", "pan-stator": "design", "radial-wrap": "design"}
    load(page, "radial-wrap", "r2")
    detail = page.locator('[data-pcbx="detail"]').text_content()
    assert "Design · quote stage" in detail and "3000 K" in detail and "177e6ea4" in detail
    load(page, "c12", "rev-a-draft")
    assert "Archive" in page.locator('[data-pcbx="detail"]').text_content()


def test_c12_connectors_on_each_side(page):
    open_page(page)
    assert_landmarks(page, C12_FRONT, "F")
    page.evaluate("window.elPcbExplorer.setFace('B')")
    assert_landmarks(page, C12_BACK, "B")
    # A point on front-face J1 must not answer from the back.
    assert page.evaluate("window.elPcbExplorer.hitTest(82.37, 125.25, 0)") != "J1"
    # The mirror runs once: x order reverses between faces, and two flips restore it.
    page.evaluate("window.elPcbExplorer.fit()")
    left, right = screen(page, 88.5, 130), screen(page, 113, 129.5)
    assert left["x"] > right["x"], "the back view is not mirrored"
    page.evaluate("window.elPcbExplorer.setFace('F')")
    a = screen(page, 84.5, 126.5)
    page.evaluate("window.elPcbExplorer.setFace('B')")
    page.evaluate("window.elPcbExplorer.setFace('F')")
    b = screen(page, 84.5, 126.5)
    assert abs(a["x"] - b["x"]) < 0.5 and abs(a["y"] - b["y"]) < 0.5


def test_pentagon_connector_and_strip_lands(page):
    open_page(page, "#board=z7-pentagon&rev=r1")
    assert_landmarks(page, PENT_FRONT, "F")
    page.evaluate("window.elPcbExplorer.setFace('B')")
    assert_landmarks(page, PENT_BACK, "B")
    page.wait_for_selector('[data-pcbx="detail"][data-mode="pinned"]')
    assert "Strip 2" in page.locator('[data-pcbx="detail"] .pcbx-title').text_content()
    # The centre opening is a mechanical ring, not a part.
    assert page.evaluate("window.elPcbExplorer.hitTest(100, 100 - 40.2324, 0.2)") == "edge-inner"


def test_w65_slot_answers_from_both_faces(page):
    open_page(page, "#board=upper-flex&rev=w65-r1")
    assert_landmarks(page, W65_UPPER, "F")
    page.evaluate("window.elPcbExplorer.setFace('B')")
    assert_landmarks(page, W65_UPPER, "B")
    f = page.evaluate("window.elPcbExplorer.feature('J62')")
    assert f["pads"][0]["drill"] == [0.65, 0.8]


def test_staggered_r2_emitter_and_its_string(page):
    open_page(page, "#board=radial-wrap&rev=r2")
    page.get_by_role("button", name="Zone 1").click()
    assert_landmarks(page, WRAP_R2, "F")
    detail = page.locator('[data-pcbx="detail"]')
    assert "cool emitter, zone 1" in detail.text_content()
    page.get_by_role("button", name=re.compile(r"Show all 3 parts of Z1T01_C1")).click()
    assert page.locator(".pcbx-mark.is-set").count() == 2, "the other emitter and the ballast"


def test_pan_cam_landmarks_and_mirrored_faces(page):
    open_page(page, "#board=pan-rotor&rev=r2&view=drawing")
    assert "R2 concept" in page.locator('[data-pcbx="rev"] option:checked').text_content()
    assert "R1 · six tracks" in page.locator('[data-pcbx="rev"] option[value=r1]').text_content()
    assert_landmarks(page, {"T10": (87, 50)})
    assert page.evaluate("window.elPcbExplorer.hitTest(80.8, 55.625, 0)") != "J2"
    page.evaluate("window.elPcbExplorer.setFace('B')")
    assert_landmarks(page, {"J2": (80.8, 55.625)}, "B")
    assert page.evaluate("window.elPcbExplorer.hitTest(87, 50, 0)") != "T10"

    load(page, "pan-stator", "r2")
    assert "R2 concept" in page.locator('[data-pcbx="rev"] option:checked').text_content()
    assert "R1 · six tracks" in page.locator('[data-pcbx="rev"] option[value=r1]').text_content()
    page.evaluate("window.elPcbExplorer.setFace('F')")
    holes = {"A1": (77.2, 55.1), "H1": (71.2132, 28.7868)}
    assert_landmarks(page, {"J1": (58.125, 79.85), **holes}, "F")
    page.evaluate("window.elPcbExplorer.setFace('B')")
    assert_landmarks(page, holes, "B")
    assert page.evaluate("window.elPcbExplorer.hitTest(58.125, 79.85, 0)") != "J1"


def test_hover_previews_and_click_pins(page):
    open_page(page, "#board=c12&rev=light-v0.2&side=back")
    zoom_around(page, *C12_BACK["J8"])
    p = screen(page, *C12_BACK["J8"])
    page.mouse.move(p["x"], p["y"])
    page.wait_for_function("window.elPcbExplorer.detailMode() === 'preview'")
    assert "J8" in page.locator('[data-pcbx="detail"] .pcbx-title').text_content()
    assert page.locator('[data-pcbx="tip"]').is_visible()
    page.mouse.move(5, 5)   # leaving the board restores the board summary
    page.wait_for_function("window.elPcbExplorer.detailMode() === 'board'")
    page.mouse.click(p["x"], p["y"])
    assert st(page)["pinned"] == "J8" and "part=J8" in page.url
    page.mouse.move(5, 5)
    assert page.evaluate("window.elPcbExplorer.detailMode()") == "pinned", "pinned details survive hovering away"
    page.locator('[data-pcbx="canvas"]').focus()
    page.keyboard.press("Escape")
    assert st(page)["pinned"] is None and "part=" not in page.url


def test_keyboard_search_and_canvas_keys(page):
    open_page(page)
    page.locator('[data-pcbx="search"]').fill("J8")
    assert page.locator(".pcbx-item").count() >= 1
    page.locator('[data-pcbx="search"]').press("Enter")
    assert st(page)["pinned"] == "J8"
    page.locator('[data-pcbx="search"]').fill("")
    page.keyboard.press("Tab")
    first = page.locator(".pcbx-item").first
    first.focus()
    page.keyboard.press("Enter")
    assert st(page)["pinned"] == first.get_attribute("data-id")
    canvas = page.locator('[data-pcbx="canvas"]')
    canvas.focus()
    v0 = st(page)["view"]
    page.keyboard.press("ArrowRight")
    page.wait_for_timeout(60)
    assert st(page)["view"]["x"] > v0["x"]
    page.keyboard.press("+")
    page.wait_for_timeout(60)
    assert st(page)["view"]["w"] < v0["w"]
    page.keyboard.press("f")
    assert st(page)["face"] == "B" and "side=back" in page.url
    page.keyboard.press("0")
    page.wait_for_timeout(60)
    assert page.evaluate("document.activeElement === document.querySelector('[data-pcbx=\"canvas\"]')")


def test_touch_tap_pins_without_scrolling(page, context, base_url):
    ctx = context.browser.new_context(has_touch=True, is_mobile=True, base_url=base_url, viewport={"width": 390, "height": 844})
    p = ctx.new_page()
    open_page(p, "#board=z7-pentagon&rev=r1")
    p.locator('[data-pcbx="canvas"]').scroll_into_view_if_needed()
    zoom_around(p, *PENT_FRONT["J1"])
    before = p.evaluate("window.scrollY")
    pt = screen(p, *PENT_FRONT["J1"])
    p.touchscreen.tap(pt["x"], pt["y"])
    p.wait_for_function("window.elPcbExplorer.state().pinned === 'J1'")
    assert abs(p.evaluate("window.scrollY") - before) < 4
    assert not p.locator('[data-pcbx="tip"]').is_visible(), "phones read the inspector, not a floating tip"
    ctx.close()


def test_deep_links(page):
    open_page(page, "#board=radial-wrap&rev=r2&part=D877")
    s = st(page)
    assert s["pinned"] == "D877" and s["view"]["w"] < 60, "a deep link zooms to its part"
    page.goto(PAGE + "#board=c12&rev=light-v0.2&side=back&part=J8")
    page.wait_for_function("window.elPcbExplorer.state().pinned === 'J8'")
    assert st(page)["face"] == "B"
    page.goto(PAGE + "#board=z7-pentagon&rev=r1&part=NOPE")
    page.wait_for_function("window.elPcbExplorer.state().board === 'z7-pentagon' && window.elPcbExplorer.state().loaded")
    assert "NOPE" in page.locator('[data-pcbx="live"]').text_content()
    page.goto(PAGE + "#board=nonsense")
    page.reload()
    page.wait_for_selector(READY)
    assert st(page)["board"] == "c12"


def test_every_layer_of_every_revision_resolves(page, manifest):
    open_page(page)
    for _, b, r in revisions(manifest):
        load(page, b["id"], r["id"])
        for layer in page.evaluate("Array.from(document.querySelectorAll('.pcbx-layer')).map(g => g.dataset.layer)"):
            page.evaluate("(id) => { const el = document.querySelector(`[data-pcbx=layers] input[value='${id}']`); if (el && !el.checked) el.click(); }", layer)
        page.wait_for_function(
            "() => Array.from(document.querySelectorAll('.pcbx-layer')).every(g => window.elPcbExplorer.layerLoaded(g.dataset.layer))",
            timeout=30000)
        assert page.locator(".pcbx-check.is-error").count() == 0, (b["id"], r["id"])


def test_no_console_errors_or_failed_requests(page):
    failures = []
    page.on("requestfailed", lambda r: failures.append(r.url))
    errors = open_page(page)
    for b in ("z7-pentagon", "upper-flex", "lower-flex", "gimbal-flex", "pan-rotor", "pan-stator", "radial-wrap", "c12"):
        load(page, b)
        page.evaluate("window.elPcbExplorer.setFace('B')") if b != "gimbal-flex" else None
    assert errors == [] and failures == []


@pytest.mark.parametrize("board", sorted({board for board, _ in PINS}))
def test_mobile_layout(context, base_url, board):
    ctx = context.browser.new_context(has_touch=True, is_mobile=True, base_url=base_url, viewport={"width": 390, "height": 844})
    p = ctx.new_page()
    open_page(p, f"#board={board}&view=drawing")
    assert p.evaluate("document.documentElement.scrollWidth") <= 390, "no sideways page scroll"
    canvas = p.locator('[data-pcbx="canvas"]').bounding_box()
    assert canvas["height"] >= 300 and canvas["width"] >= 380
    for sel in ['[data-pcbx="fit"]', ".pcbx-seg__btn", ".pcbx-board"]:
        assert p.locator(sel).first.bounding_box()["height"] >= 44, sel
    for group in p.locator(".pcbx-chip").all():
        assert group.bounding_box()["height"] >= 44
    order = p.evaluate("['[data-pcbx=catalog]','[data-pcbx=canvas]','[data-pcbx=detail]'].map(s => document.querySelector(s).getBoundingClientRect().top)")
    assert order == sorted(order), "catalog, then board, then inspector"
    ctx.close()


def test_without_javascript_the_static_catalog_works(context, base_url, manifest):
    ctx = context.browser.new_context(java_script_enabled=False, base_url=base_url)
    p = ctx.new_page()
    p.goto(PAGE)
    assert p.locator(".pcbx-static").is_visible() and not p.locator(".pcbx-app").is_visible()
    assert p.locator(".pcbx-static-board").count() == 8
    for href in p.eval_on_selector_all(".pcbx-static-preview", "as => as.map(a => a.href)"):
        assert p.request.get(href).status == 200, href
    ctx.close()


def test_fallback_when_data_fails(page):
    page.route("**/assets/pcb-explorer/manifest.json", lambda route: route.abort())
    page.goto(PAGE)
    page.wait_for_selector('#pcbx[data-state="error"]')
    assert page.locator(".pcbx-static").is_visible()
    assert "could not load" in page.locator('[data-pcbx="fallback-note"]').text_content()
    page.unroute("**/assets/pcb-explorer/manifest.json")
    page.route("**/boards/z7-pentagon/r1/board.json", lambda route: route.abort())
    page.goto(PAGE + "#board=z7-pentagon&rev=r1")
    page.reload()
    loading = page.locator('[data-pcbx="loading"]')
    loading.wait_for(state="visible")
    page.wait_for_function("document.querySelector('[data-pcbx=loading]').textContent.includes('could not be loaded')")
    href = loading.locator("a").get_attribute("href")
    assert href.endswith("preview.svg") and page.request.get(href).status == 200


def test_entry_points_from_hardware_and_the_notebook(page):
    page.goto("/hardware/")
    # Hardware opens into the explorer itself (the site pass, 13 Dec).
    page.wait_for_selector('#pcbx[data-state="ready"]', timeout=20000)
    assert page.locator("#el-pcb").count() == 0, "Hardware no longer mounts the LIGHT viewer"
    page.goto("/10-the-flex-circuits/")
    nav = page.locator('.md-nav a[href="../pcb-explorer/"]')
    assert nav.count() >= 1
    for path in ("/09-understand-the-pcb/", "/09a-pcb-build-bom/", "/10-the-flex-circuits/"):
        page.goto(path)
        assert page.locator('.md-content a[href^="../pcb-explorer/"]').count() == 1, path


def test_explorer_screenshots(page, context, base_url):
    SCREENS.mkdir(parents=True, exist_ok=True)
    page.set_viewport_size({"width": 1440, "height": 900})
    open_page(page, "#board=c12&rev=light-v0.2&side=back&part=J8")
    page.wait_for_timeout(600)
    page.screenshot(path=str(SCREENS / "pcbx-c12-back-1440.png"))
    page.goto(PAGE + "#board=z7-pentagon&rev=r1&side=back&part=LED2")
    page.wait_for_function("window.elPcbExplorer.state().pinned === 'LED2'")
    page.evaluate("window.elPcbExplorer.fit()")
    page.wait_for_timeout(600)
    page.screenshot(path=str(SCREENS / "pcbx-pentagon-back-1440.png"))
    page.goto(PAGE + "#board=upper-flex&rev=w65-r1&part=J100")
    page.wait_for_function("window.elPcbExplorer.state().pinned === 'J100'")
    page.wait_for_timeout(600)
    page.screenshot(path=str(SCREENS / "pcbx-w65-tail-1440.png"))
    page.goto(PAGE + "#board=radial-wrap&rev=r2&part=D877")
    page.wait_for_function("window.elPcbExplorer.state().pinned === 'D877'")
    page.wait_for_timeout(800)
    page.screenshot(path=str(SCREENS / "pcbx-wrap-r2-1440.png"))

    ctx = context.browser.new_context(has_touch=True, is_mobile=True, base_url=base_url, viewport={"width": 390, "height": 844})
    p = ctx.new_page()
    open_page(p, "#board=c12&rev=light-v0.2&part=U1")
    p.wait_for_timeout(600)
    p.screenshot(path=str(SCREENS / "pcbx-c12-390.png"), full_page=True)
    p.goto(PAGE + "#board=radial-wrap&rev=r2&part=D877")
    p.wait_for_function("window.elPcbExplorer.state().pinned === 'D877'")
    p.wait_for_timeout(800)
    p.screenshot(path=str(SCREENS / "pcbx-wrap-r2-390.png"), full_page=True)
    ctx.close()
