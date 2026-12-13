---
title: Detail views
description: "One template for every detail: a station opened from its card, a fixture opened from its row, and the pages one level down."
---

# Detail views

<p class="cl-lede">One template, three depths: a station, a fixture, and the pages one level down.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![The Light station's detail: eyebrow, a title that answers the card, one line and rows.](../assets/component-library/captures/detail/station.webp){ .cl-shot width="1200" height="750" loading="lazy" }

- **One component, three depths.** A detail is the same object whether a graph card opened it (a station), a row's name opened it (a fixture), or a row inside a detail opened it (a page). The depth only changes what Back says.
- **The first screen answers; everything else is one more level down.** A station's first screen is an eyebrow, a title, one line, an optional body, one action and rows. Evidence, the bulbs, history and the technical record are pages behind those rows.
- **The title answers the card and never repeats its value.** The card says "No change"; the detail says "Kept all four lights".
- **System names live in the eyebrow** and on Technical details, nowhere else.

## Anatomy { #anatomy }

| # | Part | Spec |
|---|---|---|
| 1 | Back | The host's one back row: 40 px (44 on the phone and on touch), sticky, with a 24 px fade under it once the view scrolls |
| 2 | Eyebrow | The role in the graph-role style, then the system, 12/16 · #a1a1a1, on one baseline. A fixture's eyebrow is its id and kind: "03 · Hue bulb" |
| 3 | Title | 20/24 · 560 · −0.02em · #ffffff, balanced, two lines at most |
| 4 | The line | One 18 px slot under the title, holding either a one-sentence lead (13/18 · #ededed) or the status line |
| 5 | Body | Optional: the picture on Camera |
| 6 | Action | One Secondary, where the station has one |
| 7 | Rows | Link rows, 48 px, to the pages one level down |

| Kind | Opens from | Back says | First screen |
|---|---|---|---|
| Station | its graph card; focus stays on the card | the tab it opened over: Controls or Chat | eyebrow, title, the line, an optional body, one action, rows |
| Fixture | its row's name, or its row on the Lights page | Controls, or Lights | eyebrow, title with its switch, the status line, the row's controls, the device block |
| Page | a row inside a station or fixture | the parent's short name: Light, Camera, History | its title (the row's own words), then its body |

![A fixture's detail with its title, switch, status line and channels.](../assets/component-library/captures/detail/fixture.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## States { #states }

**Pages one level down.** A page's title is the row's own words; Back is the parent's short name. Facts on every page use the one [key-value grid](rows.md#anatomy).

| Page | From | Holds |
|---|---|---|
| Why | Light | Facts behind the decision: the activity, where you were, how many people, the nearest light |
| Lights | Light | A link row per bulb with its plain value, opening that fixture |
| History | Light | Earlier decisions, each a link row with its time and words, one level further down |
| Technical details | every station | The system's facts, where system names are allowed, then Copy debug details |
| Sensors | Occupancy | What each sensor reports: the Presence Pro's targets and the camera's reading |
| Picture | Activity | The analyzed picture the answer came from, with its line |

**The picture.** A 16:9 frame at the content width (348, 308 or 358 px), radius 12, a 0.10 edge, black behind; on Camera with Live and Analyzed above it.

![Pages one level down: Why, Lights and History, each with a back row.](../assets/component-library/captures/detail/pages.webp){ .cl-shot width="1200" height="600" loading="lazy" }

## Behaviour { #behaviour }

- **A level opens** from a row or link, and focus moves to Back, so the next Tab enters it.
- **Back** goes up one level and returns focus to the row that opened it. Esc does the same.
- **Card to card.** A second graph card swaps the detail in place; the back row holds still.
- **A detail opened from a card** leaves focus on the card, so arrow keys keep browsing the rail.
- If the opener is gone, focus goes to the selected tab: never the page body.

![The Camera station's 16:9 picture in the tray, with Live and Analyzed.](../assets/component-library/captures/detail/picture.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## Motion { #motion }

| Change | Token | Reduced motion |
|---|---|---|
| A level opens | from 32 px right on `spring.surface`; in on `fade.base` from 90 ms | a fade-through in place |
| Back, one level out | the same spring turned round; out on `fade.quick` | a fade-through in place |
| The level beneath | out on `fade.quick`, back on `fade.base`; it never travels | the same |
| Card to card | out on `fade.quick`, in on `fade.base` from 90 ms; no slide | the same |
| The back row's words | out on `fade.quick`, in on `fade.base` | the same |

The incoming layer starts its fade at 90 ms (`delay.through`), when the outgoing one is almost gone, so the two never blur together.

## Copy { #copy }

| Where | Words |
|---|---|
| Back | the level it returns to: Controls · Chat · Light · Lights · History · Camera · Rear right |
| Station eyebrows | LIGHT Coordinator · CAMERA OAK-D Pro · OCCUPANCY Room sensors |
| Fixture eyebrows | 03 · Hue bulb · 03 · EL-1 spot · 02 · EL-1 ring |
| Light titles | Kept all four lights · Raised rear right to 55% · Rear right stays at 60% · No decision yet |
| Other titles | Seated on the sofa · No one in view · Waiting for the camera |
| Leads | one sentence: "You were on the sofa at 10:31." · "Set at the wall switch." |

## Accessibility { #accessibility }

- A detail is a region named by its card: "Light: No change".
- Contrast on the panel: titles 19.80:1; leads and values 16.91:1; eyebrows and keys 7.66:1; orange 11.26:1; red 6.75:1; ice 13.49:1.
- Link rows are the button family's Link: a chevron means it goes somewhere.

## Usage { #usage }

```css
.den-detail__eyebrow { display: flex; gap: var(--den-space-gap-inline); align-items: baseline; color: var(--den-color-text-muted); font: var(--den-type-meta-font); }
.den-detail__title { margin-top: var(--den-space-1); font: var(--den-type-title-font); letter-spacing: var(--den-type-title-tracking); color: var(--den-color-text-strong); text-wrap: balance; }
.den-detail__line { min-height: 18px; font: var(--den-type-body-font); color: var(--den-color-text-default); }
.den-detail__picture { aspect-ratio: 16 / 9; border: 1px solid var(--den-color-line-default); border-radius: var(--den-radius-container); background: var(--den-color-surface-page); }
.den-detail-layer { transition: opacity var(--den-motion-fade-base-duration) var(--den-motion-fade-base-easing) var(--den-motion-delay-through); }
```

## Changes in this revision { #changes }

- The separate Device page retires; a fixture's eyebrow stays.
- The seated reader in the specimens is drawn in orange.
