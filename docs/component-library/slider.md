---
title: Slider
description: "One slider for a light's level and its colour temperature: preview while you move, send when you let go, and the room confirms."
---

# Slider

<p class="cl-lede">A level or a colour temperature. Preview while you move; send when you let go; the room confirms.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![Brightness and Warmth sliders in a tray row, with readouts at the right.](../assets/component-library/captures/slider/live.webp){ .cl-shot width="1200" height="600" loading="lazy" }

One slider, three variants:

| Variant | For | Range |
|---|---|---|
| Level | Brightness of a bulb, or an EL-1 channel: Down, Spot, Ring | 1–100%; a channel that can reach zero reads Off |
| Level, virtual | The same channels on a modeled fixture | 0–100%, in ice; never sent |
| Warmth | A real bulb's colour temperature | 2200–6500 K for a Hue bulb, 2200–5000 K for the EL-1, in 100 K steps |

It is a fat monochrome slider: a 32 px track (44 on the phone) with an 8 px radius, a quiet fill, a 4 px grip and a tabular readout. The fill is what the room confirmed; your change is drawn brighter on top of it until the room answers.

## Anatomy { #anatomy }

| # | Part | Desktop | Phone |
|---|---|---|---|
| 1 | Label | 12/16 · 400 · #a1a1a1, in a 72 px column | the same |
| 2 | Track | 32 tall, radius 8, 1 px edge at 0.06, fill 0.03 | 44 tall |
| 3 | Fill | from the inner left edge to the confirmed value, white 0.20 | the same |
| 4 | Your change | ends at your value and holds the grip, white 0.45 | the same |
| 5 | Grip | 4 × 16, radius 2, #ededed; 20 tall while held | 4 × 24; 28 while held |
| 6 | Readout | 12/16 · 400, tabular, right-aligned in a 48 px column | the same |
| 7 | Ghost | lowering only: from your value back to the confirmed one, white 0.10 | the same |
| 8 | Rail | Warmth only: 4 tall, the colour-temperature ramp at 0.60, no fill | the same |

The row is `72px minmax(0, 1fr) 48px` with an 8 px gap: in the 380 px tray the track is 212 wide, in the 340 px tray 172, on the 390 px phone 222.

![Numbered parts of the slider at twice size: label, track, fill, your change, grip, readout, ghost and rail.](../assets/component-library/captures/slider/anatomy.webp){ .cl-shot width="1200" height="750" loading="lazy" }

