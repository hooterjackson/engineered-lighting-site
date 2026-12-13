"""Read a native KiCad board and draw it, for the PCB Explorer.

Standard library only, like the rest of tools/pcb. The explorer draws every new
board from its own native .kicad_pcb so the layer art, the hit targets and the
mirrored back view all come from one coordinate system:

  - world space is native KiCad millimetres, x right, y down, unmirrored;
  - a footprint's local items are rotated by the footprint angle and then
    translated; pads carry their absolute angle in the file (KiCad 6+);
  - flipped footprints already store mirrored local geometry, so nothing here
    mirrors anything. The back view is one transform applied in the browser.

Only geometry is read. Text, 3D models, embedded files and personal settings are
ignored; nothing from them reaches the published SVG.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

# --------------------------------------------------------------------------
# S-expressions

_TOKEN = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+')


def parse_sexp(text: str):
    """Parse KiCad's s-expression text into nested Python lists of strings."""
    stack: list[list] = [[]]
    for m in _TOKEN.finditer(text):
        tok = m.group(0)
        if tok == "(":
            node: list = []
            stack[-1].append(node)
            stack.append(node)
        elif tok == ")":
            stack.pop()
        elif tok[0] == '"':
            stack[-1].append(Str(bytes(tok[1:-1], "utf-8").decode("unicode_escape")
                                 if "\\" in tok else tok[1:-1]))
        else:
            stack[-1].append(tok)
    if len(stack) != 1:
        raise ValueError("unbalanced s-expression")
    return stack[0][0]


class Str(str):
    """A quoted string, kept apart from bare atoms."""


def head(node):
    return node[0] if isinstance(node, list) and node else None


def children(node, name):
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == name]


def child(node, name):
    for c in node[1:]:
        if isinstance(c, list) and c and c[0] == name:
            return c
    return None


def value(node, name, default=None):
    c = child(node, name)
    return c[1] if c is not None and len(c) > 1 else default


def num(node, name, default=None):
    v = value(node, name)
    return float(v) if v is not None else default


def xy_of(node):
    return (float(node[1]), float(node[2]))


# --------------------------------------------------------------------------
# Geometry


def rot(x: float, y: float, deg: float):
    """KiCad's rotation: positive angles turn anticlockwise on screen (y down)."""
    if not deg:
        return x, y
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return x * c + y * s, -x * s + y * c


def fmt(v: float) -> str:
    """Micrometre precision: far below anything drawn or hit-tested here."""
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def arc_path(start, mid, end, move=True) -> str:
    """SVG arc through three points (KiCad's start/mid/end form)."""
    (sx, sy), (mx, my), (ex, ey) = start, mid, end
    d = 2 * (sx * (my - ey) + mx * (ey - sy) + ex * (sy - my))
    if abs(d) < 1e-12:
        return (f"M{fmt(sx)} {fmt(sy)}" if move else "") + f"L{fmt(ex)} {fmt(ey)}"
    ux = ((sx * sx + sy * sy) * (my - ey) + (mx * mx + my * my) * (ey - sy) + (ex * ex + ey * ey) * (sy - my)) / d
    uy = ((sx * sx + sy * sy) * (ex - mx) + (mx * mx + my * my) * (sx - ex) + (ex * ex + ey * ey) * (mx - sx)) / d
    r = math.hypot(sx - ux, sy - uy)
    cross = (mx - sx) * (ey - my) - (my - sy) * (ex - mx)
    sweep = 1 if cross > 0 else 0
    side_mid = (ex - sx) * (my - sy) - (ey - sy) * (mx - sx)
    side_ctr = (ex - sx) * (uy - sy) - (ey - sy) * (ux - sx)
    large = 1 if side_mid * side_ctr > 0 else 0
    out = f"M{fmt(sx)} {fmt(sy)}" if move else ""
    if math.hypot(ex - sx, ey - sy) < 1e-9:  # a full circle drawn as one arc
        ox, oy = 2 * ux - sx, 2 * uy - sy
        return out + (f"A{fmt(r)} {fmt(r)} 0 1 {sweep} {fmt(ox)} {fmt(oy)}"
                      f"A{fmt(r)} {fmt(r)} 0 1 {sweep} {fmt(sx)} {fmt(sy)}")
    return out + f"A{fmt(r)} {fmt(r)} 0 {large} {sweep} {fmt(ex)} {fmt(ey)}"


