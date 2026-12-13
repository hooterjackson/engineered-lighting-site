---
title: Segmented control
description: "One segmented control for every choice of one mode from two to six, with a single pill that only slides."
---

# Segmented control

<p class="cl-lede">Picks one mode of two to six, with one pill that only ever slides and never resizes.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![Segmented controls for Fixtures, Scan look and aim targets, one option selected in each.](../assets/component-library/captures/segmented/live.webp){ .cl-shot width="1200" height="600" loading="lazy" }

One component replaces six earlier builds. It has two roles (neutral and virtual), two sizes (32 desktop, 44 phone), three surfaces (a track inside a panel, glass over the scan, nothing inside a menu) and two widths (hug or fill).

| Job | Options | Role · surface |
|---|---|---|
| Fixtures | Installed, Virtual | neutral · glass, in the scan's corner |
| Scan look | Cloud, Photo, Mesh | neutral · a row of the View menu |
| Camera picture | Live, Analyzed | neutral · track |
| Aim targets | Sofa, Table, Desk, Floor | neutral for an installed fixture, virtual for a modeled one |

The tray's tabs share its track, pill, sizes, focus ring and motion, with tab semantics ([Navigation](navigation.md#behaviour)).

## Anatomy { #anatomy }

| Part | Desktop | Phone |
|---|---|---|
| Track | 32 tall, border 1 + padding 1, radius 8 | 44 tall |
| Track inside a panel | fill 0.03, edge 0.06 | the same |
| Track over the scan | glass: rgba(10,10,10,0.82), blur 12, edge 0.10 | the same |
| Track inside a menu | nothing: no fill, a transparent border | the same |
| Options | equal widths, 2 px apart, 2 to 6 of them; 28 tall, radius 6 | 40 tall |
| Pill | one per control: fill 0.10, edge 0.30, radius 6 | 40 tall |
| Option padding | 10, so the label sits 12 from the outer edge | 14, label 16 in |
| Label | 13/18 · 500 · −0.005em, one line, tabular figures | the same |
| Hit | the option to the middle of each gap, the full track height | 44 |

Radii are concentric: track 8, inset 2, pill 6. Because options are equal, the pill is one size and only slides. It rests by layout (`left` and `width`), so it lands on whole pixels at any width.

![A segmented track at four times size, its track, insets, pill, label inset and gap measured, above the recipe for each part.](../assets/component-library/captures/segmented/anatomy.webp){ .cl-shot width="1200" height="750" loading="lazy" }

![The phone size of the segmented control: a 44 px track with 40 px options.](../assets/component-library/captures/segmented/phone.webp){ .cl-shot .cl-shot--phone width="390" height="844" loading="lazy" }

## States { #states }

| State | Option | Label | Pill |
|---|---|---|---|
| Rest | none | #a1a1a1 | |
| Hover | 0.06 | #ededed | |
| Pressed | 0.10, first frame, no scale | #ededed | |
| Focus-visible | | | a 2 px #ededed ring on the option's own face, inside the track |
| Selected | | #ffffff | fill 0.10, edge 0.30 |
| Selected + focus | | #ffffff | the ring replaces the 0.30 edge |
| Disabled | none | #808080 | selected: no fill, edge 0.20 |
| Busy | | #ffffff, with the 12 px glyph 4 px before it | as selected |

**Virtual** options hover and press in ice tints with a #b8d8ff label; the selected option keeps the neutral pill with an ice label. **Glass** never disables: the control hides. Inside a menu the track draws nothing, so the menu's edge and the pill's are the only two lines.

