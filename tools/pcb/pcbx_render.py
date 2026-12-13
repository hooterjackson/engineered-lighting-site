"""Path-trace the PCB Explorer's hash-pinned layouts with Blender Cycles.

Use a Python with Pillow (AVIF and WebP) and Playwright Chromium for CAD
rasterisation and encoding, plus a separate Python with Blender 4.5+ (bpy
and NumPy). Run the drawing build first. The raw files are kept in --scratch.

    python -B tools/pcb/pcbx_render.py --blender-python /path/to/python \
      --hardware /path/to/hardware --scratch /path/to/scratch [--only c12-v0.2]

For the pan-joint R2 boards also pass --source /path/to/pinned/r2. The
renderer checks the raw CAM receipt and reuses the generated layer artwork.
Use --models, --model-version and --ocp-path together for the official STEP
bodies. --r2-footprints adds the three pinned library footprints for R2.
"""
from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import subprocess
import sys
from types import SimpleNamespace
from xml.etree import ElementTree as ET

from PIL import Image, ImageChops, ImageFilter
from playwright.sync_api import sync_playwright

import pcbx_content as C
import pcbx_kicad as K
import pcbx_cam as CAM
import pcbx_pan as PAN

TOOLS = Path(__file__).resolve().parent
DOCS = TOOLS.parents[1] / "docs"
ASSETS = DOCS / "assets" / "pcb-explorer"
PPMM = 20
TILE = 512
MODEL_ROOT = re.compile(r"\$\{KICAD\d+_3DMODEL_DIR\}/(.+)")
FIT = {"phone": (730, 120_000), "desktop": (1700, 250_000)}
SVG_NS = "{http://www.w3.org/2000/svg}"
IDENTITY = {
    "c12-v0.2": {"front": "J1", "back": "J8"},
    "z7-r1": {"front": "J1", "back": "LED2"},
    "upper-w65": {"front": "J62", "back": "J62"},
    "lower-w65": {"front": "J62", "back": "J62"},
    "wrap-r2": {"front": "D877"},
    "gimbal-v0.2": {"front": "J1"},
    "pan-rotor-r2": {"back": "J2"},
    "pan-stator-r2": {"front": "J1", "back": "A1"},
}
STIFFENER_PINS = {
    "gimbal-v0.2": "e8a7fa70a77b1a1a2dcfda5cd1ba12070c9f22e8bfba9e1d076a12787c7a6803",
    "upper-v0.3": "f66766c13ecb55cbdd08ae9c4e6c9627fe4a5ca3ce26b3e60de20a275739579f",
    "lower-v0.2": "4993f8b120f8921b0fc36aae379fa8817f26301ed620d5ec8e6773120d9fdc9f",
    "upper-v0.2": "ba515f030edef1ff9560cd9323bcde5c5349a3d04b17b32b6a0b7dc1f55c5ba4",
}
R2_HEADER_MODELS = {
    "J1": ("14", 180, "753a7ffe50f922d5f088dfcdd042e6535f6c1cfdbf3ed7bf520fb801651b2172"),
    "J2": ("10", 90, "b8d52b72361b0a0eb8bd06bfbd8e035f8e21f53bb1d9bb4e83c29bd02ea6e893"),
    "J3": ("04", 90, "c0e5c962366864b39ad3a295bb6419547e18f0f5ac49060d75ea51d0e7079732"),
}


def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
                    encoding="utf-8", newline="\n")


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Rasterizer:
    """Rasterise controlled, standalone CAD SVGs without external fonts."""

    def __init__(self, page, box, size):
        self.page = page
        self.box = " ".join(map(str, box))
        self.width, self.height = size

    def mask(self, svg):
        if not svg:
            return Image.new("L", (self.width, self.height))
        svg = svg[svg.index("<svg"):]
        root = ET.fromstring(svg)
        root.attrib.update(width=str(self.width), height=str(self.height), viewBox=self.box,
                           preserveAspectRatio="none", color="white")
        ET.register_namespace("", SVG_NS[1:-1])
        encoded = self.page.evaluate(
            """async ({svg, width, height}) => {
                 const bitmap = new Image();
                 const blob = new Blob([svg], {type: "image/svg+xml;charset=utf-8"});
                 const url = URL.createObjectURL(blob);
                 try {
                   bitmap.src = url;
                   await bitmap.decode();
                   const canvas = document.createElement("canvas");
                   canvas.width = width;
                   canvas.height = height;
                   canvas.getContext("2d").drawImage(bitmap, 0, 0);
                   return canvas.toDataURL().split(",")[1];
                 } finally {
                   URL.revokeObjectURL(url);
                 }
               }""",
            {"svg": ET.tostring(root, encoding="unicode"), "width": self.width, "height": self.height})
        return Image.open(io.BytesIO(base64.b64decode(encoded))).convert("RGBA").getchannel("A")

    def paths(self, path, rule="nonzero"):
        return self.mask(K.svg_doc((0, 0, 1, 1), "Render", f'<path fill-rule="{rule}" d="{path}"/>'))

    def contours(self, path):
        """Sample each subpath in CAD millimetres for the vertical board walls."""
        paths = ["M" + part.removesuffix("Z") + "Z" for part in path.split("M")[1:]]
        return self.page.evaluate(
            """(paths) => paths.map((d) => {
                 const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
                 p.setAttribute("d", d);
                 const length = p.getTotalLength();
                 const steps = Math.max(12, Math.ceil(length / 0.30));
                 return Array.from({length: steps}, (_, i) => {
                   const point = p.getPointAtLength(i * length / steps);
                   return [point.x, point.y];
                 });
               })""", paths)


