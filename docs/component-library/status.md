---
title: Status and receipts
description: "One status line says what your change is doing, in one place: sending, confirmed with Undo, failed with Try again."
---

# Status and receipts

<p class="cl-lede">One line says what your change is doing, in one place, and then goes quiet.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![Status lines for sending, confirmed, restored, failed, offline and stale, each in its tone.](../assets/component-library/captures/status/states.webp){ .cl-shot width="1200" height="750" loading="lazy" }

The status line is a single 12/16 line: a 12 px glyph slot, the words, and at most one action. **A row has no line at rest.** It speaks from the moment you commit a change, says what happened, and empties again.

| Part of the family | Job |
|---|---|
| Status line | Say what a change is doing, or what is wrong with a thing |
| Busy glyph | Show that a send is in flight, in the control that started it |
| Receipt | Say the room did what you asked, and offer Undo |

Its twin in the room is the [scan label](scan-label.md), which shares the glyphs, tones, verbs and actions.

## Anatomy { #anatomy }

| Part | Spec |
|---|---|
| Glyph slot | 12 px, kept on every line and empty when there is no glyph, so the words always start 16 px in and never move |
| Words | Geist 12/16 · 400 · tabular figures; one line, written to fit |
| Action | Undo or Try again: 12/16 · 500 underlined words, 8 px after the words; a 24 px box overhanging the line by 4 |
| Tone | one per line: #ededed (in flight, notes), orange (your confirmed change), red (a fault, offline), #a1a1a1 (age, a new device) |

The line is never a live region and never a card.

