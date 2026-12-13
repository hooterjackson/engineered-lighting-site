---
title: Tray and sheet
description: "One drawer for the den's controls: docked right on a wide screen, rising from the bottom on a phone, opaque and non-modal."
---

# Tray and sheet

<p class="cl-lede">One drawer, two edges: docked right on a wide screen, rising from the bottom on a phone.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![The desktop tray docked right, with its header, tabs, Close and fixture rows, the room moved aside.](../assets/component-library/captures/tray/tray.webp){ .cl-shot width="1200" height="600" loading="lazy" }

The tray and the sheet are one drawer whose edge follows the layout. Same header, same panels, same focus rules, same Escape rung.

- **Opaque, not glass.** The drawer is the panel colour, #0a0a0a, with one 0.10 edge on the side that faces the room. It holds content, red words and disabled controls, none of which may sit on glass.
- **It never covers the room.** On desktop the room moves aside by half the tray's width; on the phone it lifts above the sheet.
- **Full height, non-modal, no scrim.** The room stays live beside it, and a press outside never closes it.
- **One progress for everything that moves with it.** One spring drives the tray, the room, the graph rail and the stem.

## Anatomy { #anatomy }

**Tray.**

| Part | Value |
|---|---|
| Width | 380 from 1280 px of app width; 340 below |
| Edge | 1 px at white 0.10, on the room's side only; square at every corner |
| Header | 64 px: the Controls and Chat tabs and Close at 16 px from the top; a 0.06 hairline as its last row of pixels |
| Close | Ghost, icon only, "Close controls" |
| Panels | Two tab panels, each with its own scroll and no visible scrollbar; 16 px from both edges |
| Edge fade | 24 px of the panel colour over a clipped edge, only while content is clipped |

**Sheet.**

| Part | Value |
|---|---|
| Top edge | 0.10, radius 12 on its two free corners, square at the bottom |
| Grabber band | 20 tall; the grabber 40 × 4, white 0.45, 8 from the top |
| Header row | 44: the tabs at 16; Close's 44 px box |
| Panels | 16 px from both edges: rows 358 wide |

**The EL-1 detail's header** is the one exception to the single header: while the shared EL-1 editor is open in the drawer, its own header replaces the tabs and Close. It is 64 px in the tray and 52 on the phone, with Back (only when it opened from the list), the socket id at 13/18 · 400 · #a1a1a1, 8 px before the name at 20/24 · 560, Expand or Reduce on the phone, and Close.

![The EL-1 detail's own header in the drawer and on the phone sheet: the socket id and name, Reduce on the phone, and Close.](../assets/component-library/captures/tray/el1-header.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## States { #states }

| State | Tray | Controls corner | Room and rail |
|---|---|---|---|
| Closed | off screen, hidden and inert once settled | shown | at rest |
| Opening | on `spring.surface`, live from the first frame | covered, inert | ride the same progress |
| Open · a list | in place | covered | the room shifted −190 (−170 narrow) |
| Open · Virtual | the list swaps in place: one EL-1 link row per fixture, then the group strip in ice | covered | as open |
| Open · a detail | the back row, then the detail; the selected tab goes live | covered | as open |
| Closing | inert from the first frame, visible until settled | returns | ride back |

**The sheet's heights.** Half: its top sits 8 px under the room, so the whole room stays in view, and never under 45% of the app's height. Full: its top sits 8 px under the graph strip. Past Full, a rubber band of at most 8 px. It always opens at Half.

![The phone sheet at Half height with its grabber, the room lifted above it.](../assets/component-library/captures/tray/sheet.webp){ .cl-shot .cl-shot--phone width="390" height="844" loading="lazy" }

## Behaviour { #behaviour }

| Input | Tray | Sheet |
|---|---|---|
| Open | Controls; or a graph card, with its station's detail | Controls opens at Half; a strip segment opens with its station's detail |
| While open | The room stays live | Drag the header or the grabber; tap the grabber to trade Half and Full |
| Touch | A swipe right closes after an 8 px lock; its speed decides | A drag or flick down from Half closes |
| Keyboard | Enter or Space on Controls; focus on the Controls tab | On the grabber: ↑ or End for Full, ↓ or Home for Half |
| Close | Close, Esc, or the card pressed again | Close, Esc, a flick down, the platform's Back |

**Focus.** Opened from Controls, focus lands on its selected tab; on close it returns to Controls, which stays mounted under the tray so it can take focus at once. Opened from a graph card, focus stays on the card, so arrows keep browsing.

**The grabber is a slider,** named "Sheet height", with the values "Half height" and "Full height". A screen reader adjusts it with a swipe.

## Motion { #motion }

| Change | Token | Reduced motion |
|---|---|---|
| Tray in and out | `spring.surface`, 515 ms, a JavaScript spring | fades in place on `fade.base` |
| The room aside, the rail, the stem | the tray's progress | at once |
| Sheet open and close | `spring.surface`; after a drag, from the finger's speed | fades in place at Half |
| Half and Full by a tap or a key | `spring.surface` | at once |
| A drag | the finger, 1:1 | the same |
| The room lifting | the sheet's travel to Half | at once |
| Phone corners under the sheet | out on `fade.quick`, back on `fade.base` | the same |

A tray toggled twice turns round without a jump, because the spring keeps its velocity.

![The app shell at three widths with the drawer open: the tray at wide and narrow, the sheet at Half height on the phone.](../assets/component-library/captures/tray/app-shell.webp){ .cl-shot width="1200" height="600" loading="lazy" }

## Copy { #copy }

| Where | Words |
|---|---|
| The drawer | Controls, whichever tab shows |
| Close | Close controls |
| The grabber | Sheet height: "Half height", "Full height" |
| Panels | Controls, Chat |
| The group head | Installed, Virtual: on the phone only, where the corners hide |
| A Virtual row | 01 Front left, the EL-1 link row |
| Layer 1 | no helper text: no "Drag to resize", no "Swipe down to close" |

## Accessibility { #accessibility }

- The drawer is a non-modal dialog (`aria-modal="false"`) named "Controls". Moving focus speaks: the tab on open, the corner on close. The drawer has no announcements of its own.
- The grabber's rest look, white 0.45, is 4.48:1 on the panel, above the 3:1 a mark that alone shows a control needs.
- Under touch on a wide layout, Close and the tabs grow to 44 px hits and the rows open their spacing so hits never overlap.

## Usage { #usage }

```css
.den-tray {
  position: fixed;
  inset: 0 0 0 auto;
  width: var(--den-layout-tray-wide);
  background: var(--den-color-surface-panel);
  border-left: 1px solid var(--den-color-line-default);
  z-index: var(--den-layer-panel);
}
.den-tray__head { height: 64px; padding: var(--den-space-4) var(--den-space-4) 0 15px; border-bottom: 1px solid var(--den-color-line-subtle); box-sizing: border-box; }
@media (max-width: 1279px) { .den-tray { width: var(--den-layout-tray-narrow); } }
@media (max-width: 759px) {
  .den-tray { inset: auto 0 0 0; width: auto; border-left: 0; border-top: 1px solid var(--den-color-line-default); border-radius: var(--den-radius-container) var(--den-radius-container) 0 0; }
}
```

## Changes in this revision { #changes }

- The phone's group head, shown where the corners hide.
- Each fixture name in the list ends in a chevron that opens its detail.
- In Virtual, each fixture is an EL-1 link row that opens the shared EL-1 editor.
- The EL-1 detail's own header is the one exception to the single header.
