---
title: Installed Hue bulb
description: "The compact in-scan editor of an installed Hue bulb: select it in place, adjust Brightness and Warmth, and confirm. A local exploration snapshot."
---

# Installed Hue bulb

<p class="cl-lede">An installed Hue bulb, selected in place, with a compact editor for Brightness and Warmth at its socket.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

!!! note "A local exploration snapshot"
    The mounted room on this page is a snapshot of a local exploration, not the released app. The specimens replay local sample data.

![A selected Hue bulb in the room with its compact editor showing Brightness and Warmth.](../assets/component-library/captures/hue-scan-fixture/desktop-editor.webp){ .cl-shot width="1200" height="750" loading="lazy" }

An installed Hue bulb opens at its registered socket. Its small warm glyph, neutral selection ring and unboxed socket name use the installed treatment of [Fixture icons and states](scan-fixture.md). The compact editor and its confirmation belong to the same socket. The specimen starts on 03 Rear right, 40%, 3000 K.

## Anatomy { #anatomy }

| Part | Spec |
|---|---|
| Header | The socket number and name, Geist 13/18, with an 8 px gap |
| Value buttons | Brightness, and Warmth for a bulb with a valid Kelvin range |
| Lower row | The shared [slider](slider.md): a 72 px label, a flexible track and a 48 px right-aligned value, 8 px apart, in Geist 12/16 |
| Gutter | 16 px inline for both rows |
| Focus room | 4 px above and below the lower row in every state |

## States { #states }

| State | Editor |
|---|---|
| Brightness only | A bulb without a Kelvin range shows Brightness alone |
| Warmth available | The bulb is on and its current temperature is known |
| Read-only | Disabled controls |
| Offline or unverified | The socket's existing scan state, no editor values |
| Off | Brightness at zero; raising it turns the bulb on |

## Behaviour { #behaviour }

- **Select.** Tap or click the bulb to select it in place. The header names the socket; Brightness and Warmth open in the second row. Switching fields keeps the editor in the same place above the socket. Done returns to the value buttons.
- **Close.** Click or tap empty scan. In the mounted room, dragging there orbits with the editor open.
- **Adjust in the room.** Press the bulb, draw out to its current level and keep pulling. On touch, hold for 420 ms first. The installed ring, touch zoom and release behaviour apply.
- **Adjust exactly.** Each value button opens the shared slider. The brightness track fills with level; Warmth uses the unfilled scale and the bulb's reported limits (2200–6500 K for socket 03).
- **Keys.** With the slider focused, arrows preview 1 point or 100 K; Page Up and Page Down ten steps. Releasing the key commits once. Escape or losing focus cancels an unfinished edit.
- **Readback.** The scan previews the change while you edit. On confirmation the receipt uses the returned value, and Undo restores the previous setting through the same receiver. In the specimen a request for 3100 K confirms at 3095 K, because the simulated receiver accepts whole reciprocal megakelvins; the visible value and the announcement use that same readback.

![The same editor on the phone, above the selected bulb.](../assets/component-library/captures/hue-scan-fixture/phone-editor.webp){ .cl-shot .cl-shot--phone width="390" height="844" loading="lazy" }

## Motion { #motion }

The editor uses the [slider's](slider.md#motion) motion and the scan's receipt timings: the confirmed check draws on with `spring.confirm`, and the light settles on `fade.light`.

## Copy { #copy }

- The header names the socket: "03 Rear right".
- Values read "40%" and "3000 K"; a confirmed change reads its returned value.
- Receipts and failures use the [status line](status.md#copy) words.

## Accessibility { #accessibility }

- Returning to the summary restores focus to the button that opened the field.
- Touch waits for a tap release or a clear sideways intent on the track before it moves anything.
- The announced outcome is the same readback the screen shows.

## Usage { #usage }

```css
.den-hue-editor { padding: 0 var(--den-space-gutter); background: var(--den-color-surface-glass); backdrop-filter: var(--den-color-surface-glass-blur); border: var(--den-color-surface-glass-edge); border-radius: var(--den-radius-container); }
.den-hue-editor__head { display: flex; gap: var(--den-space-gap-inline); font: var(--den-type-body-font); }
.den-hue-editor__row { display: grid; grid-template-columns: 72px minmax(0, 1fr) 48px; gap: var(--den-space-2); padding-block: var(--den-space-1); }
```

## Changes in this revision { #changes }

- Labelled as a local exploration snapshot.
