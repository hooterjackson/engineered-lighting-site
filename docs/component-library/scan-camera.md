---
title: Camera view
description: "The room surface the app draws on, the camera's lens preview, and one flight into the camera's 16:9 picture."
---

# Camera view

<p class="cl-lede">The room the app draws on, and one flight into the camera's picture and back.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![The authored room at night with light pools under the bulbs and marks drawn over it.](../assets/component-library/captures/scan-camera/room-surface.webp){ .cl-shot width="1200" height="600" loading="lazy" }

Two components:

| Component | Job |
|---|---|
| Room surface | The scan at every size, with its light, its person and its marks, back to front |
| Camera view | A preview of what the camera sees, and one flight into its 16:9 picture |

The scan is the room at every size: the old floor plan retires.

## Anatomy { #anatomy }

**Room surface, back to front.**

| Layer | What |
|---|---|
| Page | #000000 |
| Base scan | The Cloud look at night. With Lighting on it is dimmed under the pools |
| Light pools | Each real bulb's pool in its colour-temperature colour, added as light, at opacity = level |
| Body | The measured person, in orange points |
| Dim | Black 0.45 outside what the lens covers, or outside the picture |
| Marks | Fixture glyphs, rings, sensor brackets |
| Labels | Names and values, the camera's status line |
| Chrome | The graph rail, the corners, Return to room |

| Frame | Stage |
|---|---|
| Desktop | The full window; the tray shifts the room left by half its width |
| Narrow | Fitted at 0.911; labels and controls stay at true pixels |
| Phone | Full screen; the room lifts between the graph strip and the sheet |

**Camera view.**

- **Lens preview**, for a calibrated camera. Black 0.45 over everything the camera does not cover, and one 1 px guide edge where the coverage meets drawn scan. No rays, no fill, no colour.
- **Picture.** 16:9, 78% of the visible stage on desktop and the full width on a phone; radius 12; black 0.45 outside it; a status line in its top-left corner over a scrim.
- **Return to room.** The glass corner control with a left chevron, bottom left.

![The room dimmed outside what the camera covers, with the coverage edge drawn on the floor.](../assets/component-library/captures/scan-camera/lens-preview.webp){ .cl-shot width="1200" height="750" loading="lazy" }

![The camera view: a 16:9 picture framed in the room, with Return to room in the corner.](../assets/component-library/captures/scan-camera/camera-view.webp){ .cl-shot width="1200" height="600" loading="lazy" }

## States { #states }

**Room surface.**

| State | What shows |
|---|---|
| Loading | A black stage and one centred line, "Loading the scan · 64%". The rail, corners and tray stay live |
| Couldn't load | The alert glyph, "Couldn't load the scan" in red, then Try again |
| No scan | "No scan yet", centred |
| Rest | Base, pools at each bulb's level, marks, labels |
| Lighting off | Pools at 0; glows stay |
| Tray open | The room shifted by half the tray |
| Camera view | Body, marks and labels hide |

**The picture's stream.** Buffering after 1.5 s without a frame; unavailable after 3 s, or at once if the stream fails.

| Stream | Status line |
|---|---|
| Connecting | busy glyph, "Connecting to live video…" |
| Live | "Live" |
| Too dark | "Too dark" |
| Buffering | the held frame under black 0.45; "Buffering · 2 s ago" |
| Unavailable | offline glyph in red; "Video unavailable · showing scan" in #ededed |

Over the picture a fault's words stay #ededed and only the glyph is red.

![The picture's status line in Connecting, Live, Too dark, Buffering and Video unavailable.](../assets/component-library/captures/scan-camera/status-line.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## Behaviour { #behaviour }

**A press on the scan.**

| Input | On a target | On empty scan |
|---|---|---|
| Mouse | A 12 px hit; the nearest centre wins. A click moves under 5 px | Drag orbits; Shift or right drag pans; the wheel zooms |
| Touch | A 22 px hit. A still 420 ms picks up a bulb | One finger orbits; pinch zooms |
| Keyboard | Each device is a tab stop; N and P move between them | ← → orbit, ↑ ↓ tilt; H resets |

**Into the camera.**

| Input | Enter | Leave |
|---|---|---|
| Pointer | Click the lens (under 5 px of travel) | Return to room, or Esc |
| Touch | Lift on the lens | Return to room, a swipe down, a pinch in, the back gesture |
| Keyboard | Enter or Space on the lens; focus moves to Return to room | Esc, or Return to room |

In the view the picture is fixed: drag and wheel do nothing, and the device controls leave the tab order. Focus returns to whatever opened the view.

## Motion { #motion }

| Change | Token | Reduced motion |
|---|---|---|
| Flight into and out of the lens, for a calibrated camera | `spring.camera`, a JavaScript spring that keeps its velocity | cross-fade room and picture over `fade.base`; no zoom |
| The scan fading in after loading | `fade.base` | the same |
| The tray's stage shift | `spring.surface` | at once |
| The lens preview | after `delay.dwell` on hover, at once on focus or touch | the same |

## Copy { #copy }

| Where | Text |
|---|---|
| Status | Connecting to live video… · Live · Too dark · Buffering · 2 s ago · Video unavailable · showing scan |
| On a phone | each status leads with the camera's name: "OAK-D Pro · Live" |
| Corner | Return to room |
| Lens label | OAK-D Pro |
| Tray action | Look through the camera |
| Announcements | Looking through the OAK-D Pro · Back in the room |

## Accessibility { #accessibility }

- The lens is a button: "OAK-D Pro, button, Looks through the camera".
- Entering announces "Looking through the OAK-D Pro", because the whole screen changes; leaving, "Back in the room".
- The picture is an image: "Live picture from the OAK-D Pro". Its status line speaks once a status has held 1 s.
- Return to room carries `aria-keyshortcuts="Escape"`. A view opened by Enter arms Return to room only after that Enter is released.

## Usage { #usage }

```css
.den-stage { background: var(--den-color-surface-page); }
.den-stage__dim { background: var(--den-color-black-dim); }
.den-picture {
  aspect-ratio: 16 / 9;
  border-radius: var(--den-radius-container);
  border: 1px solid var(--den-color-line-default);
  background: var(--den-color-surface-page);
}
.den-picture__status {
  position: absolute;
  inset: 0 0 auto 0;
  padding: 12px var(--den-space-4);
  background: var(--den-color-black-scrim);
  font: var(--den-type-meta-font);
  color: var(--den-color-text-default);
  text-shadow: var(--den-color-black-outline), var(--den-color-black-halo);
}
@media (max-width: 759px) { .den-picture__status { background: var(--den-color-black-scrim-phone); } }
```

## Changes in this revision { #changes }

- The layer list's Body row now describes the orange person, the blue contact and the amber-orange return.