def circle_path(cx, cy, r) -> str:
    return (f"M{fmt(cx - r)} {fmt(cy)}a{fmt(r)} {fmt(r)} 0 1 0 {fmt(2 * r)} 0"
            f"a{fmt(r)} {fmt(r)} 0 1 0 {fmt(-2 * r)} 0Z")


def poly_path(points) -> str:
    if not points:
        return ""
    return "M" + "L".join(f"{fmt(x)} {fmt(y)}" for x, y in points) + "Z"


def rounded_rect_points(w, h, r, seg=4):
    """Outline of a centred w x h rectangle with corner radius r, as points."""
    r = max(0.0, min(r, w / 2, h / 2))
    if r <= 1e-9:
        return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    pts = []
    corners = [(w / 2 - r, -h / 2 + r, -90), (w / 2 - r, h / 2 - r, 0),
               (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180)]
    for cx, cy, a0 in corners:
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def bbox_of(points):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return [min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)]


def union_box(a, b):
    if a is None:
        return b
    if b is None:
        return a
    x0, y0 = min(a[0], b[0]), min(a[1], b[1])
    x1, y1 = max(a[0] + a[2], b[0] + b[2]), max(a[1] + a[3], b[1] + b[3])
    return [x0, y0, x1 - x0, y1 - y0]


def r4(v):
    """Round a published coordinate to the micrometre (the name predates the change)."""
    v = round(v + 0.0, 3)
    return 0.0 if v == 0 else v


LAYER_IDS = {
    "F.Cu": "F_Cu", "B.Cu": "B_Cu", "F.Mask": "F_Mask", "B.Mask": "B_Mask",
    "F.SilkS": "F_Silkscreen", "B.SilkS": "B_Silkscreen", "Edge.Cuts": "Edge_Cuts",
    "F.Fab": "F_Fab", "B.Fab": "B_Fab", "Dwgs.User": "Dwgs_User", "Cmts.User": "Cmts_User",
    "Eco1.User": "Eco1_User", "Eco2.User": "Eco2_User", "F.Paste": "F_Paste", "B.Paste": "B_Paste",
}
for i in range(1, 31):
    LAYER_IDS[f"In{i}.Cu"] = f"In{i}_Cu"
    LAYER_IDS[f"User.{i}"] = f"User_{i}"


# --------------------------------------------------------------------------
# The board model

SHAPES = {"circle": 0, "rect": 1, "oval": 2, "trapezoid": 3, "roundrect": 4,
          "chamfered": 5, "custom": 6}
ATTRS = {"thru_hole": 0, "smd": 1, "connect": 2, "np_thru_hole": 3}


@dataclass
class Pad:
    number: str
    kind: str            # thru_hole | smd | connect | np_thru_hole
    shape: str
    xy: tuple
    size: tuple
    angle: float         # absolute, degrees
    layers: list
    net: str = ""
    rratio: float = 0.0
    drill: tuple | None = None   # (w, h) ; h == w for round
    drill_offset: tuple = (0.0, 0.0)
    outline: list = field(default_factory=list)   # world points (custom / all)
    paths: list = field(default_factory=list)     # world points per primitive (custom)

    @property
    def through(self):
        return self.kind in ("thru_hole", "np_thru_hole")


@dataclass
class Graphic:
    layer: str
    d: str               # SVG path data in world space
    width: float         # stroke width (0 = filled only)
    filled: bool
    box: list | None = None
    start: tuple | None = None   # open line or arc: its end points and its
    end: tuple | None = None     # drawing command each way, for outline chaining
    fwd: str = ""
    back: str = ""


