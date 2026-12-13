#!/usr/bin/env python3
"""Build the PCB Explorer's catalog, board data and layer art.

    python tools/pcb/pcbx_build.py build --hardware "<hardware repository root>" --source "pan-r2=<R2 working files>"
    python tools/pcb/pcbx_build.py check

`build` reads each native board named in pcbx_content.REVISIONS from the
separate hardware repository, refuses any file whose SHA-256 differs from the
pinned value, and writes docs/assets/pcb-explorer/. Boards that already have
public assets (the main board under assets/pcb/light-v0.1/, the v0.2/v0.3 flexes
under assets/pcb/flex-v0.2/) are read from this repository instead, so the
explorer reuses their published art and teaching rather than copying it.

`check` needs no hardware checkout: it re-hashes every file the manifest names,
re-reads the public native files, and scans the explorer's output for local
paths, hostnames and supplier identifiers. Run `build` twice to confirm the
output is byte-identical.

Standard library only. Absolute local paths are arguments, never published.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[1]
DOCS = SITE / "docs"
OUT = DOCS / "assets" / "pcb-explorer"
sys.path.insert(0, str(HERE))

import pcbx_kicad as K  # noqa: E402
import pcbx_content as C  # noqa: E402
import pcbx_pan as PAN  # noqa: E402

import pcbx_render_manifest as R  # noqa: E402

LAYER_IDS = K.LAYER_IDS

COPPER_LABEL = {"F.Cu": ("Front copper", "the conductors on the front face"),
                "B.Cu": ("Back copper", "the conductors on the back face")}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def dump_json(obj) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


class Writer:
    """Collects every output so `build` can replace the folder atomically."""

    def __init__(self):
        self.files: dict[str, bytes] = {}

    def put(self, rel: str, data: bytes | str) -> dict:
        if isinstance(data, str):
            data = data.encode("utf-8")
        self.files[rel] = data
        return {"bytes": len(data), "sha256": sha256(data)}

    def flush(self):
        keep = set(self.files)
        if OUT.exists():
            for p in sorted(OUT.rglob("*"), reverse=True):
                relative = p.relative_to(OUT)
                # The renderer publishes these independently. A CAD rebuild
                # checks complete receipts and leaves those files to that tool.
                if "renders" in relative.parts:
                    continue
                rel = relative.as_posix()
                if p.is_file() and rel not in keep:
                    p.unlink()
                elif p.is_dir() and not any(p.iterdir()):
                    p.rmdir()
        for rel, data in sorted(self.files.items()):
            path = OUT / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists() or path.read_bytes() != data:
                path.write_bytes(data)


# --------------------------------------------------------------------------
# Native boards


def read_native(hardware: Path | None, rev: dict) -> tuple[str, bytes]:
    src = rev["source"]
    if src.get("site"):
        path = DOCS / src["site"]
    else:
        if hardware is None:
            raise SystemExit(f"{rev['key']}: needs --hardware to read {src['path']}")
        path = hardware / src["path"]
    data = path.read_bytes()
    got = sha256(data)
    if got != src["sha256"]:
        raise SystemExit(f"{rev['key']}: {src['path']} is {got}, pinned {src['sha256']}")
    return data.decode("utf-8"), data


def view_box(board: K.Board):
    box = K.board_box(board)
    m = max(1.0, 0.03 * max(box[2], box[3]))
    return [round(box[0] - m, 3), round(box[1] - m, 3), round(box[2] + 2 * m, 3), round(box[3] + 2 * m, 3)], box


def layer_plan(board: K.Board, rev: dict):
    plan = [("Edge.Cuts", "edge", None, "Board outline", "the shape the board is cut to")]
    for cu in board.copper:
        side = "F" if cu == "F.Cu" else "B" if cu == "B.Cu" else None
        label, plain = COPPER_LABEL.get(cu, (f"Inner copper {cu.split('.')[0][2:]}", "a conductor layer inside the board"))
        plan.append((cu, "copper", side, label, plain))
    plan += [("F.Mask", "mask", "F", "Front mask openings", "where the solder mask leaves copper exposed on the front"),
             ("B.Mask", "mask", "B", "Back mask openings", "where the solder mask leaves copper exposed on the back"),
             ("F.SilkS", "silk", "F", "Front legend", "the printed legend on the front"),
             ("B.SilkS", "silk", "B", "Back legend", "the printed legend on the back")]
    for extra in rev.get("material_layers", []):
        plan.append((extra["layer"], "material", extra.get("side"), extra["label"], extra["plain"]))
    only = rev.get("only_layers")
    return [p for p in plan if not only or p[0] in only]


def render_layer(board, layer, kind, view):
    if kind == "copper":
        return K.render_copper(board, layer, view)
    if kind == "mask":
        return K.render_graphics_layer(board, layer, view, include_pads=True)
    return K.render_graphics_layer(board, layer, view, layer_id=LAYER_IDS.get(layer))


def default_layers(layers, rev):
    ids = [l["id"] for l in layers]
    want = rev.get("default_layers")
    if want:
        # A legend made only of text draws nothing here (text is not rendered),
        # so its layer may not exist: list only layers that were written.
        return {face: [i for i in v if i in ids] for face, v in want.items()}
    f = [i for i in ("Edge_Cuts", "B_Cu", "F_Cu", "F_Silkscreen", "Holes") if i in ids]
    b = [i for i in ("Edge_Cuts", "F_Cu", "B_Cu", "B_Silkscreen", "Holes") if i in ids]
    return {"F": f, "B": b}


def build_native(w: Writer, hardware, rev):
    text, raw = read_native(hardware, rev)
    board = K.load_board(text)
    view, box = view_box(board)
    base = f"boards/{rev['board']}/{rev['id']}/"
    layers = []
    for layer, kind, side, label, plain in layer_plan(board, rev):
        if K.items_on(board, layer) == 0:
            continue
        lid = LAYER_IDS.get(layer, layer.replace(".", "_"))
        meta = w.put(base + f"layers/{lid}.svg", render_layer(board, layer, kind, view))
        layers.append({"id": lid, "kicad": layer, "kind": kind, "side": side, "label": label,
                       "plain": plain, "file": f"layers/{lid}.svg", **meta})
    if any(p.drill for fp in board.footprints for p in fp.pads) or board.vias:
        meta = w.put(base + "layers/Holes.svg", K.render_holes(board, view))
        layers.append({"id": "Holes", "kicad": None, "kind": "holes", "side": None, "label": "Drilled holes",
                       "plain": "every drilled hole, plated or not", "file": "layers/Holes.svg", **meta})
    ctx = C.Context(board=board, rev=rev, box=box)
    families, features, groups = C.features_for(ctx)
    mirror = round(2 * (box[0] + box[2] / 2), 4)
    data = {
        "schema": "pcbx/1",
        "board": rev["board"], "revision": rev["id"], "label": rev["label"],
        "generated": C.GENERATED,
        "source": {k: rev["source"][k] for k in ("path", "sha256") if k in rev["source"]} | {"bytes": len(raw)},
        "kicad": {"version": board.version, "thickness_mm": board.thickness,
                  "copper_layers": len(board.copper), "footprints": len(board.footprints),
                  "title_block": {k: v for k, v in board.title.items()
                                  if k in ("title", "rev", "date") and not rev.get("omit_title_block")}},
        "frame": {"view": view, "board": [round(v, 4) for v in box], "mirror": mirror,
                  "outline": K.outline_d(board),
                  "back": f"matrix(-1 0 0 1 {mirror} 0)"},
        "sides": rev["sides"],
        "layers": layers,
        "default_layers": default_layers(layers, rev),
        "families": families,
        "features": features,
        "groups": groups,
        "notes": rev.get("notes", []) + C.COMMON_NOTES,
    }
    meta = w.put(base + "board.json", dump_json(data))
    preview = w.put(base + "preview.svg", K_preview(board, view, rev))
    pads = {f["ref"]: f["pads"] for f in features if f.get("ref") and f.get("pads")}
    return {"data": base + "board.json", "data_meta": meta, "preview": base + "preview.svg", "preview_meta": preview,
            "features": len(features), "layers": len(layers), "size_mm": [round(box[2], 2), round(box[3], 2)],
            "_pads": pads}


def K_preview(board: K.Board, view, rev) -> str:
    """A light, fixed-colour still of the outline, lands and holes: the no-JS view."""
    edge = [g for g in K.outline_paths(board)]
    f_pads, b_pads, holes = [], [], []
    for fp in board.footprints:
        for p in fp.pads:
            if p.kind == "np_thru_hole":
                holes.append(K.drill_d(p) or K.circle_path(p.xy[0], p.xy[1], p.size[0] / 2))
                continue
            d = K.pad_d(p)
            if K.pad_on(p, "F.Cu"):
                f_pads.append(d)
            elif any(K.pad_on(p, l) for l in board.copper):
                b_pads.append(d)
            if p.drill:
                holes.append(K.drill_d(p))
    x, y, w, h = view
    sw = max(0.15, w / 600)
    body = (f'<rect x="{K.fmt(x)}" y="{K.fmt(y)}" width="{K.fmt(w)}" height="{K.fmt(h)}" fill="#000"/>\n'
            f'<path fill="#14120e" stroke="#b9b2a4" stroke-width="{K.fmt(sw)}" fill-rule="evenodd" d="{"".join(g.d for g in edge)}"/>\n'
            f'<path fill="#6f6556" d="{"".join(b_pads)}"/>\n'
            f'<path fill="#e2a24c" d="{"".join(f_pads)}"/>\n'
            f'<path fill="#000" d="{"".join(h for h in holes if h)}"/>\n')
    title = f"{rev['label']}: outline, lands and holes from the native board file"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{K.fmt(x)} {K.fmt(y)} {K.fmt(w)} {K.fmt(h)}" '
            f'role="img" aria-label="{title}"><title>{title}</title>\n{body}</svg>\n')


# --------------------------------------------------------------------------
# Independent registration check: KiCad's own IPC-D-356 netlist export


def read_d356(hardware: Path | None, spec: dict) -> tuple[str, str]:
    root = DOCS if spec.get("site") else hardware
    if root is None:
        raise SystemExit("the IPC-D-356 cross-check needs --hardware")
    path = root / (spec.get("site") or spec["path"])
    data = path.read_bytes()
    if sha256(data) != spec["sha256"]:
        raise SystemExit(f"{path.name}: SHA-256 differs from the pin")
    if spec.get("member"):
        with zipfile.ZipFile(path) as z:
            return z.read(spec["member"]).decode("latin-1"), spec["member"]
    return data.decode("latin-1"), path.name


def parse_d356(text: str):
    """(ref, pin, x, y) for every component access record. KiCad writes Y up."""
    unit = 0.00254
    for line in text.splitlines():
        if line.startswith("P  UNITS"):
            unit = 0.001 if line.split()[-1] == "1" else 0.00254
        if not re.match(r"3[0-9]7", line) or len(line) < 32:
            continue
        ref, pin = line[20:26].strip(), line[27:31].strip()
        m = re.search(r"X([+-]?\d+)Y([+-]?\d+)", line)
        if not m or ref == "VIA" or not ref:
            continue
        yield ref, pin, int(m.group(1)) * unit, -int(m.group(2)) * unit


def crosscheck(hardware, spec, pads_by_ref) -> dict:
    """Every exported pad against KiCad's own export of the same board."""
    text, name = read_d356(hardware, spec)
    worst, n, missing = 0.0, 0, 0
    for ref, pin, x, y in parse_d356(text):
        pads = [p for p in pads_by_ref.get(ref, []) if p["n"] == pin]
        if not pads:
            missing += 1
            continue
        d = min(math.hypot(p["xy"][0] - x, p["xy"][1] - y) for p in pads)
        worst = max(worst, d)
        n += 1
    if n == 0 or missing or worst > 0.005:
        raise SystemExit(f"IPC-D-356 cross-check failed for {name}: {n} pads, {missing} unmatched, worst {worst:.4f} mm")
    return {"file": name, "sha256": spec["sha256"], "pads": n, "max_deviation_mm": round(worst, 4),
            "tolerance_mm": 0.005, "note": "Pad centres compared with KiCad's own IPC-D-356 netlist export (0.0001 in resolution)."}


