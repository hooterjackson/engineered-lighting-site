"""A strict reader for the metric Gerber and Excellon subset used by EL PAN R2."""

from __future__ import annotations

from dataclasses import dataclass, field
from math import atan2, ceil, cos, dist, pi, sin, sqrt, tan, tau
import re

import pcbx_kicad as K

Point = tuple[float, float]

_COORD = re.compile(r"(?:(G0[123]))?X(-?\d+)Y(-?\d+)(?:I(-?\d+)J(-?\d+))?D0([123])")
_APERTURE = re.compile(r"%ADD(\d+)([CR]),([\d.]+)(?:X([\d.]+))?%")


def world(point):
    """Change top projection from CAM y up to the explorer's y down."""
    return point[0], 100 - point[1]


def xy(point):
    return " ".join(K.fmt(v) for v in world(point))


@dataclass(frozen=True)
class Aperture:
    shape: str
    width: float
    height: float


@dataclass(frozen=True)
class Flash:
    at: Point
    aperture: Aperture

    def svg(self):
        x, y = world(self.at)
        w, h = self.aperture.width, self.aperture.height
        if self.aperture.shape == "C":
            return K.circle_path(x, y, w / 2)
        return K.poly_path([(x-w/2, y-h/2), (x+w/2, y-h/2),
                            (x+w/2, y+h/2), (x-w/2, y+h/2)])


@dataclass(frozen=True)
class Segment:
    start: Point
    end: Point
    center: Point | None = None
    clockwise: bool = False

    @property
    def radius(self):
        return dist(self.start, self.center)

    @property
    def sweep(self):
        cx, cy = self.center
        a = atan2(self.start[1] - cy, self.start[0] - cx)
        b = atan2(self.end[1] - cy, self.end[0] - cx)
        direction = -1 if self.clockwise else 1
        return direction * ((direction * (b - a)) % tau or tau)

    def svg(self):
        if self.center is None:
            return "L" + xy(self.end)
        r = K.fmt(self.radius)
        return f"A{r} {r} 0 {int(abs(self.sweep) > pi + 1e-9)} {int(self.clockwise)} {xy(self.end)}"

    def points(self, tolerance=0.0002):
        if self.center is None:
            return [self.start, self.end]
        cx, cy = self.center
        theta = atan2(self.start[1] - cy, self.start[0] - cx)
        sweep, r = self.sweep, self.radius
        steps = max(8, ceil(abs(sweep) * sqrt(r / (8 * tolerance))))
        points = [(cx + r * cos(theta + sweep * i / steps),
                   cy + r * sin(theta + sweep * i / steps)) for i in range(1, steps)]
        return [self.start, *points, self.end]


@dataclass
class Path:
    width: float
    region: bool
    segments: list[Segment] = field(default_factory=list)

    @property
    def start(self):
        return self.segments[0].start

    @property
    def end(self):
        return self.segments[-1].end

    def svg(self):
        return "M" + xy(self.start) + "".join(s.svg() for s in self.segments) + ("Z" if self.region else "")

    def points(self):
        return [self.start] + [p for segment in self.segments for p in segment.points()[1:]]

    def circle(self):
        """Recognize a closed circular route from its actual arc commands."""
        first = self.segments[0]
        if (self.region or self.start != self.end or first.center is None
                or any(s.center != first.center or not abs(s.radius - first.radius) < 1e-6
                       or s.clockwise != first.clockwise for s in self.segments)
                or abs(abs(sum(s.sweep for s in self.segments)) - tau) > 1e-7):
            raise ValueError("Expected a full Gerber circle")
        return first.center, first.radius, self.width


@dataclass
class Gerber:
    flashes: list[Flash] = field(default_factory=list)
    paths: list[Path] = field(default_factory=list)

    def layer_body(self):
        fills = [f.svg() for f in self.flashes] + [p.svg() for p in self.paths if p.region]
        strokes = [(p.width, p.svg()) for p in self.paths if not p.region]
        return K._filled_group(fills) + K._stroked_groups(strokes)