@dataclass
class Footprint:
    ref: str
    lib: str
    value: str
    layer: str
    xy: tuple
    angle: float
    attrs: list
    descr: str
    pads: list
    graphics: list
    props: dict

    @property
    def side(self):
        return "B" if self.layer.startswith("B.") else "F"


@dataclass
class Board:
    version: str
    thickness: float
    title: dict
    copper: list           # copper layer names in stack order
    layer_names: dict      # canonical -> user name
    footprints: list
    graphics: list         # board-level gr_* items
    tracks: list           # (layer, width, d, net, box)
    vias: list             # (xy, size, drill, layers, net)
    zones: list            # (net, layer, d, box)
    nets: list


def _pts(node):
    out = []
    pts = child(node, "pts")
    if pts is None:
        return out
    for p in pts[1:]:
        if head(p) == "xy":
            out.append(xy_of(p))
        elif head(p) == "arc":  # an arc segment inside a polygon
            s, m, e = xy_of(child(p, "start")), xy_of(child(p, "mid")), xy_of(child(p, "end"))
            cx, cy, r, a0, a1 = _arc_params(s, m, e)
            steps = max(4, int(abs(a1 - a0) / math.radians(10)))
            for i in range(steps + 1):
                a = a0 + (a1 - a0) * i / steps
                out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out


def _arc_params(s, m, e):
    (sx, sy), (mx, my), (ex, ey) = s, m, e
    d = 2 * (sx * (my - ey) + mx * (ey - sy) + ex * (sy - my))
    ux = ((sx * sx + sy * sy) * (my - ey) + (mx * mx + my * my) * (ey - sy) + (ex * ex + ey * ey) * (sy - my)) / d
    uy = ((sx * sx + sy * sy) * (ex - mx) + (mx * mx + my * my) * (sx - ex) + (ex * ex + ey * ey) * (mx - sx)) / d
    r = math.hypot(sx - ux, sy - uy)
    a0 = math.atan2(sy - uy, sx - ux)
    am = math.atan2(my - uy, mx - ux)
    a1 = math.atan2(ey - uy, ex - ux)
    # choose the direction that passes through the mid point
    def norm(a):
        while a < 0:
            a += 2 * math.pi
        return a
    if norm(am - a0) <= norm(a1 - a0):
        a1 = a0 + norm(a1 - a0)
    else:
        a1 = a0 - norm(a0 - a1)
    return ux, uy, r, a0, a1


def _stroke_width(node):
    st = child(node, "stroke")
    if st is not None:
        return num(st, "width", 0.0)
    return num(node, "width", 0.0)


def _filled(node):
    f = value(node, "fill")
    if isinstance(f, list):
        f = value(f if f[0] != "type" else ["fill", f], "type")
    return f in ("yes", "solid")