![Neutral and virtual options, and neutral ones over the scan, in rest, hover, pressed, focus, selected, disabled and busy states.](../assets/component-library/captures/segmented/states.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## Behaviour { #behaviour }

- **Commit on click.** The release inside an option chooses. Sliding off before release, or a touch that turns into a scroll, does nothing.
- The pill is never dragged or scrubbed: a scrub across real aim targets would send several aims.
- The selected option is inert: no hover, no press, no re-send.
- **Arrows never choose.** They move focus only, for every instance. Space or Enter chooses.

| Key | Does |
|---|---|
| Tab | Enters on the selected option; one tab stop per group |
| ← → | Previous or next enabled option; wraps; focus only |
| Home, End | First or last enabled option |
| Space, Enter | Chooses the focused option |

A choice sent to a real fixture follows the send rules of the [status line](status.md#behaviour): the pill moves at once, the line says "Aiming at the sofa…", and a failure moves the pill back to the last confirmed option. A virtual choice applies to the model at once and sends nothing.

<div class="cl-demo" data-demo="segmented" role="group" aria-label="Segmented control demo">
<p class="cl-demo__fallback">With JavaScript on, this demo slides the pill between Cloud, Photo and Mesh and turns it round mid-slide.</p>
<p class="cl-demo__note">Mocked: nothing leaves this page</p>
</div>

## Motion { #motion }

| Change | Token | Reduced motion |
|---|---|---|
| Pill moves to the choice | `spring.control`, 279 ms, as an additive animation | a cross-fade on `fade.quick`: the pill fades in at the choice while a ghost fades out |
| A new choice mid-slide | the new step adds to the one in flight, so the pill turns round with its velocity | as above |
| Pill appears or leaves (no value) | `fade.quick`, in place | the same |
| Label colour, hover fill | `fade.quick` | the same |
| Label beside the busy glyph | eases 8 px on `spring.control` | steps at once |

The pill moves with a Web Animation on `transform` whose steps add up, which is exactly how one spring behaves when its target changes. A slide interrupted 67 ms in carried on 7 px and turned round with no jump.

## Copy { #copy }

- Options are nouns in sentence case, one word where it fits: Installed, Virtual; Cloud, Photo, Mesh; Live, Analyzed; Sofa, Table, Desk, Floor.
- One word for one thing: the option, the scan's label and the announcements use the same word.
- No icons, units or verbs inside options. No helper sentence under the control.
- Every group has a name ("Fixtures", "Scan look", "Camera picture"); a visible label appears only where the options alone are ambiguous.
- Status words belong to the status line: "Confirmed 10:41", "Couldn't aim at the sofa".

## Accessibility { #accessibility }

- The group has `role="group"` and a name; each option is a button with `aria-pressed`. Tab lands on the pressed option, so it is read first.
- Sending is announced from a polite region outside the group: "Aiming at the sofa…". A failure is assertive, because the control moved back under your focus: "Couldn't aim at the sofa. Still on the desk."
- Contrast: unselected #a1a1a1 is 7.31:1 on the track and 4.68:1 on glass over a white scan; the selected pill's edge is 3.44:1 against the track.

## Usage { #usage }

```css
.den-seg {
  position: relative;
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: 1fr;
  gap: 2px;
  height: var(--den-size-control-default-desktop);
  padding: 1px;
  border: 1px solid var(--den-color-line-subtle);
  border-radius: var(--den-radius-control);
  background: var(--den-color-fill-track);
  box-sizing: border-box;
}
.den-seg__opt {
  height: var(--den-size-control-inner-desktop);
  padding: 0 10px;
  border-radius: var(--den-radius-inner);
  color: var(--den-color-text-muted);
  font: 500 var(--den-type-body-size)/var(--den-type-body-line-height) var(--den-type-family-sans);
}
.den-seg__opt[aria-pressed="true"] { color: var(--den-color-text-strong); }
.den-seg__opt:focus-visible { outline: 2px solid var(--den-color-focus-ring); outline-offset: -2px; }
.den-seg__pill {
  position: absolute;
  top: 1px;
  bottom: 1px;
  border: 1px solid var(--den-color-line-selected);
  border-radius: var(--den-radius-inner);
  background: var(--den-color-fill-active);
}
```

## Changes in this revision { #changes }

No changes in this revision. The segmented control is as published in 2026.12.04, revision 6.
