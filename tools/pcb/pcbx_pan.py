"""Pinned sources and explorer content for the pan-joint PCB pair."""

from __future__ import annotations

from collections import defaultdict
import csv
from hashlib import sha256
from math import dist, tau
from pathlib import Path

import pcbx_cam as G
import pcbx_kicad as K

CENTER = (50.0, 50.0)
CAM_ROOT = "pan-r2"
INTERFACE = ("vendor/Interface.csv", "263073f6eb575be5a016c48a6354173d219c92d9eedeeba406f0ee4da4e3fa05")
CAM_PINS = {
    "Rotor": {
        ".GTL": "70c9c277320e309ec5f732deee589e9c700fb908d493ac3b809248105c52d2f6",
        ".GBL": "652f6a117944b3ee740090719e1c7aa8dd943bcbeb0f5abe7742b8dc73b091f0",
        ".GTS": "0248e18220124cde3b4ef5a0e70f7751f8540799ba6a76f17801679deadad08c",
        ".GBS": "73ebf20f54d013a4b32f0ef88666c6a258c872b6dfdea5ae7da32407eec89b43",
        ".GBP": "05eef92f3bf17fadca4dc679a99db3f838128b7712fd07e7df55fb73bab6ff23",
        ".GBO": "d268fe5b0552fd9a00233bf02fe1a0c2868a311abb3df66eeb12e2347367eb2b",
        ".GKO": "f0139d7e9f5873f1e79c1f23e1ef0d8aba6306c049c446917aceb8231f3a29ca",
        "-PTH.drl": "b9e1948009467e7375896bad5ff1d22e499e381829286f054e50d8fd614aafff",
    },
    "Stator": {
        ".GTL": "52bf10880fb6dea003bb65633717deeca5262e89321d40ab82b77aa7a75cd86a",
        ".GBL": "a937aa5d7e1f390688d810f5907774bd56bf394e06ccda6bd755aa21a53cb15c",
        ".GTS": "79c0855fc54241eaf498694cebe97bd5a1ee299ed3826c7ff94d04d4414e2635",
        ".GBS": "9f474ad53cb49a01430bc92cec6c1d20ebdc645aed6ba2db70e111f2f4e82624",
        ".GTP": "652ab0b3000e3762fe3c6bfed5c8b14975406835d13d6d042b3662e536e61ebb",
        ".GTO": "c1046ce76dd582cc50dc66af5f0045c7fddac6f1224bd747900f3d6a962798e9",
        ".GKO": "216fc77da28b82553b23de27474a83300a5db210031816b6b434de6923796709",
        "-PTH.drl": "9e91fe44304f8179ffb54933ee3d4c0cbe0e6dd2242533b6aadd7b7fa9fa6f87",
        "-NPTH.drl": "b182871826586da5e7a622e68db6334f48c5bf8a525a6b013d6b98ecd26d427e",
    },
}
TABLE_PINS = {
    "Rotor": (
        "613a02531d6d588eb8273ce2149ff9087a7f606920b67993f7c766ec2bb954c5",
        "aa7998a6ac9e5e281c8eb91dc90a3afd725082441298589bbc3bcf574a829d21",
        "0bb6b4323a9ec7ec872b13378268cb326e9857cd84c9f3e1d8729518000ed546",
    ),
    "Stator": (
        "842e8f43f3a60ba081320dd9d6d15fea4949b77ba5a59fe7d39b6e0ac079d03a",
        "98e1b3a9896073693e4fe07cbee3ff02ea391a7a3d9d8e2e857d4ed8f82ef0e8",
        "018d14f31ff11d5df08b655f10a01c0c936aeffe452ddd76c78b81f8ed27853f",
    ),
}
R1_PINS = {
    "Rotor": ("rotor/OD77/EL-J9-ROTOR-77-R1.kicad_pcb",
              "bb4b8f78c38ced3db3398f41c165ef126d6c75f19081a6183e82f60eb9425138"),
    "Stator": ("stator/j9-stator-r1.kicad_pcb",
               "84443807450034c05f0bb22afd92cd3a7f143e57a624f2b72228f25d691dd02d"),
}
OPEN = [
    "Choose between the single contact plane drawn here and the proposed two-plane split of six spotlight paths and four tilt paths.",
    "Confirm the main controller's J12 motor port for pan and J13 motor port for tilt.",
    "Specify the fixed adapter from C12 J9 (GH6) and J12 and J13 (PA4) to stator J1 (GH14), and the moving harness from rotor J2.",
    "Confirm the hard-gold process over the flush filled and capped vias.",
    "Qualify the wiper hardware, contact force and service life.",
    "Verify the tilt current through the 1 A GH contacts and 1 Mbit/s CAN across the sliding contacts.",
    "The fit depends on relieving the arms and bracket and lowering the yoke 3 mm.",
]
R2_STATUS = {
    "code": "design",
    "detail": "Concept, 13 December 2026. CAM generated and self-checked (0 failed checks, 1 review note). A fabrication quote package was prepared but has not been sent. Nothing has been ordered or built.",
    "evidence": ["CAM self-check and quote package, December 2026 (hardware working files; not published)"],
}
R1_STATUS = {
    "code": "archive",
    "detail": "Prepared for a quotation on 13 December 2026 and replaced the same day. The mount did not fit inside the tube, and it carried only the six spotlight circuits. No record that it was sent.",
    "evidence": ["Design archive and fit review, December 2026 (hardware working files; not published)"],
}
ROTOR_FACES = {"F": "Sliding contact face", "B": "Rear termination face"}
STATOR_FACES = {"F": "Header and wiper-tail face", "B": "Wiper-facing side"}
LAYERS = {
    ".GKO": ("Edge_Cuts", "edge", None, "Board outline", "outer profile and the central bore"),
    ".GTL": ("F_Cu", "copper", "F", "Front copper", "the conductors on the front face"),
    ".GBL": ("B_Cu", "copper", "B", "Back copper", "the conductors on the back face"),
    ".GTS": ("F_Mask", "mask", "F", "Front mask openings", "openings in the front solder mask"),
    ".GBS": ("B_Mask", "mask", "B", "Back mask openings", "openings in the back solder mask"),
    ".GTO": ("F_Silkscreen", "silk", "F", "Front legend", "white pin-one dots on the front"),
    ".GBO": ("B_Silkscreen", "silk", "B", "Back legend", "a white pin-one dot on the back"),
}