# --------------------------------------------------------------------------
# The catalog


def render_world_view(revision, outputs=None):
    data = revision["data"]
    if revision["loader"] == "el-pcb":
        raw = (OUT / data / "board.json").read_bytes()
    else:
        raw = outputs[data] if outputs is not None else (OUT / data).read_bytes()
    frame = json.loads(raw)["frame"]
    return frame["fit"] if revision["loader"] == "el-pcb" else frame["view"]


def build(hardware: Path | None, sources=None):
    sources = sources or {}
    w = Writer()
    built = {}
    for rev in C.REVISIONS:
        if rev.get("kind") == "native":
            built[rev["key"]] = build_native(w, hardware, rev)
        elif rev.get("kind") == "el-pcb":
            built[rev["key"]] = verify_el_pcb(rev)
        elif rev.get("kind") == "cam":
            built[rev["key"]] = PAN.build_cam(w, sources, rev, C.GENERATED, dump_json)
        if rev.get("d356"):
            built[rev["key"]]["crosscheck"] = crosscheck(hardware, rev["d356"], built[rev["key"]].pop("_pads"))
        else:
            built[rev["key"]].pop("_pads", None)
    manifest = C.manifest(built)
    renders = {}
    try:
        for family in manifest["families"]:
            for board in family["boards"]:
                for r in board["revisions"]:
                    if faces := R.load_revision(OUT, board["id"], r, renders, required=False,
                                                world_view=render_world_view(r, w.files)):
                        r["render"] = faces
        R.verify_total(renders)
    except ValueError as error:
        raise SystemExit(str(error)) from error
    w.put("manifest.json", dump_json(manifest))
    w.put(".gitattributes", "# Generated, hash-pinned files: keep their exact bytes on every checkout\n"
                            "# (core.autocrlf would otherwise break the SHA-256 in manifest.json).\n* -text\n")
    w.flush()
    write_static_catalog(manifest)
    scan_output()
    total = sum(len(v) for v in w.files.values()) + sum(len(v) for v in renders.values())
    print(f"pcb-explorer: {len(w.files) + len(renders)} files, {total / 1e6:.2f} MB, {len(C.REVISIONS)} revisions")


