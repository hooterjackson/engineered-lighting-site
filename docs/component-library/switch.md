---
title: Switch
description: "One switch for every on and off job: the knob shows what you asked for, the track shows what was confirmed."
---

# Switch

<p class="cl-lede">On and off. The knob shows what you asked for; the track shows what Victoria confirmed.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![Switch rows in the tray at 380 and 340 px: an installed light on, one off, one offline, a modeled fixture in ice and a setting.](../assets/component-library/captures/switch/live.webp){ .cl-shot width="1200" height="600" loading="lazy" }

One switch does every on and off job: the power of an installed light, the power of a modeled fixture, and a setting such as "Move while lit". A tap moves the knob at once, so the switch never feels dead. The track fills on the frame the room confirms, never before and never later, so it never claims something that has not happened.

| Job | Tone | Lifecycle |
|---|---|---|
| Power of an installed light | neutral | sends to Victoria: sending, confirmed, failed |
| Power of a modeled fixture | virtual (ice) | one step: nothing is sent |
| A setting with its own words | neutral | saves; confirms silently; a failure shows on its line |

A pressed-or-not button over the scan is a toggle button, not a switch. Installed | Virtual is a [segmented control](segmented.md).

## Anatomy { #anatomy }

| Part | Spec |
|---|---|
| Root | A native button, 40 × 32, transparent: the hit and the focus target |
| Track | 40 × 24, fully round; its 1 px border is transparent except when disabled and off |
| Knob | 20 × 20, inset 2, travelling 16. While pressed it stretches to 24 wide, anchored on the side it rests on |
| Busy glyph | 12 px, centred in the knob |
| Focus ring | On the track: 2 px #ededed, offset 2, over a 2 px black gap |
| Label (optional) | 13/18 · 500 · #ededed, 8 before the switch; as a list row's title, 13/18 · 560 · #ffffff |

![The switch at four times size: the 40 by 24 track and its hit, the 20 px knob and its 16 px travel, the pressed knob at 24, sending and focus.](../assets/component-library/captures/switch/anatomy.webp){ .cl-shot width="1200" height="750" loading="lazy" }

| | Fine pointer | Touch on a wide layout | Phone |
|---|---|---|---|
| Visual | 40 × 24 | 40 × 24 | 40 × 24 |
| Hit | 40 × 32 | 44 × 44 | 44 × 44 |
| A row | 62 tall | 62 | 68 |

A row keeps its height whether or not it has a status line. When a line opens, the name rises 10 px inside the row to make room, so no row below it moves.

![Switch rows on the phone sheet with their 44 px touch targets.](../assets/component-library/captures/switch/phone.webp){ .cl-shot .cl-shot--phone width="390" height="844" loading="lazy" }

## States { #states }

| State | Track | Knob |
|---|---|---|
| Off, rest | white 0.10 | #a1a1a1 |
| Off, hover | 0.14 | #a1a1a1 |
| Off, pressed | 0.20, first frame | 24 wide |
| Asked on, sending | stays 0.10, the last confirmed state | at the on side, busy glyph after 200 ms |
| Off, disabled (offline) | 0.03 with a 0.06 edge | #808080 |
| On, rest | #ededed | #0a0a0a |
| On, hover | #ffffff | #0a0a0a |
| On, pressed | #ffffff, first frame | 24 wide |
| Asked off, sending | stays #ededed | at the off side, glyph #ededed |
| On, disabled (offline) | #808080 | #0a0a0a |

A **virtual** switch has an ice track: off at virtual 3, on at #b8d8ff. It is never sending, because nothing is sent. Focus is the neutral ring on every switch: focus is never ice.