def revision(half, current):
    rotor = half == "Rotor"
    board = "pan-" + half.lower()
    common = {"board": board, "sides": ROTOR_FACES if rotor else STATOR_FACES}
    if current:
        stem = "EL-R2-" + half
        return common | {
            "key": board + "-r2", "id": "r2", "kind": "cam", "half": half,
            "label": "R2 · ten tracks (concept)", "short": "R2 concept",
            "source": {"path": stem + ".GTL", "sha256": CAM_PINS[half][".GTL"], "format": "Gerber and Excellon"},
            "status": R2_STATUS, "open": OPEN,
            "changed": ("Fits ten sliding tracks on one face. The six inner tracks serve the spotlight, and the four outer tracks carry tilt power and CAN."
                        if rotor else "Replaces the two separate termination boards with one fixed ring carrying two opposing wiper banks and a stationary pan-motor bypass."),
            "notes": ["The current concept finish is black solder mask with white pin-one dots.",
                      "The assembly concept places J2 on the rear face." if rotor else "The assembly concept places J1 and J3 on the front face. Wiper hardware is still open.",
                      ("Two-layer, 1.60 mm FR-4 ring with 35 µm copper. Hard gold over nickel on the sliding face and ENIG on the rear lands."
                       if rotor else "Two-layer, 1.60 mm FR-4 ring with 35 µm copper and ENIG. The four post holes and twenty wiper holes remain open.")],
        }
    local, digest = R1_PINS[half]
    return common | {
        "key": board + "-r1", "id": "r1", "kind": "native", "archive": True,
        "label": "R1 · six tracks, spotlight only", "short": "R1 · six tracks", "omit_title_block": True,
        "source": {"path": "output/j9-pancake-slip-ring-r1/" + local, "sha256": digest},
        "status": R1_STATUS, "content": "pan-archive",
        "sides": ROTOR_FACES if rotor else {"F": "Wire and wiper termination face", "B": "Rear face"},
        "connects": ([{"label": "Rear wire tails → three isolated spotlight pairs", "to": []},
                      {"label": "Sliding tracks ↔ the archived stator termination boards", "to": ["pan-stator"], "toRev": "r1"}]
                     if rotor else
                     [{"label": "Fixed harness ← C12 J9", "to": ["c12"]},
                      {"label": "Two parallel wiper banks ↔ the archived spotlight rotor", "to": ["pan-rotor"], "toRev": "r1"}]),
        "changed": ("The 77 mm rotor carries six spotlight tracks and rear wire terminations. An 82 mm outline was considered with the same copper geometry."
                    if rotor else "The archived design uses two identical 16 × 10 mm termination boards with six hand-wired contacts each. The drawing shows one of the two boards."),
        "notes": (["Only the 77 mm outline is shown."] if rotor else
                  ["The two spring-contact banks wire in parallel on each spotlight circuit. The contact hardware is separate from the PCB."]),
        "default_layers": {"F": ["Edge_Cuts", "F_Cu", "F_Silkscreen", "Holes"],
                           "B": ["Edge_Cuts", "B_Cu", "B_Silkscreen", "Holes"]},
    }


