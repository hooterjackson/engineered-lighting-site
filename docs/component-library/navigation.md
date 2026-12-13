---
title: Navigation
description: "No top bar: the place button, the tray's two tabs, Back, and one Escape ladder that returns focus where it came from."
---

# Navigation

<p class="cl-lede">No top bar. A place button, two tray tabs, Back, and one Escape ladder that always returns focus where it came from.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![The top band over a dotted ground: the place button, the graph rail with its stem to a seated person, and Controls on one line.](../assets/component-library/captures/navigation/top-band.webp){ .cl-shot width="1200" height="600" loading="lazy" }

The scan reaches the top of the window. What is left of a top bar is a layout rule, the **top band**: the place button, the graph rail and Controls share one top line, 16 px from the edge.

| Part | Job |
|---|---|
| Place button | The home and room you are looking at, and its menu |
| Tray tabs | Controls and Chat: the segmented track with tab semantics |
| Back | Up one level inside the tray or sheet |
| Return to room | Up one level out of the camera view |
| Escape ladder | One handler for the whole app, one rung per press |

## Anatomy { #anatomy }

**The place button** is the button family's home picker: a glass corner control reading "Victoria Den", 32 tall on desktop and 44 on the phone, with a 12 px down chevron. It sits in a 120 px slot that the graph rail never crosses, so choosing a home never moves the rail. A longer room name ends in an ellipsis; "Victoria" never shortens. Its menu opens 8 px under it.

**The tray tabs** use everything inside the [segmented](segmented.md) track: 32 tall (44 on the phone), equal columns so the pill only slides. The tray's header is 64 px: the tabs and Close at 16 px from the top, a 0.06 hairline at its foot.

**Back** is the Link kind, inline: 13/18 · 500 · #ededed with a 12 px left chevron in #a1a1a1. It lives in one back row, 40 px tall (44 on touch), held by the tray body above whichever detail is showing. The row sticks at the top of the detail's scroll area.

**Return to room** is a glass corner control with a 16 px left chevron, in the scan's bottom-left corner while the camera view is open.

![The place button with its menu open below it.](../assets/component-library/captures/navigation/place-button.webp){ .cl-shot width="1200" height="750" loading="lazy" }

![The tray header with Controls and Chat tabs, the selected pill and the unread dot.](../assets/component-library/captures/navigation/tray-tabs.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## States { #states }

| Part | State | Look |
|---|---|---|
| Tab | rest | Controls on the pill in #ffffff; Chat #a1a1a1 |
| Tab | hover (the other tab) | fill 0.06, #ededed |
| Tab | selected, detail open | live: hover lifts the pill to 0.14; pressing it goes back to the list |
| Tab | unread | a 6 px dot on Chat while its list is not on screen |
| Back | hover | #ffffff; the chevron moves 2 px left |
| Back | pressed | a 0.10 shape, 24 tall, behind the words |
| Place button | a send failed in a place you left | the alert glyph takes the chevron's box until that place shows again |
| Place button | Victoria can't be reached | the offline glyph in the chevron's box |

Neither Back nor Return to room is ever selected, disabled or busy: a Back with nowhere to go is not shown.

![A detail's back row reading Controls, at rest, hovered, pressed and focused.](../assets/component-library/captures/navigation/back.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## Behaviour { #behaviour }

**Details belong to the tab that is showing.** A detail opens over the tab on screen, and that tab stays selected; Back names it. Pressing the selected tab with a detail open goes back to its list.

| Input | Tabs |
|---|---|
| Click, tap | Shows the tab; closes an open detail |
| Tab | One tab stop, on the selected tab |
| ← → | Move focus only and wrap: a tab change closes a detail, so an arrow must never do it |
| Enter, Space | Show the focused tab |

The chat draft survives everything: tab changes, details, closing the tray, a place change. Each tab keeps its scroll.

**The Escape ladder.** One press, one rung. The first rung that applies runs, then Esc stops.

| Rung | Esc closes | Focus goes to |
|---|---|---|
| 1 | What the hand is doing: a drag, a key preview, a playing radar pulse | stays |
| 2 | The open menu or popover | its trigger |
| 3 | The newest layer: a tray detail, the tray or sheet, the camera view | whatever opened it |
| 4 | The selection in the scan | the scan |
| — | At rest, nothing: Esc never leaves the room, the home or the app | |

**Focus return.** Every layer returns focus to its opener, by any path. If the opener is gone, focus goes to the selected tab inside the tray or the scan outside it. Never the page body. Focus moves in the same frame as the change.

**Swipe back on the phone** starts in the sheet's left 24 px, locks after 8 px when the drag is more across than down, and never starts on a control that takes horizontal drags, such as a slider.

![The phone layout with the sheet open: the graph strip over a dotted ground with its stem to a seated person, and the sheet with a detail and Back.](../assets/component-library/captures/navigation/phone.webp){ .cl-shot .cl-shot--phone width="390" height="844" loading="lazy" }

## Motion { #motion }

| Change | Token | Reduced motion |
|---|---|---|
| Rail and stage as the tray opens | `spring.surface`, the tray's own progress | they move at once; the tray fades |
| Tab pill slides | `spring.control`, additive | cross-fade on `fade.quick` |
| A detail opens (push) | from 32 px right on `spring.surface`, fading in on `fade.base` | fades in place |
| Back (pop) | the same spring, turned round from where it is | fades in place |
| One detail to another | cross-fade in place; the back row holds still | the same |
| Back's chevron on hover | 2 px left on `spring.control` | colour only |
| Unread dot | in on `fade.base`, out on `fade.quick` | the same |

## Copy { #copy }

- Tabs: "Controls", "Chat". No counts, no icons, no badges with numbers.
- Back names the level it returns to: "Controls", "Chat", "Light". Never "Back to…", never an icon alone in the tray.
- Return to room stays "Return to room".
- When Victoria can't be reached, the place button's name says so: "Victoria Den, can't reach Victoria since 10:44".

## Accessibility { #accessibility }

- The tray is a non-modal dialog named "Controls" with two tab panels, each labelled by its tab; the hidden one is `inert` and keeps its scroll.
- Back is read "Controls, back, button" and carries `aria-keyshortcuts="Escape"`; so does Return to room.
- A held Esc steps once. A menu or view opened by Enter arms only after that Enter's key up.
- Browser Back and the phone's back gesture close an open menu first, then the newest layer, exactly as Esc does.
- Contrast: the selected tab 14.55:1; an unselected one 7.31:1 on the track; Back 16.91:1.

## Usage { #usage }

```css
.den-back-row {
  position: sticky;
  top: 0;
  height: var(--den-size-row-list-mouse);
  padding: 0 var(--den-space-gutter);
  display: flex;
  align-items: center;
  background: var(--den-color-surface-panel);
}
.den-back {
  font: 500 var(--den-type-body-size)/var(--den-type-body-line-height) var(--den-type-family-sans);
  color: var(--den-color-text-default);
}
.den-back svg { width: var(--den-icon-size-inline); color: var(--den-color-text-muted); transition: transform var(--den-motion-spring-control-duration) var(--den-motion-spring-control-easing); }
@media (hover: hover) { .den-back:hover svg { transform: translateX(-2px); } }
@media (pointer: coarse) { .den-back-row { height: var(--den-size-row-list-touch); } }
```

## Changes in this revision { #changes }

- When Victoria can't be reached, the place button's accessible name reads "Victoria Den, can't reach Victoria since 10:44".