def verify_el_pcb(rev):
    """The main board's published Doc 9 data: confirm it is the pinned revision."""
    base = DOCS / rev["data_root"]
    board = json.loads((base / "board.json").read_text(encoding="utf-8"))
    if board.get("pcb_sha256") != rev["source"]["sha256"]:
        raise SystemExit(f"{rev['key']}: {base}/board.json is bound to {board.get('pcb_sha256')}")
    native = (DOCS / rev["source"]["site"]).read_bytes()
    if sha256(native) != rev["source"]["sha256"]:
        raise SystemExit(f"{rev['key']}: published native board does not match the pin")
    return {"data": "../" + Path(rev["data_root"]).relative_to("assets").as_posix() + "/",
            "features": len(board["components"]), "layers": len(board["layers"]),
            "size_mm": [round(board["frame"]["outline"][2], 2), round(board["frame"]["outline"][3], 2)],
            "_pads": {c["ref"]: c["pads"] for c in board["components"]}}


MARK_START = "<!-- pcbx:catalog:start (generated by tools/pcb/pcbx_build.py; do not edit by hand) -->"
MARK_END = "<!-- pcbx:catalog:end -->"


def esc(s: str) -> str:
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def write_static_catalog(manifest):
    """The catalog as plain HTML inside docs/pcb-explorer/index.html, for no-JS readers."""
    page = DOCS / "pcb-explorer" / "index.html"
    html = page.read_text(encoding="utf-8")
    if MARK_START not in html or MARK_END not in html:
        raise SystemExit("index.html has lost its catalog markers")
    out = [MARK_START]
    for fam in manifest["families"]:
        out.append(f'<section class="pcbx-static-family" aria-labelledby="pcbx-s-{fam["id"]}">')
        out.append(f'<h2 id="pcbx-s-{fam["id"]}">{esc(fam["label"])}</h2>')
        for b in fam["boards"]:
            out.append('<article class="pcbx-static-board">')
            out.append(f'<h3>{esc(b["label"])}</h3>')
            out.append(f'<p>{esc(b["purpose"])}</p>')
            out.append('<ul class="pcbx-static-revs">')
            for r in b["revisions"]:
                link = f'#board={b["id"]}&amp;rev={r["id"]}'
                prev = ""
                if r.get("preview"):
                    prev = (f'<a class="pcbx-static-preview" href="../assets/pcb-explorer/{r["preview"]}">'
                            f'Still view (SVG)</a>')
                out.append(f'<li><a href="{link}">{esc(r["label"])}</a> '
                           f'<span class="pcbx-status" data-status="{r["status"]["code"]}">{esc(r["status"]["label"])}</span> '
                           f'{esc(r["status"]["detail"])} {prev}</li>')
            out.append('</ul>')
            if b.get("chapters"):
                links = " · ".join(f'<a href="{esc(c["href"])}">{esc(c["label"])}</a>' for c in b["chapters"])
                out.append(f'<p class="pcbx-static-links">{links}</p>')
            out.append('</article>')
        out.append('</section>')
    out.append(MARK_END)
    start = html.index(MARK_START)
    end = html.index(MARK_END) + len(MARK_END)
    new = html[:start] + "\n".join(out) + html[end:]
    if new != html:
        page.write_text(new, encoding="utf-8", newline="\n")