def _graphic(node, tf):
    """A gr_* or fp_* item as world-space SVG path data. tf maps local -> world."""
    kind = node[0].split("_", 1)[1]
    layer = value(node, "layer")
    width = _stroke_width(node)
    filled = _filled(node)
    pts: list = []
    ends = None
    if kind == "line":
        a, b = tf(*xy_of(child(node, "start"))), tf(*xy_of(child(node, "end")))
        d = f"M{fmt(a[0])} {fmt(a[1])}L{fmt(b[0])} {fmt(b[1])}"
        pts = [a, b]
        ends = (a, b, f"L{fmt(b[0])} {fmt(b[1])}", f"L{fmt(a[0])} {fmt(a[1])}")
    elif kind == "arc":
        s, m, e = (tf(*xy_of(child(node, k))) for k in ("start", "mid", "end"))
        d = arc_path(s, m, e)
        cx, cy, r, a0, a1 = _arc_params(s, m, e)
        pts = [s, m, e] + [(cx + r * math.cos(a0 + (a1 - a0) * i / 32), cy + r * math.sin(a0 + (a1 - a0) * i / 32)) for i in range(33)]
        ends = (s, e, arc_path(s, m, e, move=False), arc_path(e, m, s, move=False))
    elif kind == "circle":
        c = tf(*xy_of(child(node, "center")))
        e = tf(*xy_of(child(node, "end")))
        r = math.hypot(e[0] - c[0], e[1] - c[1])
        d = circle_path(c[0], c[1], r)
        pts = [(c[0] - r, c[1] - r), (c[0] + r, c[1] + r)]
    elif kind == "rect":
        (x0, y0), (x1, y1) = xy_of(child(node, "start")), xy_of(child(node, "end"))
        pts = [tf(x0, y0), tf(x1, y0), tf(x1, y1), tf(x0, y1)]
        d = poly_path(pts)
    elif kind == "poly":
        pts = [tf(*p) for p in _pts(node)]
        d = poly_path(pts)
    elif kind == "curve":
        p = [tf(*xy_of(q)) for q in child(node, "pts")[1:] if head(q) == "xy"]
        if len(p) != 4:
            return None
        d = (f"M{fmt(p[0][0])} {fmt(p[0][1])}C{fmt(p[1][0])} {fmt(p[1][1])} "
             f"{fmt(p[2][0])} {fmt(p[2][1])} {fmt(p[3][0])} {fmt(p[3][1])}")
        pts = p
    else:
        return None
    if not pts:
        return None
    box = bbox_of(pts)
    pad = width / 2
    box = [box[0] - pad, box[1] - pad, box[2] + 2 * pad, box[3] + 2 * pad]
    g = Graphic(layer=layer, d=d, width=width, filled=filled, box=box)
    if ends:
        g.start, g.end, g.fwd, g.back = ends
    return g


def _pad(node, fx, fy, fangle):
    number = node[1] if len(node) > 1 else ""
    kind = node[2]
    shape = node[3]
    at = child(node, "at")
    lx, ly = float(at[1]), float(at[2])
    angle = float(at[3]) if len(at) > 3 else 0.0
    wx, wy = rot(lx, ly, fangle)
    xy = (fx + wx, fy + wy)
    size = xy_of(child(node, "size"))
    layers = [str(x) for x in (child(node, "layers") or [None])[1:]]
    net = value(node, "net", "") or ""
    rratio = num(node, "roundrect_rratio", 0.0)
    drill = None
    offset = (0.0, 0.0)
    dn = child(node, "drill")
    if dn is not None:
        vals = [x for x in dn[1:] if not isinstance(x, list)]
        if vals and vals[0] == "oval":
            vals = vals[1:]
            drill = (float(vals[0]), float(vals[1]) if len(vals) > 1 else float(vals[0]))
        elif vals:
            drill = (float(vals[0]), float(vals[0]))
        off = child(dn, "offset")
        if off is not None:
            offset = xy_of(off)
    pad = Pad(number=str(number), kind=kind, shape=shape, xy=xy, size=size, angle=angle,
              layers=layers, net=str(net), rratio=rratio, drill=drill, drill_offset=offset)
    w, h = size
    if shape == "circle":
        local = [(w / 2 * math.cos(2 * math.pi * i / 24), w / 2 * math.sin(2 * math.pi * i / 24)) for i in range(24)]
    elif shape == "oval":
        local = rounded_rect_points(w, h, min(w, h) / 2, seg=6)
    elif shape == "roundrect":
        local = rounded_rect_points(w, h, rratio * min(w, h), seg=3)
    elif shape == "trapezoid":
        dlt = child(node, "rect_delta")
        dx, dy = (xy_of(dlt) if dlt is not None else (0.0, 0.0))
        local = [(-w / 2 - dy / 2, -h / 2 + dx / 2), (w / 2 + dy / 2, -h / 2 - dx / 2),
                 (w / 2 - dy / 2, h / 2 + dx / 2), (-w / 2 + dy / 2, h / 2 - dx / 2)]
    else:
        local = rounded_rect_points(w, h, 0)
    to_world = lambda px, py: (xy[0] + rot(px, py, angle)[0], xy[1] + rot(px, py, angle)[1])
    if shape == "custom":
        anchor = value(child(node, "options") or [None], "anchor", "rect")
        base = [(w / 2 * math.cos(2 * math.pi * i / 16), w / 2 * math.sin(2 * math.pi * i / 16)) for i in range(16)] \
            if anchor == "circle" else rounded_rect_points(w, h, 0)
        pad.paths.append([to_world(*p) for p in base])
        prims = child(node, "primitives")
        for prim in (prims[1:] if prims else []):
            g = _graphic([("gr_" + prim[0].split("_", 1)[1])] + prim[1:], lambda a, b: to_world(a, b)) \
                if head(prim) and head(prim).startswith("gr_") else None
            if head(prim) == "gr_poly":
                pad.paths.append([to_world(*p) for p in _pts(prim)])
            elif g is not None:
                pad.paths.append(g)  # stroked primitive kept as Graphic
        allpts = []
        for p in pad.paths:
            allpts += (p if isinstance(p, list) else [(p.box[0], p.box[1]), (p.box[0] + p.box[2], p.box[1] + p.box[3])])
        pad.outline = allpts
    else:
        pad.outline = [to_world(*p) for p in local]
    return pad


