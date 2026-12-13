---
title: Labels in the scan
description: "Every word in the room is one component: two lines with no card, naming a thing and saying what it is doing."
---

# Labels in the scan

<p class="cl-lede">Every word in the room: two lines with no card, what a thing is and what it is doing.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![Labels in an authored room: bulb names with values, a sensor name, and an authored stand-in person in orange.](../assets/component-library/captures/scan-label/live.webp){ .cl-shot width="1200" height="600" loading="lazy" }

Line 1 names the thing: the name is centred on it, and the socket id hangs to its left. Line 2 says what it is doing, in one of five tones. Its words start at one x for the label's whole life, with the status glyph hanging to their left, so nothing moves when Sending becomes Confirmed.

One component, five forms: **pair** (name and line 2), **name** (line 1 only), **status** (line 2 only), **readout** (a pair during a gesture) and **receipt** (a pair with an action).

## Anatomy { #anatomy }

| # | Part | Spec |
|---|---|---|
| 1 | Socket id | Geist 13 · 400 · tabular · #a1a1a1, 8 px before the name; hangs left of the centring |
| 2 | Name | Geist 13/18 · 560 · #ffffff; its centre sits on the anchor; one line, up to 280 px |
| 3 | Glyph | 12 px status glyph over a black keyline, 4 px before the words |
| 4 | Value or status | Geist 12/16 · 400 · tabular, in one of five tones |
| 5 | Action | Undo or Try again, 12/16 · 500, 8 px after the words, underlined |

The box is 38 px tall (18 + 4 + 16) and sits 8 px above its ring, or above the glyph when there is no ring. Every word on the scan carries a 1 px black outline in eight directions under a soft black halo, so it reads over the brightest cloud.

![A receipt label at three times size over its eight numbered parts: socket id, name, glyph, value, Undo, outline and halo, gap and box, and hit.](../assets/component-library/captures/scan-label/anatomy.webp){ .cl-shot width="1200" height="750" loading="lazy" }

| | Desktop | Narrow | Phone |
|---|---|---|---|
| Lines | 13/18 and 12/16 | the same: the stage scales, labels do not | the same |
| Gap to the anchor | 8 | 8 | 8, around the 44 px touch target |
| Above a finger | | | 24 above the finger's disc |
| Action hit | 24 tall, the word plus 4 each side | the same | 44 × 44 |

![A bulb's label on the phone, lifted above the finger's touch disc during a drag.](../assets/component-library/captures/scan-label/phone.webp){ .cl-shot .cl-shot--phone width="390" height="844" loading="lazy" }

## States { #states }

**Tones of line 2.**

| Tone | Colour | Used for |
|---|---|---|
| neutral | #ededed | A value in play: resting values, the drag readout, Sending, Restored |
| muted | #a1a1a1 | Not a change: Off, unchanged, New device |
| you | #ffb45f | Confirmed, and a held bulb's value |
| wrong | #ff625f | Couldn't confirm, offline, outside the den; always with a glyph |
| virtual | #b8d8ff | Every modeled value and the illustrative pulse |

Line 1 is always white. Words about light are neutral, never warm.

![Line 2 in its five tones, neutral, muted, you, wrong and virtual, over a bright scan.](../assets/component-library/captures/scan-label/tones.webp){ .cl-shot width="1200" height="750" loading="lazy" }

**An installed bulb.**

| State | Line 2 | Tone |
|---|---|---|
| Hover or focus | 40% · 2700 K | neutral |
| Off | Off | muted |
| New device | New device | muted |
| Offline | Offline | wrong, with the offline glyph |
| Dragging | 40 → 60% | neutral |
| Sending | Sending 60%… | neutral, with the busy glyph |
| Confirmed | Confirmed 60%, Undo | you, with the check |
| Failed | Couldn't confirm 60%, Try again | wrong, with the alert glyph |
| Restored | Restored 40% | neutral |