# --------------------------------------------------------------------------
# Disclosure scan


SCAN_PATTERNS = [
    (re.compile(r"[A-Za-z]:[\\/]+(?:Users|Claude|Program Files)", re.I), "local Windows path"),
    (re.compile(r"/(?:home|Users)/[a-z]", re.I), "local home path"),
    (re.compile(r"claude\.ai|localhost|127\.0\.0\.1|\.ts\.net|tailscale", re.I), "host name"),
    (re.compile(r"\b(?:PO|P\.O\.)\s*#?\s*\d{4,}", re.I), "purchase order"),
    (re.compile(r"\b(?:quote|order|inquiry|enquiry|invoice|account)\s*(?:no\.?|number|#|id)\s*[:#]?\s*[A-Z0-9-]{5,}", re.I), "supplier identifier"),
    (re.compile(r"\b[A-Z]{1,3}\d{6,}[A-Z0-9]*\b"), "order-like identifier"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "email address"),
    (re.compile(r"\b\d{1,5}\s+\w+\s+(?:Street|St\.|Avenue|Ave\.|Road|Rd\.|Lane|Drive|Dr\.)\b", re.I), "street address"),
]


def load_private_rules(path: Path | None):
    """The owner's private rules file (never committed): {"rules": [{"kind", "pattern", "binary"}]}."""
    if not path or not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    out = []
    for r in data.get("rules", []):
        out.append((re.compile(r["pattern"]), r.get("kind", "private rule"), bool(r.get("binary"))))
    return out