def read_board(rev, hardware, assets, cam_root):
    key = rev["key"]
    public = assets / "boards" / rev["board"] / rev["id"]
    if rev["kind"] == "el-pcb":
        public = DOCS / rev["data_root"]
    raw_board = json.loads((public / "board.json").read_text(encoding="utf-8"))
    spec = rev["source"]
    if "site" in spec or "path" in spec and spec["path"].endswith(".kicad_pcb"):
        source = DOCS / spec["site"] if spec.get("site") else hardware / spec["path"]
        raw = source.read_bytes()
        if sha(raw) != spec["sha256"]:
            raise ValueError(f"{key}: native source digest mismatch")
        text = raw.decode("utf-8")
        board = K.load_board(text)
        root = K.parse_sexp(text)
        features = raw_board.get("components") or raw_board["features"]
        return SimpleNamespace(public=public, data=raw_board, native=board, cam=None,
                               features=features, thickness=board.thickness,
                               outline=K.outline_d(board),
                               tenting=via_tenting(root), model_nodes=native_models(root),
                               sources=[{"file": source.name, "sha256": spec["sha256"]}])
    supplied = raw_board["source"]
    files = supplied.get("files") or spec.get("files") or []
    if isinstance(files, dict):
        files = [dict(meta, file=file) if isinstance(meta, dict) else {"file": file, "sha256": meta}
                 for file, meta in files.items()]
    sources = [{"file": Path(f.get("file") or f.get("path") or f["name"]).name, "sha256": f["sha256"]}
               for f in files]
    if not sources:
        sources = [{"file": Path(supplied.get("path") or supplied["file"]).name,
                    "sha256": supplied["sha256"]}]
    cam, drills, _, pin_receipt = PAN.read_cam(cam_root, rev)
    if sources != pin_receipt:
        raise ValueError("Generated canvas and native CAM render receipts differ")
    return SimpleNamespace(public=public, data=raw_board, native=None, cam=cam, cam_drills=drills,
                           features=raw_board["features"], thickness=1.6,
                           outline=raw_board["frame"]["outline"], sources=sources)


def via_tenting(root):
    """Read the setup default and any explicit per-via front/back override."""
    def closed(item, fallback):
        tenting = K.child(item, "tenting") if item else None
        return [K.value(tenting, face, default) if tenting else default
                for face, default in zip(("front", "back"), fallback)]

    defaults = closed(K.child(root, "setup"), ["no", "no"])
    return {K.xy_of(K.child(via, "at")): set(face for face, value in zip("FB", closed(via, defaults))
                                             if value == "yes") for via in K.children(root, "via")}


def native_models(root):
    result = {}
    for node in K.children(root, "footprint"):
        ref = next((str(p[2]) for p in K.children(node, "property") if len(p) > 2 and p[1] == "Reference"), None)
        if ref is None:
            ref = next((str(p[2]) for p in K.children(node, "fp_text") if len(p) > 2 and p[1] == "reference"), None)
        if ref:
            result[ref] = K.children(node, "model")
    return result


def model_xyz(node, key, default):
    parent = K.child(node, key)
    xyz = K.child(parent, "xyz") if parent else None
    return [float(x) for x in xyz[1:4]] if xyz else default