def _footprint(node):
    lib = str(node[1]) if len(node) > 1 and not isinstance(node[1], list) else ""
    layer = value(node, "layer", "F.Cu")
    at = child(node, "at")
    fx, fy = float(at[1]), float(at[2])
    fangle = float(at[3]) if len(at) > 3 else 0.0
    props = {}
    for p in children(node, "property"):
        if len(p) > 2:
            props[str(p[1])] = str(p[2])
    for t in children(node, "fp_text"):  # older files
        if len(t) > 2 and t[1] in ("reference", "value"):
            props.setdefault("Reference" if t[1] == "reference" else "Value", str(t[2]))
    attr = child(node, "attr")
    attrs = [str(a) for a in attr[1:]] if attr else []
    tf = lambda x, y: (fx + rot(x, y, fangle)[0], fy + rot(x, y, fangle)[1])
    graphics = []
    for c in node[1:]:
        if head(c) in ("fp_line", "fp_arc", "fp_circle", "fp_rect", "fp_poly", "fp_curve"):
            g = _graphic(c, tf)
            if g is not None:
                graphics.append(g)
    pads = [_pad(c, fx, fy, fangle) for c in children(node, "pad")]
    return Footprint(ref=props.get("Reference", ""), lib=lib, value=props.get("Value", ""),
                     layer=layer, xy=(fx, fy), angle=fangle, attrs=attrs,
                     descr=str(value(node, "descr", "") or ""), pads=pads, graphics=graphics, props=props)


