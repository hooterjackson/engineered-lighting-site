---
title: Aiming and zones
description: "Aiming a modeled spot and painting a modeled ring in the Virtual view: changes to the model that send nothing."
---

# Aiming and zones

<p class="cl-lede">Pointing a modeled spot and painting a modeled ring. Changes to the model, never sent to a light.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![The Virtual view with modeled fixtures marked in ice in an authored room.](../assets/component-library/captures/scan-aim/shared-model.webp){ .cl-shot width="1200" height="600" loading="lazy" }

Three components live in the Virtual view, where they change the model of the den: the **aim gesture**, the **spot beam and footprint**, and the **zone painter**.

**Superseded for EL-1 fixtures.** Every modeled fixture in the den is now an [EL-1](el1-fixture.md), which aims through its Spot output and sets its six zones through Ring. The aim gesture's readout and the zone painter on this page apply to the generic modeled fixture only.

**Nothing leaves the browser.** A modeled aim or zone paint applies to the model at once: no Sending, no busy glyph, no orange, nothing sent. Undo and Redo stay, in the model.

**In the Installed view**, with View › Show virtual spotlights in 3D on, a modeled spot is drawn as its ice pool alone, for display only: never a handle, never a beam.

## Anatomy { #anatomy }

**Aim gesture.**

| Part | Look |
|---|---|
| Source | The fixture's glyph; its ring hides while you aim |
| Ray | Ice, 1.5 px, dashed 6 4 with round caps, on a continuous dark under-stroke; it starts 4 px outside the glyph |
| Footprint reticle | Where the beam would land: the modeled cone (half-angle 12°) drawn on the surfaces it meets, in the dashed ice ring style |
| Small footprint | Under 22 px, a dashed 11 px ring stands in |
| Centre | A 5 px ice dot |
| Invalid | The ray turns red, with a solid red ring and dot |
| Readout | The fixture's own label: line 2 reads the place, distance and tilt in ice |

**Spot beam and footprint.** The beam is the light itself: ice, from 0.45 at the fixture to 0.10 at the surface, times the spot level, added as light. The pool on the surface is ice, as bright as a real pool at the same level. Beam and footprint show on hover and selection only.

**Zone painter.** A ring of six directions around a modeled fixture: the drag's angle picks a zone, and its distance sets that zone's level.

![A modeled spot being dragged: the dashed ice ray, the footprint reticle and the readout.](../assets/component-library/captures/scan-aim/aim-gesture.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## States { #states }

| State | What shows |
|---|---|
| Rest | The pool only |
| Hover | The dashed ice ring, the footprint at 0.60, the beam, the label |
| Selected | The ring #ffffff and solid; the footprint at full ice |
| Dragging | Ray, reticle and dot; the old pool stays lit until release |
| Snapped | The reticle springs onto a piece of furniture's aim point |
| Outside the den | Ray, ring and dot in red; "Outside the den" |
| Landed | The spot sweeps to the new place; the readout becomes the receipt |

![A modeled spot's ice pool, beam and dashed footprint on the sofa.](../assets/component-library/captures/scan-aim/spot-beam.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## Behaviour { #behaviour }

- **Pointer.** Press the fixture or its pool, then move. The reticle tracks the pointer 1:1 and snaps to furniture. Release on a valid point to land; anywhere else, the ray retracts.
- **Touch.** Hold the fixture for 420 ms while its ring draws on; then drag. The aim point lifts 40 px above the finger, as a dragged map pin rises above it, so the hand never covers the readout.
- **Keyboard.** On the fixture's focused button: ← → preview the next place (Sofa, Table, Desk, Floor) and land on key up; Shift + arrow moves the reticle 25 cm across the floor; ↑ ↓ preview the spot's level 5% a step.
- **Cancel.** Escape, a cancelled pointer or a blur restores the aim and the level.

![The six-zone ring of a modeled fixture with one zone being painted.](../assets/component-library/captures/scan-aim/zone-painter.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## Motion { #motion }

| Change | Token | Reduced motion |
|---|---|---|
| Beam and footprint reveal | `fade.quick` | the same |
| A level change | `fade.light` | the same |
| Sweep to a new aim | `spring.surface` | a `fade.base` cross-fade |
| Beam after the sweep | `fade.quick` | the same |
| A layer on or off | `fade.base` | the same |

## Copy { #copy }

- The resting line says the fixture is modeled: "Spot on the sofa · modeled", "Spot off · modeled", and after Undo "Spot on the sofa · restored".
- A gesture's readout drops "· modeled", because the Virtual view already says it.
- For an EL-1, Spot's landing reads "Sofa · Modeled", or "Sofa · Off · modeled" at Off, with no distance or tilt; outside the room, "Outside the den".
- Place names are lower case inside a sentence and capitalised when they lead the readout.

## Accessibility { #accessibility }

- Every light is its own button and tab stop in the scan's one keyboard model.
- The selected fixture is read with its state: "03 Rear right, modeled. Spot on the sofa."
- Ice on the page is 14.30:1; the dashed ray and footprint ride a continuous dark under-stroke so they read over bright points.

## Usage { #usage }

```css
.den-aim-ray {
  stroke: var(--den-color-role-virtual);
  stroke-width: var(--den-scan-line-width-line);
  stroke-dasharray: 6 4;
  stroke-linecap: round;
  fill: none;
}
.den-aim-ray--under { stroke: var(--den-color-black-understroke); stroke-width: 3.5px; stroke-dasharray: none; }
.den-aim-ray--invalid { stroke: var(--den-color-role-wrong); }
.den-pool { mix-blend-mode: plus-lighter; transition: opacity var(--den-motion-fade-light-duration) var(--den-motion-fade-light-easing); }
```

## Changes in this revision { #changes }

- The aim gesture and the zone painter are marked superseded for EL-1 fixtures, which aim with Spot and use Ring.
- The display-only ice pool in the Installed view stands.