![A status line at four times size: the 12 px glyph slot, the words and the inline action, numbered beside their specs.](../assets/component-library/captures/status/line-anatomy.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## States { #states }

One line per row. When two things are true it shows the first of: **offline, a fault, sending, a receipt, a note, stale.** When every row would say the same thing, the group's head says it once and the rows stay quiet.

A row with sliders and a switch row say the same moments in their own words. Where they differ, the table gives each its own row.

| State | Glyph | Words | Tone | Action | Lasts |
|---|---|---|---|---|---|
| Rest | | nothing | | | |
| Sending, a slider row | busy, after 200 ms | Sending… | #ededed | | until the answer |
| Sending, a switch row | none in the line: it turns in the knob, after 200 ms | Turning on… | #ededed | | until the answer |
| Confirmed, a slider row | check | Confirmed 10:41 | orange | Undo | 8 s |
| Confirmed, a switch row | check | Confirmed 10:41 | orange | none: the switch is its own undo | 8 s |
| Restored | slot kept | Restored 10:41 | #ededed | | 4 s |
| Failed, a slider row | alert | Couldn't confirm 60% | red | Try again | until resolved |
| Failed, a switch row | alert | Couldn't turn on | red | none: the next tap retries | until resolved |
| Offline | offline | Offline since 10:12 | red | | while offline |
| Stale | slot kept | Updated 12 min ago | #a1a1a1 | | while stale |
| From outside | slot kept | Set at the wall switch | #ededed | | 4 s |

**Who is orange:** Confirmed 10:41, All on · Confirmed 10:41, Saved for reading. **Who is not:** Restored 10:41, Removed, Set at the wall switch, Already on.

## Behaviour { #behaviour }

**Busy.**

1. The glyph waits 200 ms. An answer inside that never shows it.
2. One glyph, in one place: the control that started the change. In the line only when that control cannot hold it (a slider; Undo and Try again, which leave when pressed).
3. Once shown, it stays at least 500 ms.
4. It never dims and never disables. A newer request supersedes the first, which gets no receipt and no fault.
5. No answer after 4 s: the glyph gives way to the fault.

| Answer arrives at | A slider (glyph in the line) | A switch (glyph in the knob) |
|---|---|---|
| 150 ms | Sending…, then the receipt; no glyph | Turning on…, the track fills, the receipt |
| 350 ms | the glyph from 200 to 700 ms; the receipt at 700 | the glyph from 200 to 350; the receipt at 350 |
| none | at 4 s, Couldn't confirm 60% | at 4 s the knob returns, Couldn't turn on |

![Where the busy glyph sits, and timelines of when it appears for answers at 150 ms, 350 ms and 1.2 s, or none.](../assets/component-library/captures/status/busy-timing.webp){ .cl-shot width="1200" height="600" loading="lazy" }

**Receipt and Undo.**

- Orange only once Victoria confirms. The check draws itself on as the words fade in.
- One Undo per change, each with its own 8 s. Ctrl + Z or ⌘ + Z undoes the newest one still offered, outside a text field.
- The clock is time left: it stops while the pointer is on the line, while its action holds keyboard focus, and while the tab is hidden.
- Undo leaves when pressed. If it held focus, focus first moves to the control that made the change, and the line carries the send in #ededed.

**When its place is off screen.** An outcome speaks once, where it started. If that place has left the screen, it is announced once and waits there, with Undo and the time remaining. A fault has no expiry. No toast, bar or overlay is ever drawn.

<div class="cl-demo" data-demo="receipt" role="group" aria-label="Status line demo">
<p class="cl-demo__fallback">With JavaScript on, this demo plays a status line through pending, confirmed with an 8 s Undo, and failed.</p>
<p class="cl-demo__note">Mocked: nothing leaves this page</p>
</div>

![The receipt: the check drawing on; its life, closing on its own or held while the pointer is on it, beside a Restored note and a fault; which lines are orange; and the Undo rules.](../assets/component-library/captures/status/receipt-undo.webp){ .cl-shot width="1200" height="600" loading="lazy" }

## Motion { #motion }

| Change | Token | Reduced motion |
|---|---|---|
| A switch row's line opens; the name moves 10 | `spring.control` | fades only |
| A line's words change | old out over `fade.quick`, then new in over `fade.base` | the same |
| A line leaves | `fade.quick` | the same |
| The check draws on | `spring.confirm`, 368 ms | fades in, drawn |
| The busy glyph | after `delay.busy`, at least `hold.busy`, one turn per 800 ms | pulses 0.4 to 1, 1 s each way |
| A receipt, a note | `hold.receipt` 8 s, `hold.note` 4 s, time left | the same |

## Copy { #copy }

- **Each fact once.** The line names a value only when no readout in view shows it: "Confirmed 10:41" beside a readout, "Confirmed 60%" in the room.
- **The verb leads**, and the moments are parallel: Sending…, Confirmed 10:41, Couldn't confirm 60%, Restored 10:41.
- One verb for power, turn: Turning on…, Couldn't turn off.
- 24-hour times with tabular figures in rows; none in the room.
- No subject in the words: Victoria is the only one who confirms. No helper sentences.
- A group fault names the light and the direction: "Couldn't turn rear left on".
- Never: Done, Error, Failed to send, Setting to 60%…, an outcome in two places.

## Accessibility { #accessibility }

- While open, the line describes its control (`aria-describedby`); while closed the control drops the reference.
- One visually hidden polite region per surface says each outcome once, emptied and refilled so a repeat is read again.
- The start of a send is announced only where the control's own value did not already say it: "Sending All on to 4 lights."
- Not by colour alone: every orange line has a check; every red line has the alert or offline glyph and words.
- On a panel: #ededed 16.91:1, #a1a1a1 7.66:1, orange 11.26:1, red 6.75:1.

| Moment | A screen reader hears |
|---|---|
| A slider row | "Confirmed 60%." · "Rear right couldn't confirm 60%. Brightness is 40%." · "Restored 40%." |
| A switch row | "Rear left on, confirmed 10:41." · "Couldn't turn rear left on." |
| A choice | "Aiming at the sofa…" · "Sofa, confirmed 10:41" |

## Usage { #usage }

```html
<p class="den-line den-line--you" id="rear-right-line">
  <svg class="den-line__glyph" viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8.5 6.5 12 13 4.5"/></svg>
  <span>Confirmed 10:41</span>
  <button class="den-line__action" type="button" aria-keyshortcuts="Control+Z Meta+Z">Undo</button>
</p>
```

```css
.den-line {
  display: inline-flex;
  align-items: center;
  gap: var(--den-space-gap-tight);
  height: 16px;
  font: var(--den-type-meta-font);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  color: var(--den-color-text-default);
}
.den-line__glyph { width: var(--den-icon-size-inline); height: var(--den-icon-size-inline); fill: none; stroke: currentColor; stroke-width: var(--den-icon-stroke); }
.den-line--you { color: var(--den-color-role-you); }
.den-line--wrong { color: var(--den-color-role-wrong); }
.den-line__action { margin-left: var(--den-space-1); font-weight: 500; text-decoration: underline; text-decoration-color: var(--den-color-line-boundary); color: var(--den-color-text-default); }
```

## Changes in this revision { #changes }

No changes in this revision. The status line is as published in 2026.12.04, revision 6.
