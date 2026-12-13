"""Build the component library's public tokens.

    python tools/component-library/build_tokens.py          # build
    python tools/component-library/build_tokens.py check    # exit 1 if build would change a file
    python tools/component-library/build_tokens.py scrub LIBRARY_TOKENS_JSON

`build` reads the public token file, docs/assets/component-library/tokens.json,
and writes two things from it:

- docs/assets/component-library/tokens.css: one custom property per token,
  named --den-<token name>, on :root;
- the generated block of docs/component-library/tokens.md, between the
  `cl:generated tokens` markers: a table per group, a swatch for each colour,
  a specimen for each type style, and an anchor for each token.

`scrub` rebuilds the public token file from the library's own tokens.json.
The library file carries working notes that are not for publication, so the
scrub is an allowlist: only the tokens named in GROUPS below are copied, each
with its value taken from the library (exactly, never retyped), its type, and
the short public description written here. Nothing else in the library file
reaches the public file. A literal value is used only where the library states
the value inside a sentence; the scrub then checks the sentence still says it.

Standard library only, so CI can run `check` without the library.
"""

import json
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
ASSETS = REPO / "docs" / "assets" / "component-library"
PUBLIC = ASSETS / "tokens.json"
CSS = ASSETS / "tokens.css"
PAGE = REPO / "docs" / "component-library" / "tokens.md"
START = "<!-- cl:generated tokens start -->"
END = "<!-- cl:generated tokens end -->"

LIBRARY = "2026.12.12 · revision 7"
DATE = "2026-12-12"


# ---------------------------------------------------------------- the allowlist
#
# Each token: (name, type, source, description).
# source is one of:
#   ("at", keys...)                      the library value at that path
#   ("px", keys...)                      the library number at that path, in px
#   ("lit", value, (keys...), contains)  a literal the library states in a sentence

def at(*keys):
    return ("at",) + keys


def px(*keys):
    return ("px",) + keys


def lit(value, keys, contains=None):
    return ("lit", value, keys, contains if contains is not None else value)


def role_steps(role, steps, alpha_steps=range(1, 9)):
    out = []
    for n in steps:
        if n in alpha_steps:
            src = at("color", "role", role, "steps", str(n), "alpha")
            desc = "Step %d: the role at ladder step %d's alpha." % (n, n)
        else:
            src = at("color", "role", role, "steps", str(n), "hex")
            desc = {9: "Step 9: the role colour itself.",
                    10: "Step 10: the role plus 15% white.",
                    12: "Step 12: the role plus 60% white, the bright core."}[n]
        out.append(("color.role.%s.%d" % (role, n), "color", src, desc))
    return out


