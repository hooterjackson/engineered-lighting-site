# Component library tools

The section at `/component-library/` documents the den app's component library,
version 2026.12.12, revision 7. Its pages are `docs/component-library/*.md`;
its assets are `docs/assets/component-library/`. Three standard-library scripts
keep the generated parts honest, and the e2e suite checks each of them.

| Script | Reads | Writes |
|---|---|---|
| `build_tokens.py` | `docs/assets/component-library/tokens.json` | `tokens.css` and the generated block of `docs/component-library/tokens.md` |
| `make_placeholders.py` | `captures.json` | a "Capture pending" WebP for every capture still marked `placeholder` (needs Pillow) |
| `build_manifest.py` | every file in both folders | `docs/assets/component-library/manifest.json` |

Run `build_manifest.py` last, after any change in either folder:

```bash
python tools/component-library/build_tokens.py
python tools/component-library/build_manifest.py
mkdocs build --strict
```

`build_tokens.py check` and `build_manifest.py check` exit non-zero when an
output is stale; `tests/e2e/test_component_library.py` runs both.

## Tokens

`tokens.json` here is a public copy of the library's token file: names, values,
types and short descriptions, nothing else. `build_tokens.py scrub <library
tokens.json>` rebuilds it from the library's own file through an allowlist in
the script, copying each value exactly; the library file itself is not in this
repository. Every token becomes a `--den-*` custom property in `tokens.css`,
which `mkdocs.yml` links just before `docs/stylesheets/component-library.css`,
so the usage blocks on each page name real properties (the suite checks that
too).

## Captures

`captures.json` plans every image: `slug`, `name`, `file`, the `board` and
`section` it comes from, `alt`, `width`, `height` and `status`. Pages reference
each capture once, with its `alt` and size. A capture is `placeholder` until it
is replaced by a public-safe still of the updated board: an authored room and
an authored stand-in person, never a capture of the real den. Replace the file
at the same size, set its status to `captured`, then rebuild the manifest.

Some boards draw things a public still must not carry. `redact.json` here
lists, per capture (`slug/name`), what to mask or replace before it is taken:
`scan` (draw the authored room), `person` (the authored stand-in body),
`camera picture` (an authored still) and `entity ids` (mask every Home
Assistant id the frame prints). It sits outside `docs/`, so it is never
published; the suite checks that each entry names a planned capture.

## Privacy guard

`test_nothing_private_is_published` reads every file of the section, in `docs/`
and in the built site, against the generic rules in the suite: user paths,
local hosts and ports, private network addresses, Home Assistant ids and URLs,
tokens and keys. The rules that would have to spell out private names are kept out of
this repository. Set `CL_PRIVATE_RULES` to a JSON file of them, or to the JSON
itself (`{"rules": [{"kind", "pattern", "binary", "catches"}]}`), and the suite
applies them too; a hit names only the rule's kind. Without it,
`test_private_rules_catch_their_samples` skips and says so.

## Demos

A page may hold a demo mount, `<div class="cl-demo" data-demo="NAME">`, with a
one-sentence fallback and the caption "Mocked: nothing leaves this page". The
mounts reserve their size in `component-library.css`, so the demo script can
fill them without moving the page: each reservation is the stage the script
draws (`--cl-stage`, in px, per width band down to 320 wide) plus the frame
around it in rem, so re-measure the stages after changing a demo.

`docs/js/component-library.js` fills them: `slider`, `switch`, `segmented`,
`button`, `choices`, `text-field`, `receipt` (the status line), `pulse` and
`markers`. It is vanilla, makes no request, and does nothing on a page without
a mount. Every write goes to a timer in the script that answers in about
600 ms, or not at all when "Fail next send" is pressed, so the fault arrives at
4 s as it does in the app. `docs/stylesheets/component-library-demos.css` draws
the demos in the den app's own look: Geist and Geist Mono, self-hosted in
`docs/assets/component-library/fonts/` under the SIL Open Font License 1.1
(`OFL.txt` beside them), and the `--den-*` properties of `tokens.css`. The frame
and caption around each demo stay in this site's look.

The `pulse` mount is a stills player. It keeps its fallback until it is given
stills through data attributes:

| Attribute | Holds |
|---|---|
| `data-frames` | image paths, comma-separated, relative to the page (same site only) |
| `data-times` | when each frame shows, in ms from the start of the pulse, one per frame (default 120 ms apart) |
| `data-end` | when one pulse ends, in ms (default: the last time + 400) |
| `data-still` | the one image shown under reduced motion (default: the middle frame) |
| `data-name` | the sensor's name, shown above "Illustrative pulse" |
| `data-alt` | what the stills show, for assistive technology |

Hovering for 200 ms loops it, a tap or Enter plays it once, and reduced motion
shows the one still. The sensing page's stills live in
`docs/assets/component-library/pulse/`; the manifest lists them as captures,
and the suite checks that the page names every one of them and nothing else. The `markers` mount draws an authored room by default;
`data-still` swaps in a public-safe image under the same mark. While its pulse
plays it draws a plain band of the sweep's blue from the mark, so the
"Illustrative pulse" line never shows over nothing.
