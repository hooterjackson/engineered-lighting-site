---
title: Choices
description: "Three jobs, three components: a choice chip answers and is sent, a checkbox shows or hides, a select picks a setting."
---

# Choices

<p class="cl-lede">A chip answers and is sent; a checkbox shows or hides; a select picks a setting.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![A row of three choice chips under a question line, one chip chosen in white.](../assets/component-library/captures/choices/chips.webp){ .cl-shot width="1200" height="600" loading="lazy" }

Chips and checkboxes stay separate because they do different jobs and fail differently.

| Component | Job | Fails? |
|---|---|---|
| Choice chip | Answers a question once, such as a correction to a guess. It is sent, and it can be withdrawn. None chosen is normal | Yes: the line above says so |
| Checkbox | Shows or hides a layer of this screen. Several at once; nothing leaves the screen | Never: no pending, no receipt, never orange |
| Select | Picks one value from three or more in a setting, such as which home Chat talks to | Never: it changes at once |

Neither does a neighbour's job. A [switch](switch.md) changes the house and is confirmed. A [segmented control](segmented.md) always has one of two to six modes. A toggle button is one command, on or off.

## Anatomy { #anatomy }

**Choice chips.**

| Part | Desktop | Phone |
|---|---|---|
| Group | flex, gap 8, wraps with a row gap of 8 | the same |
| Chip | a native button with `aria-pressed`: 32 tall, padding 12 inside the 1 px edge, radius 8, edge 0.10, no fill | 44 tall, padding 16 |
| Label | 13/18 · 500, one line, never truncated | the same |
| The line | one 12/16 line above the chips, 8 above them | 16 above |

The question owns the line above the chips, and the answer's receipt takes the question's place in the same line, so nothing shifts.

**Checkbox rows.**

| Part | Desktop | Phone |
|---|---|---|
| Row | a native button with `role="checkbox"`: 32 tall, padding 8, radius 8 | 44 tall, padding 12 |
| Label | 13/18 · 500 · #ededed, first | the same |
| Box | 16 × 16, radius 4, edge 0.45; last in the row | still 16: the row is the hit |
| Check | the icon set's check at 12, #0a0a0a on an #ededed box | the same |

**Select.** A trigger with the Secondary look (32 tall, edge 0.10, radius 8) showing the value and a 12 px down chevron; the list on the raised surface #191919, radius 12, rows 32 tall (44 on the phone), the chosen row with a check at its end. On desktop the list opens over the trigger, the chosen option on the value.

![Layer rows with checkboxes in the View menu on glass, checked and unchecked.](../assets/component-library/captures/choices/checkbox-rows.webp){ .cl-shot width="1200" height="750" loading="lazy" }

