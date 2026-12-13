---
title: Sensing
description: "Sensor marks, the illustrative radar pulse both radars share, and the measured person drawn in warm orange points."
---

# Sensing

<p class="cl-lede">Where the sensors are, what a radar pulse looks like, and the person they measure.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![An authored room with the sensor marks at rest and an authored stand-in person in orange points.](../assets/component-library/captures/scan-sensing/live.webp){ .cl-shot width="1200" height="600" loading="lazy" }

Three components:

| Component | Job |
|---|---|
| Sensor mark | Shows where a sensor is, and lets you hover it for its pulse |
| Radar pulse | An illustrative picture of how a radar finds you |
| Person | The measured person, drawn as points |

The den has three sensors: the Inovelli switch and the Presence Pro, which are mmWave radars, and the OAK-D Pro camera. **The pulse is illustrative**: it shows how a radar works, not a measurement, and it always says so.

**The person** is crisp warm orange points with pale gold highlights. **Both radars share one sequence**: a blue sweep goes out, the side of the person facing the sensor lights blue on contact, and a curved amber-orange return travels back to the sensor that sent it. When the contact passes, the person is orange again.

## Anatomy { #anatomy }

**Sensor mark.**

- **Outline.** The device's saved box, projected into the scan. A free-standing device draws its silhouette: the Presence Pro a four-cornered hull, the OAK-D Pro lens a hexagon. The switch draws the face that looks into the room.
- **Brackets, at rest.** A bracket at each corner of the outline, each arm a quarter of its edge, 3 to 6 px; 1.5 px #a1a1a1 over a 3.5 px black under-stroke. They always show: they are how you find a sensor.
- **Minimum size.** A mark smaller than 12 px becomes a 12 px square. On the phone, every sensor does.
- **Facing chevron.** Directional sensors only, today the Presence Pro: an open chevron showing which way it faces.

| | Desktop | Narrow | Phone |
|---|---|---|---|
| Switch face | 14 × 19 | 13 × 17 | a 12 px square |
| Presence Pro | 21 × 28 | 19 × 26 | a 12 px square |
| Lens | 19 × 19 | 17 × 17 | a 12 px square |
| Hit radius | 12 | 12 | 22 |

**Radar pulse.**

| Part | Look |
|---|---|
| Sweep | A band of blue light spreading from the sensor through the room's walls, floor and ceiling. It is added as light: it brightens and saturates the surfaces, never tints them. Its front is pearl blue, easing to a deeper blue wake behind it |
| Contact | Only when someone is measured: the person's points that face the sensor light saturated blue, then release |
| Return | Only when someone is measured: a curved wave, amber in its body and cream at its leading crest, travelling back to the sensor that sent the pulse. It shrinks and fades as it arrives |
| Caption | "Illustrative pulse" in ice, as the sensor name's second line |

**Person.**

- Measured points only, about 1 cm dots, drawn additively as light. What the person holds is steady #ededed points.
- A floor ring of 0.45 m at white 0.30 (0.42 m at the seat when seated), with a 60° facing arc at white 0.60 when the heading is known.
- A stem from the graph's Perception card to the person, at rest at white 0.60, white while emphasised. Only for someone measured in the last 3 s; up to four stems, never crossing.

![The Inovelli switch and Presence Pro marks in rest, empty, occupied, unavailable, out of sight, hover, tap and keyboard focus, then the Presence Pro related and the lens at rest and hovered.](../assets/component-library/captures/scan-sensing/sensor-marks.webp){ .cl-shot width="1200" height="750" loading="lazy" }

