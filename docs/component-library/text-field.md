---
title: Text field
description: "Two components cover every text entry: the chat composer and a short field that names or holds a value."
---

# Text field

<p class="cl-lede">The composer writes to the home; the field names or holds a short value.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![The chat composer at rest with its placeholder, Voice and Send buttons, at the foot of the tray under the last exchange.](../assets/component-library/captures/text-field/composer.webp){ .cl-shot width="1200" height="600" loading="lazy" }

| Component | Job | Lifecycle |
|---|---|---|
| Composer | Write to the home: a question, a command | Sends on Enter or Send; busy in Send; lands in the transcript, or stays with a red line |
| Field | Name or hold a short value: a light's name, a room label | Saves on Enter or on leaving, only when the words changed; quiet on success |

Both are drawn by one edge at 0.45, because that edge alone shows that there is somewhere to type.

## Anatomy { #anatomy }

| Part | Spec |
|---|---|
| Box | fill 0.03, edge 0.45, radius 12, border 1 + padding 3, so buttons inside take radius 8 |
| Control | a one-row textarea: 13/18 · 400 · #ededed; the caret #ffffff; selected text white on 0.30 |
| Placeholder | "Ask your home", #a1a1a1. Never a label |
| Label | Composer: "Message", visually hidden. Field: shown, 12/16 · 500 · #a1a1a1, 8 above the box |
| Status line | above the box: a 16 px line and an 8 px gap |
| Keycap | "/" after the placeholder while the composer is focused and empty, fine pointers only |
| Voice | a Ghost icon toggle, 32 (44 on the phone) |
| Send | a Primary icon button, 32 (44); unavailable without words, busy in place |

The composer grows from one line to six (four on the phone), 18 px a line, with the buttons on the last line; past that it scrolls, its clipped edge fading over 24 px. In the tray it is 348 px wide (308 in the narrow tray).

![A labelled Name field at rest, hovered, focused, saving, invalid, invalid with focus, failed to save and disabled.](../assets/component-library/captures/text-field/field.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## States { #states }

| State | Edge | Text | Other |
|---|---|---|---|
| Rest | 0.45 | placeholder #a1a1a1 | Send unavailable |
| Hover | 0.45, fill 0.06 | unchanged | over the text only, never while focused |
| Focus by key | 0.45 | caret #ffffff | 2 px #ededed ring, offset 2, black gap |
| Focus by click or tap | 0.45 | caret #ffffff | no ring: the caret is the cue |
| Words | 0.45 | #ededed | Send turns white |
| Sending | 0.45 | read-only, caret hidden | Send busy after 200 ms, at least 500 ms |
| Couldn't send | 0.45 | the words stay, editable | the line above: alert glyph, "Couldn't send" in red |
| Offline | 0.45 | still editable | the line: "Offline since 10:12" in red; Send unavailable |
| Disabled | 0.06 | #808080 | skipped by Tab |

Busy never dims: the composer keeps full contrast while it sends.

![The composer at rest, focused, with words, growing to several lines, sending and failed.](../assets/component-library/captures/text-field/states.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## Behaviour { #behaviour }

- **On a keyboard, Enter sends and Shift + Enter adds a line.** On the phone the keyboard's return adds a line and Send sends, so a stray return never sends.
- **Send** is unavailable without words, but keeps its tab stop and its focus.
- **The words leave the field** as the message lands in the transcript; the field takes input again at once.
- **A failed send keeps the words**, editable, with "Couldn't send" above.
- **"/"** in an empty composer opens the command list over the box; arrows move, Enter picks, Escape closes it before anything else.
- **The field** saves on Enter or on leaving, and only when the words changed. "Saving…" appears after 200 ms; success says nothing, because the new name is the receipt.

<div class="cl-demo" data-demo="text-field" role="group" aria-label="Text field demo">
<p class="cl-demo__fallback">With JavaScript on, this demo sends a message to a mock and shows the composer's sending and failed states.</p>
<p class="cl-demo__note">Mocked: nothing leaves this page</p>
</div>

## Motion { #motion }

| Change | Token | Reduced motion |
|---|---|---|
| A line more or less | `spring.control`, on the measured height | instant |
| The command list opens | `fade.base` with a 0.98 scale from the box's edge | fade only |
| The list closes | `fade.quick`, no scale | the same |
| Send or Voice pressed | first frame, scale 0.97 | no scale |
| The words leave | fade over 120 ms while the box shrinks on the spring | the fade; the box changes at once |
| The message arrives | rises from the composer's top into its slot | fades in place |
| The sheet rides the keyboard | `spring.surface` | at once |

Nothing waits for a transition to end: the field takes input on the first frame of every move.

## Copy { #copy }

- Placeholder: "Ask your home". No helper sentence: the keycap carries the hint.
- Label: "Message", hidden. Send is "Send message" and Voice is "Voice input", in their tooltips too. Neither label ever changes.
- Lines: "Couldn't send"; "Offline since 10:12". 24-hour times. No subject: Victoria is the only one who answers.
- The field: a one- or two-word label in sentence case ("Name"); errors in three words or fewer ("Name in use", "Needs a name"); "Saving…"; a failed save "Couldn't save".

## Accessibility { #accessibility }

- The composer's text area is named "Message". Send uses `aria-disabled` without words, so focus never drops.
- One announcer speaks for the composer and the transcript: "Couldn't send. Message kept.", "Offline since 10:12", "Back online".
- Contrast: the 0.45 edge is 4.48:1 against the panel; the placeholder 7.31:1; text 16.13:1; the red line 6.75:1.
- On the phone the sheet rides the on-screen keyboard and keeps at least 214 px above it: the header, the latest lines of the transcript and the composer.

![The composer at the foot of the phone sheet.](../assets/component-library/captures/text-field/phone.webp){ .cl-shot .cl-shot--phone width="390" height="844" loading="lazy" }

## Usage { #usage }

```css
.den-composer {
  display: flex;
  align-items: flex-end;
  gap: var(--den-space-1);
  padding: 3px;
  border: 1px solid var(--den-color-line-boundary);
  border-radius: var(--den-radius-container);
  background: var(--den-color-fill-track);
  background-clip: padding-box;
}
.den-composer textarea {
  flex: 1;
  resize: none;
  padding: 7px 0 7px 8px;
  border: 0;
  background: none;
  color: var(--den-color-text-default);
  caret-color: var(--den-color-caret);
  font: var(--den-type-body-font);
  letter-spacing: var(--den-type-body-tracking);
}
.den-composer textarea::placeholder { color: var(--den-color-text-muted); opacity: 1; }
.den-composer textarea::selection { background: var(--den-color-fill-selection); color: var(--den-color-text-strong); }
```

## Changes in this revision { #changes }

- The composer is 348 px wide in the tray and 308 px in the narrow tray.
- One announcer speaks for the composer and the transcript.
- On the phone the sheet keeps 214 px above the on-screen keyboard.
