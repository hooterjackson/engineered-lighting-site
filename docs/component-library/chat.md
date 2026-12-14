---
title: Chat
description: "The Chat tab: a transcript that scrolls and a composer under it, and nothing else on its layer."
---

# Chat

<p class="cl-lede">A transcript that scrolls and a composer under it, and nothing else on its layer.</p>
<p class="cl-version">Library 2026.12.12 · revision 7</p>

![A chat transcript: your message in a quiet bubble at the right, the reply as plain text at the left.](../assets/component-library/captures/chat/transcript.webp){ .cl-shot width="1200" height="600" loading="lazy" }

Your words sit in a quiet bubble at the right. The home's replies are plain text at the left, the full width, with no name and no bubble, so the two voices are told apart by place, not labels.

| Part | Job |
|---|---|
| Transcript | Holds the conversation and scrolls it |
| Time line | Says when |
| Your message | What you said |
| Reply | What the home said, with links and a status line when it acted |
| Waiting | Says the home is working, with Stop |
| Composer | The [text field's](text-field.md) composer, unchanged |
| Chat menu | Acts on the conversation |

## Anatomy { #anatomy }

| # | Part | Spec |
|---|---|---|
| 1 | Chat menu | A Ghost icon button in the tray's header, 8 px before Close; only while Chat's list shows |
| 2 | Transcript | A scroll area with `role="log"`, padding 16, anchored to the latest message |
| 3 | Edge fade | 24 px over a clipped edge only |
| 4 | Time line | 12/16 · 400 · #a1a1a1, centred; before the first message, and after a gap of 10 minutes or more |
| 5 | Your message | At the right, at most 75% of the column: fill white 0.06 (#191919), radius 12, padding 8 12, 13/18 · 400 · #ededed |
| 6 | Reply | The full width at the left: 13/18 · 400 · #ededed, paragraphs 18 px apart; a streamed line never re-breaks under the reader's eye |
| 7 | Links | Link buttons 4 px under the words, 16 apart, at most three, each naming the card or light it opens |
| 8 | Line | A status line under the words or links |
| 9 | Composer | 24 px under the last message |

In the tray the column is 348 px wide (308 in the narrow tray, 358 on the phone).

![A reply with links under its words and a status line with a receipt.](../assets/component-library/captures/chat/replies.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## States { #states }

| State | Look |
|---|---|
| Your message | #ededed on #191919 |
| Two of yours in a row | 4 px apart, each its own bubble |
| Reply | #ededed on the panel |
| Reply with links | links 4 px under the words |
| A change in the model | the reply alone: nothing is sent, so no Sending, no orange |
| Waiting | nothing for 200 ms; then the busy glyph and "Waiting for a reply…" where the first words will land, with Stop |
| Streaming | the words so far, with Stop |
| Stopped | the words so far, then "Stopped" |
| Cut off | the words so far, "Couldn't finish", Try again |
| Can't reach Victoria | the app-level notice only; Chat shows no line of its own |

![Waiting for a reply with the busy glyph and Stop, then a streamed reply.](../assets/component-library/captures/chat/waiting.webp){ .cl-shot width="1200" height="750" loading="lazy" }

## Behaviour { #behaviour }

- **Sending.** Your message rises from the composer into its slot, and the transcript moves up with it. The composer takes input again at once.
- **Waiting.** If no word has arrived by 200 ms, the waiting line appears with Stop, and stays at least 500 ms.
- **Streaming.** Words appear in runs. What sits above a new line moves up; Stop and the line under it hold still.
- **A reply that acts.** When a reply changes the lights, it names the change once and its status line follows the [status family](status.md#states): "Sending…", then "Confirmed 10:41" with Undo.
- **Links** open the station or fixture they name, in the tray, under a back row.
- **Unread.** A reply that lands while Chat is not showing puts the dot on the Chat tab.
- The draft survives tab changes, details and closing the tray.

## Motion { #motion }

| Change | Token | Reduced motion |
|---|---|---|
| Your message rises into its slot | `spring.control`, fading in on `fade.base` | fades in place |
| A reply grows a line | `spring.control`, one additive step a block | at once |
| Streamed words appear | `fade.quick` per run | the same: opacity is not motion |
| The waiting line | after `delay.busy`, in on `fade.base`; out on `fade.quick` | the same |
| The busy glyph | one turn per 800 ms, only while shown | pulses 0.4 to 1, 1 s each way |
| Stop leaves; links take its place | `fade.quick`, then `spring.control` | heights at once; fades stay |

## Copy { #copy }

| Moment | On screen |
|---|---|
| Empty | a blank transcript and the composer's "Ask your home" |
| Waiting | Waiting for a reply… · Stop |
| Stopped | Stopped |
| Cut off | Couldn't finish · Try again |
| A change | Sending… · Confirmed 10:42 · Undo |
| Time lines | 10:41 · Yesterday 21:12 · Tuesday 21:12 · 2 Dec 21:12 |

No names on the voices, no avatars, no greeting.

## Accessibility { #accessibility }

- The transcript is a log named "Conversation", one tab stop, with live announcements off: one announcer speaks for Chat, so nothing is read twice.
- When Chat is not showing, a new reply is announced once: "New reply in Chat", and the tab is named "Chat, new reply".
- Focus put on Stop while waiting stays on it when the first words arrive.
- Text is only #ffffff, #ededed and #a1a1a1, plus #808080 for disabled menu rows, with orange only in a confirmed line and red only in a fault; the lowest text pair is #a1a1a1 on the panel at 7.66:1. Ice appears nowhere in Chat.

![Chat on the phone sheet with the composer at its foot.](../assets/component-library/captures/chat/phone.webp){ .cl-shot .cl-shot--phone width="390" height="844" loading="lazy" }

## Usage { #usage }

```css
.den-log { display: flex; flex-direction: column; gap: var(--den-space-2); padding: var(--den-space-4); overflow-y: auto; }
.den-msg--you {
  align-self: flex-end;
  max-width: 75%;
  padding: var(--den-space-2) var(--den-space-3);
  border-radius: var(--den-radius-container);
  background: var(--den-color-fill-hover);
  font: var(--den-type-body-font);
  color: var(--den-color-text-default);
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.den-msg--reply { font: var(--den-type-body-font); color: var(--den-color-text-default); white-space: pre-wrap; }
.den-time { align-self: center; font: var(--den-type-meta-font); color: var(--den-color-text-muted); font-variant-numeric: tabular-nums; }
```

## Changes in this revision { #changes }

- The command list's help is organised into eight groups.
- The seated reader in the specimens takes the phone's new body, which is still drawn paler than on the desktop, with orange flecks.
