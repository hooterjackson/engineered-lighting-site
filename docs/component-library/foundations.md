---
title: Foundations
description: "The values every den component may use: colour, type, spacing, radius, surfaces, icons, motion and the state layer."
---

# Foundations

<p class="cl-lede">Every value a component may use. A value that is not here is not allowed.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![The eight-step alpha ladder as swatches over the panel, with the 12-step scales of the four roles (you, wrong, light, virtual) below it.](../assets/component-library/captures/foundations/colour-ladder.webp){ .cl-shot width="1200" height="600" loading="lazy" }

The foundations are small on purpose: one alpha ladder, four greys, four surfaces, four role colours, five type styles, three control heights, four radii, nineteen icons and a handful of timings. Each is a token with a name, listed in full on [Tokens](tokens.md).

## Anatomy { #anatomy }

### Colour { #colour }

**One alpha ladder.** Every static translucent colour is one of eight alphas, applied to white (neutrals), black (scrims, strokes, the halo) or a role colour. Step N means the same job everywhere.

| Step | Alpha | Neutral job | Black job |
|---|---|---|---|
| 1 | 0.03 | Tracks, the composer | |
| 2 | 0.06 | Hover fill; subtle line | |
| 3 | 0.10 | Pressed and selected fill; default line | |
| 4 | 0.14 | Hover on a selected control | |
| 5 | 0.20 | Press on a selected control; strong line | |
| 6 | 0.30 | The selected edge; guides in the scan; selected text | |
| 7 | 0.45 | A boundary line with no fill behind it; graph wires | Dim outside the camera frame; a stale picture |
| 8 | 0.60 | Rings and stems at rest in the scan | Under-strokes; scrims |

The one exception is glass, at 0.82. Step 7 is 4.48:1 against the panel, just under 4.5:1, so it is a line colour and never text.

**Text.** Four greys:

| Token | Value | Job |
|---|---|---|
| `text.strong` | #ffffff | Titles, names, selected text, values that matter; the caret |
| `text.default` | #ededed | Body text and controls |
| `text.muted` | #a1a1a1 | Captions, meta, unselected options, chevrons, ids |
| `text.disabled` | #808080 | Disabled controls only |

Disabled is a colour, not an opacity: opacity over the scan gives unknowable contrast. Disabled text needs an opaque surface, so a control over glass hides instead of disabling.

**Surfaces.**

| Token | Value | Job |
|---|---|---|
| `surface.page` | #000000 | App background and the scan |
| `surface.panel` | #0a0a0a | The tray and phone sheet, docked to the window edge |
| `surface.raised` | #191919 | Menus, popovers and tooltips over the panel |
| `surface.glass` | rgba(10,10,10,0.82), blur 12 px, 1 px edge at white 0.10 | Every control that sits over the scan |

0.82 is the lowest glass fill at which every neutral text colour except disabled passes over any backdrop, a white one included. Glass is for controls only: content never sits on it, and red words never do.

![The four text greys, each with its contrast on the panel, raised and glass surfaces, above the page, panel, raised and glass surfaces.](../assets/component-library/captures/foundations/text-and-surfaces.webp){ .cl-shot width="1200" height="750" loading="lazy" }

**The four roles.** Everything else is neutral.

| Role | Value | Means | Never |
|---|---|---|---|
| `you` | #ffb45f | Your own change, once Victoria confirms it | A drag preview, a value being sent, a virtual edit |
| `wrong` | #ff625f | A failure, an offline device, an invalid aim; and the one fix beside it | A routine action such as Stop; a destructive one; words on glass |
| `light` | #ffddb0 | The light itself: pools, glows, beams | Words: text about light is neutral |
| `virtual` | #b8d8ff | Virtual or modeled: modeled fixtures, guides, modeled values, anything illustrative | Real hardware, selection, the mode switch |

Each role has a 12-step scale: steps 1 to 8 are the role at the ladder's alphas, 9 is the role, 10 is the role plus 15% white and 12 the role plus 60% white.

**The person and the radar.** Two sensing exceptions sit beside the roles, drawn only in the scan and never as words. The measured person is crisp warm orange points with pale gold highlights, from a tint of #ff8029 to a core of #ffe09e. Both radars share one illustrative pulse: a blue sweep added to the room as light, a saturated blue contact (about #2497ff) on the side of the body that faces the sensor, and a curved amber-orange return to the sensor that sent it. When the contact passes, the body is orange again. The body's orange is not the `you` role.

**Light by colour temperature.** Real light comes from one ramp, warm at 2700 K and white at 6500 K, interpolated in mireds: 2200 K #fecf90, 2700 K #ffddb0, 3000 K #ffe3be, 3500 K #ffeacf, 4000 K #fff0dc, 5000 K #fff8ee, 6500 K #ffffff. No light is bluer than white, so a cool real bulb never reads as virtual.

### Type { #type }

Geist, self-hosted, in five styles. Each style is one unit of size, line-height, weight and tracking.

