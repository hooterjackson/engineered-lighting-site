---
title: Notices
description: "Captions, notes, notices, the modeled tag, the unread dot, keycaps and empty states: the app's quiet text."
---

# Notices

<p class="cl-lede">The app's quiet text: a caption states a fact, a note a consequence, a notice a fault and its one fix.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![Captions after a name and under a title, a note under a modeled spot, and a notice with Try again in the tray beside its retrying and connecting lines.](../assets/component-library/captures/notices/caption-note-notice.webp){ .cl-shot width="1200" height="750" loading="lazy" }

These families are text, and most of them live one level down from the first screen.

| Part | Job | Never |
|---|---|---|
| Caption | A fact about the thing above or beside it | A sentence, a changing status, red, orange |
| Note | A consequence the screen cannot show, one level down | Instructions; more than one per view |
| Notice | A fault, or work in progress, for a whole section or the app, with its one fix | Floating, on the scan, a warning flavour |
| Qualifier | Says a thing is modeled, where nothing else does | A box, a pill, a second meaning |
| Dot | A reply on the Chat tab you have not seen | A count, a role colour |
| Keycap | A key a shortcut needs | Touch, the phone, a button's label |
| Empty state | A region or section with nothing to show | A picture, a greeting, a tip |

## Anatomy { #anatomy }

**Caption.** 12/16 · 400 · #a1a1a1 · tabular figures, one line. After a name it sits 8 px away on the name's baseline; under a title, 4 px below. Facts are separated by a middle dot with a space each side.

**Note.** 12/16 · 400 · #a1a1a1, wrapping, two lines at most.

**Notice.** The fault's glyph (alert or offline) in wrong 9, the words in #ff625f, then Try again, the Red kind, inline. The app-level notice sits in a 40 px slot under the tray's tabs.

**Qualifier.** One word, "modeled", in ice #b8d8ff at its line's own size: 8 px after a name, or after a middle dot inside a caption ("EL-1 spot · modeled").

**Dot.** 6 × 6, round, #ededed, 4 px after the Chat tab's word, centred on the cap line. The word never moves for it.

**Keycap.** A `<kbd>`: 20 tall, at least 20 wide, padding 0 4, a 1 px edge at white 0.20, radius 4, Geist 12/16 · #a1a1a1 · tabular. Arrows and Mac modifiers are drawn glyphs at 12 px in a 20 × 20 keycap, never symbol characters.

![The modeled qualifier in ice after a name, inside a caption and on a scan label, and the unread dot on the Chat tab.](../assets/component-library/captures/notices/tag-and-dot.webp){ .cl-shot width="1200" height="750" loading="lazy" }