def read_gerber(text):
    for header in ("%FSLAX36Y36*%", "%MOMM*%", "%LPD*%", "G75*"):
        if header not in text.splitlines():
            raise ValueError("Expected absolute metric 3.6 Gerber with multiquadrant arcs")
    image = Gerber()
    aperture_table = {}
    aperture = None
    position = None
    mode = "G01"
    active = None
    region = False
    ended = False
    tokens = re.findall(r"%[^%]*%|[^*\s][^*]*\*", text)
    if "".join(tokens) != re.sub(r"[\r\n]", "", text):
        raise ValueError("Malformed Gerber command terminators")
    for token in tokens:
        cmd = token.replace("*", "")
        if ended:
            raise ValueError("Data after Gerber M02")
        if cmd.startswith("G04") or cmd in ("%FSLAX36Y36%", "%MOMM%", "%LPD%", "G75"):
            continue
        if match := _APERTURE.fullmatch(cmd):
            number, shape, w, h = match.groups()
            if (shape == "R") != (h is not None):
                raise ValueError("Invalid Gerber aperture dimensions")
            aperture_table[int(number)] = Aperture(shape, float(w), float(h or w))
        elif re.fullmatch(r"D\d+", cmd):
            aperture = aperture_table[int(cmd[1:])]
        elif cmd in ("G01", "G02", "G03"):
            mode = cmd
        elif cmd == "G36" and not region:
            region = True
            active = None
        elif cmd == "G37" and region:
            if active is None or active.start != active.end:
                raise ValueError("Gerber region contour must be closed")
            region = False
            active = None
        elif cmd == "M02" and not region:
            ended = True
        elif match := _COORD.fullmatch(cmd):
            inline, x, y, i, j, operation = match.groups()
            mode = inline or mode
            point = int(x) / 1e6, int(y) / 1e6
            if operation == "2":
                if region and active is not None and active.start != active.end:
                    raise ValueError("Gerber region contour must be closed")
                active = None
            elif operation == "3" and aperture is not None and not region:
                image.flashes.append(Flash(point, aperture))
                active = None
            elif operation == "1" and position is not None and (region or aperture and aperture.shape == "C"):
                width = 0.0 if region else aperture.width
                if active is None or active.width != width:
                    active = Path(width, region)
                    image.paths.append(active)
                center = None
                if mode != "G01":
                    if i is None or j is None:
                        raise ValueError("Gerber arc lacks a centre offset")
                    center = round(position[0] + int(i) / 1e6, 6), round(position[1] + int(j) / 1e6, 6)
                    if abs(dist(position, center) - dist(point, center)) > 2e-6:
                        raise ValueError("Invalid Gerber arc radii")
                elif i is not None:
                    raise ValueError("Unexpected arc offset on Gerber line")
                active.segments.append(Segment(position, point, center, mode == "G02"))
            else:
                raise ValueError("Invalid Gerber coordinate operation")
            position = point
        else:
            raise ValueError(f"Unsupported Gerber command {cmd[:50]}")
    if not ended:
        raise ValueError("Missing Gerber M02")
    return image


@dataclass(frozen=True)
class Drill:
    at: Point
    diameter: float
    plated: bool


def read_excellon(text, plated):
    lines = [line.strip() for line in text.splitlines() if line and not line.startswith(";")]
    if lines[:2] != ["M48", "METRIC"] or lines[-1] != "M30":
        raise ValueError("Expected a metric Excellon drill program")
    header = lines.index("%")
    if lines[header-1] != "G90" or lines[header+1] != "G05":
        raise ValueError("Expected absolute Excellon drill hits")
    tools = {}
    for line in lines[2:header-1]:
        match = re.fullmatch(r"T(\d+)C([\d.]+)", line)
        if not match:
            raise ValueError("Unsupported Excellon tool declaration")
        tools[match[1]] = float(match[2])
    drills = []
    diameter = None
    for line in lines[header+2:-1]:
        if match := re.fullmatch(r"T(\d+)", line):
            diameter = tools[match[1]]
        elif diameter and (match := re.fullmatch(r"X(-?\d+\.\d+)Y(-?\d+\.\d+)", line)):
            drills.append(Drill((float(match[1]), float(match[2])), diameter, plated))
        else:
            raise ValueError(f"Unsupported Excellon drill command {line[:50]}")
    return drills