![The Warmth slider's rail running from warm to white, with no fill.](../assets/component-library/captures/slider/warmth.webp){ .cl-shot width="1200" height="600" loading="lazy" }

## States { #states }

| State | Track | Fill and your change | Grip | Readout |
|---|---|---|---|---|
| Rest | 0.03 | fill at the confirmed value | #ededed | #ededed |
| Hover | 0.06 | unchanged | unchanged | unchanged |
| Pressed | 0.10, first frame | unchanged | #ffffff, stretched | unchanged |
| Yours, raising | as pressed | your change runs past the fill to your value | #ffffff | #ffffff |
| Yours, lowering | as pressed | the bar ends at your value; the ghost runs on to the confirmed one | #ffffff | #ffffff |
| Sending | rest | unchanged | #ededed | #ffffff |
| Confirmed | rest | your change merges into the fill | #ededed | #ededed |
| Failed | rest | back to the last confirmed value | glides back | rolls back |
| Off | rest | Level reads Off with the grip at the start; Warmth disabled | | Off |
| Offline | disabled | the last value in #808080 | #808080 | #808080 |

Orange never appears on the slider. It arrives in the row's status line, with the receipt, once Victoria confirms.

![The slider at rest, hovered, held, sending, confirmed, failed, off and offline.](../assets/component-library/captures/slider/states.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## Behaviour { #behaviour }

**The commit rule.** Preview while you move; send when you let go.

- **Mouse or pen.** A press anywhere on the track puts the grip under the pointer on that frame, then it follows 1:1 and the number snaps to 1%. Releasing sends.
- **Touch.** Nothing moves on touch-down. The first 8 px decide: sideways starts a drag; up or down leaves the gesture to the sheet's scroll. A tap sets and sends the tapped value. The number snaps to 5% under a finger.
- **Keys.** A key previews at once; its release sends. A held key repeats the preview and sends once, on key up.
- **Cancel.** Escape during a drag, a cancelled pointer or a blur puts the value back and sends nothing: "Cancelled, nothing sent".
- **Unchanged.** A release at the value already requested sends nothing.
- **Off.** A light that is off always takes a release: it turns on at that value.

| Key | Level | Warmth |
|---|---|---|
| ← ↓ · → ↑ | 1% | 100 K |
| Shift + arrow, Page Up, Page Down | 10% | 1000 K |
| Home · End | lowest · highest | 2200 K · the device's maximum |

**After the send.** Confirmed: your change merges into the fill, and the row's line shows "Confirmed 10:41" in orange with Undo for 8 s, then empties. Undo sends the previous value and ends in "Restored 10:41", neutral, for 4 s. Failed: after 4 s with no answer the grip glides back and the line reads "Couldn't confirm 60%" with Try again. A change made at the wall switch moves the slider and writes "Set at the wall switch" for 4 s.

<div class="cl-demo" data-demo="slider" role="group" aria-label="Slider demo">
<p class="cl-demo__fallback">With JavaScript on, this demo previews a brightness as you drag and sends it to a mock when you let go.</p>
<p class="cl-demo__note">Mocked: nothing leaves this page</p>
</div>

## Motion { #motion }

Springs run only for changes that are not under the hand.

| Change | Token | Reduced motion |
|---|---|---|
| Press: the grip lands on the first frame, then stretches 16 → 20 | `spring.control` | stretches at once |
| Drag and held keys | none: follows 1:1 | the same |
| Release: the grip settles on the sent value | `spring.control` | at once |
| A single key, an outside value, a failure's return | `spring.control` | at once |
| Your change merges into the fill | `fade.quick` on opacity; the fill grows on `spring.control` | the fade stays; the fill moves at once |
| Readout rolls when a value arrives | `spring.control` per digit | changes at once |
| The scan's light during and after a drag | `fade.follow`, then `fade.light` | the same |

The stretch is in height only, to whole pixels, so the grip never blurs at a fractional width.

## Copy { #copy }

**Each fact once: the status line names a value only when no readout in the row shows it.**

| Where | Say | Never |
|---|---|---|
| Label | Brightness, Warmth, Down, Spot, Ring, Zone 3 | Level, White, a unit |
| Readout | 40%, 2700 K, Off | 0% for a light that is off; 2700K |
| Sending | Sending… | Sending 60%… beside a readout of 60% |
| Confirmed | Confirmed 10:41, Undo | Done |
| After Undo | Restored 10:41 | a check or orange |
| Failed | Couldn't confirm 60%, Try again | Error; Failed to send |
| From outside | Set at the wall switch | |
| At rest | nothing | Confirmed 10:31 in grey |

## Accessibility { #accessibility }

- A real range input inside the grip, role `slider`, named by its visible label inside a group named for the fixture ("03 Rear right").
- Value text: "40%", "2700 K", "Off", "Offline, last 35%".
- One polite region says outcomes only: "Confirmed 60%", "Couldn't confirm 60%. Brightness is 40%", "Restored 40%", "Cancelled, nothing sent". Sending is not announced: the value text already spoke the value.
- A screen reader's increment (a swipe) previews and sends at once, one deliberate step at a time.
- Under touch on a wide layout an invisible hit adds 6 px above and below, and slider rows open from 8 to 12 px apart so neighbouring hits never overlap.

![Sliders on the phone sheet: 44 px tracks and taller grips.](../assets/component-library/captures/slider/phone.webp){ .cl-shot .cl-shot--phone width="390" height="844" loading="lazy" }

## Usage { #usage }

```css
.den-slider { display: grid; grid-template-columns: 72px minmax(0, 1fr) 48px; gap: var(--den-space-2); align-items: center; }
.den-slider__label { font: var(--den-type-meta-font); color: var(--den-color-text-muted); }
.den-slider__track {
  position: relative;
  height: var(--den-size-control-default-desktop);
  border: 1px solid var(--den-color-line-subtle);
  border-radius: var(--den-radius-control);
  background: var(--den-color-fill-track);
}
.den-slider__fill { position: absolute; inset: 1px auto 1px 1px; border-radius: var(--den-radius-inner); background: var(--den-color-fill-active-pressed); }
.den-slider__grip { width: 4px; height: 16px; border-radius: 2px; background: var(--den-color-text-default); }
.den-slider__track:active .den-slider__grip { height: 20px; background: var(--den-color-text-strong); }
.den-slider__readout { font: var(--den-type-meta-font); font-variant-numeric: tabular-nums; text-align: right; color: var(--den-color-text-default); }
@media (max-width: 759px) { .den-slider__track { height: var(--den-size-control-default-phone); } }
```

## Changes in this revision { #changes }

No changes in this revision. The slider is as published in 2026.12.04, revision 6.