![An installed bulb's label through hover, dragging, sending, confirmed and failed.](../assets/component-library/captures/scan-label/states.webp){ .cl-shot width="1200" height="600" loading="lazy" }

## Behaviour { #behaviour }

**Decluttering.** One label per thing; its highest state wins. Labels place in priority order and keep 8 px from footprints already placed.

| Priority | Label | When it cannot fit |
|---|---|---|
| 1 | The gesture in progress | never hides |
| 2 | A failure | never hides |
| 3 | Sending, confirmed, restored | moves, then hides behind 1 and 2 |
| 4 | The selected or focused device | moves, then hides |
| 5 | Hover, a finger landing, a sensor's pulse | moves, then hides |

**Buttons in labels.** Undo and Try again are the only interactive parts; the rest of the label takes no pointer. A press on them never starts a grab or an orbit, and a hit never overlaps a target. While any press or key preview is in progress, every label button is inert.

**Keyboard.** The scan is a focusable group named "Den scan". Every device has its own control: each installed bulb is a slider ("03 Rear right", 40%), each sensor a button. Tab moves through them in socket order; N and P jump to the next and previous device. ↑ → add 5% and ↓ ← take 5% as a preview, sent on key up. Each Undo and Try again sits right after its own device's control.

## Motion { #motion }

Labels follow the room 1:1 as it orbits and zooms. Only changes of state and place animate.

| Change | Token | Reduced motion |
|---|---|---|
| Appear | `fade.quick` | the same |
| Every exit | `fade.quick` | the same |
| Line 2, a change the system makes | old out over `fade.quick`, then new in over `fade.base` | the same |
| Line 2 under the hand | none: switches at once | the same |
| Busy glyph | after `delay.busy`, at least `hold.busy` | pulses |
| Confirmed check | `spring.confirm` draws it on | fades in, drawn |
| A re-place or settle | `spring.control` | at once |

## Copy { #copy }

- Sentence case; lowercase after a middle dot: "40% · unchanged".
- A range carries its unit once: "40 → 60%"; "40% → Off"; "Off → 60%".
- Receipts lead with the verb: "Sending 60%…", "Confirmed 60%", "Couldn't confirm 60%", "Restored 40%".
- Off has its own verbs: "Turning off…", "Confirmed off", "Couldn't turn off".
- No clock times in the scan: a receipt lives 8 s, so its time is always now.
- With the tray open, a receipt drops what the row already shows: "Confirmed", "Sending…".
- No helper sentences in the room.

## Accessibility { #accessibility }

- The label's words are hidden from screen readers; its device's control carries the name and value, and its action is a real button.
- The room's polite region speaks outcomes: "03 Rear right, sending 60%", "03 Rear right, confirmed 60%", "03 Rear right couldn't confirm 60%. Last confirmed 40%."
- With the outline and halo, 12 px red words over the brightest cloud, with every bulb at full, clear 4.5:1 at 99.2% of their edge pixels.
- `prefers-contrast: more` thickens the outline to 2 px on the axes.

## Usage { #usage }

```css
.den-tag { position: absolute; transform: translate(-50%, -100%); text-align: center; pointer-events: none; }
.den-tag__name, .den-tag__line { text-shadow: var(--den-color-black-outline), var(--den-color-black-halo); }
.den-tag__id { font: var(--den-type-body-font); font-weight: 400; color: var(--den-color-text-muted); font-variant-numeric: tabular-nums; margin-right: var(--den-space-gap-inline); }
.den-tag__name { font: var(--den-type-body-font); font-weight: 560; color: var(--den-color-text-strong); }
.den-tag__line { font: var(--den-type-meta-font); font-variant-numeric: tabular-nums; color: var(--den-color-text-default); }
.den-tag__line--muted { color: var(--den-color-text-muted); }
.den-tag__line--you { color: var(--den-color-role-you); }
.den-tag__line--wrong { color: var(--den-color-role-wrong); }
.den-tag__line--virtual { color: var(--den-color-role-virtual); }
.den-tag__action { pointer-events: auto; }
```

## Changes in this revision { #changes }

- The live specimen shows the orange person and the shared radar pulse.
- Sensor marks follow [Sensing](scan-sensing.md#anatomy): the Presence Pro is drawn as its hull, the OAK-D Pro lens as a hexagon, and every sensor shows its rest brackets.
- Generic modeled-fixture labels are marked superseded by the [EL-1](el1-fixture.md).