REVISIONS = [revision(half, current) for half in ("Rotor", "Stator") for current in (True, False)]
FAMILY = {
    "id": "pan-joint", "label": "Pan joint", "boards": [
        {"id": "pan-rotor", "label": "Pan slip ring · rotor",
         "purpose": "The rotating half of the pan-joint slip ring. It carries circuits from the fixed fixture to the moving spotlight and tilt motor.",
         "connects": [
             {"label": "R2 sliding tracks ↔ two wipers per circuit on the fixed stator", "to": ["pan-stator"]},
             {"label": "R2 J2 → tilt motor and spotlight through the heat-sink centre", "to": []},
         ],
         "revisions": ["pan-rotor-r2", "pan-rotor-r1"]},
        {"id": "pan-stator", "label": "Pan slip ring · stator",
         "purpose": "The fixed half of the pan-joint slip ring. Its wipers touch the rotor tracks as the fixture pans.",
         "connects": [
             {"label": "R2 J1 ← C12 J9, J12 and J13 through the proposed adapter harness", "to": ["c12"]},
             {"label": "R2 wiper banks → rotating tracks", "to": ["pan-rotor"]},
             {"label": "R2 J3 → fixed pan motor through the stationary bypass", "to": []},
         ],
         "revisions": ["pan-stator-r2", "pan-stator-r1"]},
    ],
}


def read_pinned(root, relative, wanted):
    raw = (root / relative).read_bytes()
    actual = sha256(raw).hexdigest()
    if actual != wanted:
        raise SystemExit(f"{Path(relative).name}: hash {actual} differs from pinned {wanted}")
    return raw.decode("utf-8-sig")


def read_cam(source_root, rev):
    """Read only the hash-pinned CAM and assembly tables from the named root."""
    if source_root is None:
        raise SystemExit(f"{rev['key']}: supply --source {CAM_ROOT}=<R2 working files>")
    half = rev["half"]
    stem = "EL-R2-" + half
    images, drills, receipt = {}, [], []
    for suffix, digest in CAM_PINS[half].items():
        name = stem + suffix
        text = read_pinned(source_root, f"cam/{half}/{name}", digest)
        if suffix.endswith(".drl"):
            drills.extend(G.read_excellon(text, suffix == "-PTH.drl"))
        else:
            images[suffix] = G.read_gerber(text)
        receipt.append({"file": name, "sha256": digest})
    tables = []
    for path, digest in zip((f"assembly/{stem}-lands.csv", f"assembly/{stem}-holes.csv",
                             f"vendor/{half}/{stem}-Centroid.csv", INTERFACE[0]),
                            (*TABLE_PINS[half], INTERFACE[1])):
        tables.append(list(csv.DictReader(read_pinned(source_root, path, digest).splitlines())))
        receipt.append({"file": Path(path).name, "sha256": digest})
    return images, drills, tables, receipt


def closest(items, point, get_point, label):
    match = min(items, key=lambda item: dist(get_point(item), point))
    delta = dist(get_point(match), point)
    if delta > 0.005:
        raise ValueError(f"{label}: {delta:.6f} mm source residual exceeds 5 µm")
    return match, delta


def at(row):
    return float(row["X_mm"]), float(row["Y_mm"])


def land_net(raw):
    return "T" + raw if raw.isdecimal() else ("" if "_tab" in raw else raw)


def record(number, flash, net, drill=None):
    plated = drill is not None and drill.plated
    pad = K.Pad(number, ("thru_hole" if plated else "np_thru_hole") if drill else "smd",
                "circle" if flash.aperture.shape == "C" else "rect", G.world(flash.at),
                (flash.aperture.width, flash.aperture.height), 0, [], net,
                drill=(drill.diameter, drill.diameter) if drill else None)
    return K.pad_record(pad)