![The stand-in person in orange with pale gold highlights, its floor ring, facing arc and stem.](../assets/component-library/captures/scan-sensing/person.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## States { #states }

**Sensor marks.**

| State | When | Drawn |
|---|---|---|
| Rest | default | brackets |
| Hover | a mouse or pen inside the target | the outline at 60%, the facing chevron, the name |
| Related | its graph card is held or hovered (Occupancy for the Presence Pro, Camera for the lens) | the outline at 60% and the chevron; no name |
| Keyboard focus | Tab, or N and P | the focus ring, the outline in white, the name |
| Pressed (touch) | finger down, before 420 ms | the outline draws in over the hold |
| Playing | a pulse runs | the outline in white, the name and "Illustrative pulse" |
| Can't draw | no registration, or Labelled surfaces off | the name only; no pulse |
| Out of sight | the box is behind a surface or its wall is cut away | no mark, no hit; focusing it still shows the name |

**Person.**

| State | Body | Ring | Stem |
|---|---|---|---|
| Live, standing or seated | orange points | ring at 30%, facing arc at 60% | at 60%; white while emphasised |
| During a pulse | the contact lights the sensor-facing points blue | unchanged | unchanged |
| After a pulse | orange again when the contact passes | unchanged | unchanged |
| Several people | one each | one each, shrunk when closer than 0.9 m | one each, up to four |
| Body layer off | hidden | hidden | hidden |

<div class="cl-demo" data-demo="markers" role="group" aria-label="Sensor marker demo">
<p class="cl-demo__fallback">With JavaScript on, this demo shows a sensor mark at rest, on hover, on tap and with keyboard focus.</p>
<p class="cl-demo__note">Mocked: nothing leaves this page</p>
</div>

## Behaviour { #behaviour }

- **Mouse and pen.** Hovering shows the outline and the name at once. After 200 ms inside the target, the pulse starts and loops. A click restarts the loop; leaving stops it.
- **Touch.** On finger down the name lifts above the finger and the outline draws in over 420 ms. Lift before then: one pulse plays and the name stays for 4 s. Hold to 420 ms: the pulse loops while the finger stays down.
- **Keyboard.** Each device is a button after the bulbs, in order: the switch, the Presence Pro, the lens. Enter or Space plays one pulse; on the lens it looks through the camera. Esc stops a playing pulse and focus stays put; with nothing playing, Esc is left to the page.
- **The lens.** A click opens the [camera view](scan-camera.md); for a calibrated camera, hovering first previews what it sees.
- **The body** takes no presses: a press on it orbits the room. Hovering it lights the Perception card and its stem.

**Timing.** One clock drives the whole pulse. A wave leaves every 1200 ms while looping; the return leaves 160 ms after the contact and flies for at most 900 ms. A single pulse ends after its last part: the wave leaving the room or the return finishing its arrival, whichever comes later. Then it fades over 200 ms. Nothing drawn is ever removed in one frame.

| Trigger | Mode | Ends |
|---|---|---|
| Hover for 200 ms | loop | leave |
| Click while looping | restarts the loop | leave |
| Touch hold, 420 ms | loop | lift |
| Tap, Enter, Space | once | after the last part, then 200 ms |

<div class="cl-demo" data-demo="pulse" role="group" aria-label="Radar pulse stills" data-frames="../../assets/component-library/pulse/switch-door-0300.webp,../../assets/component-library/pulse/switch-door-0710.webp,../../assets/component-library/pulse/switch-door-0900.webp,../../assets/component-library/pulse/switch-door-1020.webp,../../assets/component-library/pulse/switch-door-1160.webp,../../assets/component-library/pulse/switch-door-1310.webp,../../assets/component-library/pulse/switch-door-2100.webp" data-times="0,410,600,720,860,1010,1800" data-end="2600" data-still="../../assets/component-library/pulse/switch-door-0900.webp" data-alt="Seven stills of one illustrative pulse from the Inovelli switch, with the switch's name and the words Illustrative pulse above it, and an authored stand-in person in orange at the door of an authored room: the blue sweep leaving the switch; the sweep reaching the body; the blue contact on the side that faces the switch; the curved amber-orange return a quarter, half and three quarters of the way back to the switch; then the person orange again as the sweep leaves the room.">
<p class="cl-demo__fallback">Stills of the illustrative pulse appear here: sweep, contact and return.</p>
<p class="cl-demo__note">Mocked: nothing leaves this page</p>
</div>

![Stills of the illustrative pulse: the blue sweep, the blue contact on the body and the curved amber-orange return.](../assets/component-library/captures/scan-sensing/pulse-sequence.webp){ .cl-shot width="1200" height="600" loading="lazy" }

## Motion { #motion }

| Change | Token | Reduced motion |
|---|---|---|
| Brackets grow into the outline | `fade.quick`, 120 ms | brackets and outline cross-fade |
| Touch hold | the same growth, linear over 420 ms | the outline's opacity rises over 420 ms |
| 60% to white as the pulse starts | `fade.quick` | the same |
| The name's second line arrives | line 1 rises 20 px on `spring.control` while line 2 fades in | line 2 fades in; line 1 stays |
| Points | as measured: each point eases over 40 to 120 ms | the same |
| A stem appears | grows from the card on `spring.surface` | `fade.base` |
| A person enters or leaves | `fade.base` | the same |

## Copy { #copy }

- Names: "Inovelli switch", "Presence Pro", "OAK-D Pro".
- Line 2: "Illustrative pulse". No other words, no underline.
- Nothing about the person in the scan: the Perception card says "1 person", so the fact appears once.

## Accessibility { #accessibility }

| Device | Name | Description |
|---|---|---|
| Inovelli switch | "Inovelli switch" | "Plays an illustrative pulse" |
| Presence Pro | "Presence Pro" | "Plays an illustrative pulse" |
| OAK-D Pro | "OAK-D Pro" | "Looks through the camera" |

- The polite announcer speaks results only: "Inovelli switch pulse, illustrative." People coming and going are not announced.
- The body is not a tab stop; the Perception card is, and its name carries the count.
- The pulse never runs on its own: it needs a hover, a hold, a tap or a key.

![Two phone views with the Inovelli switch's name lifted above the finger: a hold with two people in pale gold and orange points, then the switch's illustrative pulse held, its return on the way back.](../assets/component-library/captures/scan-sensing/phone.webp){ .cl-shot .cl-shot--phone width="390" height="844" loading="lazy" }

## Usage { #usage }

```css
.den-sensor-bracket {
  fill: none;
  stroke: var(--den-color-text-muted);
  stroke-width: var(--den-scan-line-width-line);
  stroke-linecap: round;
}
.den-sensor-bracket--under { stroke: var(--den-color-black-understroke); stroke-width: 3.5px; }
.den-sensor-outline { stroke: var(--den-color-scan-line-rest); transition: stroke var(--den-motion-fade-quick-duration) var(--den-motion-fade-quick-easing); }
.den-sensor-outline[data-playing], .den-sensor-outline:focus-visible { stroke: var(--den-color-scan-line-active); }
.den-pulse-caption { color: var(--den-color-role-virtual); font: var(--den-type-meta-font); }
/* Specimen colours for the person and the pulse: the scan only, never words. */
.den-person { --tint: var(--den-color-person-tint); --core: var(--den-color-person-core); }
.den-pulse { --contact: var(--den-color-person-contact); --sweep: var(--den-color-radar-sweep-front); --return: var(--den-color-radar-return-body); }
```

## Changes in this revision { #changes }

- The person is orange at rest, with pale gold highlights, and orange again after a pulse. The phone views still draw it paler, with orange flecks.
- The sweep is light, not a tint; the contact is blue; the return is a curved amber-orange wave back to the emitting sensor.
- One marker treatment per sensor in rest, empty, occupied, unavailable, hover, tap and keyboard focus, and the one-mode marks use the same stroke recipe in every state.
- A row for after a pulse; readability over the bright Cloud look measured; the return's timing of at most 900 ms kept.