![Neutral and virtual switches off and on, in rest, hover, pressed, focus, sending and disabled states.](../assets/component-library/captures/switch/states.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## Behaviour { #behaviour }

**Switch commits immediately.** A click commits when the pointer comes up inside; a press that leaves before release commits nothing. On touch a tap commits and a scroll cancels. The knob does not drag.

| Moment | Knob | Track | Row's status line |
|---|---|---|---|
| Rest | confirmed side | confirmed colour | none |
| Tap | slides to the request at once | unchanged | "Turning on…" in #ededed |
| Still sending after 200 ms | at the request, busy glyph inside | unchanged | unchanged |
| Confirmed | stays | fills and the knob inverts, on the frame the answer arrives | the check draws on, "Confirmed 10:41" in orange, for 8 s |
| Failed (no answer in 4 s) | slides back to the confirmed side | unchanged | alert glyph, "Couldn't turn on" in red, until resolved |
| A tap after a failure | the tap is the retry | | "Turning on…" replaces the failure |
| Undone (Ctrl or ⌘ + Z within 8 s) | slides back | follows its readback | "Restored 10:41" in #ededed, no check, for 4 s |

At rest the row says nothing, because the switch is the state. A modeled fixture's switch changes the model at once, with no glyph, no words and no orange.

| Key | Does |
|---|---|
| Tab | One stop per switch |
| Space | Toggles on key release |
| Enter | Toggles on key press |
| Arrows | Nothing: a switch is not a slider |

<div class="cl-demo" data-demo="switch" role="group" aria-label="Switch demo">
<p class="cl-demo__fallback">With JavaScript on, this demo turns a mocked light on: the knob moves at once and the track fills when the mock confirms.</p>
<p class="cl-demo__note">Mocked: nothing leaves this page</p>
</div>

![One switch row through a send: at rest, the knob moved, the busy glyph, then the filled track and orange receipt.](../assets/component-library/captures/switch/lifecycle.webp){ .cl-shot width="1200" height="600" loading="lazy" }

## Motion { #motion }

| Change | Token | Reduced motion |
|---|---|---|
| Knob travels 16 | `spring.control`, 279 ms | instant |
| Knob stretches to 24 while pressed | `spring.control` | at once, not animated: a press always shows |
| Track colour on press | the first frame | the same |
| Track fills and knob inverts | `fade.quick`, on the frame the answer arrives | the same |
| Busy glyph | after `delay.busy`, in on `fade.quick`; one turn per 800 ms | pulses 0.4 to 1, 1 s each way |
| Knob returns after a failure | `spring.control`, at once | instant |
| Status line opens; the name moves 10 | `spring.control` | instant |
| Receipt check | `spring.confirm`, 368 ms | fades in, drawn |

Snappy's 0.6% overshoot is a tenth of a pixel on a 16 px travel, so it reads as a firm stop rather than a bounce.

## Copy { #copy }

The switch has no words of its own: no "On" or "Off" beside it, because the knob says it.

| Moment | Words | Colour |
|---|---|---|
| Rest | none | |
| Sending | Turning on… · Turning off… | #ededed |
| Confirmed, 8 s | Confirmed 10:41 | orange, with the check |
| Undone, 4 s | Restored 10:41 | #ededed, no check |
| Failed | Couldn't turn on · Couldn't turn off | red, with the alert glyph |
| Failed, but the switch already shows that state | Couldn't confirm on · Couldn't confirm off | red, with the alert glyph |
| A setting saving | Saving… | #ededed |
| A setting that failed | Couldn't save | red |
| Offline | Offline since 10:12 | red, with the offline glyph |

A visible label is for a setting only: sentence case, one to three words, naming what turns on ("Move while lit"). Never "Enable…" or "Turn on…".

## Accessibility { #accessibility }

- Role `switch` with `aria-checked`, rendered as a native button. Its name is the fixture's name plus "power" ("Front left power"), or the setting's label. Never "On" or "Off".
- `aria-checked` is the knob: your latest request. Screen readers say "on" at the tap.
- While its line is open, the switch is described by it. One polite region per panel says the outcome once: "Rear left on, confirmed 10:41." or "Couldn't turn rear left on."
- Offline uses native `disabled`: "Front right power, switch, on, dimmed".
- Knob against track: 6.16:1 off, 16.91:1 on.

## Usage { #usage }

```css
.den-switch { width: 40px; height: 32px; padding: 4px 0; background: none; border: 0; }
.den-switch__track {
  display: block;
  width: var(--den-size-switch-track-width);
  height: var(--den-size-switch-track-height);
  border-radius: var(--den-radius-full);
  background: var(--den-color-fill-active);
  transition: background-color var(--den-motion-fade-quick-duration) var(--den-motion-fade-quick-easing);
}
.den-switch__knob {
  width: var(--den-size-switch-knob);
  height: var(--den-size-switch-knob);
  margin: 2px;
  border-radius: var(--den-radius-full);
  background: var(--den-color-text-muted);
  transition: transform var(--den-motion-spring-control-duration) var(--den-motion-spring-control-easing),
              width var(--den-motion-spring-control-duration) var(--den-motion-spring-control-easing);
}
.den-switch[aria-checked="true"] .den-switch__knob { transform: translateX(16px); }
.den-switch[data-confirmed="on"] .den-switch__track { background: var(--den-color-text-default); }
.den-switch[data-confirmed="on"] .den-switch__knob { background: var(--den-color-surface-panel); }
.den-switch:active .den-switch__knob { width: 24px; }
.den-switch:focus-visible .den-switch__track { outline: 2px solid var(--den-color-focus-ring); outline-offset: 2px; box-shadow: 0 0 0 2px var(--den-color-focus-gap); }
@media (prefers-reduced-motion: reduce) { .den-switch__knob { transition: none; } }
```

## Changes in this revision { #changes }

No changes in this revision. The switch is as published in 2026.12.04, revision 6.