def ring_shape(radius, width, layer="*"):
    return {"t": "ring", "c": CENTER, "r": K.r4(radius), "w": K.r4(width), "l": layer}


def ring_feature(ref, family, side, radius, width, **facts):
    outer = radius + width / 2
    layer = facts.pop("layer", "*")
    return {"ref": ref, "family": family, "side": side, "shapes": [ring_shape(radius, width, layer)],
            "bbox": [K.r4(50-outer), K.r4(50-outer), K.r4(2*outer), K.r4(2*outer)], **facts}


def footprint_bounds(pads):
    x0 = min(p["xy"][0] - p["size"][0] / 2 for p in pads)
    y0 = min(p["xy"][1] - p["size"][1] / 2 for p in pads)
    x1 = max(p["xy"][0] + p["size"][0] / 2 for p in pads)
    y1 = max(p["xy"][1] + p["size"][1] / 2 for p in pads)
    return [K.r4(v) for v in (x0, y0, x1-x0, y1-y0)]


def routes(artwork, start, end):
    found = [p for p in artwork.paths if min(dist(p.start, start) + dist(p.end, end),
                                              dist(p.end, start) + dist(p.start, end)) < 0.005]
    if len(found) != 1:
        raise ValueError(f"Expected one CAM route between {start} and {end}, read {len(found)}")
    return found[0]


def route_feature(ref, family, layer, path, **facts):
    points = [[K.r4(v) for v in G.world(p)] for p in path.points()]
    x, y, w, h = K.bbox_of(points)
    m = path.width / 2
    return {"ref": ref, "family": family, "side": layer[0],
            "shapes": [{"t": "line", "pts": points, "w": path.width, "l": "*"}],
            "bbox": [K.r4(v) for v in (x-m, y-m, w+2*m, h+2*m)], **facts}


FEATURE_FAMILIES = {
    "track": {"label": "Sliding track", "kind": "electrical"},
    "connector": {"label": "Connector", "kind": "electrical"},
    "wiper": {"label": "Wiper tail hole", "kind": "electrical"},
    "via": {"label": "Interlayer via", "kind": "electrical"},
    "post": {"label": "Mounting post hole", "kind": "mechanical"},
    "mask": {"label": "Mask opening", "kind": "material"},
    "body": {"label": "Board body", "kind": "mechanical"},
    "distribution": {"label": "Wiper bank distribution", "kind": "electrical"},
    "bypass": {"label": "Stationary pan bypass", "kind": "electrical"},
}


def verify_rotor_artwork(images, tracks, lands):
    front, back, topmask, backmask = (images[name] for name in (".GTL", ".GBL", ".GTS", ".GBS"))
    sweeps = [p.circle() for p in front.paths]
    for flash in front.flashes:
        position = dist(CENTER, flash.at)
        if not any(abs(position - radius) + flash.aperture.width / 2 <= width / 2
                   for _, radius, width in sweeps):
            raise ValueError("Rotor via flash extends beyond the wear paths")
    circles = sorted(sweeps, key=lambda circle: circle[1])
    if len(circles) != len(tracks) or any((c, round(r, 6), w) !=
                                         (CENTER, float(row["Radius mm"]), float(row["Nominal width mm"]))
                                         for (c, r, w), row in zip(circles, tracks.values())):
        raise ValueError("Rotor track dimensions differ from the interface")
    if any(r + w / 2 >= s - v / 2 for (_, r, w), (_, s, v) in zip(circles, circles[1:])):
        raise ValueError("Rotor wear paths overlap")

    # The rear artwork is a graph of round strokes and flashes at their endpoints.
    # Rectangular lands and mounting pads give the unique labels for its islands.
    graph = defaultdict(set)
    for path in back.paths:
        for segment in path.segments:
            graph[segment.start].add(segment.end)
            graph[segment.end].add(segment.start)
    for flash in back.flashes:
        graph[flash.at]
    back_regions = 0
    pending = set(graph)
    land_centers = {flash.at for flash in lands.values()}
    while pending:
        connected = {pending.pop()}
        follow = list(connected)
        while follow:
            point = follow.pop()
            new = graph[point] - connected
            connected.update(new)
            follow.extend(new)
        if len(connected & land_centers) != 1:
            raise ValueError("Rear route does not connect to exactly one J2 land")
        pending.difference_update(connected)
        back_regions += 1

    backmask_flashes = backmask.flashes
    for i, first in enumerate(backmask_flashes):
        for second in backmask_flashes[i+1:]:
            if (abs(first.at[0]-second.at[0]) < (first.aperture.width+second.aperture.width)/2
                    and abs(first.at[1]-second.at[1]) < (first.aperture.height+second.aperture.height)/2):
                raise ValueError("Rear mask openings overlap")
    measured = {
        "GTL": (len(circles), sum(G.closed_stroke_area(p) for p in front.paths)),
        "GBL": (back_regions, G.linear_artwork_area(back)),
        "GTS": (len(topmask.paths), sum(G.closed_stroke_area(p) for p in topmask.paths)),
        "GBS": (len(backmask_flashes), sum(G.flash_area(f) for f in backmask_flashes)),
    }
    expected = {"GTL": (10, 1530.369), "GBL": (12, 28.402), "GTS": (1, 2317.170), "GBS": (12, 18.980)}
    for name, (count, area) in measured.items():
        expected_count, expected_area = expected[name]
        if count != expected_count or abs(area - expected_area) > 0.001:
            raise ValueError(f"Rotor {name}: {count} regions and {area:.3f} mm² differ from CAM audit")
        print(f"pan-rotor R2 {name}: {count} regions / {area:.3f} mm²")
    return circles, {key: {"regions": count, "area_mm2": round(area, 3)}
                     for key, (count, area) in measured.items()}


