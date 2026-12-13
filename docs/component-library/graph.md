---
title: Inference graph
description: "Five stations, read left to right, that answer why the light is like this: Occupancy, Camera, Perception, Activity, Light."
---

# Inference graph

<p class="cl-lede">Five stations, read left to right, that answer "why is the light like this?".</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![The graph rail of five cards, Occupancy, Camera, Perception, Activity and Light, joined by flow arrows.](../assets/component-library/captures/graph/rail.webp){ .cl-shot width="1200" height="600" loading="lazy" }

The stations are Occupancy, Camera, Perception, Activity and Light. Each shows a role and one value, nothing else. Flow arrows join Camera to Perception to Activity to Light. A stem joins Perception to each person measured now.

| Component | Job |
|---|---|
| Graph node | A station's card: its role and one value; a press opens its detail |
| Graph connector | Flow arrows, the gate, and the stem to each measured person |
| Graph rail | Places the cards along the top band, spaced or joined |

## Anatomy { #anatomy }

**Node.** A button: the whole card is the target. Glass at rest (0.82, blur 12, a 0.10 edge), radius 8.

- Line 1, the role: caps, the one mono style, #a1a1a1; #ffffff while its detail is open. No system name: that sits one level down, in the detail's eyebrow.
- Line 2, the value: 15/20 · 560 when the narrowest card in the window is 140 px or wider, else 13/18 · 560. Tabular figures, one line.
- A red value carries a 12 px glyph 4 px before it: offline for Offline and No video, alert for Failed and No reply.

**Connectors.**

- **Flow arrow.** 1.5 px at white 0.45 over an under-stroke, at the cards' mid-height, 6 px clear of each card, with an open chevron 4 deep and 7 tall.
- **Gate.** Occupancy to Activity, above the rail. Not drawn at rest: it shows only as the echo of Occupancy or Activity.
- **Stem.** One for each person measured in the last 3 s, at white 0.60, white while Perception is emphasised; from Perception's bottom edge to the person. Up to four, never crossing.

**Rail.** Five cards, 24 px apart, as wide as min(cap, floor((span − 96) ÷ 5)), where the cap is 156 for 15 px values and 128 for 13 px. When cards would fall under 112 px the rail becomes a joined strip; on the phone, a joined strip of four, without Camera.

| Window | Tray | Form | Card | Value |
|---|---|---|---|---|
| 1440 | closed | spaced 5 | 156 | 15 |
| 1440 | open | spaced 5 | 156; slides, no resize | 15 |
| 1180 | closed | spaced 5 | 128 | 13 |
| 1180 | open | spaced 5 | 112 | 13 |
| 390 | | joined 4 | 90 × 48 | 13 |

![The flow arrow, the gate shown as an echo, and the stem from Perception to the stand-in person.](../assets/component-library/captures/graph/connectors.webp){ .cl-shot width="1200" height="750" loading="lazy" }

![The joined strip of four segments at the top of the phone.](../assets/component-library/captures/graph/phone-strip.webp){ .cl-shot .cl-shot--phone width="390" height="844" loading="lazy" }

## States { #states }

| State | Base | Fill | Edge | Role |
|---|---|---|---|---|
| Rest | glass | none | 0.10 | #a1a1a1 |
| Hover | #0a0a0a | 0.06 | 0.10 | #a1a1a1 |
| Pressed | #0a0a0a | 0.10, scale 0.97 | 0.10 | #a1a1a1 |
| Focus-visible | | | | 2 px #ededed ring, offset 2, black gap |
| Lit | glass | none | 0.45 | the scan points here right now |
| Open | #0a0a0a | 0.10 | 0.30 | #ffffff |
| Wrong | #0a0a0a | | | the value in red with its glyph |

Every filled state sits on an opaque base, so text contrast no longer depends on the room behind it. Red never sits on glass: a wrong value makes the card opaque.

| Node | Values |
|---|---|
| Occupancy | Occupied · Empty · Offline · — |
| Camera | Live · Too dark · Recording · Offline · the camera's name while its view is open |
| Perception | 1 person · 2 people · No one · Offline · — |
| Activity | Reading · Asking · Not asked · No reply · — |
| Light | No change · Adjusted · Yours · Failed · — |

![A graph card in rest, hover, pressed, focus, lit, open and wrong states.](../assets/component-library/captures/graph/node-states.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## Behaviour { #behaviour }

| Input | Rule |
|---|---|
| Click or tap | Opens the station's detail in the tray or sheet. A second press on the open card restores what the tray showed before |
| Hover | The fill shows at once. After 200 ms the card's connectors turn white and its echo draws in the scan; a pointer just crossing the rail changes nothing |
| Keyboard focus | The same echo, at once |
| Touch | No hover preview. A tap opens the detail, and while it is open the card's echo shows |
| Keyboard | The rail is one tab stop. ← → move, Home and End jump, no wrap |

**Linked with the scan.** Hovering the Presence Pro lights Occupancy; hovering the lens lights Camera; hovering a person lights Perception. In the other direction, each card's echo draws its sensor or person in the scan.

## Motion { #motion }

| Change | Token | Reduced motion |
|---|---|---|
| Hover, lit and open edges; a value's tone | `fade.quick` | the same |
| Press | fill on the first frame, scale 0.97 on `spring.control` | fill only |
| Value roll: digits roll in their column, words rise 6 px through a cross-fade | `spring.control`, with opacity on `fade.quick` | a cross-fade in place |
| The rail with the tray | `spring.surface`, the tray's own progress | moves at once while no part of the tray covers it |
| Arrow pulse when a downstream value settles | rises on `fade.quick`, falls on `fade.light` | the same: colour only |
| A stem in or out | `fade.base` | the same |

A newer value waits for a 1 s hold, then rolls from what is on screen.

## Copy { #copy }

- A role and one value. No status words, no counts of frames, no system names on the card.
- The detail answers the card and never repeats its value: the card says "No change", the detail says "Kept all four lights".
- "—" means waiting: nothing to show yet.

## Accessibility { #accessibility }

- Real buttons in a toolbar, one tab stop, arrow keys, `aria-expanded`.
- Focus triggers the echo, so the link between card and room is not mouse-only.
- Contrast on glass over a white backdrop: white 12.08:1, #a1a1a1 4.68:1, orange 6.87:1; red only on the opaque card, 6.75:1.

## Usage { #usage }

```css
.den-node {
  min-width: 112px;
  padding: var(--den-space-2) var(--den-space-3);
  border: 1px solid var(--den-color-line-default);
  border-radius: var(--den-radius-control);
  background: var(--den-color-surface-glass);
  backdrop-filter: var(--den-color-surface-glass-blur);
  text-align: left;
}
.den-node__role { font-family: var(--den-type-family-mono); font-weight: 500; letter-spacing: 0.08em; text-transform: uppercase; color: var(--den-color-text-muted); }
.den-node__value { font: var(--den-type-heading-font); letter-spacing: var(--den-type-heading-tracking); color: var(--den-color-text-strong); font-variant-numeric: tabular-nums; }
.den-node[aria-expanded="true"] { background: var(--den-color-surface-panel); border-color: var(--den-color-line-selected); }
.den-node[data-lit] { border-color: var(--den-color-line-boundary); }
.den-wire { stroke: var(--den-color-scan-line-wire); stroke-width: var(--den-scan-line-width-line); }
```

## Changes in this revision { #changes }

- The person is drawn orange in the desktop frames, with the shared radar pulse; the phone strip still draws it paler, with orange flecks.
- The phone's "Light open" frame reads "Kept all four lights".