def load_board(text: str) -> Board:
    root = parse_sexp(text)
    if head(root) != "kicad_pcb":
        raise ValueError("not a kicad_pcb file")
    version = str(value(root, "version", ""))
    general = child(root, "general")
    thickness = num(general, "thickness", 0.0) if general else 0.0
    tb = child(root, "title_block")
    title = {}
    if tb is not None:
        for c in tb[1:]:
            if isinstance(c, list) and len(c) > 1:
                title[str(c[0]) if c[0] != "comment" else f"comment{c[1]}"] = str(c[-1])
    copper, names = [], {}
    layers = child(root, "layers")
    for l in (layers[1:] if layers else []):
        name = str(l[1])
        names[name] = str(l[3]) if len(l) > 3 else name
        if name.endswith(".Cu"):
            copper.append(name)
    # stack order: F.Cu, In1..InN, B.Cu
    def cu_key(n):
        if n == "F.Cu":
            return 0
        if n == "B.Cu":
            return 999
        m = re.match(r"In(\d+)\.Cu", n)
        return int(m.group(1)) if m else 500
    copper.sort(key=cu_key)

    footprints, graphics, tracks, vias, zones = [], [], [], [], []
    ident = lambda x, y: (x, y)
    nets = set()
    for c in root[1:]:
        h = head(c)
        if h == "footprint":
            fp = _footprint(c)
            footprints.append(fp)
            for p in fp.pads:
                if p.net:
                    nets.add(p.net)
        elif h in ("gr_line", "gr_arc", "gr_circle", "gr_rect", "gr_poly", "gr_curve"):
            g = _graphic(c, ident)
            if g is not None:
                graphics.append(g)
        elif h == "segment":
            a, b = xy_of(child(c, "start")), xy_of(child(c, "end"))
            w = num(c, "width", 0.0)
            box = bbox_of([a, b])
            box = [box[0] - w / 2, box[1] - w / 2, box[2] + w, box[3] + w]
            tracks.append((value(c, "layer"), w, f"M{fmt(a[0])} {fmt(a[1])}L{fmt(b[0])} {fmt(b[1])}",
                           str(value(c, "net", "") or ""), box, (a, b)))
        elif h == "arc":
            s, m, e = (xy_of(child(c, k)) for k in ("start", "mid", "end"))
            w = num(c, "width", 0.0)
            box = bbox_of([s, m, e])
            box = [box[0] - w / 2, box[1] - w / 2, box[2] + w, box[3] + w]
            tracks.append((value(c, "layer"), w, arc_path(s, m, e), str(value(c, "net", "") or ""), box, (s, m, e)))
        elif h == "via":
            at = xy_of(child(c, "at"))
            ly = [str(x) for x in (child(c, "layers") or [None])[1:]]
            vias.append((at, num(c, "size", 0.0), num(c, "drill", 0.0), ly, str(value(c, "net", "") or "")))
        elif h == "zone":
            net = str(value(c, "net_name", "") or value(c, "net", "") or "")
            for fpoly in children(c, "filled_polygon"):
                layer = value(fpoly, "layer")
                pts = _pts(fpoly)
                if pts:
                    zones.append((net, layer, poly_path(pts), bbox_of(pts)))
        elif h == "net" and len(c) > 1:
            nets.add(str(c[-1]))
    for t in tracks:
        if t[3]:
            nets.add(t[3])
    nets.discard("")
    return Board(version=version, thickness=thickness, title=title, copper=copper, layer_names=names,
                 footprints=footprints, graphics=graphics, tracks=tracks, vias=vias, zones=zones,
                 nets=sorted(nets))


# --------------------------------------------------------------------------
# Drawing


def pad_on(pad: Pad, layer: str) -> bool:
    for l in pad.layers:
        if l == layer:
            return True
        if l.startswith("*.") and layer.endswith(l[1:]):
            return True
        if l == "F&B.Cu" and layer in ("F.Cu", "B.Cu"):
            return True
    return False


def pad_d(pad: Pad, grow: float = 0.0) -> str:
    """Filled outline of a pad (optionally grown, for mask openings)."""
    if pad.shape == "custom":
        out = []
        for p in pad.paths:
            if isinstance(p, list):
                out.append(poly_path(p))
            else:
                out.append(p.d)
        return "".join(out)
    if grow:
        w, h = pad.size[0] + 2 * grow, pad.size[1] + 2 * grow
        if pad.shape == "circle":
            return circle_path(pad.xy[0], pad.xy[1], w / 2)
        r = {"oval": min(w, h) / 2, "roundrect": pad.rratio * min(pad.size) + grow}.get(pad.shape, grow)
        local = rounded_rect_points(w, h, r, seg=3)
        pts = [(pad.xy[0] + rot(x, y, pad.angle)[0], pad.xy[1] + rot(x, y, pad.angle)[1]) for x, y in local]
        return poly_path(pts)
    if pad.shape == "circle":
        return circle_path(pad.xy[0], pad.xy[1], pad.size[0] / 2)
    return poly_path(pad.outline)