| Style | Size / line | Weight | Tracking | Use |
|---|---|---|---|---|
| Title | 20 / 24 | 560 | −0.02em | Tray and inspector titles |
| Heading | 15 / 20 | 560 | −0.01em | Section heads, wide graph values |
| Body | 13 / 18 | 400 · 500 · 560 | −0.005em | Reading (400), controls (500), names (560) |
| Meta | 12 / 16 | 400 · 500 | 0 | Captions, status lines, slider labels and values |
| Id and key | 13 or 12, inherited | 400 | the size's own | Socket ids, keys, hex codes, keycaps, in #a1a1a1 with tabular figures |

Graph roles have a style of their own, the one use of Geist Mono: caps, weight 500, +0.08em, #a1a1a1. Selection changes colour, never weight, so nothing shifts. Every value that changes in place uses tabular figures.

![The type styles set one under another: title, heading, body, meta and the id style, each with its size and line-height.](../assets/component-library/captures/foundations/type-scale.webp){ .cl-shot width="1200" height="750" loading="lazy" }

### Spacing and size { #spacing }

A 4 px base: 4, 8, 12, 16, 20, 24, 32, 40, 48, 64. The 2 px half step exists only as the inset of a pill or knob inside its track.

| Size | Desktop | Phone | Use |
|---|---|---|---|
| Inline | 24 | 44 | Text controls inside a line: Undo, Try again |
| Control | 32 | 44 | Every button, segmented track, tab, field, slider, menu row and corner control |
| Inner | 28 | 40 | A pill inside a track |

**Hit areas.** With a mouse every target is at least 24 × 24. On the phone layout (app width under 760 px) controls grow to 44. Touch on a wide layout keeps the 32 px visual and adds an invisible 44 × 44 hit. In the scan every target has one hit radius: 12 px with a mouse or pen, 22 px on touch. The visual never moves to make room for its hit.

![The 4 px spacing scale as squares, the control heights from inline 24 to phone 44, and a narrow touch layout with its 44 px hit areas outlined.](../assets/component-library/captures/foundations/spacing-and-hits.webp){ .cl-shot width="1200" height="750" loading="lazy" }

### Radius, surfaces and icons { #radius }

| Token | Value | Use |
|---|---|---|
| `radius.mark` | 4 | Tags, keycaps, fixture glyphs |
| `radius.inner` | 6 | A pill inside a track |
| `radius.control` | 8 | Buttons, fields, tracks, menu rows, glass controls, graph nodes |
| `radius.container` | 12 | Popovers, menus, the composer, the phone sheet's top, the camera frame |
| `radius.full` | 9999 | Switch track and knob, dots, markers |

Radii are concentric: inner radius = outer radius − inset, with the inset measured from the outer edge, hairline included. Docked edges are square.

**No shadows.** On black a shadow cannot be seen, and a hairline can. Depth is a surface step plus a real 1 px border. Text drawn on the scan has no backing card: it carries a 1 px black outline in eight directions under a soft black halo.

**Icons.** Nineteen icons on a 16 × 16 grid, live area 2 to 14, stroke 1.5, round caps and joins, no fill, current colour. Two sizes: 16 in controls and 12 inline with text. The status glyphs (help, alert, offline, busy) share one circle of radius 6, so one never grows or shrinks when another replaces it.

## States { #states }

One recipe per state, stated as what changes from rest. Hover and press raise the fill one ladder step. A state change never changes a control's size.

| State | Fill | Edge | Text | Other |
|---|---|---|---|---|
| Rest | none (a track: 0.03) | 0.10 | #ededed | |
| Hover | 0.06 | unchanged | unchanged | Fine pointers only, on `fade.quick` |
| Pressed | 0.10, on the first frame | unchanged | unchanged | Scale 0.97 on standalone buttons |
| Focus-visible | unchanged | unchanged | unchanged | 2 px #ededed ring, offset 2, over a 2 px black gap |
| Selected | 0.10 | 0.30 | #ffffff | Never on fill alone |
| Disabled | none | 0.06 | #808080 | Never opacity; over the scan, hide instead |
| Busy | unchanged | unchanged | the glyph replaces the label | |

**Virtual controls** keep the same steps in ice: rest edge virtual 3, text #b8d8ff, hover virtual 2. Selected uses the neutral white fill and edge with an ice label: ice says modeled, white says selected. **The Red kind**, Try again beside a fault, has a wrong 7 edge and #ff625f text; while it re-sends it takes the neutral busy look, because red is the fault, not the work.