![Keycaps for letters, named keys, arrows and Mac modifiers, alone and in chords.](../assets/component-library/captures/notices/keycaps.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## States { #states }

| Notice state | Look |
|---|---|
| Fault, on an opaque surface | red glyph, red words, Try again |
| Retrying | "Reconnecting to Victoria…" in #ededed; the busy glyph after 200 ms |
| Fault, still there | the fix rests and the notice stays |
| Fault resolved | the words fade out, then the slot closes |
| Fault, on glass | red glyph, #ededed words, no fix: the fix waits in the tray |
| Work in progress | busy glyph and #ededed words: "Connecting to Victoria…" |

A fix that cannot run is not offered. A notice lasts exactly as long as its fault: no close button, no timer.

**Empty states** come in two forms: a section's one caption ("None saved"), or a region's one centred line ("No scan yet"). When the emptiness is a fault, the line is a notice with Try again. The first layer of the screen never gets one.

![A section's empty caption, the same section's notice when it fails to load, and a region's centred empty line.](../assets/component-library/captures/notices/empty-states.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## Behaviour { #behaviour }

**The rule for a helper sentence.**

1. Never on the first layer: the scan, the rail and the corners carry values, labels and controls only.
2. A caption states a fact; it never instructs. No "Drag to…", "Tap to…".
3. A note is allowed one level down, once per view, only for a consequence the screen cannot show.
4. A notice is only for a fault or work in progress that concerns a whole section or the app.
5. Nothing floats. No toast, no card, no banner over the room. An event whose place is not on screen is announced once and waits there.

| Surface | Caption | Note | Notice |
|---|---|---|---|
| Panel, sheet | yes | one level down | with its fix |
| Raised | yes | no | with its fix |
| Glass | inside a control only | no | red glyph, #ededed words, no fix |
| The scan | no: scan labels | no | no |

The notice's fix is a tab stop right after its words. If it holds focus when the notice leaves, focus moves to the tray's selected tab. Keycaps show only with a fine pointer, never on touch.

![The app-level notice under the tray's tabs reading that Victoria cannot be reached, with Try again.](../assets/component-library/captures/notices/app-notice.webp){ .cl-shot width="1200" height="600" loading="lazy" }

## Motion { #motion }

| Change | Token | Reduced motion |
|---|---|---|
| A notice's slot opens; the list below moves 40 px | `spring.surface`, 515 ms | at once |
| Its words fade in | `fade.base` | the same |
| Words out, then the slot closes | `fade.quick`, then `spring.surface` | fade, then at once |
| The fix goes busy | after `delay.busy`, at least `hold.busy` | the glyph pulses |
| The dot | in on `fade.base`, out on `fade.quick` | the same |

Captions, notes and keycaps never animate.

## Copy { #copy }

| Part | Examples |
|---|---|
| Caption | Den · 4 Hue · Decided 10:31 · Wall switch · last used 09:58 · EL-1 spot · modeled |
| Note | Aims and zone paints stay in the model; nothing is sent to a bulb. |
| Notice | Can't reach Victoria since 10:44 · Couldn't load the den's lights · Connecting to Victoria… |
| Fix | Try again |
| Qualifier | modeled |
| Keycap | H · ? · Esc · Ctrl + Z · Command + Z · Shift + drag |
| Empty state | None saved · No scan yet |

Captions carry no full stop; a note is one sentence with one. A notice names the fault, subject first, with its time. Never "Error", "Oops", "Please" or "Something went wrong".

## Accessibility { #accessibility }

- A notice is not a live region. The app's announcer says the event once, politely: "Can't reach Victoria", then "Reconnecting to Victoria", then "Connected to Victoria".
- The middle dot and its spaces are hidden from screen readers; a hidden comma carries the pause, so "EL-1 spot · modeled" is read "EL-1 spot, modeled".
- The dot adds ", new reply" to the Chat tab's name: "Chat, new reply, tab".
- A keycap's glyph is hidden; visually hidden words name the key ("Left arrow"). The control carries `aria-keyshortcuts`.
- Contrast: captions 7.66:1 on the panel; red words 6.75:1; the qualifier 13.49:1.

## Usage { #usage }

```css
.den-caption { font: var(--den-type-meta-font); color: var(--den-color-text-muted); font-variant-numeric: tabular-nums; }
.den-qualifier { color: var(--den-color-role-virtual); }
.den-notice { display: flex; gap: var(--den-space-gap-tight); align-items: center; font: var(--den-type-meta-font); color: var(--den-color-role-wrong); }
.den-dot { width: var(--den-size-dot-unread); height: var(--den-size-dot-unread); border-radius: var(--den-radius-full); background: var(--den-color-text-default); }
kbd.den-key {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  box-sizing: border-box;
  height: var(--den-size-keycap-height);
  min-width: var(--den-size-keycap-height);
  padding: 0 4px;
  border: 1px solid var(--den-color-line-strong);
  border-radius: var(--den-radius-mark);
  font: var(--den-type-meta-font);
  color: var(--den-color-text-muted);
}
```

## Changes in this revision { #changes }

- The latest decision has a one-row form, "Latest decision · 10:31 ›", for when the graph rail is hidden.
- No specimen draws the earlier white body; the live stage's person is orange.
