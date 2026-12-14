---
title: View menu and corners
description: "Four quiet glass corner controls over the scan, and the one View menu that changes how the room is shown."
---

# View menu and corners

<p class="cl-lede">Four quiet corner controls, all the same object, and one menu that changes how the room is shown.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![The four glass corner controls over the scan: the place, Controls, Installed and Virtual, and View.](../assets/component-library/captures/view-menu/corners.webp){ .cl-shot width="1200" height="600" loading="lazy" }

The scan keeps four controls, one per corner, each the button family's corner token: glass, 32 tall on desktop and 44 on the phone, 16 px from the edges (12 on the phone), plus the safe area.

| Corner | Control | Name |
|---|---|---|
| Top left | The place button with a down chevron | "Victoria Den" |
| Top right | Controls, with the sidebar icon | "Controls" |
| Bottom left | Installed and Virtual, a glass [segmented control](segmented.md) | "Fixtures" |
| Bottom left, camera view | Return to room | "Return to room" |
| Bottom right | View, with the layers icon | "View" |

All four share one glass, one edge, one height, one radius, one glyph size and 13 px words, so no corner outranks another. The place name keeps the name weight, 560, because it is a name.

## Anatomy { #anatomy }

**The View menu** is a popover, not a floating card: it reads as the View corner opened up.

- **One material.** The corners' own glass, never an opaque card, and no shadow.
- **One edge.** It shares View's right edge and sits 8 px above it. View stays visible below it in its open look.
- **One direction.** It grows up out of View.
- **Only controls.** No helper sentences, counts or state words in the rows.

| Part | Desktop | Phone and touch |
|---|---|---|
| Surface | 252 wide, border 1 + padding 3, radius 12 | the same |
| Command row | 32, padding 8, 13/18 · 500 | 44, padding 12 |
| Step row | a label, then two icon buttons, 2 px apart | 44 |
| Hairline | 1 px at 0.06, inset 8 | the same |
| Scan look | a segmented row, 244 × 32 | 244 × 44 |
| Layer row | a checkbox row, 244 × 32, box last | 244 × 44 |

**Contents, in order.** Reset view; Turn ‹ ›; Zoom − +; a hairline; Scan look (Cloud, Photo, Mesh); the layer rows, each listed only where its layer exists (Inference graph, Lighting, Body, Labelled surfaces, Show virtual spotlights in 3D); and at the foot, Gestures and keys.

![The View menu open above its corner: Reset view, Turn, Zoom, Scan look and the layer rows.](../assets/component-library/captures/view-menu/view-menu.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## States { #states }

The corners use the settled recipes and add none: rest (glass, 0.10 edge), hover (0.06), pressed (0.10, scale 0.97), focus (the 2 px ring over a black gap), open (0.10, edge 0.30, white words).

| When | Hides | Moves | Stays |
|---|---|---|---|
| The tray opens | Controls rides under it | View rides along the tray's edge | the place, except where the rail becomes the strip |
| The sheet opens (phone) | all four corners and an open View menu | | the strip |
| The camera view | Installed and Virtual, View | Return to room takes the bottom left | the place, Controls |
| The graph off (phone) | | the top pair rises | all four |

At a zoom limit the step button stays focusable with `aria-disabled` and no disabled look; the room eases 4% past the limit and back, so the press still answers.

## Behaviour { #behaviour }

- **Reset view** returns to the start view on `spring.camera`, closes the menu and moves focus to the scan. It answers H.
- **Turn** steps through eight stops; **Zoom** through five detents. Orbit is a drag and pinch is two fingers, so these give a single-pointer path for both, as WCAG 2.2 asks.
- **Scan look** applies at once and sends nothing.
- **Gestures and keys** swaps the page above it for the list of gestures and keys; pressing it again swaps back. The row itself never moves.
- Escape closes the menu and returns focus to View.

![The Gestures and keys list open inside the View menu, with keycaps at the trailing edge.](../assets/component-library/captures/view-menu/gestures-keys.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## Motion { #motion }

| Change | Token | Reduced motion |
|---|---|---|
| View opens | `fade.base`, scaling from 0.98 on `spring.control` | fade only |
| View closes, by any path | `fade.quick`, no scale | the same |
| Press, corner or step button | fill on the first frame, scale 0.97 | fill only |
| Page swap inside the menu | out on `fade.quick`, in on `fade.base`; height on `spring.control` | height at once; fades stay |
| View rides the tray | `spring.surface` | moves at once |
| Phone corners under the sheet | out on `fade.quick`, back on `fade.base` | the same |

## Copy { #copy }

| Where | Words |
|---|---|
| Corners | Victoria Den · Controls · Installed · Virtual · View · Return to room |
| View's rows | Reset view · Turn · Zoom · Cloud · Photo · Mesh |
| Layers | Inference graph · Lighting · Body · Labelled surfaces · Show virtual spotlights in 3D |
| Foot row | Gestures and keys (Gestures on touch) |
| Heard only | Turn left · Turn right · Zoom out · Zoom in · Scan look · Layers · Fixtures |
| Announced | View reset |
| Never | Show …, Open controls, 2/8, Fit, Full screen, Help, helper sentences |

## Accessibility { #accessibility }

- View is a popover (`role="dialog"`) because it holds a segmented control, steppers and checkboxes, which a menu may not.
- Each corner's accessible name is its visible words.
- Under reduced transparency the glass turns opaque #0a0a0a.

![The four corners on the phone at 44 px, under the graph strip.](../assets/component-library/captures/view-menu/phone.webp){ .cl-shot .cl-shot--phone width="390" height="844" loading="lazy" }

## Usage { #usage }

```css
.den-corner {
  position: absolute;
  height: var(--den-size-control-default-desktop);
  padding: 0 calc(var(--den-space-3) - 1px);
  background: var(--den-color-surface-glass);
  backdrop-filter: var(--den-color-surface-glass-blur);
  border: var(--den-color-surface-glass-edge);
  border-radius: var(--den-radius-control);
  color: var(--den-color-text-default);
  z-index: var(--den-layer-chrome);
}
.den-corner--tl { top: calc(var(--den-space-edge-inset-desktop) + env(safe-area-inset-top)); left: calc(var(--den-space-edge-inset-desktop) + env(safe-area-inset-left)); }
.den-view-menu { width: var(--den-size-menu-view); padding: 3px; border-radius: var(--den-radius-container); background: var(--den-color-surface-glass); backdrop-filter: var(--den-color-surface-glass-blur); z-index: var(--den-layer-overlay); }
@media (max-width: 759px) { .den-corner { height: var(--den-size-control-default-phone); } }
```

## Changes in this revision { #changes }

- The person is orange in the desktop frames; the phone frames still draw it paler, with orange flecks.
- The place button hides only where the rail becomes the strip.
- The page swap inside the menu was retimed.