def official_model(path, model_root, digests):
    match = MODEL_ROOT.fullmatch(path)
    if not match:
        return None
    relative = Path(match[1])
    if relative.suffix.lower() == ".wrl":
        relative = relative.with_suffix(".step")
    if relative.suffix.lower() not in {".step", ".stp"}:
        return None
    model = (model_root / relative).resolve()
    if not model.is_relative_to(model_root) or not model.is_file():
        return None
    if model not in digests:
        digests[model] = sha(model.read_bytes())
    return {"path": str(model), "sha256": digests[model]}


def official_placements(board, candidates, model_root, library_footprints):
    if board.native is None:
        return cam_placements(board, candidates, model_root, library_footprints)
    if not model_root:
        return []
    result, digests = [], {}
    by_ref = {part.ref: part for part in board.native.footprints}
    for ref in candidates:
        part = by_ref[ref]
        for node in board.model_nodes.get(ref, ()):
            if any(isinstance(item, str) and item == "hide" for item in node[2:]):
                continue
            receipt = official_model(str(node[1]), model_root, digests)
            if receipt:
                result.append(receipt | {"ref": ref, "xy": part.xy, "footprintAngle": part.angle,
                                        "offset": model_xyz(node, "offset", [0, 0, 0]),
                                        "rotation": model_xyz(node, "rotate", [0, 0, 0]),
                                        "scale": model_xyz(node, "scale", [1, 1, 1])})
    return result


def cam_placements(board, candidates, model_root, library_footprints):
    """Align official connector models to the R2 lands by their pinned footprints."""
    if not model_root or not library_footprints:
        return []
    features = {feature.get("ref"): feature for feature in board.features}
    result, digests = [], {}
    for ref in candidates:
        pins, angle, digest = R2_HEADER_MODELS[ref]
        name = f"JST_GH_BM{pins}B-GHS-TBT_1x{pins}-1MP_P1.25mm_Vertical.kicad_mod"
        raw = (library_footprints / name).read_bytes()
        if sha(raw) != digest:
            raise ValueError(f"{ref}: R2 library footprint digest mismatch")
        footprint = K.parse_sexp(raw.decode("utf-8"))
        footprint.append(["at", "0", "0"])
        assembled = features[ref]
        cx, cy = assembled["body"]["xy"]
        contacts = {str(pad["n"]): pad["xy"] for pad in assembled["pads"]}
        for pad in K._footprint(footprint).pads:
            x, y = pad.xy
            dx, dy = K.rot(x, y if assembled["side"] == "F" else -y, angle)
            expected = contacts.get(pad.number)
            if expected is None:
                expected = min((xy for name_, xy in contacts.items() if name_.startswith("MP")),
                               key=lambda xy: math.dist((cx + dx, cy + dy), xy))
            if math.dist((cx + dx, cy + dy), expected) > .005:
                raise ValueError(f"{ref}.{pad.number}: R2 library footprint does not align to CAM")
        node = K.child(footprint, "model")
        receipt = official_model(str(node[1]), model_root, digests)
        if receipt:
            datum = {"file": name, "sha256": digest}
            if datum not in board.sources:
                board.sources.append(datum)
            result.append(receipt | {"ref": ref, "xy": [cx, cy], "footprintAngle": angle,
                                    "offset": model_xyz(node, "offset", [0, 0, 0]),
                                    "rotation": model_xyz(node, "rotate", [0, 0, 0]),
                                    "scale": model_xyz(node, "scale", [1, 1, 1])})
    return result


def footprint_local_box(part):
    rotation = part.angle
    boxes = [g.box for g in part.graphics if g.box and g.layer.endswith(".Fab")]
    if not boxes:
        boxes = [g.box for g in part.graphics if g.box and g.layer.endswith((".CrtYd", ".Courtyard"))]
    items = []
    for x, y, w, h in boxes:
        if w and h and rotation % 90:
            # World AABBs of non-orthogonal shapes overestimate the body.
            continue
        items.extend((x + dx, y + dy) for dx, dy in ((0, 0), (0, h), (w, 0), (w, h)))
    if not items:
        items = [world for p in part.pads if p.number for world in p.outline]
    if items:
        return K.bbox_of([K.rot(x - part.xy[0], y - part.xy[1], -rotation) for x, y in items])
    return None


def proxy_style(ref, lib):
    if ref.startswith("J"):
        return "connector", 2.2
    if ref.startswith("D") and "LED" in lib.upper():
        return "emitter", .60
    if ref.startswith("R"):
        return "resistor", .42
    if ref.startswith("C"):
        return "capacitor", .62
    if ref.startswith("L"):
        return "inductor", 1.4
    if ref == "U1" and "WROOM" in lib.upper():
        return "module", 2.7
    if ref.startswith(("U", "Q", "D")):
        return "package", 1.15
    return "package", .8