def drill_d(pad: Pad) -> str:
    if not pad.drill:
        return ""
    w, h = pad.drill
    ox, oy = rot(*pad.drill_offset, pad.angle)
    cx, cy = pad.xy[0] + ox, pad.xy[1] + oy
    if abs(w - h) < 1e-9:
        return circle_path(cx, cy, w / 2)
    local = rounded_rect_points(w, h, min(w, h) / 2, seg=6)
    return poly_path([(cx + rot(x, y, pad.angle)[0], cy + rot(x, y, pad.angle)[1]) for x, y in local])


def svg_doc(view, layer_id, body) -> str:
    x, y, w, h = view
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{fmt(x)} {fmt(y)} {fmt(w)} {fmt(h)}" '
            f'data-layer="{layer_id}">\n{body}</svg>\n')


def _filled_group(ds):
    ds = [d for d in ds if d]
    if not ds:
        return ""
    return '<path fill="currentColor" fill-rule="nonzero" d="' + "".join(ds) + '"/>\n'


def _stroked_groups(items):
    """items: (width, d). One path per stroke width keeps files small."""
    by = {}
    for w, d in items:
        by.setdefault(round(w, 4), []).append(d)
    out = []
    for w in sorted(by):
        out.append(f'<path fill="none" stroke="currentColor" stroke-width="{fmt(max(w, 0.02))}" '
                   f'stroke-linecap="round" stroke-linejoin="round" d="{"".join(by[w])}"/>\n')
    return "".join(out)


def render_copper(board: Board, layer: str, view) -> str:
    fills, strokes = [], []
    for net, zl, d, _ in board.zones:
        if zl == layer:
            fills.append(d)
    for fp in board.footprints:
        for p in fp.pads:
            if p.kind == "np_thru_hole" and not (p.size[0] > (p.drill or (0, 0))[0] + 1e-6):
                continue
            if pad_on(p, layer):
                if p.shape == "custom":
                    for prim in p.paths:
                        if isinstance(prim, list):
                            fills.append(poly_path(prim))
                        elif prim.width and not prim.filled:
                            strokes.append((prim.width, prim.d))
                        else:
                            fills.append(prim.d)
                else:
                    fills.append(pad_d(p))
        for g in fp.graphics:
            if g.layer == layer:
                (fills.append(g.d) if g.filled else strokes.append((g.width, g.d)))
    for g in board.graphics:
        if g.layer == layer:
            (fills.append(g.d) if g.filled else strokes.append((g.width, g.d)))
    for tl, w, d, net, box, _ in board.tracks:
        if tl == layer:
            strokes.append((w, d))
    for at, size, drill, ly, net in board.vias:
        if _via_on(board, ly, layer):
            fills.append(circle_path(at[0], at[1], size / 2))
    return svg_doc(view, layer.replace(".", "_"), _filled_group(fills) + _stroked_groups(strokes))


def _via_on(board, vlayers, layer):
    if len(vlayers) == 2 and vlayers[0] in board.copper and vlayers[1] in board.copper:
        i0, i1 = board.copper.index(vlayers[0]), board.copper.index(vlayers[1])
        i = board.copper.index(layer) if layer in board.copper else -1
        return min(i0, i1) <= i <= max(i0, i1)
    return layer in vlayers


def render_holes(board: Board, view) -> str:
    ds = []
    for fp in board.footprints:
        for p in fp.pads:
            if p.drill:
                ds.append(drill_d(p))
    for at, size, drill, ly, net in board.vias:
        if drill:
            ds.append(circle_path(at[0], at[1], drill / 2))
    return svg_doc(view, "Holes", _filled_group(ds))


def render_graphics_layer(board: Board, layer: str, view, layer_id=None, include_pads=False) -> str:
    fills, strokes = [], []
    for fp in board.footprints:
        for g in fp.graphics:
            if g.layer == layer:
                (fills.append(g.d) if g.filled else strokes.append((g.width, g.d)))
        if include_pads:
            for p in fp.pads:
                if pad_on(p, layer):
                    fills.append(pad_d(p))
    for g in board.graphics:
        if g.layer == layer:
            (fills.append(g.d) if g.filled else strokes.append((g.width, g.d)))
    for net, zl, d, _ in board.zones:
        if zl == layer:
            fills.append(d)
    return svg_doc(view, layer_id or layer.replace(".", "_"), _filled_group(fills) + _stroked_groups(strokes))


