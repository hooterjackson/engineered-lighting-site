---
title: Rows, headers and lists
description: "How the tray is built from regions: one hairline above each, heads that name a view, strips, key-value facts and disclosures."
---

# Rows, headers and lists

<p class="cl-lede">The tray is a column of regions, each drawing one hairline above itself.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![A detail's eyebrow, title and section heads, separated by full and inset hairlines.](../assets/component-library/captures/rows/dividers-heads.webp){ .cl-shot width="1200" height="750" loading="lazy" }

| Part | Job | Never |
|---|---|---|
| Divider | Separates regions (full width) and the rows of one set (inset 16) | Ice, dashed, two in a row, at a view's top or bottom |
| View head | Names a detail: an eyebrow and a title | The card's own word as the title |
| Section head | Names a block inside a view | A trailing control, a count |
| Group head | Names a set only where nothing else on screen does | A count, a kind, a time |
| Strip | One statement and one trailing slot, with up to two status lines | Two slots, a card |
| Key-value list | Facts and evidence one level down | Right-aligned values, rules between rows |
| Disclosure | A short reveal that leads nowhere | Evidence: Why and History are pages |

## Anatomy { #anatomy }

**Divider.** 1 px at white 0.06 (#191919 on the panel). Full width between regions; inset 16 px from both edges between rows of one set. A real border, so forced colours keep it. Decoration only: no state rests on it alone.

**Headings.**

| Level | Style |
|---|---|
| Eyebrow | A station's role in the graph-role style, then its system in 12/16 · #a1a1a1; or a fixture's id and kind: "04 · Hue bulb" |
| View title | 20/24 · 560 · −0.02em · #ffffff, balanced, two lines at most |
| Section head | 15/20 · 560 · #ffffff |
| Group head | the set's name, only where nothing else names it |

**Strip.** Its own full hairline, then padding 12 16. A head row as tall as its tallest control: a **name** in 13/18 · 560 · #ffffff (an optional "modeled" qualifier 8 px after it), then exactly one trailing slot: a command group of Secondary buttons 8 px apart. Then 0 to 2 status lines in fixed slots.

**Key-value list.** One grid for every set of facts: a 96 px key column, a 16 px gap, values left-aligned from 112 px, rows 8 px apart, one pitch per list (24 px; 40 with a Copy button; 52 on the phone). Keys 12/16 · #a1a1a1; values 12/16 · #ededed, tabular, wrapping, never truncated.

**Disclosure.** A whole-row button, 40 tall with a mouse and 44 on touch, its label 13/18 · 500 · #ededed with a chevron that turns down when open.

![A key-value list with keys in a 96 px column and values left-aligned after it.](../assets/component-library/captures/rows/key-value.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## States { #states }

**The group strip** ("All four", with All on and All off).

| Moment | Lines |
|---|---|
| Rest | none |
| Sending | "Sending All on…" |
| Confirmed | "All on · Confirmed 10:41" with Undo |
| Partial | two action lines: "3 of 4 on · Confirmed 10:41" with Undo, and "Couldn't turn rear left on" with Try again |
| Nothing to change | "Already on" |

**Disclosure.**

| State | Look |
|---|---|
| Closed | #ededed, chevron right in #a1a1a1 |
| Hover | the row at 0.06 |
| Pressed | 0.10 on the first frame; no scale: a row never shrinks |
| Focus-visible | a 2 px ring inside the row |
| Open | the label #ffffff, the chevron turned down |

A section with nothing in it is not shown, so a disclosure is never disabled.

![The All four strip with All on and All off, and its status lines.](../assets/component-library/captures/rows/strips.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## Behaviour { #behaviour }

- **Where each strip shows.** The group strip always follows its set's rows. The latest-decision row shows only while the graph rail is hidden, and opens Light as the card does. The den camera's row always ends the Controls list.
- **In place, or a page.** A short reveal that leads nowhere is a disclosure; evidence (Why, Lights, History, Technical details) is a page one level down.
- Key-value lists take no input of their own; a Copy button in a row is the button family's.

![A disclosure row closed and open, its chevron turned down.](../assets/component-library/captures/rows/disclosure.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## Motion { #motion }

| Change | Token | Reduced motion |
|---|---|---|
| A disclosure opens or closes | `spring.reveal`: the confirm curve, 368 ms | at once |
| Its chevron turns 90° | the same, with the panel | colour only |
| The panel's words arrive and leave | `fade.base` in, `fade.quick` out | the same |
| A strip's line opens or closes | `spring.control` | height at once; the words still fade |
| A line's words change | old out on `fade.quick`, then new in on `fade.base` | the same |
| A receipt's check | `spring.confirm` | fades in, drawn |

## Copy { #copy }

| Part | Words | Never |
|---|---|---|
| Group head | Installed · Virtual | a count or a kind ("Four Hue bulbs"), a time |
| Eyebrow | a role and its system; a fixture's id and kind | a status, a time |
| View title | what the card's word stands for; a fixture's name; a page's row words | the card's own word, "Details", "Settings for…" |
| Section head | a block's name | verbs, "More" |
| Strip | All four · a renamed group's name | "All four on", a headline sentence |
| Strip lines | All on · Confirmed 10:41 · 3 of 4 on · Couldn't turn rear left on · Already on | one voice for the whole strip |

## Accessibility { #accessibility }

- Headings are real `h2` and `h3`; a key-value list is a `dl`.
- A disclosure is a button with `aria-expanded`, inside its heading.
- Contrast on the panel: titles 19.80:1, values 16.91:1, keys 7.66:1.

## Usage { #usage }

```css
.den-region { border-top: 1px solid var(--den-color-line-subtle); }
.den-row + .den-row { box-shadow: none; border-top: 1px solid var(--den-color-line-subtle); margin-inline: var(--den-space-gutter); }
.den-title { font: var(--den-type-title-font); letter-spacing: var(--den-type-title-tracking); color: var(--den-color-text-strong); text-wrap: balance; }
.den-facts {
  display: grid;
  grid-template-columns: 96px minmax(0, 1fr);
  column-gap: var(--den-space-4);
  row-gap: var(--den-space-2);
  font: var(--den-type-meta-font);
  font-variant-numeric: tabular-nums;
}
.den-facts dt { color: var(--den-color-text-muted); }
.den-facts dd { margin: 0; color: var(--den-color-text-default); text-wrap: pretty; }
```

## Changes in this revision { #changes }

- A partial result in a strip is two action lines: Undo for the lights that changed, Try again for the one that failed.