def proxies(board, rev, face):
    if rev["board"] in {"z7-pentagon", "upper-flex", "lower-flex", "gimbal-flex"}:
        return {}
    result = {}
    if board.native:
        for part in board.native.footprints:
            if part.side != face or not part.pads or part.ref.startswith(("H", "TP", "JP", "FID")) or "dnp" in part.attrs:
                continue
            if rev["board"] == "radial-wrap" and not part.ref.startswith(("D", "R")):
                continue  # The exposed insertion tail is part of the flex itself.
            if rev["board"].startswith("pan-") and not part.ref.startswith("J"):
                continue
            if all(p.kind == "np_thru_hole" or not p.number for p in part.pads):
                continue
            if part.ref == "J18" and all(p.through for p in part.pads):
                continue
            box = footprint_local_box(part)
            if box is None:
                continue
            style, height = proxy_style(part.ref, part.lib)
            result[part.ref] = [part.xy, part.angle, box, style, height]
        return result
    for feature in board.features:
        if feature.get("side") != face or feature.get("ref") not in {"J1", "J2", "J3"} or not feature.get("pads"):
            continue
        body = feature["body"]
        w, h = body["size"]
        result[feature["ref"]] = [body["xy"], body["rotation"], [-w / 2, -h / 2, w, h], "connector", 2.2]
    return result


def native_holes(board, face):
    paths, points, walls = [], [], []
    for part in board.native.footprints:
        for pad in part.pads:
            if not pad.drill:
                continue
            dx, dy = K.rot(*pad.drill_offset, pad.angle)
            xy = [pad.xy[0] + dx, pad.xy[1] + dy]
            path = K.drill_d(pad)
            paths.append(path)
            points.append([part.ref + "." + pad.number, *xy])
            walls.append([path, pad.kind != "np_thru_hole", xy])
    for i, (xy, _, drill, _, _) in enumerate(board.native.vias):
        if not drill:
            continue
        path = K.circle_path(*xy, drill / 2)
        points.append([f"via-{i + 1}", *xy])
        if face not in board.tenting.get(xy, set()):
            paths.append(path)
            walls.append([path, True, xy])
    return "".join(paths), points, walls


def pad_keys(features):
    locations = {}
    for feature in features:
        for pad in feature.get("pads", []):
            if feature.get("ref") and pad.get("xy"):
                locations.setdefault((feature["ref"], str(pad["n"])), []).append(pad["xy"])
    return locations


def ellipse(xy, radius, n=32):
    x, y = xy
    return [(x + radius * math.cos(i * math.tau / n), y + radius * math.sin(i * math.tau / n)) for i in range(n)]


def land_geometry(flash):
    x, y = CAM.world(flash.at)
    width, height = flash.aperture.width, flash.aperture.height
    if flash.aperture.shape == "C":
        return ellipse((x, y), width / 2)
    return [(x + a, y + b) for a, b in K.rounded_rect_points(width, height, 0)]


def registration_targets(board, face):
    found = pad_keys(board.features)
    result = []
    if board.native:
        for part in board.native.footprints:
            for pad in part.pads:
                if not K.pad_on(pad, face + ".Cu"):
                    continue
                if pad.kind == "np_thru_hole":
                    continue
                found_xy = found.get((part.ref, pad.number))
                if not found_xy:
                    raise ValueError(f"No explorer pad for {part.ref}.{pad.number}")
                expected = min(found_xy, key=lambda point: math.dist(pad.xy, point))
                geometry = pad.paths[0] if pad.shape == "custom" else pad.outline
                result.append([part.ref + "." + pad.number, pad.xy, expected, geometry,
                               "custom land anchor" if pad.shape == "custom" else "land"])
        if not result:
            for i, (xy, size, _, layers, _) in enumerate(board.native.vias):
                if K._via_on(board.native, layers, face + ".Cu"):
                    result.append([f"native via {i + 1}", xy, xy, ellipse(xy, size / 2), "via land"])
                    break
        return result
    flashes = board.cam[".GTL" if face == "F" else ".GBL"].flashes
    for feature in board.features:
        fside = feature.get("side")
        for pad in feature.get("pads", []):
            if fside in ("F", "B") and fside != face and not (pad.get("through") or feature.get("through")):
                continue
            if pad.get("attr") == 3:
                continue
            nearby, _ = PAN.closest(flashes, pad["xy"], lambda f: CAM.world(f.at), feature["ref"])
            result.append([feature["ref"] + "." + str(pad["n"]), CAM.world(nearby.at), pad["xy"],
                           land_geometry(nearby), "CAM land"])
        if feature.get("family") == "via":
            expected = feature["shapes"][0]["c"]
            nearby, _ = PAN.closest(flashes, expected, lambda f: CAM.world(f.at), feature["ref"])
            result.append([feature["ref"] + ".land", CAM.world(nearby.at), expected,
                           land_geometry(nearby), "CAM via land"])
    return result


