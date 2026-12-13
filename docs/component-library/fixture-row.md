---
title: Fixture row
description: "One row per socket in the tray: its id and name, its switch, one status line and its channels."
---

# Fixture row

<p class="cl-lede">One socket: its id and name, its switch, one status line and its channels.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![A fixture row at twice size: the name link, status line, switch and channel sliders.](../assets/component-library/captures/fixture-row/anatomy.webp){ .cl-shot width="1200" height="750" loading="lazy" }

**The head** is one band, 38 px tall (44 on the phone): the id and name on the left, as a link to the fixture's detail, centred on the switch at the right. When something is happening, the **status line** opens under the name and the name rises to make room. Under the head come the **channels**: the sliders for this kind of fixture.

## Anatomy { #anatomy }

| # | Part | Spec |
|---|---|---|
| 1 | Name link | The id (13/18 · 400 · tabular · #a1a1a1), 8 px, the name (13/18 · 560 · #ffffff, one line), a 12 px right chevron in #a1a1a1 |
| 2 | Status line | The [status line](status.md#anatomy), 12/16, 4 px under the name; its 12 px glyph slot always kept |
| 3 | Switch | The [switch](switch.md), its right edge on the row's content edge |
| 4 | Channels | [Sliders](slider.md), 8 px apart |

| | Tray 380 | Tray 340 | Phone 390 |
|---|---|---|---|
| Content | 348 | 308 | 358 |
| Slider track | 212 | 172 | 222 |
| Controls | 32 | 32 | 44 |
| Compact row | 62 | 62 | 68 |

A 1 px rule sits above every row but the first. The start gutter is 16, or 15 inside the tray, whose own 1 px edge counts toward it.

![A fixture row on the phone sheet with 44 px controls.](../assets/component-library/captures/fixture-row/phone.webp){ .cl-shot .cl-shot--phone width="390" height="844" loading="lazy" }

**Kinds.** The fixture's kind sets its channels.

| Kind | Installed | Virtual |
|---|---|---|
| Hue bulb | Brightness 1–100% · Warmth 2200–6500 K | not modeled |
| EL-1 spot head | Down 1–100% · Warmth 2200–5000 K · Spot 0–100% · Aim at | the EL-1 link row |
| EL-1 ring | Down 1–100% · Warmth 2200–5000 K · Ring 0–100% | the EL-1 link row |

**The EL-1 link row.** In Virtual each EL-1 is one 42 px row: the name link, "01 Front left ›", which opens the shared EL-1 editor. Its channels live in that editor, not in the row.

![Rows for a Hue bulb, an EL-1 spot head and an EL-1 ring, and the compact EL-1 link row.](../assets/component-library/captures/fixture-row/kinds.webp){ .cl-shot width="1200" height="600" loading="lazy" }

## States { #states }

| State | Head | Line | Switch | Channels |
|---|---|---|---|---|
| At rest | name centred | none | the confirmed state | the confirmed values |
| Off | | none: the switch says off | off | Brightness reads Off; Warmth disabled |
| Selected in the room | the whole row at 0.06 | | | |
| Dragging a slider | | none: the readout is your value | | your change in white |
| Sending | name raised | Sending… | | your change until the answer |
| Turning on or off | raised | Turning on… · Turning off… | knob at the request, glyph in the knob | |
| Confirmed | raised | Confirmed 10:41 in orange, Undo, 8 s | | |
| Failed | raised | Couldn't confirm 60%, Try again | | back to the confirmed value |
| Offline | raised | Offline since 10:12 in red | disabled at its last state | disabled, last values in #808080 |

![A fixture row at rest, sending, confirmed with Undo and failed with Try again, and a second row offline.](../assets/component-library/captures/fixture-row/states.webp){ .cl-shot width="1200" height="600" loading="lazy" }

## Behaviour { #behaviour }

- The name link opens the fixture's [detail](detail.md); its focus returns there on Back.
- The switch and each slider keep their own commit rules: the switch on click, a slider on release.
- One line per row: a new change replaces the last one's words, so Undo always targets the change you just made.
- Selecting a light in the room tints its row, in both views.

## Motion { #motion }

| Change | Token | Reduced motion |
|---|---|---|
| The line opens; name and line move 10 px as one | `spring.control` | at once |
| The line's words | in on `fade.base`, out on `fade.quick` | the same |
| The receipt's check | `spring.confirm` | fades in, drawn |
| The busy glyph | after `delay.busy`, at least `hold.busy` | pulses |
| Selected in the room | `fade.quick` | the same |
| The name link's chevron on hover | 2 px toward the detail on `spring.control` | colour only |

## Copy { #copy }

**Each fact once: the line names a value only when no readout in the row shows it.**

| Moment | In the row | Announced |
|---|---|---|
| At rest | nothing | nothing |
| Sending | Sending… | nothing: the slider already said 60% |
| Confirmed | Confirmed 10:41 · Undo | Confirmed 60%. |
| After Undo | Restored 10:41 | Restored 40%. |
| No answer | Couldn't confirm 60% · Try again | Rear right couldn't confirm 60%. Brightness is 40%. |
| Power, no answer | Couldn't turn on | Couldn't turn rear left on. |

## Accessibility { #accessibility }

- The row is a group named by its fixture: "03 Rear right". Its switch is "Rear right power"; its sliders are named by their labels.
- The line describes the control that made the change while it is open.
- Under touch on a wide layout, the rows open their spacing so 44 px hits never overlap.

## Usage { #usage }

```css
.den-fixture-row { padding: var(--den-space-row-block) var(--den-space-4) var(--den-space-row-block) 15px; }
.den-fixture-row + .den-fixture-row { border-top: 1px solid var(--den-color-line-subtle); }
.den-fixture-row__head { display: flex; align-items: center; justify-content: space-between; min-height: 38px; }
.den-fixture-row__id { font: var(--den-type-body-font); font-weight: 400; color: var(--den-color-text-muted); font-variant-numeric: tabular-nums; }
.den-fixture-row__name { font: var(--den-type-body-font); font-weight: 560; color: var(--den-color-text-strong); margin-left: var(--den-space-gap-inline); }
.den-fixture-row[data-selected] { background: var(--den-color-fill-hover); }
@media (max-width: 759px) { .den-fixture-row__head { min-height: 44px; } }
```

## Changes in this revision { #changes }

- The 42 px EL-1 link row, "01 Front left ›", for each fixture in Virtual.
