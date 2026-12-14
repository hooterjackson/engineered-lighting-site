---
title: Changelog
description: "What changed in each version of the den's component library, and why, newest first."
---

# Changelog

<p class="cl-lede">What changed in each version of the library, and why. Newest first.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

## 2026.12.12 · revision 7 { #2026-12-12 }

**12 December 2026**, finished on 13 December 2026. This version brings the library in line with the den's current look, and with what the released app already does right.

### The person and the radar pulse { #r7-person }

The measured person is now **orange at rest**: crisp warm orange points with pale gold highlights, from #ff8029 to #ffe09e, and orange again after the radar pulse. The Presence Pro and the Inovelli switch now **share one illustrative pulse**: a blue sweep, a blue contact on the side of the person facing the sensor, then a curved amber-orange return to the sensor that sent it. The earlier white body and its crest retire. The return still takes at most 900 ms, and the "Illustrative pulse" caption stays.

Why: the orange body and the shared pulse are the den's approved look, and the released app already draws them. One sequence for both radars means one thing to learn.

### Sensing and the room { #r7-sensing }

- [Sensing](scan-sensing.md): the orange body; the sweep is light added to the room, not a tint; a blue contact; the curved amber-orange return. A new row for the moment after a pulse. Readability over the bright Cloud look was measured.
- [Sensing](scan-sensing.md): one marker treatment per sensor in every state (rest, empty, occupied, unavailable, hover, tap and keyboard focus), drawn with the same stroke recipe throughout.
- [Composed prototype](composed.md): every desktop frame updated with the orange body and the radar frames; the phone frames still draw the person paler, with orange flecks. Every frame takes the sensing silhouettes for marks, "Illustrative pulse" in ice, and a drawn floor ring and facing arc.

### Foundations and shared controls { #r7-foundations }

- [Tokens](tokens.md): the person's colours rewritten and the radar's colours added; one exceptions sentence for the scan's point cloud.
- [Foundations](foundations.md): person and radar rows in the colour section; the body's orange is a sensing exception, not the `you` role; the rows for the earlier white body reversed.

### Fixtures and lighting { #r7-fixtures }

- [Labels in the scan](scan-label.md): the orange person and the shared pulse in the live specimen; sensor marks follow Sensing, with the Presence Pro drawn as its hull, the lens as a hexagon and rest brackets on every sensor.
- [Fixture icons and states](scan-fixture.md): the generic modeled-fixture specimens are marked superseded by the EL-1.
- [Aiming and zones](scan-aim.md): the aim gesture and zone painter are superseded for the EL-1, which aims with Spot and uses Ring. The display-only modeled pool in the Installed view stands.
- [EL-1 custom fixture](el1-fixture.md): Down's footprint retires, so Down shows only its soft pool; Spot names the surface its parked direction reaches; the EL-1 detail has its own header in the drawer and sheet; 8 px between a socket id and its name.

Why: every modeled fixture in the den is now an EL-1, so the generic modeled fixture's tools step back rather than show two ways to do one thing.

### The tray and the phone sheet { #r7-tray }

- [Tray and sheet](tray.md): a group head on the phone, where the corners hide; in Virtual, each fixture is one EL-1 link row; the EL-1 detail's header is the one exception to the tray's single header.
- [Fixture row](fixture-row.md): the 42 px EL-1 link row, "01 Front left ›".
- [Device, setup and aim blocks](device-blocks.md): setup gains its Verify step, and a "Waiting for operator approval" state after it.
- [Detail views](detail.md): the separate Device page retires; the device block is the fixture detail's last section.
- [Rows, headers and lists](rows.md): a partial result in a strip is two action lines, Undo and Try again.

### Status and the latest decision { #r7-status }

- [Inference graph](graph.md): the orange body in the desktop frames, with the shared pulse; the phone strip still draws the person paler, with orange flecks. The phone's "Light open" frame reads "Kept all four lights".
- [Notices](notices.md): the latest decision's one-row form, "Latest decision · 10:31 ›".
- [Navigation](navigation.md): when Victoria can't be reached, the place button's name says so: "Victoria Den, can't reach Victoria since 10:44".

### View and camera { #r7-view }

- [View menu and corners](view-menu.md): the orange person in the desktop frames, while the phone frames still draw it paler, with orange flecks; the place button hides only where the rail becomes the strip; the menu's page swap retimed.
- [Camera view](scan-camera.md): the layer list's Body row describes the orange person and the pulse.

### Chat { #r7-chat }

- [Chat](chat.md): the command list's help in eight groups.
- [Text field](text-field.md): the composer is 348 px in the tray and 308 px in the narrow tray; one announcer; the phone sheet keeps 214 px above the keyboard.

### Finished on 13 December 2026 { #r7-finished }

- No frame anywhere draws the white body any more. The tray's desktop frames, the notices' live stage and the detail specimens draw the orange person; the tray's phone frames and the chat specimens, which use the phone's body, still draw the person paler, with orange flecks.
- [Labels in the scan](scan-label.md): sensor marks follow the sensing recipe; buttons match their specified sizes.
- [Sensing](scan-sensing.md): one-mode marks use the sensing stroke recipe in every state, with under-strokes; the Presence Pro's chevron stays open.
- [Inference graph](graph.md): the sensor marks in every scan on the board follow Sensing: rest brackets, a 60% outline on hover and Related, white while the pulse plays, and the Presence Pro's open chevron.
- [Inference graph](graph.md): under reduced motion, the hero holds the pulse's three wavefront contours, at 1, 2 and 3 m.
- [Composed prototype](composed.md): keyboard focus on a sensor or the lens draws a box of radius 8 round the mark, with a 2 px black gap, not a round ring. Bulbs keep their round targets.

### Labelled as local explorations { #r7-explorations }

- [EL-1 custom fixture](el1-fixture.md): the live specimen runs a local exploration, not the released app.
- [Installed Hue bulb](hue-scan-fixture.md): the mounted room is a snapshot of a local exploration.

### Not changed on purpose { #r7-unchanged }

The `you` role stays #ffb45f and the `virtual` role #b8d8ff. The default and subtle lines, the inner and container radii and every motion token are unchanged. The scan's point-cloud rule, the "Illustrative pulse" caption and the return's timing stay as they were.

## 2026.12.04 · revision 6 { #2026-12-04 }

**4 December 2026.** The previous version: the full set of components after their final consistency pass, with the foundations and tokens 1.0 applied across every board.