def layer_svg(board, layer):
    native = board.native
    if native:
        view = (0, 0, 1, 1)
        if layer.endswith(".Cu"):
            return K.render_copper(native, layer, view)
        return K.render_graphics_layer(native, layer, view, include_pads=layer.endswith(".Mask"))
    ids = {meta.get("kicad") or meta["id"]: meta["file"] for meta in board.data["layers"]}
    src = ids.get(layer) or ids.get(K.LAYER_IDS.get(layer)) or ids.get(layer.replace(".", "_"))
    return (board.public / src).read_text(encoding="utf-8") if src else ""


def stiffeners(board, rev, hardware):
    specs = []
    if rev["key"] in STIFFENER_PINS:
        path = hardware / Path(rev["source"]["path"]).parent / "stiffener-regions.csv"
        raw = path.read_bytes()
        digest = sha(raw)
        if digest != STIFFENER_PINS[rev["key"]]:
            raise ValueError("Stiffener source digest mismatch")
        if {"file": path.name, "sha256": digest} not in board.sources:
            board.sources.append({"file": path.name, "sha256": digest})
        for row in csv.DictReader(raw.decode("utf-8-sig").splitlines()):
            if "face" in row:
                x, y = float(row["x_min_mm"]), float(row["y_min_KiCad_mm"])
                w, h = float(row["x_max_mm"]) - x, float(row["y_max_KiCad_mm"]) - y
                specs.append([row["face"], [x, y, w, h], float(row["PI_thickness_mm"])])
            else:
                x, y = float(row["x_min_native_mm"]), float(row["y_min_native_mm"])
                w, h = float(row["x_max_native_mm"]) - x, float(row["y_max_native_mm"]) - y
                t = float(row["total_finished_insertion_mm"]) - board.thickness
                specs.append([row["side"], [x, y, w, h], t])
    if rev["key"] == "upper-w65":
        specs.extend(["F", rect, .15] for rect in C.drawing_rects(board.native))
    return specs


def render_box(board):
    frame = board.data["frame"]
    x, y, w, h = frame.get("view") or frame["fit"]
    w = math.ceil(w * PPMM) / PPMM
    h = math.ceil(h * PPMM) / PPMM
    return [x, y, w, h], (round(w * PPMM), round(h * PPMM))


def pan_holes(board):
    walls, points = [], []
    for i, item in enumerate(board.data["holes"], 1):
        xy = item["xy"]
        observed, _ = PAN.closest(board.cam_drills, xy, lambda d: CAM.world(d.at), f"CAM drill {i}")
        points.append([f"CAM drill {i}", *CAM.world(observed.at)])
        if item["open"]:
            walls.append([K.circle_path(*xy, item["diameter_mm"] / 2), item["plated"], xy])
    return "".join(path for path, _, _ in walls), points, walls