def scan_output(extra_rules: Path | None = None, site: Path | None = None):
    """Refuse output that leaks local paths, hosts, supplier identifiers or anything
    the owner's private rules name. Matches are reported by rule and file only."""
    private = load_private_rules(extra_rules)
    targets = [p for p in OUT.rglob("*")] + [DOCS / "pcb-explorer" / n for n in ("index.html", "explorer.js", "explorer.css")]
    if site:
        for sub in ("pcb-explorer", "assets/pcb-explorer"):
            targets += list((site / sub).rglob("*"))
    bad = []
    for p in targets:
        if not p.is_file():
            continue
        raw = p.read_bytes()
        is_text = p.suffix in (".html", ".js", ".css", ".json", ".svg", ".txt", ".csv", ".md", ".xml")
        text = raw.decode("utf-8", errors="replace") if is_text else raw.decode("latin-1")
        try:
            rel = p.relative_to(SITE).as_posix()
        except ValueError:
            rel = p.relative_to(site).as_posix() if site else p.name
        if p.suffix.lower() in (".avif", ".webp"):
            try:
                metadata = R.image_metadata(raw, p.suffix.lower())
            except ValueError as error:
                bad.append(f"{rel}: {error}")
                continue
            for name, value in metadata:
                bad.append(f"{rel}: image metadata ({name})")
                text = value.decode("utf-8", errors="replace")
                for rx, what in SCAN_PATTERNS:
                    if rx.search(text):
                        bad.append(f"{rel}: image metadata contains {what}")
                for rx, kind, _ in private:
                    if rx.search(text):
                        bad.append(f"{rel}: image metadata contains private rule ({kind})")
            continue
        if is_text and not rel.endswith((".kicad_pcb",)):
            for rx, what in SCAN_PATTERNS:
                for m in rx.finditer(text):
                    s = m.group(0)
                    if what == "order-like identifier" and _allowed_token(s):
                        continue
                    bad.append(f"{rel}: {what}: {s[:40]}")
        # A board's own reference designators (D13, R2 ...) can look like other
        # projects' record ids; they are exempt only where they are refs here.
        refs = set(re.findall(r'"ref":"([^"]+)"', text)) if p.suffix == ".json" else set()
        for rx, kind, binary in private:
            if not (is_text or binary):
                continue
            if any(m.group(0) not in refs for m in rx.finditer(text)):
                bad.append(f"{rel}: private rule ({kind})")
    if bad:
        raise SystemExit("disclosure scan failed:\n  " + "\n  ".join(sorted(set(bad))[:60]))