def outline_paths(board: Board):
    return [g for g in board.graphics if g.layer == "Edge.Cuts"] + \
           [g for fp in board.footprints for g in fp.graphics if g.layer == "Edge.Cuts"]


def outline_d(board: Board, tol: float = 2e-3) -> str:
    """The Edge.Cuts outline as closed sub-paths, for an even-odd substrate fill."""
    parts, open_ = [], []
    for g in outline_paths(board):
        (open_ if g.start is not None else parts).append(g)
    out = [g.d if g.d.endswith("Z") or g.start is None else g.d for g in parts]
    near = lambda p, q: abs(p[0] - q[0]) <= tol and abs(p[1] - q[1]) <= tol
    used = [False] * len(open_)
    for i, g in enumerate(open_):
        if used[i]:
            continue
        used[i] = True
        first, cur = g.start, g.end
        d = [f"M{fmt(first[0])} {fmt(first[1])}", g.fwd]
        while not near(cur, first):
            nxt = None
            for j, h in enumerate(open_):
                if used[j]:
                    continue
                if near(h.start, cur):
                    nxt, cmd, cur2 = j, h.fwd, h.end
                    break
                if near(h.end, cur):
                    nxt, cmd, cur2 = j, h.back, h.start
                    break
            if nxt is None:
                break  # an open outline: leave it unfilled rather than guess
            used[nxt] = True
            d.append(cmd)
            cur = cur2
        if near(cur, first):
            out.append("".join(d) + "Z")
    return "".join(out)


def board_box(board: Board):
    box = None
    for g in outline_paths(board):
        box = union_box(box, g.box)
    if box is None:
        for fp in board.footprints:
            for p in fp.pads:
                box = union_box(box, bbox_of(p.outline))
    return box


def items_on(board: Board, layer: str) -> int:
    n = sum(1 for z in board.zones if z[1] == layer) + sum(1 for t in board.tracks if t[0] == layer)
    n += sum(1 for g in board.graphics if g.layer == layer)
    for fp in board.footprints:
        n += sum(1 for p in fp.pads if pad_on(p, layer)) + sum(1 for g in fp.graphics if g.layer == layer)
    return n


# --------------------------------------------------------------------------
# Hit-target data in the Doc 9 schema (el-pcb/1 components)


def pad_record(p: Pad):
    # Defaults are left out to keep large boards light: rot 0, shape 1 (rect),
    # attr 1 (surface mount). The browser restores them.
    rec = {"n": p.number, "net": p.net, "xy": [r4(p.xy[0]), r4(p.xy[1])],
           "size": [r4(p.size[0]), r4(p.size[1])]}
    if r4(p.angle % 360):
        rec["rot"] = r4(p.angle % 360)
    if SHAPES.get(p.shape, 1) != 1:
        rec["shape"] = SHAPES.get(p.shape, 1)
    if ATTRS.get(p.kind, 1) != 1:
        rec["attr"] = ATTRS.get(p.kind, 1)
    if p.shape == "roundrect":
        rec["r"] = r4(p.rratio * min(p.size))
    if p.shape == "custom" or p.shape == "trapezoid":
        b = bbox_of(p.outline)
        rec["bbox"] = [r4(v) for v in b]
        rec["shape"] = 6
    if p.through:
        rec["through"] = True
    if p.drill:
        rec["drill"] = [r4(p.drill[0]), r4(p.drill[1])]
    return rec


def footprint_box(fp: Footprint):
    box = None
    for p in fp.pads:
        box = union_box(box, bbox_of(p.outline))
    for g in fp.graphics:
        if g.layer.endswith(("Fab", "CrtYd", "Courtyard")) and g.box:
            box = union_box(box, g.box)
    if box is None:
        box = [fp.xy[0] - 0.5, fp.xy[1] - 0.5, 1.0, 1.0]
    return [r4(v) for v in box]