def prepare(page, board, rev, work, hardware, samples, models, library_footprints):
    box, size = render_box(board)
    raster = Rasterizer(page, box, size)
    outline = raster.paths(board.outline, "evenodd")
    edge_contours = raster.contours(board.outline)
    outline.save(work / "outline.png")
    is_flex = rev["board"] in {"upper-flex", "lower-flex", "gimbal-flex", "radial-wrap"}
    stiffener = stiffeners(board, rev, hardware)
    jobs = []
    for face in rev["sides"]:
        face_name = "front" if face == "F" else "back"
        path, holes, walls = native_holes(board, face) if board.native else pan_holes(board)
        openings = raster.paths(path)
        silicon = ImageChops.subtract(outline, openings)
        silicon.save(work / (face_name + "-substrate.png"))
        copper = raster.mask(layer_svg(board, face + ".Cu"))
        mask = raster.mask(layer_svg(board, face + ".Mask"))
        silk = raster.mask(layer_svg(board, face + ".SilkS"))
        Image.merge("RGBA", (copper, mask, silk, silicon)).save(work / (face_name + "-mask.png"))
        pan_r2 = rev["board"].startswith("pan-") and rev["id"] == "r2"
        is_gold = rev["board"] == "pan-rotor" and face == "F"
        enig = (pan_r2 and not is_gold) or rev["key"] == "c12-v0.2"
        material = "white" if rev["board"] == "z7-pentagon" else ("flex" if is_flex else "neutral")
        if rev["key"] == "c12-v0.2" or pan_r2:
            material = "black"
        material_label = {
            "black": ["Black mask and white silkscreen as confirmed by the owner; ENIG per C12 fabrication intent" if not pan_r2 else
                      "Owner-directed black mask and white pin-one dots for this concept, superseding the colour in the fabrication drawing"],
            "white": ["TG150 FR‑4, white mask; bare board", "Exposed finish appearance is illustrative"],
            "flex": ["Polyimide substrate and translucent coverlay", "Exposed finish appearance is illustrative"],
            "neutral": ["Mask colour not recorded", "Neutral illustrative mask and silk"],
        }[material]
        if is_gold:
            material_label.append("Hard gold over nickel, filled and capped vias, 1.6 mm FR-4" if pan_r2 else
                                  "Archived proposal: hard gold over nickel on the wear tracks")
        elif enig and rev["key"] != "c12-v0.2":
            material_label.append("ENIG, 1.6 mm FR-4")
        elif rev["board"] == "c12" and rev["key"] != "c12-v0.2":
            material_label.append("Pad finish colour not recorded")
        parts = proxies(board, rev, face)
        official = official_placements(board, parts, models, library_footprints)
        if official:
            from pcbx_step import step_meshes

            for model in official:
                cached = work.parent / "step-meshes" / (model["sha256"] + ".json")
                if not cached.exists():
                    file = Path(model["path"])
                    if sha(file.read_bytes()) != model["sha256"]:
                        raise ValueError(f"{model['ref']}: official STEP file changed during scene preparation")
                    mesh = step_meshes(file)
                    temporary = cached.with_name(f"{cached.stem}-{work.name}.tmp")
                    dump(temporary, mesh)
                    temporary.replace(cached)
                model["mesh"] = str(cached)
        model_label = ["Component body proxies from footprint fab or courtyard extents, or matching land extents, with illustrative body heights"] if parts else ["Bare substrate and CAD features; no component meshes"]
        if rev["board"] == "radial-wrap" and parts:
            model_label.append("Unlit emitter and resistor proxies at native footprint placements")
        if stiffener:
            material_label.append("Separate polyimide stiffener solids from drawing regions")
        jobs.append({"face": face_name, "material": material, "finish": "hard gold" if is_gold else ("ENIG" if enig else "neutral"),
                     "parts": parts, "officialModels": official, "models": model_label, "materials": material_label,
                     "targets": registration_targets(board, face), "holes": holes,
                     "holeWalls": [[raster.contours(d)[0], plated] for d, plated, _ in walls]})
    config = {"box": box, "size": size, "samples": samples, "thickness": board.thickness,
              "edge": edge_contours, "stiffeners": stiffener, "faces": jobs}
    dump(work / "scene.json", config)
    return config


def encode(path, image, budget, format_):
    # Construct fresh pixel-only images so no ICC, EXIF or renderer paths survive.
    clean = Image.frombytes("RGBA", image.size, image.tobytes())
    for quality in (82, 74, 65, 56, 46, 35, 23):
        result = io.BytesIO()
        if format_ == "avif":
            clean.save(result, format="AVIF", quality=max(20, quality - 10), speed=7,
                       subsampling="4:4:4", advanced={"alpha:lossless": "1"})
        else:
            clean.save(result, format="WEBP", quality=quality, method=5, exact=True, alpha_quality=100)
        blob = result.getvalue()
        if len(blob) <= budget:
            path.write_bytes(blob)
            return blob
    raise ValueError(f"{path.name} cannot meet its {budget:,}-byte budget")


def edge_error(actual, expected):
    """Return the alpha silhouette's subpixel translation from edge profiles."""
    result = []
    for a, b in ((actual, expected), (actual.transpose(Image.Transpose.TRANSPOSE),
                                      expected.transpose(Image.Transpose.TRANSPOSE))):
        # Use integrated occupancy. Pure translation conserves area, and its
        # first moment changes by area times displacement even across holes.
        moments = []
        for img in (a, b):
            strip = img.convert("F").resize((img.width, 1), Image.Resampling.BOX)
            profile = list(strip.getdata())
            moments.append(sum((x + .5) * v for x, v in enumerate(profile)) / max(1, sum(profile)))
        result.append(moments[0] - moments[1])
    return math.hypot(*result)