ALLOWED_TOKENS = re.compile(r"^(?:BM04B|GRM|CL\d|RC\d|ERJ|C\d{4}|LM\d|TPS\d|ESP32|SM\d|STM|ULN|PCA\d|TMP\d|MCP\d|SN\d|AP\d|DMG|BSS|SS\d|SMAJ|SMBJ|GH\d|ASM\d|EL\d|MOLEX|M\d|PI\d|FR\d|D\d|R\d|J\d|U\d|Q\d|F\d|L\d|H\d|TP\d)", re.I)


def _allowed_token(s: str) -> bool:
    return bool(ALLOWED_TOKENS.match(s))


def check():
    manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    problems = []
    renders = {}
    for fam in manifest["families"]:
        for b in fam["boards"]:
            for r in b["revisions"]:
                try:
                    faces = R.load_revision(OUT, b["id"], r, renders, required=True,
                                            world_view=render_world_view(r))
                    if faces != r.get("render"):
                        problems.append(f"{b['id']}/{r['id']}: manifest differs from its render receipts")
                except ValueError as error:
                    problems.append(str(error))
                for key in ("data", "preview"):
                    rel = r.get(key)
                    if not rel or rel.startswith("../"):
                        continue
                    data = (OUT / rel).read_bytes()
                    if r.get(key + "_sha256") and sha256(data) != r[key + "_sha256"]:
                        problems.append(f"{rel}: hash differs from the manifest")
                if r.get("data") and not r["data"].startswith("../"):
                    board = json.loads((OUT / r["data"]).read_text(encoding="utf-8"))
                    base = (OUT / r["data"]).parent
                    for l in board["layers"]:
                        p = (base / l["file"]).resolve()
                        if not p.exists():
                            problems.append(f"{r['data']}: missing layer {l['file']}")
                        elif sha256(p.read_bytes()) != l["sha256"]:
                            problems.append(f"{l['file']}: layer hash differs")
    try:
        R.verify_total(renders)
    except ValueError as error:
        problems.append(str(error))
    on_disk = {p.relative_to(OUT).as_posix() for p in OUT.rglob("*") if p.is_file() and "renders" in p.parts}
    for rel in sorted(on_disk - renders.keys()):
        problems.append(f"{rel}: render file is not covered by a receipt")
    scan_output()
    if problems:
        raise SystemExit("\n".join(problems))
    print("pcb-explorer: check passed")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--hardware", type=Path, help="root of the hardware repository checkout")
    b.add_argument("--source", action="append", default=[], metavar="NAME=PATH",
                   help="named additional source root (pan-r2 for the fabrication artwork and tables)")
    sub.add_parser("check")
    s = sub.add_parser("scan")
    s.add_argument("--rules", type=Path, help="the owner's private rules JSON (never committed)")
    s.add_argument("--site", type=Path, help="a built site/ folder to scan as well")
    args = ap.parse_args(argv)
    if args.cmd == "build":
        sources = {}
        for option in args.source:
            name, sep, folder = option.partition("=")
            if not sep or name != PAN.CAM_ROOT or not folder or name in sources:
                b.error(f"expected one --source {PAN.CAM_ROOT}=<R2 working files>")
            sources[name] = Path(folder)
        build(args.hardware, sources)
    elif args.cmd == "check":
        check()
    else:
        scan_output(args.rules, args.site)
        print("pcb-explorer: scan passed" + (" (with private rules)" if args.rules else "") + (" (with built site)" if args.site else ""))


if __name__ == "__main__":
    main()
