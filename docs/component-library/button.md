---
title: Button
description: "Five kinds of button for every command in the den's app: Primary, Secondary, Red, Ghost and Link."
---

# Button

<p class="cl-lede">Five kinds cover every command, from the one Primary in a view to an inline Undo.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![The five kinds on the panel, each with its job: Primary and Secondary above, Red, Ghost and Link below.](../assets/component-library/captures/button/five-kinds.webp){ .cl-shot width="1200" height="600" loading="lazy" }

| Kind | Job | At rest |
|---|---|---|
| Primary | The next step of a flow ("Identify socket 04"); Send in the composer. One per view | Fill and edge #ffffff, text #000000 |
| Secondary | Every other command: All on, All off, Identify, Replace device; the corner controls | Edge 0.10, no fill, text #ededed |
| Red | The fix beside a fault: Try again | Edge wrong 7, text #ff625f |
| Ghost | Quiet commands where an edge would be noise: close, menu, toolbar icons, Undo in a line | No edge, no fill, text #ededed |
| Link | Goes somewhere and changes nothing: Why, a fixture's name, Back | Text #ededed with a 12 px chevron in #a1a1a1 |

**What is red: one thing.** Try again. Stop, All off and Cancel are Secondary, because Undo reverses them or they lose nothing. Removing a device is a neutral Secondary with its own confirmation: red means wrong, never destructive.

**A chevron goes somewhere; an underline acts here; a box acts.** Nothing is two of these, so a boxed button never carries a right chevron.

## Anatomy { #anatomy }

| Part | Desktop | Phone |
|---|---|---|
| Height | 32 | 44 |
| Padding | 12 inside the 1 px edge | 16 |
| Icon and gap | 16 icon, 8 to the label | the same |
| Icon only | 32 × 32 | 44 × 44 |
| Radius and edge | 8, a real 1 px border | the same |
| Label | 13/18 · 500 · −0.005em, never wraps | the same |
| Inline label | 12/16 · 500, inheriting its line | the same |
| Hit | the box, 24 minimum; inline, the word plus 4 each side | 44 × 44 |

Every kind is weight 500, Primary included: the fill carries its emphasis. Edges and gaps are measured to a glyph's ink, not its box, so a trailing icon button hangs and its ink lands on the 16 px margin.

The corner controls over the scan are one token: a glass Secondary, 32 on desktop and 44 on the phone, inset 16 and 12.

