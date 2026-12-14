---
title: Composed prototype
description: "Stills of the scan-first prototype, where the den app's components meet: the room, the graph rail, the corners and the tray."
---

# Composed prototype

<p class="cl-lede">The scan-first prototype, where every component meets: the room, the graph, the corners and the tray.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![The composed prototype on arrival: an authored room, the graph rail, the four corners and an authored stand-in person.](../assets/component-library/captures/composed/arrive.webp){ .cl-shot width="1200" height="600" loading="lazy" }

The prototype puts the room first. The scan fills the window; the [graph rail](graph.md) runs along the top band; the four [corner controls](view-menu.md) sit at the edges; [Controls](tray.md) slides in from the right and moves the room aside. Nothing floats over the room: words in it are [labels](scan-label.md), and everything else lives in the tray, one level down.

These are stills of the playable prototype, at desktop and phone sizes. They show an authored room and an authored stand-in person.

## Anatomy { #anatomy }

| Layer | Component |
|---|---|
| The room | [Camera view](scan-camera.md#anatomy): the scan, its light, the person |
| Marks in the room | [Fixture icons and states](scan-fixture.md), [Sensing](scan-sensing.md) |
| Words in the room | [Labels in the scan](scan-label.md) |
| The top band | [Navigation](navigation.md): the place button, the rail, Controls |
| The corners | [View menu and corners](view-menu.md) |
| The drawer | [Tray and sheet](tray.md), with [fixture rows](fixture-row.md) and [details](detail.md) |

![Controls slides in from the right and the room moves aside.](../assets/component-library/captures/composed/controls-open.webp){ .cl-shot width="1200" height="600" loading="lazy" }

## States { #states }

The prototype's stories, each a still on the board:

| Story | What happens |
|---|---|
| Arrive | The graph and the room, at rest |
| Someone walks in | The graph points at them with Perception's stem |
| Hover a bulb | Its ring at its level |
| Drag out past the ring | 40 → 60%, sent when you let go |
| Victoria confirms at the bulb | Undo for 8 s |
| Hover the switch | The illustrative pulse leaves the wall, finds the person, and returns |
| Hover the Presence Pro | Its facing, and Occupancy lights |
| Controls slides in | The room moves aside |
| Phone: Controls sheet | The room lifts above it |

![The phone with the Controls sheet open and the room lifted above it.](../assets/component-library/captures/composed/phone-sheet.webp){ .cl-shot .cl-shot--phone width="390" height="844" loading="lazy" }

## Behaviour { #behaviour }

Each component behaves as its own page describes. What the composition adds is the order of things: the room is always live beside the tray; an outcome speaks once, where it started; and Escape closes the newest thing first.

## Motion { #motion }

One spring carries the tray, the room's shift, the graph rail and the stem together, so the composition moves as one piece. Under reduced motion they move at once and the tray fades in place.

## Copy { #copy }

The composition adds no words of its own. There are no helper sentences on its first layer: the room, the rail and the corners carry values, labels and controls only.

## Accessibility { #accessibility }

Tab order runs the place button, the rail (one stop), Controls (skipped while the tray covers it), the scan, Installed and Virtual, View, then the tray. Each part keeps its own focus and announcement rules.

![The phone prototype at rest: the graph strip, the room and the four corners.](../assets/component-library/captures/composed/phone.webp){ .cl-shot .cl-shot--phone width="390" height="844" loading="lazy" }

## Changes in this revision { #changes }

- The desktop frames draw the orange person and the shared radar frames. The phone frames still draw the person paler, with orange flecks.
- Sensor marks use the [Sensing](scan-sensing.md) silhouettes; "Illustrative pulse" is in ice; the floor ring and facing arc are drawn, not baked in.
