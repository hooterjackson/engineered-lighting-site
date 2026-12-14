"""Draw a placeholder image for every planned capture that has not been taken.

    python tools/component-library/make_placeholders.py          # only missing files
    python tools/component-library/make_placeholders.py --force  # redraw every placeholder

Reads docs/assets/component-library/captures.json. For each entry whose status
is "placeholder" it writes a dark tile at the capture's planned size with
"Capture pending" in small ink, as WebP, so the pages build and keep their
layout before the real captures exist. Entries with any other status are real
captures and are never touched. Run build_manifest.py afterwards.

Needs Pillow (already pinned in requirements-site.txt for the social cards).
"""

import json
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFont

REPO = pathlib.Path(__file__).resolve().parents[2]
DOCS = REPO / "docs"
CAPTURES = DOCS / "assets" / "component-library" / "captures.json"

GROUND = (15, 13, 11)        # --el-bg-1
EDGE = (40, 38, 34)          # the hairline, painted opaque over the ground
INK = (156, 147, 127)        # --el-ink-3: small and quiet
WORDS = "Capture pending"


def draw(width, height):
    img = Image.new("RGB", (width, height), GROUND)
    pen = ImageDraw.Draw(img)
    pen.rectangle([0, 0, width - 1, height - 1], outline=EDGE, width=1)
    size = max(12, round(min(width, height) / 32))
    font = ImageFont.load_default(size=size)
    box = pen.textbbox((0, 0), WORDS, font=font)
    x = (width - (box[2] - box[0])) / 2 - box[0]
    y = (height - (box[3] - box[1])) / 2 - box[1]
    pen.text((x, y), WORDS, font=font, fill=INK)
    return img


def main(argv):
    force = "--force" in argv
    entries = json.loads(CAPTURES.read_text(encoding="utf-8"))
    made = 0
    for e in entries:
        if e["status"] != "placeholder":
            continue
        path = DOCS / e["file"]
        if path.exists() and not force:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        draw(e["width"], e["height"]).save(path, "WEBP", lossless=True, method=6)
        made += 1
    print("drew %d placeholder(s)" % made)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