def closed_stroke_area(path):
    """Area with the audit's arc chord tolerance and round outside joins."""
    path.circle()
    points = path.points()
    perimeter = sum(dist(a, b) for a, b in zip(points, points[1:]))
    # The difference between the chamfered outer buffer and mitered inner
    # buffer is width times the centreline length, less the clipped wedges.
    wedge = 0.0
    for i, b in enumerate(points[:-1]):
        a, c = points[i - 1 if i else -2], points[i + 1]
        incoming = atan2(b[1] - a[1], b[0] - a[0])
        outgoing = atan2(c[1] - b[1], c[0] - b[0])
        angle = abs((outgoing - incoming + pi) % tau - pi)
        wedge += tan(angle / 2) - sin(angle) / 2
    return perimeter * path.width - wedge * (path.width / 2) ** 2


def flash_area(flash):
    width, height = flash.aperture.width, flash.aperture.height
    return width * height if flash.aperture.shape == "R" else pi * (width / 2) ** 2


def linear_artwork_area(image):
    """Integrate the union of the rotor's round-ended straight traces and flashes."""
    circles, polygons = [], []
    for flash in image.flashes:
        x, y = flash.at
        rx, ry = flash.aperture.width / 2, flash.aperture.height / 2
        if flash.aperture.shape == "C":
            circles.append((x, y, rx))
        else:
            polygons.append([(x-rx, y-ry), (x+rx, y-ry), (x+rx, y+ry), (x-rx, y+ry)])
    for path in image.paths:
        for segment in path.segments:
            x1, y1 = segment.start
            x2, y2 = segment.end
            radius = path.width / 2
            length = dist(segment.start, segment.end)
            if path.region or segment.center is not None or not length:
                raise ValueError("Area audit expects linear strokes")
            nx, ny = -(y2-y1)*radius/length, (x2-x1)*radius/length
            polygons.append([(x1+nx, y1+ny), (x1-nx, y1-ny), (x2-nx, y2-ny), (x2+nx, y2+ny)])
            circles.extend([(x1, y1, radius), (x2, y2, radius)])
    cuts = sorted({y for poly in polygons for _, y in poly} |
                  {y + d for _, y, r in circles for d in (-r, 0, r)})
    edges = [(a, b) for poly in polygons for a, b in zip(poly, poly[1:] + poly[:1])]

    def section(y, active_circles, active_polygons):
        intervals = []
        for x, cy, r in active_circles:
            delta = sqrt(max(0, r*r - (y-cy)**2))
            intervals.append((x-delta, x+delta))
        for lower, upper in active_polygons:
            values = [ax + (y-ay)*(bx-ax)/(by-ay) for (ax, ay), (bx, by) in (lower, upper)]
            intervals.append((min(values), max(values)))
        right = -float("inf")
        width = 0.0
        for left, end in sorted(intervals):
            width += max(0, end - max(left, right))
            right = max(right, end)
        return width

    def integrate(f, a, b, fa, fm, fb, area, depth=0):
        m = (a + b) / 2
        fl, fr = f((a + m) / 2), f((m + b) / 2)
        left, right = (m-a) * (fa+4*fl+fm)/6, (b-m) * (fm+4*fr+fb)/6
        if depth == 18 or abs(left + right - area) < 1e-9:
            return left + right
        return integrate(f, a, m, fa, fl, fm, left, depth+1) + integrate(f, m, b, fm, fr, fb, right, depth+1)

    area = 0.0
    for a, b in zip(cuts, cuts[1:]):
        m = (a + b) / 2
        active_circles = [(x, y, r) for x, y, r in circles if abs(y-m) < r]
        active_polygons = []
        for i in range(0, len(edges), 4):
            crossing = [e for e in edges[i:i+4] if min(e[0][1], e[1][1]) < m < max(e[0][1], e[1][1])]
            if crossing:
                active_polygons.append(crossing)
        f = lambda y: section(y, active_circles, active_polygons)
        fa, fm, fb = f(a), f(m), f(b)
        area += integrate(f, a, b, fa, fm, fb, (b-a)*(fa+4*fm+fb)/6)
    return area