![A select at twice size: the trigger labelled Option reading First · Second, and its open list on the raised surface with the chosen option checked.](../assets/component-library/captures/choices/select.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## States { #states }

**Chips.**

| State | Fill | Edge | Label |
|---|---|---|---|
| Rest | none | 0.10 | #ededed |
| Hover | 0.06 | 0.10 | #ededed |
| Pressed | 0.10, scale 0.97 | 0.10 | #ededed |
| Chosen | 0.10 | 0.30 | #ffffff |
| Saving | as chosen | | the label stays; the busy glyph 4 px before it |
| Disabled | none | 0.06 | #808080 |

Every chip is neutral: white says chosen. Orange is never on a chip; it belongs to the line once the save is confirmed. Red is never on a chip either: a failure moves the chip back and the line says why.

| Line | Shows | Colour | Lasts |
|---|---|---|---|
| Question | the question | #a1a1a1 | at rest and while saving |
| Noted | check, Noted, Undo | orange; Undo #ededed | 8 s |
| Removed, Restored | the word | #ededed | 4 s |
| Couldn't save | alert glyph, Couldn't save, Try again | red | until fixed |

**Checkboxes** on glass: unchecked shows the 0.45 edge; checked fills the box #ededed with a dark check; hover fills the row 0.06; keyboard focus draws a 2 px ring inside the row over the 0.06 fill. A disabled row is never listed on glass: it hides.

![State tables for the choice chip, the checkbox row and the select: chips not chosen and chosen at rest, hover, pressed, focus, saving and disabled; checkbox rows unchecked and checked at rest, hover, pressed and focus; the select's trigger and option at rest, hover, pressed, focus and open with the chosen option.](../assets/component-library/captures/choices/states.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## Behaviour { #behaviour }

| Input | Chips | Checkboxes | Select |
|---|---|---|---|
| Click, tap | Chooses; the chosen chip again withdraws | Toggles the row; the menu stays open | Opens; an option chooses and closes |
| Tab | One stop per group | Each row | The trigger |
| ← → or ↑ ↓ | Move focus only; nothing is sent | | Move in the list |
| Space, Enter | Choose or withdraw; a held key acts once | Toggle | Choose and close |
| Escape | Nothing here | Closes the menu; focus returns to its trigger | Closes and keeps the value |

Undo and Try again come before the chip group in the tab order, in the line. When either leaves, focus moves to the chip first, so it never falls to the page.

<div class="cl-demo" data-demo="choices" role="group" aria-label="Choices demo">
<p class="cl-demo__fallback">With JavaScript on, this demo chooses a chip, saves it to a mock, and offers Undo.</p>
<p class="cl-demo__note">Mocked: nothing leaves this page</p>
</div>

## Motion { #motion }

| Change | Token | Reduced motion |
|---|---|---|
| Hover fill | `fade.quick` | the same |
| Press | fill on the first frame; chips and the trigger scale 0.97 on `spring.control` | fill only |
| Chosen or checked, on or off | `fade.quick` | the same |
| The line changes | old words out over `fade.quick`, then new in over `fade.base` | the same |
| Noted's check | `spring.confirm`, 368 ms | fades in, drawn |
| A menu or list opens | `fade.base` with a scale from 0.98 on `spring.control` | fade only |

## Copy { #copy }

| Where | Words | Rule |
|---|---|---|
| Answers | Not reading · Wrong lamp · Too dim | Short, in one voice: what is wrong, not a sentence about yourself |
| Saved | Noted | Not "Feedback saved", not "Thanks" |
| Undone | Removed, Restored | |
| Failed | Couldn't save, Couldn't remove, then Try again | |
| Layers | Inference graph · Lighting · Body · Labelled surfaces · Show virtual spotlights in 3D | Nouns, in one order |
| Never | Show …, Enable …, a "modeled" tag, a helper line | |

## Accessibility { #accessibility }

- Chips: a group of native buttons with `aria-pressed`. Announcements: "Noted: wrong lamp.", "Removed: wrong lamp.", "Couldn't save: wrong lamp."
- Checkboxes: "Lighting, checkbox, checked", in a group named "Layers". Nothing is announced on a change: the reader already says checked.
- Select: a select-only combobox with a listbox: "Home, combobox, Auto, Victoria, collapsed".
- Every enabled text pair is at least 6.75:1. The box's 0.45 edge, the one edge that alone shows the control, is at least 3.44:1 over a white scan.

## Usage { #usage }

```css
.den-chip {
  height: var(--den-size-control-default-desktop);
  padding: 0 calc(var(--den-space-3) - 1px);
  border: 1px solid var(--den-color-line-default);
  border-radius: var(--den-radius-control);
  color: var(--den-color-text-default);
  font: 500 var(--den-type-body-size)/var(--den-type-body-line-height) var(--den-type-family-sans);
}
.den-chip[aria-pressed="true"] { background: var(--den-color-fill-active); border-color: var(--den-color-line-selected); color: var(--den-color-text-strong); }
.den-check__box {
  width: var(--den-size-checkbox);
  height: var(--den-size-checkbox);
  border: 1px solid var(--den-color-line-boundary);
  border-radius: var(--den-radius-mark);
}
.den-check[aria-checked="true"] .den-check__box { background: var(--den-color-text-default); border-color: var(--den-color-text-default); color: var(--den-color-surface-panel); }
```

## Changes in this revision { #changes }

No changes in this revision. The choices are as published in 2026.12.04, revision 6.
