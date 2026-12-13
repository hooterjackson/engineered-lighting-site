"""Regenerate the component library's public file manifest.

    python tools/component-library/build_manifest.py          # write manifest.json
    python tools/component-library/build_manifest.py check    # exit 1 if it is stale

The manifest, docs/assets/component-library/manifest.json, lists every file
under docs/component-library/ and docs/assets/component-library/ except itself:
its path (relative to docs/), its size in bytes, its SHA-256 and its origin.

    authored     written by hand: pages, .pages, captures.json, .gitattributes
    generated    written by a script in this folder (build_tokens.py)
    capture      a published capture of a board (captures.json status other than "placeholder"),
                 or a still of the pulse player in pulse/
    placeholder  a stand-in drawn by make_placeholders.py until its capture is taken
    font         a self-hosted font file

The e2e suite checks the files on disk match the manifest exactly, so run this
after any change in either folder. Standard library only.
"""

import hashlib
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
DOCS = REPO / "docs"
ROOTS = (DOCS / "component-library", DOCS / "assets" / "component-library")
MANIFEST = DOCS / "assets" / "component-library" / "manifest.json"
CAPTURES = DOCS / "assets" / "component-library" / "captures.json"
GENERATED = {
    "component-library/tokens.md",
    "assets/component-library/tokens.css",
    "assets/component-library/tokens.json",
}
FONTS = {".woff2", ".woff", ".ttf", ".otf"}
PULSE = "assets/component-library/pulse/"   # the pulse player's stills, named on the sensing page


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def origin(rel, capture_status):
    if rel in GENERATED:
        return "generated"
    if rel in capture_status:
        return "placeholder" if capture_status[rel] == "placeholder" else "capture"
    if rel.startswith(PULSE) and rel.endswith(".webp"):
        return "capture"
    if pathlib.PurePosixPath(rel).suffix in FONTS:
        return "font"
    return "authored"


def render():
    captures = json.loads(CAPTURES.read_text(encoding="utf-8"))
    status = {c["file"]: c["status"] for c in captures}
    files = []
    for root in ROOTS:
        for path in sorted(p for p in root.rglob("*") if p.is_file()):
            if path == MANIFEST:
                continue
            rel = path.relative_to(DOCS).as_posix()
            files.append({"path": rel, "bytes": path.stat().st_size, "sha256": sha256(path),
                          "origin": origin(rel, status)})
    files.sort(key=lambda f: f["path"])
    data = {
        "about": "Every file of the component library section, except this manifest. "
                 "Paths are relative to the site's docs folder.",
        "library": "2026.12.12 · revision 7",
        "count": len(files),
        "files": files,
    }
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "build"
    text = render()
    if cmd == "check":
        current = MANIFEST.read_text(encoding="utf-8") if MANIFEST.exists() else ""
        if current != text:
            print("stale: %s" % MANIFEST.relative_to(REPO).as_posix())
            return 1
        return 0
    if cmd != "build":
        raise SystemExit(__doc__)
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print("wrote %s (%d files)" % (MANIFEST.relative_to(REPO).as_posix(), json.loads(text)["count"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
