---
title: EL-1 custom fixture
description: "The EL-1 in the scan: its rounded housing, six perimeter zones, the fixed Down diffuser and the aimable Spot. A local exploration."
---

# EL-1 custom fixture

<p class="cl-lede">The EL-1 in the scan: one housing with six perimeter zones, a fixed Down diffuser and an aimable Spot.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

!!! note "A local exploration"
    The live EL-1 specimen runs a local exploration of the Virtual room, not the released app. Its stills show the current design, which is not settled: whether the EL-1's light is warm or ice is not yet decided, and the still of its light in the room draws it in ice. Details of the exploration may change before it ships.

![The EL-1 housing, a rounded cylinder, as the room camera sees it from four angles: 24° above, side-on, 30° below and directly below.](../assets/component-library/captures/el1-fixture/housing.webp){ .cl-shot width="1200" height="750" loading="lazy" }

The EL-1 has six independently tunable perimeter outputs, a fixed downward diffuser and an aimable spotlight. The socket is the entry point. Ring opens in single-zone mode; the same chooser offers Sweep zones and returns to Single zone. The Ring detail in Controls offers both editing methods too.

## Anatomy { #anatomy }

**The housing in the room.** A rounded cylinder 6″ across and 4″ tall (0.1524 × 0.1016 m), registered to its socket's mount point and orientation and projected through the room's camera on every frame, with the room's depth for occlusion. Orbiting changes its silhouette from a low rounded side profile toward a circle seen along its axis; moving closer enlarges it in perspective.

The resting housing is an uninterrupted fill. During interaction one continuous stroke follows its silhouette. The hit area, label type, focus stroke, grab handles and editor dimensions stay in screen pixels.

**The side-on symbol.** On the boards the EL-1 is a 21 × 14 px side-on symbol with 3.5 px rounded shoulders; the state tiles enlarge it to 84 × 56. Focus and selection keep the same silhouette.

| Output | What it is |
|---|---|
| Ring | Six perimeter zones, each with its own brightness and warmth |
| Down | A fixed diffuser under the socket; it shows only its soft pool on the surfaces beneath it |
| Spot | An aimable spotlight with named destinations: Sofa, Table, Desk, Floor |

![Eight state tiles of the EL-1's side-on symbol at four times size: lit, off, offline, new device, keyboard focus, selected, virtual at rest and virtual on hover; the installed states are illustrative.](../assets/component-library/captures/el1-fixture/states.webp){ .cl-shot width="1200" height="600" loading="lazy" }

## States { #states }

| State | Housing |
|---|---|
| Rest | Only its fill and any emitted glow. Unlit, the fill is #12161a |
| Hover | A 1.5 px white stroke (#ffffff) and the socket's name |
| Selected (click or tap) | The same white stroke, held |
| Keyboard focus | A 2 px neutral stroke (#ededed) on the same silhouette |
| Zero visible output | The dark silhouette stays |

The socket id, name and value use the [scan label](scan-label.md) treatment, with 8 px from the id to the name.

## Behaviour { #behaviour }

- **Ring, single zone.** Hover the housing, or tap it on touch, to reveal the six room-facing directions. Each ray starts 14 px outside the projected silhouette, on its bearing. A pull locks to its starting zone: moving along the ray changes brightness, moving across it changes warmth. A 17 px grip at Off keeps a zone reachable. Release records one edit; cancelling restores both values.
- **Ring, sweep zones.** A deliberate stroke along the smooth contour picks up each zone at its current level, carries through adjacent zones and commits once.
- **Down** is fixed. Its editor offers Brightness and Warmth.
- **Spot.** Selecting Spot shows its aiming line and receiving outline at every brightness, including Off, so the target says where light would land. Guides are drawn at scene depth: a nearer fixture hides the part of the beam it covers. An aim preview keeps the committed light; a valid release changes the landing; cancelling restores it.
- **Closing.** Click or tap empty scan to close the editor. Dragging there orbits the room and keeps the editor open.

**Exact controls.** The in-scan editor, the drawer and the phone sheet share one set of eight brightness and warmth pairs, one selected output and the spot's aim. Choosing an output by name and moving its sliders is the touch and keyboard alternative to dragging in the room. The sliders follow the library's [brightness and warmth behaviour](slider.md#behaviour).

**The drawer's header.** The EL-1 detail in the drawer and sheet has its own header: the socket id and name, Back only when it opened from the fixture list, Expand or Reduce on the phone, and Close. It is the one exception to the [tray's](tray.md#anatomy) single header.

![A still of the authored room with the EL-1's modeled downlight from socket 04, Rear left, drawn in ice on the left wall and the floor beside it; the housing itself is not drawn in the still.](../assets/component-library/captures/el1-fixture/ring-and-spot.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## Motion { #motion }

| Change | Token | Reduced motion |
|---|---|---|
| Stroke and name on hover | `fade.quick` | the same |
| A held ray turns white | `fade.quick` | the same |
| Light follows a preview during a drag | `fade.follow` | the same |
| Light settles after release | `fade.light` | the same |

## Copy { #copy }

- Spot's landing label reads "Sofa · Modeled", or "Sofa · Off · modeled" at Off, with no distance or tilt. A landing outside the room reads "Outside the den".
- With no saved aim, Spot keeps a parked direction and names the surface it reaches: "Wall · Modeled", or "Wall · Off · modeled".
- Outputs are named Ring, Down and Spot; zones by number.

## Accessibility { #accessibility }

- Keyboard users can work from the socket, or use the named outputs and the exact sliders, which give every value without dragging.
- The housing's focus stroke is the neutral 2 px ring, as on every control.
- The editor's header stays visible as its lower row switches between values, a slider and choices.

![The EL-1 editor in the drawer with its own header, outputs and sliders.](../assets/component-library/captures/el1-fixture/drawer.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## Usage { #usage }

```css
.den-el1 { fill: #12161a; stroke: none; }
.den-el1:hover, .den-el1[aria-selected="true"] { stroke: var(--den-color-scan-line-active); stroke-width: var(--den-scan-line-width-line); }
.den-el1:focus-visible { stroke: var(--den-color-focus-ring); stroke-width: 2px; }
.den-el1-ray { stroke-width: var(--den-scan-line-width-line); stroke-linecap: round; }
.den-el1-ray[data-held] { stroke: var(--den-color-scan-line-active); }
.den-el1-ray--under { stroke: var(--den-color-scan-line-virtual-understroke); stroke-width: 4.5px; }
```

**Modeling assumptions.** The model uses an illustrative 2200–5000 K range and assumes a flush mount. Zone 1's starting orientation, the spot's reach, beam spread and optical gain are illustrative until the fixture is calibrated. The specimen runs on simulated output.

## Changes in this revision { #changes }

- Down's footprint and its "Down · fixed" label retire: Down shows only its soft pool.
- Spot's parked-direction words: "Wall · Modeled" and "Wall · Off · modeled".
- The EL-1 detail's own header in the drawer and sheet.
- 8 px between the socket id and the name, as in every scan label.
- Labelled as a local exploration.
