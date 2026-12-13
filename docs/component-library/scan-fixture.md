---
title: Fixture icons and states
description: "A light in the scan: its glyph, the ring that says which light and sets its level, the level drag, and the light itself."
---

# Fixture icons and states

<p class="cl-lede">A light in the scan: the glyph at its socket, the ring that is also its handle, and the light it casts.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![Installed Hue bulb glyphs in the authored room: 01 off with a grey edge, 02 lit at 70% with its glow, 03 hovered with its ring and label, and 04 offline with a red edge.](../assets/component-library/captures/scan-fixture/glyphs.webp){ .cl-shot width="1200" height="750" loading="lazy" }

Five components:

| Component | Job |
|---|---|
| Glyph | Marks a light at its socket and says whether it is on |
| Ring | Says which light. For an installed bulb it is drawn at the bulb's level, so it is also the handle |
| Level drag | Sets a real bulb's level, sent once when you let go |
| Pointer | Shows the grab point, the press, the hold and the catch |
| Light | Where the light falls, how bright and how warm |

The words in the room belong to [Labels in the scan](scan-label.md). The [EL-1](el1-fixture.md) has its own housing and controls; the generic modeled-fixture specimens are marked superseded by it.

## Anatomy { #anatomy }

| Part | Installed Hue bulb |
|---|---|
| Body | 9 × 13 px, radius 4 |
| Edge | 1.5 px, inside the body |
| Keyline | 1 px black outside the body |
| Glow | under the ring and the glyph |

The glyph is a screen mark: it keeps its pixel size through zoom, depth and layout. A lit glyph has a warm core and edge; an off one is dark.

**The ring** is a circle on the horizontal plane 12 cm below the socket, projected each frame. Its radius is 0.14 + 1.16 × level metres (0.14 m when off). Hover draws it at white 0.60; selected at #ffffff; always over a 3.5 px black under-stroke. A ring never comes within 6 px of its glyph.

**Hits.** 12 px radius with a mouse or pen, 22 px on touch, tested together with the sensors and the lens: the nearest centre wins.

![An installed bulb's ring drawn at its level, at hover and selected.](../assets/component-library/captures/scan-fixture/ring-at-rest.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## States { #states }

| State | What changes |
|---|---|
| Hover | The ring appears at 0.60; the label appears; the cursor is grab |
| Pressed | The ring turns white on the first frame; nothing is selected until release |
| Selected | The ring stays white; the label stays |
| Keyboard focus | A 2 px #ededed outline round the glyph over a black gap |
| Dragging | The glyph previews the held level |
| Select only | Offline or new devices: no ring; hover and selection outline the glyph; a drag orbits |

**The level drag.**

| State | Ring | Line 2 of the label |
|---|---|---|
| Held, not caught | the ring in hand waits on the start | `40%` in #a1a1a1 |
| Caught | the handle fills and grows | `40%` in #ededed |
| Caught and moved | the ring in hand at the level; a dashed start ring once 8 px clear | `40 → 60%` |
| Back on the start | one dashed ring | `40% · unchanged` |
| Off | the ring at 0.14 m | `40% → Off` |
| Full | the ring stops at 1.30 m | `40 → 100%` |

![A level drag: the ring in hand, the dashed start ring, the handle and the readout 40 → 60%.](../assets/component-library/captures/scan-fixture/level-drag.webp){ .cl-shot width="1200" height="600" loading="lazy" }

## Behaviour { #behaviour }

**How a drag maps to a level.** The pointer meets the bulb's plane; its distance from the socket sets the level: up to 0.14 m is Off, 0.14 to 1.30 m maps to 1 to 100% (5% steps on touch), and beyond 1.30 m is 100%.

- **The catch.** The level is held at the start until the pointer is more than 6% and more than 9 px from the start ring. Releasing before that sends nothing.
- **The detent.** Back within 4% or 6 px of the start, the ring eases onto it, turns dashed and reads "unchanged". It lets go again only past 6% and 9 px, so it never flickers.
- **What is sent.** Once, on release, if the level was caught, left the start and differs from it. Keys send on key up. A change made in Home reaches the real bulb whether or not anyone is in the den.
- **Touch.** Hold 420 ms to pick up a bulb; on the phone the room zooms round the finger. Moving 8 px first orbits instead.
- **Keyboard.** ↑ ↓ preview 5% steps on the focused bulb, sent on key up. Esc cancels.

## Motion { #motion }

| Change | Token | Reduced motion |
|---|---|---|
| Ring and label appear | `fade.quick` | the same |
| The handle fills and grows 8 → 10 px at the catch | `spring.control` | at once |
| The ring eases onto the start at the detent | `spring.control` | at once |
| The light follows a held level | `fade.follow`, 120 ms linear | the same |
| The light settles on a confirmed level | `fade.light`, 400 ms | the same |
| The phone's zoom round a held bulb | `spring.surface` | at once |

## Copy { #copy }

| State | Line 2 under "03 Rear right" |
|---|---|
| Rest, hover, selected | 40% · 2700 K |
| Off · New device | Off · New device |
| Offline | Offline, with the offline glyph |
| Sending | Sending 60%… |
| Confirmed | Confirmed 60%, Undo |
| No readback after 4 s | Couldn't confirm 60%, Try again |
| After Undo | Restored 40% |

## Accessibility { #accessibility }

- Each installed bulb is a slider in the scan's keyboard model: "01 Front left, slider, 30%".
- A select-only device is still a tab stop, with its state in its name.
- The ring's white over a black under-stroke reads over the brightest cloud.

**Light.** A real bulb's pool is its colour-temperature colour from the foundations ramp, added as light, with opacity equal to its level. With Lighting on, the scan dims under the pools so off to 100% reads in even steps. 6500 K is white, never ice.

![Light pools at several levels and colour temperatures under one bulb.](../assets/component-library/captures/scan-fixture/light.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## Usage { #usage }

```css
.den-glyph {
  width: 9px;
  height: 13px;
  border-radius: var(--den-radius-mark);
  outline: 1px solid var(--den-color-black-understroke);
}
.den-glyph[data-lit] { background: var(--den-color-role-light-12); border: 1.5px solid var(--den-color-role-light); }
.den-ring { fill: none; stroke: var(--den-color-scan-line-rest); stroke-width: var(--den-scan-line-width-line); }
.den-ring[aria-selected="true"], .den-ring[data-held] { stroke: var(--den-color-scan-line-active); }
.den-ring--under { stroke: var(--den-color-black-understroke); stroke-width: 3.5px; }
.den-light { mix-blend-mode: plus-lighter; transition: opacity var(--den-motion-fade-light-duration) var(--den-motion-fade-light-easing); }
```

## Changes in this revision { #changes }

- The generic modeled-fixture specimens are marked "Superseded by EL-1".
- The EL-1 is shown in each of its states and from four camera views of its housing.