![A neutral, a virtual and a red control in rest, hover, pressed, focus, selected and disabled states.](../assets/component-library/captures/foundations/state-layer.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## Behaviour { #behaviour }

**Your change, from start to end.** While you drag and while a change sends, values and words stay neutral white. Orange appears only once Victoria confirms the change. A failed send is red.

| Moment | Look |
|---|---|
| Dragging | Neutral: a white ring, "40 → 60%" in #ededed, a white readout |
| Sending | The busy glyph in the control that started it, #ededed words ("Sending 60%…") |
| Confirmed | Orange, the check drawing itself on, with Undo for 8 s |
| Failed | After 4 s, red words with the alert glyph, then Try again |
| Restored | After Undo: neutral, no check, for 4 s |

**A virtual change sends nothing.** A modeled level or aim applies to the model at once: no Sending, no busy glyph, no orange. Undo and Redo stay, in the model.

**Focus** is neutral on every control, including virtual and red ones. Keyboard only (`:focus-visible`). Inside a track (a segment, a tab) the ring is drawn on the option's own face, so it never leaves its column.

## Motion { #motion }

Four springs on two curves, four fades and a set of delays.

| Token | Curve | CSS duration | For |
|---|---|---|---|
| `spring.control` | snappy, bounce 0.15, d 200 ms | 279 ms | Switch knob, segmented pill, tab indicator, slider grip, press scale, menu scale-in |
| `spring.surface` | smooth, bounce 0, d 350 ms | 515 ms | The tray and sheet, and everything that moves with them |
| `spring.camera` | smooth, bounce 0, d 600 ms | 882 ms | Camera flight into and out of the lens; view reset |
| `spring.confirm` | smooth, bounce 0, d 250 ms | 368 ms | The check that draws itself on when a change is confirmed |

Each CSS duration is the spring's settle time, so a transition never ends before the spring does. Surface and camera run as a small JavaScript spring with the same stiffness and damping, which keeps its velocity when the target changes: a tray toggled twice turns round without a jump.

| Token | Duration | For |
|---|---|---|
| `fade.quick` | 120 ms ease-out | Hover reveals, icon swaps, colour changes, every exit |
| `fade.base` | 200 ms ease-out | Popover and menu entry, status-line swaps, reduced-motion stand-ins |
| `fade.light` | 400 ms ease-out | Light pools settling on a confirmed level |
| `fade.follow` | 120 ms linear | The scan light following a held value |

| Delay or hold | Value | For |
|---|---|---|
| `delay.busy` | 200 ms | The busy glyph appears only if a send is still pending |
| `hold.busy` | 500 ms | Once shown, the glyph stays at least this long |
| `hold.arm` | 420 ms | A held touch arms a pickup |
| `delay.dwell` | 200 ms | A hover that changes the room waits this long |
| `delay.fail` | 4 s | No confirmation by now: "Couldn't confirm" |
| `hold.receipt` | 8 s | The Undo window |
| `hold.note` | 4 s | A note with no action, such as Restored |

**Reduced motion** removes travel, not feedback. Springs become an instant change or a fade in place; fades stay; the busy glyph's turn becomes an opacity pulse from 0.4 to 1 over 1 s each way; a knob or grip still stretches when pressed, at once.

![The four spring curves plotted against time, each beside what it moves: the switch knob and segmented pill, the tray's View control, the camera and the confirmed check.](../assets/component-library/captures/foundations/motion-springs.webp){ .cl-shot width="1200" height="600" loading="lazy" }

## Copy { #copy }

- Sentence case. One ellipsis character, never three dots.
- Times are 24-hour with tabular figures: 10:41.
- A space before K, none before %: 2700 K, 60%.
- No helper sentences on the first layer of the screen. A caption states a fact; it never instructs.
- Each fact once: a value is named only where nothing else on screen already shows it.

## Accessibility { #accessibility }

- Contrast is measured on the 8-bit colour a browser actually paints. Every text pair passes 4.5:1 on its real surface, except #808080 on a disabled control, which WCAG exempts because the control is inactive.
- Anything that alone identifies a control or its state meets 3:1: that is why the selected edge is 0.30 over a fill and a standalone boundary is 0.45.
- Never colour alone: every orange line has a check, every red line has the alert or offline glyph and words.
- `prefers-reduced-transparency` makes glass opaque #0a0a0a. `prefers-contrast: more` thickens the text outline on the scan. Hairlines are real borders, so they survive forced colours.

## Usage { #usage }

The foundations as CSS, from [tokens.css](../assets/component-library/tokens.css):

```css
.den-panel {
  background: var(--den-color-surface-panel);
  color: var(--den-color-text-default);
  font: var(--den-type-body-font);
  letter-spacing: var(--den-type-body-tracking);
}
.den-glass {
  background: var(--den-color-surface-glass);
  backdrop-filter: var(--den-color-surface-glass-blur);
  border: var(--den-color-surface-glass-edge);
  border-radius: var(--den-radius-control);
}
.den-control:focus-visible {
  outline: var(--den-color-focus-width) solid var(--den-color-focus-ring);
  outline-offset: var(--den-color-focus-offset);
  box-shadow: 0 0 0 2px var(--den-color-focus-gap);
}
.den-control {
  transition: background-color var(--den-motion-fade-quick-duration) var(--den-motion-fade-quick-easing);
}
.den-control:active {
  background: var(--den-color-fill-active);
  transition: background-color 0ms;
}
@media (prefers-reduced-transparency: reduce) {
  .den-glass { background: var(--den-color-surface-panel); backdrop-filter: none; }
}
```

## Changes in this revision { #changes }

- The person and radar rows: the measured person is orange with pale gold highlights, and both radars share one illustrative pulse of blue sweep, blue contact and amber-orange return.
- The body's orange is documented as a sensing exception, not the `you` role.
- The rows describing the earlier white body were reversed.