def geometry_silhouette(actual, expected):
    # Compare subpixel silhouettes in a separate, unoccluded Cycles ID pass.
    residual = edge_error(actual, expected)
    if residual > .5:
        raise ValueError(f"render silhouette residual {residual:.4f} px exceeds 0.5 px")
    hi = expected.point(lambda v: 255 if v >= 128 else 0)
    measured = actual.point(lambda v: 255 if v >= 128 else 0)
    outside = ImageChops.subtract(measured, hi.filter(ImageFilter.MaxFilter(3)))
    missing = ImageChops.subtract(hi.filter(ImageFilter.MinFilter(3)), measured)
    if outside.getbbox() or missing.getbbox():
        raise ValueError("Cycles substrate silhouette differs from CAD away from its antialiased boundary")
    return residual


def publish(work, assets, rev, board, config, no_zoom=False, model_version=None):
    base = assets / "boards" / rev["board"] / rev["id"] / "renders"
    audit = json.loads((work / "gate.json").read_text(encoding="utf-8"))
    for job in config["faces"]:
        face = job["face"]
        out = base / face
        out.mkdir(parents=True, exist_ok=True)
        image = Image.open(work / (face + ".png")).convert("RGBA")
        if face == "back":
            image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        substrate = Image.open(work / (face + "-silhouette.png")).convert("RGBA").getchannel("A")
        if face == "back":
            substrate = substrate.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        expected = Image.open(work / (face + "-substrate.png")).convert("L")
        silhouette = geometry_silhouette(substrate, expected)
        if image.size != expected.size:
            raise ValueError("Encoded image and CAD mask dimensions differ")
        gate = audit["faces"][face]
        gate["silhouetteResidualPx"] = round(silhouette, 6)
        preferred = IDENTITY.get(rev["key"], {}).get(face)
        # Inspect a pad on an asymmetric feature, even on a symmetric board.
        choices = gate.pop("padChecks")
        if choices:
            marks = [c for c in choices if preferred and c["id"].startswith(preferred + ".")]
            gate["asymmetric"] = (marks or choices)[0]
        else:
            gate["asymmetric"] = gate.pop("firstHole", None)
        gate.pop("firstHole", None)
        gate["maxResidualPx"] = round(max(gate["maxResidualPx"], silhouette), 6)
        gate["maxResidualMm"] = round(max(gate["maxResidualMm"], silhouette / PPMM), 6)
        if gate["maxResidualPx"] > .5 or gate["maxResidualMm"] > .1:
            raise ValueError(f"{rev['key']} {face}: ID render failed registration")
        orientation = {
            "frame": "Native top projection, x right and y down",
            "camera": "Orthographic along " + ("−Z" if face == "front" else "+Z"),
            "storedFlipX": face == "back",
            "viewer": "Back view mirrors the world group once about frame.mirror",
        }
        provenance = {"sourceFiles": board.sources, "blender": audit["blender"], "samples": config["samples"],
                      "denoiser": audit["denoiser"], "viewTransform": "AgX – Medium High Contrast",
                      "models": job["models"], "licenses": ["Project-owned board geometry and authored proxies; no imported models, HDRIs or external textures"],
                      "materials": job["materials"]}
        model_audit = audit.get("models", {}).get(face, {})
        if model_audit.get("official"):
            count = len(model_audit["official"])
            model_note = f"{count} official KiCad library footprint bodies ({model_version}), tessellated from STEP by OpenCASCADE"
            fallback = model_audit["fallback"]
            provenance["models"] = [model_note] + ([f"{len(fallback)} labelled footprint proxy bodies: {', '.join(fallback)}"] if fallback else [])
            provenance["licenses"] = ["KiCad library models: CC BY-SA 4.0 with the KiCad exception for generated design output",
                                      "Project-owned rendered board geometry and authored proxies; no external lighting or textures"]
            provenance["modelReceipt"] = sha(json.dumps(model_audit["official"], sort_keys=True).encode("ascii"))
        result = {"box": config["box"], "ppmm": PPMM, "gate": gate, "provenance": provenance,
                  "orientation": orientation, "fit": {}}

        def write_variants(name, bitmap, box, budget):
            variants = {"width": bitmap.width, "height": bitmap.height}
            for format_ in ("avif", "webp"):
                path = out / (name + "." + format_)
                data = encode(path, bitmap, budget, format_)
                with Image.open(io.BytesIO(data)) as decoded:
                    alpha = decoded.convert("RGBA").getchannel("A")
                    codec_error = edge_error(alpha, bitmap.getchannel("A"))
                    if codec_error * PPMM * box[2] / bitmap.width > .5:
                        raise ValueError(f"{path.name}: encoded silhouette shifted by {codec_error:.4f} px")
                sidecar = path.with_suffix(path.suffix + ".json")
                digest = sha(data)
                record = {"schema": "pcbx-render/1", "board": rev["board"], "revision": rev["id"],
                          "face": face, "file": path.name, "format": format_, "box": box,
                          "ppmm": bitmap.width / box[2], "basePpmm": PPMM, "orientation": orientation,
                          "provenance": provenance, "gate": gate, "sha256": digest, "bytes": len(data),
                          "pixels": [bitmap.width, bitmap.height],
                          "encodedSilhouetteResidualPx": round(codec_error, 6)}
                dump(sidecar, record)
                variants[format_] = {"path": path.relative_to(assets).as_posix(), "bytes": len(data),
                                     "sha256": digest, "sidecar": sidecar.relative_to(assets).as_posix(),
                                     "sidecarSha256": sha(sidecar.read_bytes())}
            return variants

        for tier, (length, budget) in FIT.items():
            ratio = min(1, length / max(image.size))
            scaled = image.resize(tuple(max(1, round(x * ratio)) for x in image.size), Image.Resampling.LANCZOS)
            result["fit"][tier] = write_variants(tier, scaled, config["box"], budget)
        # Wide/fine layouts retain native 20 px/mm detail on-demand, without
        # exposing all full-size pixels as a single high-bandwidth fit image.
        if not no_zoom and max(image.size) > 3600:
            tiles = []
            for y in range(0, image.height, TILE):
                for x in range(0, image.width, TILE):
                    w, h = min(TILE, image.width - x), min(TILE, image.height - y)
                    bitmap = image.crop((x, y, x + w, y + h))
                    if bitmap.getbbox() is None:
                        continue
                    rect = [config["box"][0] + x / PPMM, config["box"][1] + y / PPMM, w / PPMM, h / PPMM]
                    tiles.append({"box": rect, **write_variants(f"zoom-{x // TILE}-{y // TILE}", bitmap, rect, 50_000)})
            result["zoom"] = {"ppmm": PPMM, "tileSize": TILE, "width": image.width, "height": image.height,
                              "tiles": tiles}
        dump(out / "index.json", result)
        print(f"{rev['key']} {face}: {gate['pads']} pads, {gate['holes']} holes, {gate['maxResidualPx']:.4f} px; "
              + ", ".join(f"{tier} {data['avif']['bytes']:,}/{data['webp']['bytes']:,} B"
                          for tier, data in result["fit"].items()), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender-python", type=Path, required=True)
    parser.add_argument("--hardware", type=Path, required=True)
    parser.add_argument("--source", type=Path, help="Root of the pinned pan-joint R2 CAM release")
    parser.add_argument("--models", type=Path, help="Official KiCad STEP library root")
    parser.add_argument("--model-version", help="Library release and commit recorded in the receipts")
    parser.add_argument("--ocp-path", type=Path, help="Python package directory providing OpenCASCADE bindings")
    parser.add_argument("--r2-footprints", type=Path, help="Folder containing the three pinned R2 reference connector footprints")
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--assets", type=Path, default=ASSETS)
    parser.add_argument("--only", nargs="+", help="Build only these internal revision keys")
    parser.add_argument("--samples", type=int, default=30)
    parser.add_argument("--no-zoom", action="store_true", help="Omit optional zoom assets")
    args = parser.parse_args()
    if bool(args.models) != bool(args.model_version) or bool(args.models) != bool(args.ocp_path):
        parser.error("--models, --model-version and --ocp-path must be supplied together")
    model_root = args.models.resolve(strict=True) if args.models else None
    if args.ocp_path:
        sys.path.insert(0, str(args.ocp_path.resolve(strict=True)))
    revs = [r for r in C.REVISIONS if not args.only or r["key"] in args.only]
    if args.only and {r["key"] for r in revs} != set(args.only):
        parser.error("Unknown revision key")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        for rev in revs:
            print("Preparing " + rev["key"], flush=True)
            board = read_board(rev, args.hardware, args.assets, args.source)
            work = args.scratch.resolve() / rev["key"]
            work.mkdir(parents=True, exist_ok=True)
            config = prepare(page, board, rev, work, args.hardware, args.samples, model_root, args.r2_footprints)
            with (work / "cycles.log").open("w", encoding="utf-8") as log:
                subprocess.run([str(args.blender_python.resolve()), "-B", str(TOOLS / "pcbx_cycles.py"), str(work)],
                               stdout=log, stderr=subprocess.STDOUT, check=True, cwd=work)
            publish(work, args.assets, rev, board, config, args.no_zoom, args.model_version)


if __name__ == "__main__":
    main()