def format_port(row):
    source = row["Source on unchanged C12"]
    port = source.split(".")[0]
    detail = {"J12": ", the main board’s first motor port assigned to pan in this concept",
              "J13": ", the main board’s second motor port assigned to tilt in this concept"}.get(port, "")
    return f"C12 {source}{detail}"


def build_features(rev, images, drills, tables, inner, outer):
    lands, holes, centroids, interface = tables
    rotor = rev["half"] == "Rotor"
    tracks = {r["Track"]: r for r in sorted(interface, key=lambda r: int(r["Track"][1:]) if r["Track"] != "-" else 99)
              if r["Track"] != "-"}
    if len(tracks) != 10 or len(interface) != 14:
        raise ValueError("Unexpected pan interface census")
    front = images[".GTL"]
    back = images[".GBL"]
    land_artwork = back if rotor else front
    land_flashes, connector_pads, assigned_lands = {}, defaultdict(list), set()
    max_land, max_drill, max_via = 0.0, 0.0, 0.0
    planned_drills = {}
    features = []

    for i, row in enumerate(holes, 1):
        diameter = float(row["Diameter_mm"])
        plated = row["Kind"] == "PTH"
        role = row["Role"]
        match, residual = closest([d for d in drills if d.plated == plated and d.diameter == diameter],
                                  at(row), lambda d: d.at, f"Drill {i}")
        if match.at in planned_drills:
            raise ValueError("Duplicate drill assignment")
        planned_drills[match.at] = (match, role)
        max_drill = max(max_drill, residual)
        if role == "post":
            ref = f"H{i}"
            pad = record("1", G.Flash(match.at, G.Aperture("C", diameter, diameter)), "", match)
            features.append({"ref": ref, "title": f"{ref} · stator post hole", "family": "post",
                             "side": "FB", "through": True, "pads": [pad], "bbox": footprint_bounds([pad]),
                             "what": "An open Ø2.20 mm non-plated hole.",
                             "here": "One of four holes on a 30 mm radius that align the fixed board with its support posts."})
        if role == "via":
            net = land_net(row["Track_or_net"])
            for image in (front, back):
                _, delta = closest(image.flashes, match.at, lambda f: f.at, f"{net} via flash")
                max_via = max(max_via, delta)
            x, y = [K.r4(v) for v in G.world(match.at)]
            r = diameter / 2
            ref = f"V{i}"
            features.append({"ref": ref, "title": f"{ref} · {net} via", "family": "via", "side": "FB",
                             "bbox": [K.r4(x-r), K.r4(y-r), diameter, diameter],
                             "shapes": [{"t": "circle", "c": [x, y], "r": r, "l": "*"}],
                             "related": [net, "J2"] if rotor else ["D" + net[1:], "J1"],
                             "what": f"A Ø{diameter:.2f} mm plated interlayer via on {net}.",
                             "here": ("Connects the wear track to its rear route. The design calls for resin fill and a flush copper cap on both faces."
                                      if rotor else "Connects the connector-side feed to its rear distribution trace. Solder mask covers this via.")})
    if len(planned_drills) != len(drills):
        raise ValueError("CAM drill count differs from the assembly holes table")
    for row in lands:
        port, number = row["Ref"], row["Pad"]
        flash, residual = closest(land_artwork.flashes, at(row), lambda f: f.at, f"{port}.{number} land")
        max_land = max(max_land, residual)
        if flash.at in assigned_lands:
            raise ValueError("Duplicate land assignment")
        assigned_lands.add(flash.at)
        land_flashes[(port, number)] = flash
        net = land_net(row["Track_or_net"])
        if port in ("A", "B"):
            other, residual = closest(back.flashes, flash.at, lambda f: f.at, f"{port}{number} rear land")
            max_land = max(max_land, residual)
            drill, role = planned_drills[flash.at]
            if role != "wiper" or other.aperture != flash.aperture:
                raise ValueError("Wiper land disagrees with the hole or rear land")
            circuit = tracks[net]
            ref = port + number
            pad = record(number, flash, net, drill)
            other_ref = ("B" if port == "A" else "A") + number
            features.append({"ref": ref, "title": f"{ref} · wiper tail hole", "family": "wiper",
                             "side": "FB", "through": True, "pads": [pad], "bbox": footprint_bounds([pad]),
                             "what": f"An open Ø0.40 mm plated hole for bank {port}’s {net} wiper tail.",
                             "here": f"It carries {circuit['Function']} in parallel with {other_ref}. The contact presses on the rotor’s {net} sliding track.",
                             "related": [other_ref, "D" + number, "J1"]})
        else:
            connector_pads[port].append(record(number, flash, net))

    # Each connector centroid is separately pinned, and the visible proxy is
    # bounded by the matching land artwork for that footprint.
    connector_text = {
        "J2": ("The moving output. Pins 1–4 go to the tilt motor; pins 5–10 carry three isolated spotlight pairs through the heat-sink centre.", "B"),
        "J1": ("The fixed input from the proposed C12 adapter harness. Pins 1–10 feed the wipers. Pins 11–14 carry the fixed pan-motor branch to J3.", "F"),
        "J3": ("The output to the fixed pan motor. Its two power conductors and CAN pair stay on the stator.", "F"),
    }
    for row in centroids:
        ref = row["Designator"]
        pins = connector_pads.pop(ref)
        bbox = footprint_bounds(pins)
        here, side = connector_text[ref]
        if side != row["Layer"][0].replace("T", "F"):
            raise ValueError(f"{ref} assembly side mismatch")
        cx, cy = G.world((float(row["Mid X (mm)"]), float(row["Mid Y (mm)"])))
        features.append({"ref": ref, "title": f"{ref} · {row['Comment']}", "value": row["Comment"], "family": "connector",
                         "side": side, "bbox": bbox, "pads": pins,
                         "body": {"xy": [cx, cy], "size": [bbox[2], bbox[3]], "rotation": 0},
                         "what": f"A surface-mount GH-series header with {sum(p['n'].isdigit() for p in pins)} electrical positions and two mounting tabs.",
                         "here": here})
    if connector_pads:
        raise ValueError("Missing assembly centroid for CAM lands")

    audit = {}
    if rotor:
        circles, regions = verify_rotor_artwork(images, tracks, land_flashes)
        audit["artwork"] = regions
        audit["tracks"] = []
        for (center, radius, width), (track, row) in zip(circles, tracks.items()):
            port, pin = row["Exit"].split(".")
            observed = next(p for p in lands if (p["Ref"], p["Pad"]) == (port, pin))
            if land_net(observed["Track_or_net"]) != track:
                raise ValueError("Rotor land assignment differs from interface")
            features.append(ring_feature(track, "track", "F", radius, width,
                                         title=f"{track} · {row['Function']}", value=f"R{radius:.2f} mm × {width:.2f} mm",
                                         related=["J2"],
                                         what="A continuous copper wear track with hard gold over nickel.",
                                         here=f"{format_port(row)} feeds this track through stator J1.{row['J1 pin']} and wipers {row['Brush A']} and {row['Brush B']}. Rotor {row['Exit']} carries it to the {row['Destination'].lower()}."))
            audit["tracks"].append({"track": track, "radius_mm": round(radius, 4), "width_mm": width,
                                    "length_mm": round(tau * radius, 3)})
        _, r, w = images[".GTS"].paths[0].circle()
        features.append(ring_feature("M1", "mask", "F", r, w, layer="F_Mask", title="M1 · annular mask opening",
                                     what="One wide opening in the front solder mask.",
                                     here="It exposes all ten hard-gold tracks and leaves clearances at the inner and outer board edges."))
    else:
        for track, row in tracks.items():
            number = track[1:]
            a, b = land_flashes[("A", number)], land_flashes[("B", number)]
            if (row["Brush A"], row["Brush B"]) != ("A" + number, "B" + number):
                raise ValueError("Stator wiper labels differ from interface")
            route = routes(back, a.at, b.at)
            features.append(route_feature("D" + number, "distribution", "B_Cu", route,
                                          title=f"D{number} · {track} bank distribution",
                                          what="A routed arc on the stator’s rear copper.",
                                          here=f"It joins {row['Brush A']} and {row['Brush B']} in parallel on the {row['Function']} circuit from {format_port(row)}.",
                                          related=[row["Brush A"], row["Brush B"]]))
        for row in (r for r in interface if r["Track"] == "-"):
            pin = row["J1 pin"]
            port, out_pin = row["Exit"].split(".")
            start, end = land_flashes[("J1", pin)], land_flashes[(port, out_pin)]
            net = next(p["Track_or_net"] for p in lands if (p["Ref"], p["Pad"]) == ("J1", pin))
            if net != next(p["Track_or_net"] for p in lands if (p["Ref"], p["Pad"]) == (port, out_pin)):
                raise ValueError("Pan bypass land assignment differs from interface")
            path = routes(front, start.at, end.at)
            features.append(route_feature(net, "bypass", "F_Cu", path,
                                          title=f"{net} · {row['Function']}", what="A stationary front-copper trace.",
                                          here=f"It carries {row['Function']} from {format_port(row)} via stator J1.{pin} to {row['Exit']}. The circuit stays on the fixed board.",
                                          related=["J1", "J3"]))
    features.append(ring_feature("PCB", "body", "FB", (inner+outer)/2, outer-inner,
                                 title="PCB · FR-4 ring", what="A 1.60 mm rigid two-layer board with a Ø52 mm bore.",
                                 here=("The rotor is bonded to an insulated carrier and turns with the pan output and yoke."
                                       if rotor else "The stator stays fixed above the rotor, supported by four mounting posts.")))
    crosscheck = {
        "file": "Gerber lands and Excellon holes",
        "method": "CAM centres compared with pinned assembly CSVs; dimensions in millimetres.",
        "pads": len(lands), "holes": len(holes), "max_mm": round(max(max_land, max_drill, max_via), 6),
        "pad_max_mm": round(max_land, 6), "drill_max_mm": round(max_drill, 6),
        "via_flash_max_mm": round(max_via, 6), **audit,
    }
    return features, planned_drills, crosscheck