GROUPS = [
    {
        "id": "surface", "title": "Surfaces",
        "description": "Four surfaces. The page is true black; the panel holds docked content; "
                       "raised holds menus over the panel; glass holds controls over the scan.",
        "tokens": [
            ("color.surface.page", "color", at("color", "surface", "page", "value"),
             "App background and the scan."),
            ("color.surface.panel", "color", at("color", "surface", "panel", "value"),
             "The tray and the phone sheet: surfaces docked to the window edge."),
            ("color.surface.raised", "color", at("color", "surface", "raised", "value"),
             "Menus, popovers and tooltips that open over the panel: the panel plus white 0.06."),
            ("color.surface.glass", "color", at("color", "surface", "glass", "background"),
             "Every control that sits over the scan. The lowest fill at which every neutral text colour passes over a white backdrop."),
            ("color.surface.glassBlur", "filter", at("color", "surface", "glass", "backdropFilter"),
             "The glass backdrop blur. It calms the point cloud behind a control; it is not there for contrast."),
            ("color.surface.glassEdge", "border", at("color", "surface", "glass", "border"),
             "The glass edge."),
        ],
    },
    {
        "id": "text", "title": "Text",
        "description": "Four greys, no more. Disabled is a colour, never an opacity.",
        "tokens": [
            ("color.text.strong", "color", at("color", "text", "strong", "value"),
             "Titles, names, selected text and values that matter."),
            ("color.text.default", "color", at("color", "text", "default", "value"),
             "Body text and controls."),
            ("color.text.muted", "color", at("color", "text", "muted", "value"),
             "Captions, meta, unselected options, chevrons and ids."),
            ("color.text.disabled", "color", at("color", "text", "disabled", "value"),
             "Disabled controls only: their labels, readouts, knobs and grips."),
            ("color.caret", "color", at("color", "caret", "value"),
             "The caret in a field. The same white as strong text."),
        ],
    },
    {
        "id": "line", "title": "Lines",
        "description": "Hairlines are real 1 px borders. A control its label identifies may use the default line; "
                       "an edge that carries meaning on its own uses selected over a fill and boundary without one.",
        "tokens": [
            ("color.line.subtle", "color", at("color", "line", "subtle", "value"),
             "Dividers inside a surface, track outlines, disabled borders."),
            ("color.line.default", "color", at("color", "line", "default", "value"),
             "Outlines of labelled controls, surface edges, glass edges."),
            ("color.line.strong", "color", at("color", "line", "strong", "value"),
             "Keycaps; the edge of a selected control that is disabled."),
            ("color.line.selected", "color", at("color", "line", "selected", "value"),
             "The selected edge, drawn over the 0.10 selected fill."),
            ("color.line.boundary", "color", at("color", "line", "boundary", "value"),
             "An edge with no fill behind it that alone shows a control: a checkbox box, a field outline."),
        ],
    },
    {
        "id": "fill", "title": "Fills",
        "description": "State fills step up the alpha ladder: hover one step, press and selection the next.",
        "tokens": [
            ("color.fill.track", "color", at("color", "fill", "track", "value"),
             "Tracks, the composer, a selected control that is disabled."),
            ("color.fill.hover", "color", at("color", "fill", "hover", "value"),
             "Hover; a selected row."),
            ("color.fill.active", "color", at("color", "fill", "active", "value"),
             "Pressed and selected; the switch's off track."),
            ("color.fill.activeHover", "color", at("color", "fill", "activeHover", "value"),
             "Hover on a selected control."),
            ("color.fill.activePressed", "color", at("color", "fill", "activePressed", "value"),
             "Press on a selected control."),
            ("color.fill.selection", "color", at("color", "fill", "selection", "value"),
             "Selected text in a field, under white words."),
        ],
    },
    {
        "id": "scan-line", "title": "Lines in the scan",
        "description": "Marks drawn over the room. Every line rides on a black under-stroke 2 px wider than itself.",
        "tokens": [
            ("color.scanLine.guide", "color", at("color", "scanLine", "guide", "value"),
             "Guides and the gate bracket, at 1 px."),
            ("color.scanLine.wire", "color", at("color", "scanLine", "wire", "value"),
             "Graph wires and arrows, at 1.5 px."),
            ("color.scanLine.rest", "color", at("color", "scanLine", "rest", "value"),
             "Stems, rings and outlines at rest, at 1.5 px."),
            ("color.scanLine.active", "color", at("color", "scanLine", "active", "value"),
             "The ring or stem being dragged or selected."),
            ("color.scanLine.virtualRest", "color", at("color", "scanLine", "virtualRest", "value"),
             "Room-box corners, sensor brackets and grips on the Virtual scan."),
            ("color.scanLine.virtualUnderstroke", "color", at("color", "scanLine", "virtualUnderstroke", "value"),
             "The dark edge under Virtual room marks, 4.5 px wide."),
            ("scanLine.width.line", "dimension", at("color", "scanLine", "rest", "width"),
             "Rings, wires, stems and glyph edges."),
            ("scanLine.width.guide", "dimension", at("color", "scanLine", "guide", "width"),
             "Guides."),
        ],
    },
    {
        "id": "black", "title": "Black: dims, scrims, outlines",
        "description": "Black keeps marks and words readable over a bright scan. There are no shadows.",
        "tokens": [
            ("color.black.dim", "color", at("color", "black", "dim", "value"),
             "Outside the camera frame or footprint; a stale camera picture."),
            ("color.black.understroke", "color", at("color", "black", "understroke", "value"),
             "The default backing for scan lines, 2 px wider than the line."),
            ("color.black.scrim", "gradient", at("color", "black", "scrim", "value"),
             "The camera picture's status band on desktop."),
            ("color.black.scrimPhone", "gradient", at("color", "black", "scrim", "phone"),
             "The camera picture's status band on the phone."),
            ("color.black.scrimBand", "gradient", at("color", "black", "scrim", "band", "value"),
             "The phone's top band over the scan, held to the graph strip's foot."),
            ("color.black.outline", "shadow", at("color", "black", "outline", "value"),
             "A 1 px outline in eight directions under every word drawn on the scan or the camera picture."),
            ("color.black.halo", "shadow", at("color", "black", "halo", "value"),
             "The soft halo over the outline, for text drawn straight on the scan."),
        ],
    },
    {
        "id": "focus", "title": "Focus",
        "description": "Focus is neutral on every control. Keyboard focus only.",
        "tokens": [
            ("color.focus.ring", "color", at("color", "focus", "ring"),
             "The focus ring."),
            ("color.focus.width", "dimension", at("color", "focus", "width"),
             "The ring's width."),
            ("color.focus.offset", "dimension", at("color", "focus", "offset"),
             "The ring's offset from the control."),
            ("color.focus.gap", "color", lit("#000000", ("color", "focus", "gap")),
             "The gap between control and ring, so the ring always sits on black."),
        ],
    },
    {
        "id": "role", "title": "Roles",
        "description": "Four colours carry meaning. Everything else is neutral.",
        "tokens": [
            ("color.role.you", "color", at("color", "role", "you", "value"),
             "Your own change, once Victoria confirms it: a confirmed change, a hold."),
            ("color.role.wrong", "color", at("color", "role", "wrong", "value"),
             "Something is wrong: a failure, an offline device, an invalid aim. Never words on glass."),
            ("color.role.light", "color", at("color", "role", "light", "value"),
             "The light itself: pools, glows, beams. Never words."),
            ("color.role.virtual", "color", at("color", "role", "virtual", "value"),
             "Virtual or modeled: modeled fixtures, guides, modeled values, anything illustrative."),
        ],
    },
    {
        "id": "role-you", "title": "Role scale: you",
        "description": "Steps 1 to 8 are the role at the ladder's alphas. Step 12 is not used for this role.",
        "tokens": role_steps("you", [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]),
    },
    {
        "id": "role-wrong", "title": "Role scale: wrong",
        "description": "Steps 1 to 8 are the role at the ladder's alphas; 9 is the role.",
        "tokens": role_steps("wrong", [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12]),
    },
    {
        "id": "role-light", "title": "Role scale: light",
        "description": "Steps 1 to 8 are the role at the ladder's alphas; 9 is the role.",
        "tokens": role_steps("light", [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12]),
    },
    {
        "id": "role-virtual", "title": "Role scale: virtual",
        "description": "Steps 1 to 8 are the role at the ladder's alphas; 9 is the role.",
        "tokens": role_steps("virtual", [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12]),
    },
    {
        "id": "person", "title": "The person and the radar pulse",
        "description": "Two sensing exceptions to the roles. They are drawn only in the scan, never as words.",
        "tokens": [
            ("color.person.tint", "color", lit("#ff8029", ("color", "person", "points")),
             "The measured person's warm orange points, at rest and after a radar contact."),
            ("color.person.core", "color", lit("#ffe09e", ("color", "person", "points")),
             "The pale gold highlights in the person's points."),
            ("color.person.contact", "color", lit("#2497ff", ("color", "person", "crest")),
             "The radar contact: the sensor-facing side of the body lights saturated blue."),
            ("color.radar.sweepFront", "color",
             lit("color(srgb 0.24 0.66 1)", ("color", "person", "radar", "sweep"), "rgb(0.24, 0.66, 1.0)"),
             "The leading edge of the blue sweep, added to the room as light."),
            ("color.radar.sweepWake", "color",
             lit("color(srgb 0.13 0.35 0.75)", ("color", "person", "radar", "sweep"), "rgb(0.13, 0.35, 0.75)"),
             "The deeper blue the sweep eases to behind its front."),
            ("color.radar.returnBody", "color",
             lit("rgb(255, 137, 36)", ("color", "person", "radar", "return"), "rgb(255, 137–227, 36–160)"),
             "The amber body of the curved return to the sensor that sent the pulse."),
            ("color.radar.returnCrest", "color",
             lit("rgb(255, 227, 160)", ("color", "person", "radar", "return"), "rgb(255, 137–227, 36–160)"),
             "The cream leading crest of the return."),
        ],
    },
    {
        "id": "kelvin", "title": "Light by colour temperature",
        "description": "Real light is drawn from one ramp, warm at 2700 K and white at 6500 K. No light is bluer than white.",
        "tokens": [
            ("color.kelvin.%s" % k, "color", at("color", "kelvin", "ramp", k), "%s K." % k)
            for k in ("2200", "2700", "3000", "3500", "4000", "5000", "6500")
        ],
    },
    {
        "id": "type-family", "title": "Type: families and weights",
        "description": "Geist for everything; Geist Mono for graph roles only. Three weights.",
        "tokens": [
            ("type.family.sans", "fontFamily", at("type", "family", "sans"),
             "Every word in the app."),
            ("type.family.mono", "fontFamily", at("type", "family", "mono"),
             "Graph roles only."),
            ("type.weight.regular", "fontWeight", at("type", "weights", "regular"),
             "Reading text, status lines and identifiers."),
            ("type.weight.medium", "fontWeight", at("type", "weights", "medium"),
             "Controls and labels: actions."),
            ("type.weight.semibold", "fontWeight", at("type", "weights", "semibold"),
             "Names and titles: things."),
        ],
    },
    {
        "id": "type-style", "title": "Type: styles",
        "description": "Each style ships as one unit of size, line-height, weight and tracking, set on the element that carries the text.",
        "tokens": [
            ("type.title", "typography", {
                "fontFamily": "sans", "fontSize": at("type", "styles", "title", "size"),
                "lineHeight": at("type", "styles", "title", "lineHeight"),
                "fontWeight": at("type", "styles", "title", "weight"),
                "letterSpacing": at("type", "styles", "title", "tracking")},
             "Tray and inspector titles."),
            ("type.heading", "typography", {
                "fontFamily": "sans", "fontSize": at("type", "styles", "heading", "size"),
                "lineHeight": at("type", "styles", "heading", "lineHeight"),
                "fontWeight": at("type", "styles", "heading", "weight"),
                "letterSpacing": at("type", "styles", "heading", "tracking")},
             "Section heads and wide graph values."),
            ("type.body", "typography", {
                "fontFamily": "sans", "fontSize": at("type", "styles", "body", "size"),
                "lineHeight": at("type", "styles", "body", "lineHeight"),
                "fontWeight": lit(400, ("type", "styles", "body", "weights"), "400"),
                "letterSpacing": at("type", "styles", "body", "tracking")},
             "Reading text at 400, controls at 500, names at 560."),
            ("type.meta", "typography", {
                "fontFamily": "sans", "fontSize": at("type", "styles", "meta", "size"),
                "lineHeight": at("type", "styles", "meta", "lineHeight"),
                "fontWeight": lit(400, ("type", "styles", "meta", "weights"), "400"),
                "letterSpacing": lit("0", ("type", "styles", "meta", "tracking"), "0")},
             "Captions, status lines, slider labels and values, at 400 or 500."),
        ],
    },
    {
        "id": "space", "title": "Spacing",
        "description": "A 4 px base. The 2 px half step exists only as the inset of a pill or knob inside its track.",
        "tokens": [
            ("space.%s" % k, "dimension", px("space", "scale", k), "%s px." % v)
            for k, v in (("0", 0), ("0.5", 2), ("1", 4), ("2", 8), ("3", 12), ("4", 16), ("5", 20),
                         ("6", 24), ("8", 32), ("10", 40), ("12", 48), ("16", 64))
        ] + [
            ("space.edgeInset.desktop", "dimension", px("space", "recipes", "edgeInset", "desktop"),
             "Corner controls and the graph rail from the window edge, desktop. Plus the safe area."),
            ("space.edgeInset.phone", "dimension", px("space", "recipes", "edgeInset", "phone"),
             "The same on the phone."),
            ("space.gutter", "dimension", px("space", "recipes", "gutter", "value"),
             "Inline padding of the panel, tray and sheet."),
            ("space.row.block", "dimension", px("space", "recipes", "row", "block"),
             "A list row's block padding."),
            ("space.row.inline", "dimension", px("space", "recipes", "row", "inline"),
             "A list row's inline padding."),
            ("space.gap.tight", "dimension", px("space", "recipes", "gapTight", "value"),
             "A label and its sub-line; a 12 px glyph and its words."),
            ("space.gap.inline", "dimension", px("space", "recipes", "gapInline", "value"),
             "A 16 px icon and its label; an id and its name."),
            ("space.gap.group", "dimension", px("space", "recipes", "gapGroup", "value"),
             "Between groups; graph rail columns."),
            ("space.tagClearance", "dimension", px("space", "recipes", "tagClearance", "value"),
             "A scan label sits this far above its ring or glyph."),
        ],
    },
    {
        "id": "size", "title": "Sizes and hits",
        "description": "Three control heights. With a mouse every target is at least 24 px; on touch, 44 px.",
        "tokens": [
            ("size.control.inline.desktop", "dimension", px("size", "control", "inline", "desktop"),
             "Text controls inside a line: Undo, Try again."),
            ("size.control.inline.phone", "dimension", px("size", "control", "inline", "phone"),
             "The same on the phone."),
            ("size.control.default.desktop", "dimension", px("size", "control", "default", "desktop"),
             "Every button, segmented track, tab, field, slider, menu row and corner control."),
            ("size.control.default.phone", "dimension", px("size", "control", "default", "phone"),
             "The same on the phone."),
            ("size.control.inner.desktop", "dimension", px("size", "control", "inner", "desktop"),
             "A pill inside a track."),
            ("size.control.inner.phone", "dimension", px("size", "control", "inner", "phone"),
             "The same on the phone."),
            ("size.switch.trackWidth", "dimension", lit("40px", ("size", "control", "switch", "track"), "40 x 24"),
             "The switch track's width."),
            ("size.switch.trackHeight", "dimension", lit("24px", ("size", "control", "switch", "track"), "40 x 24"),
             "The switch track's height."),
            ("size.switch.knob", "dimension", lit("20px", ("size", "control", "switch", "knob"), "20, travel 16"),
             "The switch knob. It travels 16 px and stretches to 24 px while pressed."),
            ("size.keycap.height", "dimension", px("size", "control", "keycap", "height"),
             "A keycap's height and minimum width."),
            ("size.checkbox", "dimension", lit("16px", ("size", "control", "checkbox", "box"), "16 x 16"),
             "The checkbox box, on every layout."),
            ("size.hit.fine", "dimension", lit("24px", ("size", "hit", "fine"), "24 x 24"),
             "The smallest target with a mouse."),
            ("size.hit.coarse", "dimension", lit("44px", ("size", "hit", "coarse"), "44 x 44"),
             "The smallest target on touch."),
            ("size.hit.scanMouse", "dimension", px("size", "hit", "scan", "mouse"),
             "Hit radius of every target in the scan with a mouse or pen."),
            ("size.hit.scanTouch", "dimension", px("size", "hit", "scan", "touch"),
             "Hit radius of every target in the scan on touch."),
            ("size.menu.minWidth.desktop", "dimension", px("size", "menu", "minWidth", "desktop"),
             "A menu's minimum width."),
            ("size.menu.minWidth.phone", "dimension", px("size", "menu", "minWidth", "phone"),
             "The same on the phone."),
            ("size.menu.view", "dimension", px("size", "menu", "view", "value"),
             "The View menu's width."),
            ("size.row.list.mouse", "dimension", px("size", "row", "list", "mouse"),
             "A list row with a mouse."),
            ("size.row.list.touch", "dimension", px("size", "row", "list", "touch"),
             "A list row on touch and the phone."),
            ("size.dot.unread", "dimension", px("size", "dot", "unread", "size"),
             "The unread dot on the Chat tab."),
            ("size.field.maxLines.desktop", "number", at("size", "field", "maxLines", "desktop"),
             "Lines the composer grows to before it scrolls."),
            ("size.field.maxLines.phone", "number", at("size", "field", "maxLines", "phone"),
             "The same on the phone."),
        ],
    },
    {
        "id": "radius", "title": "Radius",
        "description": "Concentric: an inner radius is the outer radius less the inset, measured from the outer edge.",
        "tokens": [
            ("radius.mark", "dimension", px("radius", "mark", "value"), "Tags, keycaps, fixture glyphs."),
            ("radius.inner", "dimension", px("radius", "inner", "value"), "A pill inside a track."),
            ("radius.control", "dimension", px("radius", "control", "value"),
             "Buttons, fields, tracks, menu rows, glass controls, graph nodes."),
            ("radius.container", "dimension", px("radius", "container", "value"),
             "Popovers, menus, the composer, the phone sheet's top, the camera frame."),
            ("radius.full", "dimension", px("radius", "full", "value"), "Switch track and knob, dots, markers."),
        ],
    },
    {
        "id": "layer", "title": "Layers",
        "description": "Stacking order, back to front.",
        "tokens": [
            ("layer.%s" % k, "number", at("elevation", "z", k), d)
            for k, d in (("scan", "The scan."), ("scanMarks", "Marks in the scan."),
                         ("scanLabels", "Labels in the scan."),
                         ("dismiss", "The layer that takes the closing press of an open menu."),
                         ("chrome", "The graph rail, corners and glass controls."),
                         ("panel", "The tray and the sheet."),
                         ("overlay", "Menus, popovers and tooltips."))
        ],
    },
    {
        "id": "layout", "title": "Layout",
        "description": "The tray's two widths and the bands that choose them.",
        "tokens": [
            ("layout.tray.wide", "dimension", at("layout", "tray", "wide"), "The tray from 1280 px of app width."),
            ("layout.tray.narrow", "dimension", at("layout", "tray", "narrow"), "The tray from 760 to 1279 px."),
            ("layout.breakpoint.phone", "dimension",
             lit("760px", ("layout", "breakpoint", "phone"), "< 760px"),
             "Below this app width the phone sheet replaces the tray and controls grow to 44 px."),
            ("layout.breakpoint.wide", "dimension",
             lit("1280px", ("layout", "breakpoint", "wide"), ">= 1280px"),
             "From this app width the tray is 380 px."),
        ],
    },
    {
        "id": "spring", "title": "Motion: springs",
        "description": "Two curves, one per bounce. Each CSS duration is the spring's settle time. "
                       "Surface and camera run as a JavaScript spring with the same stiffness and damping, so they keep their velocity when reversed.",
        "tokens": [t for k, use in (
            ("control", "Switch knob, segmented pill, tab indicator, slider grip, press scale, menu scale-in."),
            ("surface", "The tray and phone sheet, and everything that moves with them."),
            ("camera", "Camera flight into and out of the lens; view reset."),
            ("confirm", "The check that draws itself on once when a change is confirmed."),
        ) for t in (
            ("motion.spring.%s.duration" % k, "duration", at("motion", "spring", k, "duration"), use),
            ("motion.spring.%s.easing" % k, "easing", at("motion", "spring", k, "easing"),
             "The %s spring as a CSS linear() curve." % k),
            ("motion.spring.%s.stiffness" % k, "number", at("motion", "spring", k, "stiffness"),
             "Stiffness k, mass 1."),
            ("motion.spring.%s.damping" % k, "number", at("motion", "spring", k, "damping"),
             "Damping c."),
        )],
    },
    {
        "id": "fade", "title": "Motion: fades",
        "description": "Opacity is not motion, so fades stay under reduced motion.",
        "tokens": [t for k, use in (
            ("quick", "Hover reveals, icon swaps, colour changes on controls, every exit."),
            ("base", "Popover and menu entry, status-line swaps, every reduced-motion stand-in."),
            ("light", "Light pools and glows settling on a confirmed level."),
            ("follow", "The scan light following a held value during a drag."),
        ) for t in (
            ("motion.fade.%s.duration" % k, "duration", at("motion", "fade", k, "duration"), use),
            ("motion.fade.%s.easing" % k, "easing", at("motion", "fade", k, "easing"), "Its easing."),
        )],
    },
    {
        "id": "timing", "title": "Delays and holds",
        "description": "Time, not motion: reduced motion leaves these as they are.",
        "tokens": [
            ("motion.%s" % k, "duration", at("motion", "timing", k, "value"), d)
            for k, d in (
                ("delay.busy", "The busy glyph appears only if a send is still pending after this."),
                ("hold.busy", "Once shown, the busy glyph stays at least this long."),
                ("delay.tooltip", "Hover delay before a tooltip opens."),
                ("hold.arm", "A held touch arms a pickup or the phone zoom."),
                ("hold.receipt", "The Undo window and the life of a confirmed receipt."),
                ("delay.dwell", "A hover that changes the room waits this long."),
                ("delay.fail", "A send with no confirmation by now ends in Couldn't confirm."),
                ("hold.note", "A note with no action, such as Restored."),
                ("delay.through", "Where the incoming layer of a fade-through starts."),
            )
        ],
    },
    {
        "id": "icon", "title": "Icons",
        "description": "A 16 × 16 grid, live area 2 to 14, stroke 1.5, round caps and joins, no fill, current colour.",
        "tokens": [
            ("icon.size.default", "dimension", px("icon", "sizes", "default"), "Icons in controls."),
            ("icon.size.inline", "dimension", px("icon", "sizes", "inline"), "Icons inline with 12 or 13 px text."),
            ("icon.stroke", "number", at("icon", "stroke"), "Stroke width in grid units."),
        ] + [
            ("icon.%s" % k, "svg", at("icon", "set", k, "svg"), d)
            for k, d in (
                ("chevron-right", "Links, rows, disclosure (closed)."), ("chevron-left", "Back."),
                ("chevron-down", "Pickers, selects, disclosure (open)."),
                ("check", "Confirmed, copied, noted, checkbox tick."), ("close", "Tray, sheet, menu."),
                ("plus", "Zoom in."), ("minus", "Zoom out."), ("fullscreen", "Full screen."),
                ("help", "Gestures and keys, on the status circle."), ("layers", "View and layers."),
                ("sidebar", "Controls, desktop and phone."), ("menu", "App menu, chat menu."),
                ("mic", "Voice."), ("copy", "Copy an id."), ("bookmark", "Save as a preference."),
                ("alert", "Failed, on the status circle."), ("offline", "Offline: a slashed circle."),
                ("busy", "Sending, saving, verifying; one turn per 800 ms."), ("send", "Send a chat message."),
            )
        ] + [
            ("icon.key.%s" % k, "svg", at("icon", "keys", "set", k, "svg"), "Keycap glyph: %s." % d)
            for k, d in (("arrow-up", "up arrow"), ("arrow-down", "down arrow"), ("arrow-left", "left arrow"),
                         ("arrow-right", "right arrow"), ("command", "Command"), ("shift", "Shift"),
                         ("option", "Option"), ("control", "Control"))
        ],
    },
]


