"""Read and verify Explorer render receipts without Blender or image libraries."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path, PurePosixPath

BASE_PPMM = 20
FIT_BUDGET = {"phone": 120_000, "desktop": 250_000}
TOTAL_BUDGET = 25_000_000
FACE_NAMES = {"F": "front", "B": "back"}


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _number(value):
    return type(value) in (float, int) and math.isfinite(value)


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _near(a, b):
    return math.isclose(a, b, rel_tol=0, abs_tol=1e-5)


def _box(box):
    return (isinstance(box, list) and len(box) == 4
            and all(_number(v) for v in box) and min(box[2:]) > 0)


def _boxes(data):
    """Read box headers. Payloads stay opaque unless the caller opens a container."""
    offset = 0
    while offset < len(data):
        _require(len(data) - offset >= 8, "truncated AVIF box")
        size = int.from_bytes(data[offset:offset + 4], "big")
        name = data[offset + 4:offset + 8]
        header = 8
        if size == 1:
            _require(len(data) - offset >= 16, "truncated extended AVIF box")
            size = int.from_bytes(data[offset + 8:offset + 16], "big")
            header = 16
        if size == 0:
            size = len(data) - offset
        _require(header <= size <= len(data) - offset, "invalid AVIF box length")
        yield name, data[offset + header:offset + size]
        offset += size


def image_metadata(data, suffix):
    """Return forbidden metadata chunks/items in the published image containers."""
    found = []
    if suffix == ".webp":
        _require(len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
                 and int.from_bytes(data[4:8], "little") + 8 == len(data),
                 "invalid WebP container")
        offset = 12
        while offset < len(data):
            _require(len(data) - offset >= 8, "truncated WebP chunk")
            name = data[offset:offset + 4]
            size = int.from_bytes(data[offset + 4:offset + 8], "little")
            end = offset + 8 + size
            _require(end + size % 2 <= len(data), "invalid WebP chunk length")
            if name in (b"EXIF", b"XMP ", b"ICCP"):
                found.append((name.decode("ascii").strip(), data[offset + 8:end]))
            offset = end + size % 2
    elif suffix == ".avif":
        boxes = dict(_boxes(data))
        _require(b"avif" in boxes.get(b"ftyp", b""), "invalid AVIF container")
        meta = boxes.get(b"meta", b"")
        _require(len(meta) >= 4, "AVIF has no image metadata container")
        for name, payload in _boxes(meta[4:]):
            if name == b"iinf":
                _require(len(payload) >= 6, "truncated AVIF item list")
                offset = 6 if payload[0] == 0 else 8
                for item, entry in _boxes(payload[offset:]):
                    if item != b"infe":
                        continue
                    _require(len(entry) >= 8, "truncated AVIF item")
                    offset = 8 if entry[0] == 2 else 10
                    if entry[0] not in (2, 3) or entry[offset:offset + 4] in (
                            b"Exif", b"mime", b"uri ", b"xml "):
                        # Item contents are addressed through iloc. Refuse the
                        # whole item and scan the container for private strings.
                        found.append(("AVIF descriptive item", data))
            elif name == b"iprp":
                for group, properties in _boxes(payload):
                    if group == b"ipco":
                        for prop, value in _boxes(properties):
                            if prop == b"colr" and value[:4] in (b"rICC", b"prof"):
                                found.append(("AVIF embedded colour profile", value))
            elif name in (b"xml ", b"bxml", b"uuid"):
                found.append(("AVIF descriptive box", payload))
        for name in (b"xml ", b"bxml", b"uuid"):
            if name in boxes:
                found.append(("AVIF descriptive box", boxes[name]))
    else:
        raise ValueError("render must use AVIF or WebP")
    return found


def _verify_gate(gate):
    for key in ("maxResidualPx", "maxResidualMm", "silhouetteResidualPx"):
        maximum = 0.10 if key.endswith("Mm") else 0.5
        value = gate.get(key)
        _require(_number(value) and 0 <= value <= maximum, f"registration {key} exceeds {maximum}")
    for key in ("pads", "holes"):
        _require(type(gate.get(key)) is int and gate[key] >= 0, f"invalid registration {key} count")
    pad = gate.get("asymmetric")
    if gate["pads"]:
        _require(isinstance(pad, dict) and bool(pad.get("id")), "missing asymmetric registration pad")
        for key, maximum in (("residualPx", .5), ("residualMm", .1)):
            value = pad.get(key)
            _require(_number(value) and 0 <= value <= maximum, f"asymmetric pad {key} exceeds {maximum}")
    else:
        _require(pad is None, "registration pad is recorded on a face with no pads")


def _verify_fit(directory, tier, name, face, record_files):
    _require(isinstance(tier, dict), f"missing {name} fit tier")
    box = face["box"]
    width, height = tier.get("width"), tier.get("height")
    _require(type(width) is int and type(height) is int and min(width, height) > 0,
             f"invalid {name} render dimensions")
    _require(abs(height - width * box[3] / box[2]) <= 1.1
             or abs(width - height * box[2] / box[3]) <= 1.1,
             f"{name} render stretches the world box")
    _verify_encodings(directory, tier, box, face, record_files, FIT_BUDGET[name])


def _verify_encodings(directory, variant, box, face, record_files, budget=None):
    for fmt in ("avif", "webp"):
        entry = variant[fmt]
        rel = entry["path"]
        asset = PurePosixPath(rel)
        sidecar_path = entry["sidecar"]
        sidecar = PurePosixPath(sidecar_path)
        _require(asset.as_posix() == rel and directory in asset.parents and ".." not in asset.parts
                 and asset.suffix == "." + fmt and sidecar == PurePosixPath(rel + ".json"),
                 f"unsafe render or receipt path for {fmt}")
        raw = record_files(rel)
        _require(len(raw) == entry["bytes"] and _sha(raw) == entry["sha256"],
                 f"{rel}: file differs from the manifest")
        if budget is not None:
            _require(len(raw) <= budget, f"{rel}: {len(raw)} bytes exceeds {budget} bytes")
        _require(not image_metadata(raw, asset.suffix), f"{rel}: image metadata must be stripped")
        receipt_raw = record_files(sidecar_path)
        _require(_sha(receipt_raw) == entry["sidecarSha256"], f"{sidecar_path}: receipt hash differs")
        receipt = json.loads(receipt_raw)
        _verify_receipt(receipt, asset, directory, box, variant, entry, face)


def _verify_receipt(receipt, asset, directory, box, variant, entry, face):
    width, height = variant["width"], variant["height"]
    expected = {
        "schema": "pcbx-render/1", "board": directory.parts[1], "revision": directory.parts[2],
        "face": directory.name, "file": asset.name, "format": asset.suffix[1:],
        "box": box, "pixels": [width, height], "basePpmm": BASE_PPMM,
        "orientation": face["orientation"], "provenance": face["provenance"],
        "gate": face["gate"], "bytes": entry["bytes"], "sha256": entry["sha256"],
    }
    for key, value in expected.items():
        _require(receipt.get(key) == value, f"{asset}: receipt {key} differs")
    ppmm = receipt.get("ppmm")
    _require(_number(ppmm) and _near(ppmm, width / box[2]), f"{asset}: receipt density differs")
    residual = receipt.get("encodedSilhouetteResidualPx")
    _require(_number(residual) and 0 <= residual * BASE_PPMM / ppmm <= 0.5,
             f"{asset}: encoding exceeds the silhouette tolerance")



def _verify_face(directory, face, source, record_files):
    box = face["box"]
    _require(_box(box) and face["ppmm"] == BASE_PPMM, f"{directory}: invalid base render geometry")
    gate, provenance = face["gate"], face["provenance"]
    _verify_gate(gate)
    _require(face["orientation"].get("storedFlipX") is (directory.name == "back"),
             f"{directory}: the back camera must be stored with exactly one x-flip")
    pins = {item["file"]: item["sha256"] for item in provenance["sourceFiles"]}
    primary = PurePosixPath(source["path"]).name
    _require(pins.get(primary) == source["sha256"], f"{directory}: render uses a different source")
    for source_file in source.get("files", ()):
        _require(pins.get(source_file["file"]) == source_file["sha256"],
                 f"{directory}: render provenance differs for {source_file['file']}")
    for name, digest in pins.items():
        _require(name == PurePosixPath(name).name and "\\" not in name and _valid_hash(digest),
                 f"{directory}: invalid source receipt")
    for tier in FIT_BUDGET:
        _verify_fit(directory, face["fit"].get(tier), tier, face, record_files)
    if zoom := face.get("zoom"):
        density = zoom["ppmm"]
        _require(density in (BASE_PPMM, 40) and zoom["tileSize"] == 512 and zoom["tiles"],
                 f"{directory}: invalid zoom grid")
        for variant in zoom["tiles"]:
            x, y, width, height = variant["box"]
            _require(x + 1e-5 >= box[0] and y + 1e-5 >= box[1]
                     and x + width - 1e-5 <= box[0] + box[2]
                     and y + height - 1e-5 <= box[1] + box[3]
                     and 0 < variant["width"] <= 512 and 0 < variant["height"] <= 512
                     and _near(density * width, variant["width"]) and _near(density * height, variant["height"]),
                     f"{directory}: tile differs from the face grid")
            _verify_encodings(directory, variant, variant["box"], face, record_files)


def _valid_hash(value):
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def load_revision(root: Path, board, revision, files, *, required, world_view=None):
    """Read receipts from the generated asset tree and add their exact bytes to files."""
    result = {}

    def read(rel):
        raw = (root / rel).read_bytes()
        files[rel] = raw
        return raw

    for side, name in FACE_NAMES.items():
        if side not in revision["sides"]:
            continue
        directory = PurePosixPath("boards", board, revision["id"], "renders", name)
        index = str(directory / "index.json")
        if not required and not (root / index).is_file():
            continue
        try:
            face = json.loads(read(index))
            _verify_face(directory, face, revision["source"], read)
            if world_view is not None:
                x, y, width, height = world_view
                expected = [x, y, math.ceil(width * BASE_PPMM) / BASE_PPMM,
                            math.ceil(height * BASE_PPMM) / BASE_PPMM]
                _require(all(_near(value, reference) for value, reference in zip(face["box"], expected)),
                         f"{directory}: render box differs from the board frame")
        except (KeyError, TypeError, ValueError, OSError) as e:
            raise ValueError(f"{index}: {e}") from e
        result[name] = face
    return result


def verify_total(files):
    total = sum(map(len, files.values()))
    _require(total <= TOTAL_BUDGET, f"render assets total {total} bytes, exceeding {TOTAL_BUDGET} bytes")
    return total
