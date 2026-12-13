---
title: Device, setup and aim blocks
description: "The evidence inside a fixture's detail: what is in the socket, how a new bulb is set up, and where a spot is aimed."
---

# Device, setup and aim blocks

<p class="cl-lede">The evidence inside a fixture's detail, and the few actions that go with it.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![The Device block: model, verified date, supported channels, an id with Copy, Identify and Replace device.](../assets/component-library/captures/device-blocks/device.webp){ .cl-shot width="1200" height="750" loading="lazy" }

A fixture's detail is one level down from its row, so it may hold evidence. Three blocks hold it:

| Block | Job | Where |
|---|---|---|
| Device | What is in the socket, what it verifiably does, its ids; Identify; Replace device | the last section of an installed fixture's detail |
| Setup | Confirms where a new device is before Victoria controls it | the first block of a new device's detail |
| Aim | Aims an installed spot at a named target, or stops it | after the channels of an installed EL-1 spot head |

## Anatomy { #anatomy }

**The shared shell.** Each block is a section labelled by its heading, on the panel, with a 0.06 hairline above it and 16 px insets. Blocks never carry a fill, an edge or a card, so a detail reads as one column broken into parts. Headings are 15/20 · 560 · #ffffff.

**Device block.**

| Part | Spec |
|---|---|
| Heading | Device |
| Facts | The [key-value grid](rows.md#anatomy); every row the Copy button's height, 32 px (44 on the phone), a 40 px pitch |
| Model | The product: "Philips Hue White Ambiance" |
| Supports | One verified channel a line, with its range: "Brightness 1–100%", "Warmth 2200–6500 K" |
| Not verified | Channels the device claims but has not shown |
| Entity | Each id with a Copy button, icon only |
| Actions | Identify and Replace device, Secondary |

**Aim block** (an installed EL-1 spot head). A head with "Aim" and Stop; then the targets, a [segmented control](segmented.md) named "Aim 03 at": Sofa, Table, Desk, Floor; then its status slot.

## States { #states }

**Device block.**

| State | What shows |
|---|---|
| Verified | Model, Verified, Supports, Entity; Identify, Replace device |
| Offline | Identify stays where it is, unavailable but focusable, so nothing moves; Replace device stays |
| New device | Model and Entity only; Verified and Supports wait for setup |
| Waiting for operator approval | after the second check of setup, until an operator approves |

**Setup steps.**

| Step | Heading | Actions |
|---|---|---|
| Waiting | Waiting for the rear left bulb · "Fit it and switch it on." | none |
| Found | Set up the new bulb · "It blinks so you can confirm where it is." | Identify socket 04 (Primary) |
| Asking | Is the rear left light blinking? | Yes, it's blinking (Primary) · No, another light · Cancel |
| Checking | Checking rear left · "Reading it back…" | none |
| Verify | the second check | |
| Approval | Waiting for operator approval | none |

While the question stands, the bulb keeps blinking: Victoria re-sends the identify cycle until you answer or cancel, so you are only ever asked about a light that is blinking.

![The setup steps: waiting for a bulb, found, asking if it is blinking, and checking.](../assets/component-library/captures/device-blocks/setup.webp){ .cl-shot width="1200" height="600" loading="lazy" }

## Behaviour { #behaviour }

- **Identify** is an action, not a toggle: it goes busy until the bridge accepts the command, then the line says "Flashing rear right".
- **Copy** copies an id. On success its icon turns to a check that draws itself on, held 2.5 s, and "Copied" is announced. If the copy is refused, the id's text is selected so the next copy works, and "Couldn't copy" shows under the row.
- **Replace device** cannot be undone, so it never acts on its first press: it opens a confirmation with Cancel focused first. It is a neutral Secondary, never red.
- **Aim.** A target chosen sends to the fixture: the group goes busy and the line names it ("Aiming at the sofa…"); confirmed, "Confirmed 10:41" with Undo, which re-aims at the last target. **Stop** halts the head where it is and turns the spot off; Down keeps its level.

![The Aim block of an installed EL-1 spot head: targets Sofa, Table, Desk and Floor with Stop.](../assets/component-library/captures/device-blocks/aim.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## Motion { #motion }

| Change | Token | Reduced motion |
|---|---|---|
| A block arrives, leaves or changes step | old words out on `fade.quick`; height on `spring.reveal`; new words in on `fade.base` | height at once; fades stay |
| A status line opens or closes | `spring.control` | at once; words fade |
| The bulb's mark pulses while it blinks | opacity 0.4 to 1, 1 s each way | the same: opacity is not motion |
| Copy's icon to a check | `fade.quick`, then `spring.confirm` | the check fades in, drawn |

## Copy { #copy }

| Block | Words |
|---|---|
| Device | Device · Model · Verified · Supports · Not verified · Entity |
| Identify | Identify · Flashing rear right · Couldn't flash rear right · Try again |
| Replace | Replace device · "Victoria forgets this bulb." · "Socket 04 keeps its name and place." · Cancel · Replace |
| Setup | Waiting for the rear left bulb · Set up the new bulb · Identify socket 04 · Is the rear left light blinking? · Checking rear left |
| Aim | Aim · Stop · Sofa · Table · Desk · Floor |

## Accessibility { #accessibility }

- Each block is a region named by its heading.
- Copy is named "Copy entity id" and described by its own id, so a list of ids reads distinctly.
- An unavailable Identify keeps its tab stop with `aria-disabled`.
- Setup's question is announced when it appears: "Is the rear left light blinking?"

## Usage { #usage }

```css
.den-block { padding: var(--den-space-4); border-top: 1px solid var(--den-color-line-subtle); }
.den-block h3 { margin: 0; font: var(--den-type-heading-font); letter-spacing: var(--den-type-heading-tracking); color: var(--den-color-text-strong); text-wrap: balance; }
.den-block__facts { display: grid; grid-template-columns: 96px minmax(0, 1fr) auto; column-gap: var(--den-space-4); align-items: center; }
.den-block__facts > * { min-height: var(--den-size-control-default-desktop); display: flex; align-items: center; }
@media (max-width: 759px) { .den-block__facts > * { min-height: var(--den-size-control-default-phone); } }
```

## Changes in this revision { #changes }

- The setup story's Verify step, and the "Waiting for operator approval" state after it.