# ---------------------------------------------------------------- scrub

def _get(lib, keys):
    node = lib
    for k in keys:
        node = node[k]
    return node


def _resolve(lib, src):
    if isinstance(src, dict):
        return {k: _resolve(lib, v) for k, v in src.items()}
    if not isinstance(src, tuple):
        return src
    kind = src[0]
    if kind == "at":
        return _get(lib, src[1:])
    if kind == "px":
        v = _get(lib, src[1:])
        if not isinstance(v, (int, float)):
            raise SystemExit("not a number at %s: %r" % (".".join(src[1:]), v))
        return "%spx" % (int(v) if float(v).is_integer() else v)
    if kind == "lit":
        _, value, keys, contains = src
        stated = json.dumps(_get(lib, keys), ensure_ascii=False) if not isinstance(_get(lib, keys), str) \
            else _get(lib, keys)
        if str(contains) not in stated:
            raise SystemExit("the library no longer states %r at %s" % (contains, ".".join(keys)))
        return value
    raise SystemExit("unknown source %r" % (src,))


def scrub(library_path):
    lib = json.loads(pathlib.Path(library_path).read_text(encoding="utf-8"))
    groups = []
    for g in GROUPS:
        tokens = []
        for name, typ, src, desc in g["tokens"]:
            value = _resolve(lib, src)
            if typ == "typography":
                value["fontFamily"] = _resolve(lib, at("type", "family", value["fontFamily"]))
            tokens.append({"name": name, "type": typ, "value": value, "description": desc})
        groups.append({"id": g["id"], "title": g["title"], "description": g["description"], "tokens": tokens})
    out = {
        "name": "Home den component library tokens",
        "library": LIBRARY,
        "date": DATE,
        "about": "Public token values of the component library: names, values, types and descriptions. "
                 "tokens.css holds the same values as --den-* custom properties.",
        "groups": groups,
    }
    _write(PUBLIC, json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    print("wrote %s (%d tokens)" % (PUBLIC.relative_to(REPO).as_posix(), sum(len(g["tokens"]) for g in groups)))


# ---------------------------------------------------------------- build

def css_name(name):
    parts = []
    for part in name.split("."):
        part = re.sub(r"(?<=[a-z0-9])([A-Z])", r"-\1", part).lower()
        parts.append(part)
    return "--den-" + "-".join(parts)


def anchor(name):
    return css_name(name)[2:]


def _num(v):
    return str(v)


def css_lines(tok):
    name, typ, v = tok["name"], tok["type"], tok["value"]
    base = css_name(name)
    if typ == "svg":
        return []
    if typ == "typography":
        return [
            "%s-family: %s;" % (base, v["fontFamily"]),
            "%s-size: %s;" % (base, v["fontSize"]),
            "%s-line-height: %s;" % (base, v["lineHeight"]),
            "%s-weight: %s;" % (base, _num(v["fontWeight"])),
            "%s-tracking: %s;" % (base, v["letterSpacing"]),
            "%s-font: %s %s/%s %s;" % (base, _num(v["fontWeight"]), v["fontSize"], v["lineHeight"], v["fontFamily"]),
        ]
    return ["%s: %s;" % (base, _num(v))]


def build_css(data):
    out = ["/* Component library tokens, %s (%s)." % (data["library"], data["date"]),
           "   Generated by tools/component-library/build_tokens.py from tokens.json. Do not edit.",
           "   Every value is the library's own; the names are --den-<token name>. */",
           "", ":root {"]
    for g in data["groups"]:
        lines = [l for t in g["tokens"] for l in css_lines(t)]
        if not lines:
            continue
        out.append("  /* %s */" % g["title"])
        out.extend("  " + l for l in lines)
    out.append("}")
    return "\n".join(out) + "\n"


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def specimen(tok):
    typ, base = tok["type"], css_name(tok["name"])
    if typ == "color":
        return '<span class="cl-swatch" style="background: var(%s)"></span>' % base
    if typ == "gradient":
        return '<span class="cl-swatch cl-swatch--wide" style="background: var(%s), #fff"></span>' % base
    if typ == "typography":
        return ('<span class="cl-type-specimen" style="font: var(%s-font); letter-spacing: var(%s-tracking)">'
                "Kept all four lights</span>" % (base, base))
    if typ == "fontWeight":
        # Set in the app's own face: this site's IBM Plex is loaded at 400 and 600 only.
        return ('<span class="cl-type-specimen" style="font-family: var(--den-type-family-sans); font-weight: var(%s)">'
                "Rear right</span>" % base)
    if typ == "svg":
        return ('<svg class="cl-icon" viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" '
                'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg>'
                % tok["value"])
    if typ == "dimension" and tok["name"].startswith("radius."):
        return '<span class="cl-radius" style="border-radius: min(var(%s), 20px)"></span>' % base
    if typ == "dimension" and (tok["name"].startswith("space.") or tok["name"].startswith("size.")):
        return '<span class="cl-bar" style="width: min(var(%s), 100%%)"></span>' % base
    return ""


def show_value(tok):
    v = tok["value"]
    if tok["type"] == "typography":
        return "%s %s/%s · %s · %s" % (v["fontWeight"], v["fontSize"], v["lineHeight"], v["letterSpacing"],
                                       v["fontFamily"].split(",")[0])
    if tok["type"] == "svg":
        return " ".join(re.findall(r'd="([^"]+)"', v))
    return str(v)


def build_md(data):
    out = [START, ""]
    for g in data["groups"]:
        out.append("## %s { #%s }" % (g["title"], g["id"]))
        out.append("")
        out.append(g["description"])
        out.append("")
        rows = []
        for t in g["tokens"]:
            a = anchor(t["name"])
            css = "" if t["type"] == "svg" else "<br><code>%s</code>" % css_name(t["name"])
            rows.append(
                '<tr id="%s"><td class="cl-tokens__spec">%s</td>'
                '<td><a class="cl-tokens__name" href="#%s"><code>%s</code></a>%s</td>'
                '<td><code class="cl-tokens__value%s">%s</code><br><span class="cl-tokens__type">%s</span></td>'
                '<td>%s</td></tr>'
                % (a, specimen(t), a, esc(t["name"]), css,
                   " cl-tokens__value--long" if len(show_value(t)) > 32 else "",
                   esc(show_value(t)), esc(t["type"]), esc(t["description"])))
        out.append('<div class="cl-table-scroll" tabindex="0" role="region" aria-label="%s tokens">'
                   '<table class="cl-tokens"><thead><tr><th><span class="cl-vh">Specimen</span></th><th>Token</th>'
                   "<th>Value and type</th><th>Use</th></tr></thead><tbody>" % esc(g["title"]))
        out.extend(rows)
        out.append("</tbody></table></div>")
        out.append("")
    out.append(END)
    return "\n".join(out)


def render():
    data = json.loads(PUBLIC.read_text(encoding="utf-8"))
    page = PAGE.read_text(encoding="utf-8")
    if page.count(START) != 1 or page.count(END) != 1:
        raise SystemExit("tokens.md must hold one generated block")
    head, rest = page.split(START)
    _, tail = rest.split(END)
    return {CSS: build_css(data), PAGE: head + build_md(data) + tail}


def _write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "build"
    if cmd == "scrub":
        if len(argv) != 3:
            raise SystemExit(__doc__)
        scrub(argv[2])
        cmd = "build"
    outputs = render()
    if cmd == "check":
        stale = [p for p, text in outputs.items() if p.read_text(encoding="utf-8") != text]
        for p in stale:
            print("stale: %s" % p.relative_to(REPO).as_posix())
        return 1 if stale else 0
    if cmd != "build":
        raise SystemExit(__doc__)
    for p, text in outputs.items():
        _write(p, text)
        print("wrote %s" % p.relative_to(REPO).as_posix())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
