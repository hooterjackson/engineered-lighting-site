---
title: Component library
description: "The components of the den's lighting app: what each one is for, how it looks and behaves, and the tokens it is built from."
---

# Component library

<p class="cl-lede">The parts the den's lighting app is built from: one component per job, each with its looks, states, timings and words written down.</p>
<p class="cl-version">Library 2026.12.12 · revision 7 · 12 December 2026</p>

The app is how the den in Victoria is lit and understood: a 3D scan of the room you can look into, the lights in it, the sensors that notice you, and a tray of controls. This library is the design behind it. Every page describes one component the way the app should build it.

**Who it is for.** Anyone building or reviewing the app's interface, and anyone curious how a small, quiet lighting app is specified down to the pixel and the millisecond.

**What it covers.** Foundations (colour, type, spacing, motion), the controls, the words the app uses when something is happening, the marks drawn in the scan, the tray and its details, and one composed prototype that puts them together.

## How to read a page { #how-to-read }

Every component page has the same parts, in the same order, each with a fixed anchor you can link to:

| Part | Anchor | What it says |
|---|---|---|
| Anatomy | `#anatomy` | The parts and their sizes |
| States | `#states` | Every look the component can take, and when |
| Behaviour | `#behaviour` | Pointer, touch, keyboard and screen reader |
| Motion | `#motion` | What moves, on which timing, and what reduced motion does |
| Copy | `#copy` | The words, and the words it never uses |
| Accessibility | `#accessibility` | Contrast, names, focus and announcements |
| Usage | `#usage` | Markup to copy, built on the public tokens |
| Changes in this revision | `#changes` | What changed in 2026.12.12, revision 7 |

A page leaves out a part that does not apply. Values are the library's own: sizes in CSS pixels, times in milliseconds, colours as the app paints them. Token names such as `fade.quick` or `line.subtle` are short forms of the full names on [Tokens](tokens.md): [`motion.fade.quick.duration`](tokens.md#den-motion-fade-quick-duration) and [`color.line.subtle`](tokens.md#den-color-line-subtle).

**About the images.** The images show an authored room and an authored stand-in person in an authored pose, never a capture of the real den or of anyone in it. Where the scan appears, it is that authored room.

**About the demos.** Some pages carry a small working demo. Every demo is mocked: nothing it does leaves the page, and each one says so.

**Explorations.** Two pages show work that runs only as a local exploration, not in the released app: the EL-1 custom fixture's live specimen and the installed Hue bulb's room snapshot. Each is labelled where it appears.

## The components { #components }

### Foundations { #group-foundations }

<div class="cl-grid" markdown>

- [Foundations](foundations.md) The values every component may use: colour, type, spacing, radius, icons, motion and the state layer.

</div>

### Controls { #group-controls }

<div class="cl-grid" markdown>

- [Button](button.md) Five kinds for every command, from the one Primary in a view to an inline Undo.
- [Segmented control](segmented.md) One mode of two to six, chosen with a single pill that only slides.
- [Switch](switch.md) On and off. The knob shows what you asked for; the track shows what was confirmed.
- [Slider](slider.md) A level or a colour temperature, previewed while you move and sent when you let go.
- [Choices](choices.md) Choice chips that answer once, checkboxes that show or hide, and a select for a setting.
- [Text field](text-field.md) The chat composer and the short field that names a thing.

</div>

### Feedback and navigation { #group-feedback }

<div class="cl-grid" markdown>

- [Status and receipts](status.md) One line that says what your change is doing, with Undo or Try again.
- [Notices](notices.md) Captions, notes, notices, the modeled tag, keycaps and empty states.
- [Navigation](navigation.md) The top band, the place button, the tray's tabs, Back and the Escape ladder.

</div>

### Scan and graph { #group-scan }

<div class="cl-grid" markdown>

- [Labels in the scan](scan-label.md) Two lines with no card: what a thing is, and what it is doing.
- [Aiming and zones](scan-aim.md) Pointing a modeled spot and painting a modeled ring, in the model only.
- [Sensing](scan-sensing.md) Sensor marks, the illustrative radar pulse and the measured person.
- [Camera view](scan-camera.md) The room surface, the lens preview and the flight into the camera's picture.
- [Inference graph](graph.md) Five stations that answer "why is the light like this?".

</div>

### Fixture controls { #group-fixtures }

<div class="cl-grid" markdown>

- [Fixture icons and states](scan-fixture.md) The glyph, the ring and the level drag of a light in the scan.
- [EL-1 custom fixture](el1-fixture.md) The EL-1's housing, its six-zone ring, Down and Spot. A local exploration.
- [Installed Hue bulb](hue-scan-fixture.md) The compact in-scan editor of a real Hue bulb. A local exploration snapshot.

</div>

### Tray and details { #group-tray }

<div class="cl-grid" markdown>

- [Tray and sheet](tray.md) One drawer: docked right on a wide screen, rising from the bottom on a phone.
- [View menu and corners](view-menu.md) Four quiet corner controls and the one menu that changes the view.
- [Rows, headers and lists](rows.md) Hairlines, heads, strips, key-value facts and disclosures.
- [Fixture row](fixture-row.md) One socket: its name, switch, status line and channels.
- [Detail views](detail.md) One template for a station, a fixture and the pages one level down.
- [Device, setup and aim blocks](device-blocks.md) The evidence and actions inside a fixture's detail.
- [Chat](chat.md) A transcript and a composer, and nothing else on its layer.

</div>

### Composed { #group-composed }

<div class="cl-grid" markdown>

- [Composed prototype](composed.md) Stills of the scan-first prototype, where every component meets.

</div>

## Tokens and changes { #reference }

- [Tokens](tokens.md): every value, with its CSS custom property, as a page, a stylesheet and data.
- [Changelog](changelog.md): what changed in each version of the library, newest first.