![A Secondary button with an icon drawn at twice size, its height, padding, gap and radius measured.](../assets/component-library/captures/button/anatomy.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## States { #states }

A press shows on the first frame. Hover appears only with a fine pointer. Disabled is never opacity. Busy and disabled ignore input and show no hover.

| State | Primary | Secondary | Red |
|---|---|---|---|
| Rest | #ffffff fill, #000000 text | edge 0.10, #ededed | edge wrong 7, #ff625f |
| Hover | #ededed fill | fill 0.06 | fill wrong 2 |
| Pressed | #a1a1a1 fill, scale 0.97 | fill 0.10, scale 0.97 | fill wrong 3, scale 0.97 |
| Focus-visible | 2 px #ededed ring, offset 2, black gap | the same | the same |
| Selected | never a toggle | fill 0.10, edge 0.30, #ffffff | never: an action |
| Disabled | fill 0.03, edge 0.20, #808080 | edge 0.06, #808080 | the neutral recipe |
| Busy | the glyph replaces the label | the glyph in #ededed | the neutral busy look |

A **virtual** Secondary uses ice: an edge at virtual 3 and #b8d8ff text; selected keeps the white fill and edge with the ice label. A virtual control sends nothing, so it never goes busy. A **glass** corner never disables: it hides, so the slot is empty rather than grey.

![A grid of button states for each kind: rest, hover, pressed, focus, selected, disabled and busy.](../assets/component-library/captures/button/states.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## Behaviour { #behaviour }

- **Commit on release.** A button acts on click, released over itself. Sliding off before release cancels; on touch, a scroll cancels.
- **Busy.** `aria-busy` goes on at once and input is ignored. After 200 ms the 12 px busy glyph takes the label's place, inside the label's own width, and stays at least 500 ms. Nothing beside it moves.
- **The latest command wins.** A second command while one is in flight goes busy at once and the first is superseded without a word. The same command pressed again is ignored.
- **Confirmation lives in the line, not the button.** A button rests the moment the room answers. Its status line says what happened, and only once Victoria has confirmed it does anything turn orange.
- **What Undo cannot reverse** does not act on its first press: it opens a small confirmation with Cancel, focused first, and the action repeated.

| Key | Does |
|---|---|
| Tab, Shift + Tab | Next or previous button; icon-only buttons are stops too |
| Enter | Activates on key down; a held key acts once |
| Space | Shows pressed while held; activates on key up |
| Esc | Closes what a trigger opened and returns focus to it |
| Ctrl + Z or ⌘ + Z | Undo while it is offered, outside text fields |

Focus never falls to the page. When Undo or Try again leaves after being pressed, focus first moves to the command that started the send.

<div class="cl-demo" data-demo="button" role="group" aria-label="Button demo">
<p class="cl-demo__fallback">With JavaScript on, this demo sends a mocked All on and shows its busy glyph, receipt and Undo.</p>
<p class="cl-demo__note">Mocked: nothing leaves this page</p>
</div>

| Moment | Button | Line |
|---|---|---|
| Release | `aria-busy`, label still shown | Empty; it keeps its slot |
| 200 ms | The glyph replaces the label | Unchanged |
| Confirmed | Rests | Orange check and "All on · Confirmed 10:41" with Undo, for 8 s |
| Failed, after 4 s | Rests | Alert glyph and "Couldn't confirm All on" in red, then Try again |

![All on sending, confirmed with an orange receipt and Undo, and failed with a red line and Try again.](../assets/component-library/captures/button/send-lifecycle.webp){ .cl-shot width="1200" height="600" loading="lazy" }

## Motion { #motion }

| Change | Token | Reduced motion |
|---|---|---|
| Hover fill | `fade.quick`, 120 ms | the same |
| Press fill | the first frame, 0 ms | the same |
| Press scale 0.97 (0.985 at full width) | `spring.control`, 279 ms | none |
| Label out, glyph in | after `delay.busy`, over `fade.quick` | the same |
| Glyph turn | once per 800 ms, only while it shows | an opacity pulse, 0.4 to 1, 1 s each way |
| Copy's icon to a check | `fade.quick`, then `spring.confirm` draws it in 368 ms | the check fades in, drawn |

The busy glyph animates only while it is shown, so a resting button never keeps the compositor busy beside the scan.

## Copy { #copy }

- Say what happens, in three words at most: "All on", "Try again", "Return to room", "Identify socket 04".
- One label per action. State goes to ARIA and the status line: a toggle keeps its words when pressed.
- No status and no counts in a label: "All on", not "Turn all 4 on".
- No "Please", no "Click", no ellipsis on a label. An ellipsis belongs to a line in progress.
- Icon only: a verb and an object as the name, with the same words in the tooltip: "Close controls", "Zoom in", "Send message".
- Red names the fix: "Try again". Links name the place: "Why", a fixture's name.

## Accessibility { #accessibility }

| Kind or moment | Heard |
|---|---|
| Labelled button | The visible words; an `aria-label` only adds context after them |
| Icon only | A verb and an object: "Close controls" |
| Toggle | Its label, with `aria-pressed` |
| Menu trigger | Its label, with `aria-haspopup` and `aria-expanded` |
| Sending | `aria-busy`; the polite region says "Sending All on to 4 lights" once |
| Outcome | Polite, once: "All on. Confirmed 10:41" or "Couldn't confirm All on" |

Contrast at rest: Secondary text 16.91:1 on the panel, Primary 21:1, Red 6.75:1. The live region belongs to the row or the app's announcer, never inside a button, so its words never join the button's name.

## Usage { #usage }

```html
<button class="den-btn" type="button">All on</button>
<button class="den-btn den-btn--primary" type="button">Identify socket 04</button>
```

```css
.den-btn {
  height: var(--den-size-control-default-desktop);
  padding: 0 calc(var(--den-space-3) - 1px);
  border: 1px solid var(--den-color-line-default);
  border-radius: var(--den-radius-control);
  background: transparent;
  color: var(--den-color-text-default);
  font: 500 var(--den-type-body-size)/var(--den-type-body-line-height) var(--den-type-family-sans);
  letter-spacing: var(--den-type-body-tracking);
  transition: background-color var(--den-motion-fade-quick-duration) var(--den-motion-fade-quick-easing),
              transform var(--den-motion-spring-control-duration) var(--den-motion-spring-control-easing);
}
@media (hover: hover) { .den-btn:hover { background: var(--den-color-fill-hover); } }
.den-btn:active { background: var(--den-color-fill-active); transform: scale(0.97); transition-duration: 0ms, var(--den-motion-spring-control-duration); }
.den-btn--primary { background: var(--den-color-text-strong); border-color: var(--den-color-text-strong); color: var(--den-color-surface-page); }
.den-btn:disabled { border-color: var(--den-color-line-subtle); color: var(--den-color-text-disabled); }
@media (max-width: 759px) { .den-btn { height: var(--den-size-control-default-phone); padding-inline: calc(var(--den-space-4) - 1px); } }
@media (prefers-reduced-motion: reduce) { .den-btn:active { transform: none; } }
```

## Changes in this revision { #changes }

No changes in this revision. The button is as published in 2026.12.04, revision 6.