def build_cam(writer, sources, rev, generated, encode):
    """Build the same PCBX drawing schema from R2 fabrication coordinates."""
    images, drills, tables, receipt = read_cam(sources.get(CAM_ROOT), rev)
    rotor = rev["half"] == "Rotor"
    profiles = sorted(p.circle() for p in images[".GKO"].paths)
    expected = [(CENTER, 26.0), (CENTER, 38.5 if rotor else 38.1)]
    if [(c, round(r, 6)) for c, r, _ in profiles] != expected:
        raise ValueError("CAM profiles differ from the verified R2 drawing")
    inner, outer = [round(r, 6) for _, r, _ in profiles]
    box = [round(50-outer, 3), round(50-outer, 3), 2*outer, 2*outer]
    margin = max(1, 0.03 * 2 * outer)
    view = [round(50-outer-margin, 3), round(50-outer-margin, 3),
            round(2*(outer+margin), 3), round(2*(outer+margin), 3)]
    outline = K.circle_path(*CENTER, outer) + K.circle_path(*CENTER, inner)
    features, planned_drills, crosscheck = build_features(rev, images, drills, tables, inner, outer)
    base = f"boards/{rev['board']}/{rev['id']}/"
    layers = []

    for suffix, (lid, kind, side, label, plain) in LAYERS.items():
        if suffix in images:
            file = f"layers/{lid}.svg"
            meta = writer.put(base + file, K.svg_doc(view, lid, images[suffix].layer_body()))
            layers.append({"id": lid, "kind": kind, "side": side, "label": label, "plain": plain, "file": file, **meta})

    hole_d = K._filled_group([K.circle_path(*G.world(d.at), d.diameter / 2) for d in drills])
    hole_meta = writer.put(base + "layers/Holes.svg", K.svg_doc(view, "Holes", hole_d))
    layers.append({"id": "Holes", "kind": "holes", "side": None, "file": "layers/Holes.svg",
                   "label": "Via drill locations" if rotor else "Drilled holes",
                   "plain": ("pre-fill drill locations for twelve flush capped vias" if rotor
                             else "open post and wiper holes, plus tented via drills"), **hole_meta})
    defaults = {"F": ["Edge_Cuts", "F_Cu"], "B": ["Edge_Cuts", "B_Cu"]}
    defaults["B" if rotor else "F"].append("B_Silkscreen" if rotor else "F_Silkscreen")
    if not rotor:
        for side in defaults:
            defaults[side].append("Holes")
    source = rev["source"] | {"files": receipt}
    data = {"schema": "pcbx/1", "board": rev["board"], "revision": rev["id"], "label": rev["label"],
            "generated": generated, "source": source,
            "fabrication": {"thickness_mm": 1.6, "copper_layers": 2, "copper_mm": 0.035,
                            "material": "FR-4", "front_finish": "hard gold over nickel" if rotor else "ENIG",
                            "back_finish": "ENIG", "mask_colour": "black", "quote_drawing_mask_colour": "green"},
            "frame": {"view": view, "board": box, "mirror": 100, "outline": outline,
                      "back": "matrix(-1 0 0 1 100 0)",
                      "cam_to_world": {"x": "X_cam", "y": "100 - Y_cam", "projection": "top on both faces"}},
            "sides": rev["sides"], "layers": layers, "default_layers": defaults,
            "families": FEATURE_FAMILIES, "features": features, "groups": [],
            "notes": rev["notes"] + ["Layer art and hit targets use the same top-projection fabrication geometry. The back view mirrors the complete board once.",
                                    "The interface table is the source for connections. This concept has no native schematic or netlist."],
            "holes": [{"xy": [K.r4(v) for v in G.world(at)], "diameter_mm": d.diameter,
                       "plated": d.plated, "open": role in ("post", "wiper")}
                      for at, (d, role) in planned_drills.items()]}
    meta = writer.put(base + "board.json", encode(data))
    preview_body = (f'<rect x="{view[0]}" y="{view[1]}" width="{view[2]}" height="{view[3]}" fill="#000"/>'
                    f'<path fill="#14120e" stroke="#b9b2a4" stroke-width=".15" fill-rule="evenodd" d="{outline}"/>'
                    f'<g color="#6f6556">{images[".GBL"].layer_body()}</g>'
                    f'<g color="#e2a24c">{images[".GTL"].layer_body()}</g>'
                    + "".join(f'<path fill="#000" d="{K.circle_path(*G.world(at), d.diameter/2)}"/>'
                              for at, (d, role) in planned_drills.items() if role in ("post", "wiper")))
    preview = writer.put(base + "preview.svg", K.svg_doc(view, "Preview", preview_body))
    print(f"{rev['key']}: {crosscheck['pads']} lands, {crosscheck['holes']} drills, max residual {crosscheck['max_mm']:.6f} mm")
    return {"data": base + "board.json", "data_meta": meta, "preview": base + "preview.svg", "preview_meta": preview,
            "features": len(features), "layers": len(layers), "size_mm": box[2:],
            "crosscheck": crosscheck, "source": source}


def link_specs():
    result = []
    for port in ("J9", "J12", "J13"):
        result += [
            {"from": ["c12", port], "fromRev": "light-v0.2", "to": ["pan-stator", "J1"], "toRev": "r2",
             "label": "Concept adapter harness to the fixed slip ring"},
            {"from": ["pan-stator", "J1"], "fromRev": "r2", "to": ["c12", port], "toRev": "light-v0.2",
             "label": f"Concept adapter harness from C12 {port}"},
        ]
    for n in range(1, 11):
        for bank in ("A", "B"):
            result += [
                {"from": ["pan-stator", f"{bank}{n}"], "fromRev": "r2", "to": ["pan-rotor", f"T{n}"], "toRev": "r2",
                 "label": f"Wiper contact on rotor track T{n}"},
                {"from": ["pan-rotor", f"T{n}"], "fromRev": "r2", "to": ["pan-stator", f"{bank}{n}"], "toRev": "r2",
                 "label": f"Stator wiper {bank}{n} rides this track"},
            ]
    result.append({"from": ["pan-rotor", "J2"], "fromRev": "r2",
                   "label": "Moving harness to the tilt motor and spotlight through the heat-sink centre"})
    return result
