# Infer: "Typed 6 times" (beat sheet)

30 s pitch film for Infer (infer.so). 16:9, 1920x1080, **30 fps, frames 0 to 899 (900 frames)**. No narrator; it works muted. All copy is on-screen type plus UI rebuilt from infer.so.

Frame ranges are `from` inclusive and `to` exclusive, as in cinetic's `examples/launch/edit.json`. Seconds are `frame / 30`.

> **Frame rate change.** The brief first asked for 60 fps. The coordinator then switched the film to 30 fps to match the cinetic kit. Every frame here is at 30 fps: the 60 fps draft numbers were halved, then snapped to the 30 fps music grid (100 BPM = 18 frames a beat, 72 a bar, bar 1 at f222). No 60 fps numbers remain in this file or in `beats.json`.

**The film in one sentence.** Dana said her VIN once and, with Infer off, the agency typed it six times while she waited on hold, **until** Infer took the call; **then** her one sentence filled every screen at once, even one with no API, **so** the follow-up set itself and the producer had nothing to do.

---

## Story (cinetic's five lines)

1. **Who.** Dana Whitfield, who just bought a 2024 RAV4, and the service team at Hartwell Insurance (the site's fictional agency).
2. **Want and cost.** Dana wants the car on her policy. She says the VIN once. With Infer off, the team types it into the policy, the carrier portal (twice), the activity log and an email, then writes it on a sticky note, all while Dana waits on hold. One picture escalates: the pile of screens grows and the hold timer climbs.
3. **Turn (f222, 7.4 s, 24.7 % of the film).** The hold timer rewinds to 00:00 and the same pill flips from `Infer · off` to `Infer · live`. Infer takes the call.
4. **Steps.**
   - Her sentence becomes the record: the words lift into the fields, and "me" becomes "Dana".
   - The record fills all five screens at once.
   - On the portal with no API, Infer works the screen and submits.
   - The task list ticks itself off. When the follow-up is set, the sticky note falls off.
5. **Payoff.**
   - Dana's ID card goes out by email and text.
   - The producer has "Nothing to do."
   - The fallen sticky note turns up lying on the website page and becomes the "See it work" button.

**One artefact.** Dana's one request (her VIN and her sentence) is followed through the call, the record, Applied Epic, the carrier portal, Outlook, the task list and the Return card.

**Concept: before and after** (cinetic concept 8), told through one sentence (concept 6). Chosen because the brief's core fact is "structured data, not a transcript to re-key", and re-keying is naturally a before and after. **Rejected:** a conversation built on hold music (`options.md`, concept 2), and one task with a desk fold (concept 3).

## Devices

- **Signature: the digits "4471"** (the VIN ending, from the site). They return seven times, each by a different move:
  - in Dana's bubble (f17);
  - typed by hand into five screens (f73–141);
  - on the sticky note (f154);
  - lifted into the VIN field (f318);
  - landing in five screens at once (f366);
  - on Dana's ID card (f550);
  - in the sticky note's slot, sliding out to make way for the button label (f834).
- **Opening: the hero and the cost.** At frame 0 the site's call card is ringing, with the grey pill `Infer · off`, so the product is named and recognisable within 2 s. Dana says the VIN, then the cost piles up.
- **Text arrivals** (none used more than twice):
  - word cut-on: line 1, and the deadpan "Nothing to do.";
  - push-replace, with a counter swapped in place: line 2;
  - focus pull: line 3;
  - build-up from a card edge: line 4;
  - odometer roll: the proof figure;
  - masked rise: the claim (its only use).
- **Type treatment: a value swapped in place on a fixed baseline.** Four instances: "Typed 2 → 6 times", "me → Dana", "0 → 27%", and "4471" giving way to "See it work".
- **Spectacle** (b10, f350–421, 2.37 s): one sentence's values fan out to five screens and all land on f366. 10 endpoints, and the smallest label is at least 28 px at the widest zoom.
- **Macro moments:** the carrier portal with no API (b11–b12) and the Producer row (b14–b15).
- **Integrations:** Dana's record followed through the systems the site names for this workflow (Applied Epic, Carrier portal, Outlook), drawn the way the site draws them: labelled screens, with no third-party logos or product chrome.
- **Lockup:** grows out of the sticky note, which is already on screen when the page appears. It becomes the site's "See it work" button under the claim, with the Infer logo above and `infer.so` below. Every lockup element arrives inside the last 75 frames (2.5 s).
- **Poster frame: f372.** The five cream screens on the aubergine panel each show a peach-marked "…4471" around the record card. The sticky note is still on the Activity screen, and "Once is enough" is building in beneath.

## World (tokens from infer.so's CSS)

**Grounds** change only at story turns:
- beige `#efeae8`: the agency desk (b01–b05);
- aubergine panel `#34252f`: Infer's stage, the site's scene panels (b06–b16);
- cream page `#fdfbf9`: the website itself (b17–b18).

**Cards.** Cream `#fdfbf9`, radius 14 px, shadow `0 16px 56px rgba(0,0,0,.22)` (the site's `0 8px 28px` at 2x). Row fill `#f6f1ef`, rules `#e4dbd7`.

**Colour.**
- Ink `#2b1e28`, body text `#4c3742`, muted `#72656a`.
- Accent peach `#ffb597`, at most a tenth of the frame: markers, the active tab, the live pill, the sticky note and the button.
- Teal `#0b2b2e` is used for the logo only.

**Type.**

| Face | Used for | Size |
|---|---|---|
| Source Serif 4, weight 400 (the site's H1 face) | Framing lines | 72 px |
| | Claim | 84 px |
| | Card titles | 40 px |
| | Proof counter | 160 px |
| Instrument Sans 400/500 | UI values | 32 px or more after camera zoom |
| DM Mono 400/500 | System labels, chips, timers (tabular figures), the button | 28 px or more after camera zoom |

All text is in sentence case. UI labels keep the site's wording, but not its CSS uppercase. Framing copy is one centred line with no full stop and no eyebrow above it.

**Motion.**
- Arrivals use the site's spring curve, `cubic-bezier(.2,.8,.2,1)`: fast in, long settle.
- Zooms change scale by a constant ratio per frame (log zooms).
- Nothing linear, no cross-fades, no empty frames, no screen shake or flash.
- Nothing is fully still before f870.

**Light.** One soft key light from the top, so card shadows fall downward. Every beat has two planes moving at different rates.

---

## Beat table

Each beat is one new idea, every 0.8–2.2 s, with three exceptions (marked †):
- b06 is a 20-frame transition beat, the turn;
- b16 and b17 are reading holds, which have to last at least words ÷ 3 + 0.5 s;
- b18 is the lockup, the film's only rest.

Shots carry a composition tag, and no two neighbouring shots share one.

| Beat | Shot · composition | Frames (s) | On-screen text | Reading window, f (got/needs) | UI on screen (site element it imitates) | Camera | Transition into next beat (what carries across) | SFX (frame: role) |
|---|---|---|---|---|---|---|---|---|
| **b01 The call** | S1 · full-ui | 0–40 (0.00–1.33) | Pill `Infer · off`, eyebrow `Inbound call · voice`, title `Dana Whitfield`, timer `00:00`<br>Bubble (label `Dana`): "VIN ending 4471" | pill 0–202 (202/35)<br>bubble 17–63 (46/45) | Hero call card on the beige desk. Site parts: `.s1-call` (mono eyebrow and serif title), grey `.pill-s` status pill, timer, `.wave` bars, `.tx` transcript. | Locked; log push 1.00 → 1.04 | Continuous: the line arrives over the same card | 0: ring · 8: click |
| **b02 Said once** | S1 · full-ui | 40–70 (1.33–2.33) | **Dana said it once** | 40–101 (61/55) | Same card | Push continues; at f63–75 the card shrinks to 0.42 into the top-right corner and its timer row reads `On hold` | **Carry the subject:** the call card, still about a fifth of the frame tall, goes to the corner, while the line is still being read. Screen 1 lands under it at f70. | 66: music:hold-start |
| **b03 Typed** | S2 · stack | 70–101 (2.33–3.37) | `Applied Epic · Policy AU-88213`, then `Carrier portal · Vehicle add`; "4471" typed into each VIN field | (evidence) | Two system "screens" in the site's `.screen` style: a cream card, a mono label and labelled fields | Drift up-left 1 px/f | Continuous (same shot) | keys 75, 79, 96, 100 |
| **b04 Typed again** | S2 · stack | 101–151 (3.37–5.03) | **Typed 2 times** → 3 → 4 → 5<br>`Carrier portal · Lienholder`, `Applied Epic · Activity`, `Outlook · To Dana Whitfield`<br>Corner card: `On hold`, timer 00:09 → 06:41 | 104–202 (98/45); only the digit changes | Screens piling up at slight angles; corner call card | Drift; pile creeps 1.00 → 1.03 | Continuous (same shot) | keys 113, 117, 127, 139 |
| **b05 Six** | S3 · macro | 151–202 (5.03–6.73) | Sticky note: "Follow up · 4471"<br>**Typed 6 times**<br>Corner: `On hold 06:47` | note 156–202 (46/45)<br>"6" 161–202 (41/25) | Peach sticky note stuck to the Activity screen; the counter line | Log nudge 1.00 → 1.10 toward the note | Into **the rewind** (b06). The hold music stops dead at f200. | 154: paper · 200: music:hold-stop |
| **b06 Rewind** † | S4 · ground (the turn) | 202–222 (6.73–7.40) | Timer rolling back 06:47 → 00:00 | n/a | The corner call card returning to its exact b01 pose | Card log scale 0.42 → 1.0 | **Carry the subject, place changes:** the call card returns while the aubergine panel spreads out from its shadow and covers the frame by f220. Beige desk → Infer's stage. | (silence) |
| **b07 Infer takes the call** | S5 · full-ui | 222–280 (7.40–9.33) | Pill flips to peach **`Infer · live`**, timer `00:00`<br>**Infer takes the call**<br>Tabs `Engage · Execute · Return` (Engage active) | pill 224–350 (126/35)<br>line 231–286 (55/55) | Same call card, now on the site's aubergine scene panel; peach `.pill-s`; the site's `.tab` row | Locked; push 1.00 → 1.03 | Continuous: the line wipes out at f280–286 as Dana's bubble rises into the same card | 222: music:in (bar 1) |
| **b08 Dana's sentence** | S6 · split | 280–306 (9.33–10.20) | Dana's bubble, verbatim from the site: "A 2024 RAV4, VIN ending 4471. Mostly me, and the loan is with Harbor Lending."<br>Peach markers under "2024 RAV4", "4471", "me", "Harbor Lending" | (evidence; the four marked values carry it) | Call card and intake card side by side, the site's scene 1 layout (`.s1-call` + `.s1-intake`). The record card enters from the right at f294. | Pan right 8% (f294–310); ground parallax 0.6 | **The word still being read:** the marked words lift out of the line | — |
| **b09 Into the record** | S6 · split | 306–350 (10.20–11.67) | Record card `Vehicle add`:<br>Caller · Verified<br>Vehicle · 2024 RAV4<br>VIN · …4471<br>Driver · me → **Dana**<br>Lienholder · Harbor Lending<br>Effective · Today | me → Dana 326–365 (39/25) | Intake card fields being filled | Locked after the pan | **Camera out of the object:** the record card holds the centre while the camera pulls back | 326: tick |
| **b10 Once is enough** (spectacle) | S7 · quantity | 350–421 (11.67–14.03) | All five screens fill at once<br>**Once is enough**<br>Tab: Execute | 376–421 (45/45) | Record card centred; the five screens upright in a ring around it; the sticky note still on the Activity screen | Log pull-back 1.0 → 0.56 (f350–365), the film's one scale jump | **Camera into the object:** a push into `Carrier portal · Vehicle add` that pushes the line out of frame | 366: hit + music:lift (bar 3) |
| **b11 No API** | S8 · macro | 421–456 (14.03–15.20) | "No API · working the screen"<br>Pill cursor `Infer` | 433–498 (65/65) | The site's `.noapi` line; the site's pill cursor (`.cursor-in`); a focus ring stepping through fields | Log push 0.56 → 1.8 (f421–436), then drift 0.5 px/f | **Cause and effect:** the cursor's press on "Submit vehicle add" | — |
| **b12 Submitted** | S8 · macro | 456–495 (15.20–16.50) | "Submit vehicle add" → **"Submitted"** | 458–495 (37/25) | Button state flip | Drift | **Match on shape:** in a pull-back, the five screens shrink into the task card's rows | 456: click |
| **b13 Checked** | S9 · full-ui | 495–536 (16.50–17.87) | `Policy AU-88213 · change request`<br>"Add a 2024 RAV4 and its lienholder for Dana Whitfield"<br>✓ "Open the auto policy in Applied Epic"<br>✓ "Submit the vehicle add in the carrier portal"<br>✓ "Log the request and set the follow-up in Applied Epic"<br>Chips: Applied Epic · Carrier portal · Outlook | (evidence; the ticks carry it) | Execute task card: `.s2-task`, `.todo` rows in their done state (filled aubergine circle, cream check), `.chips` | Log pull-back 1.8 → 1.0 (f495–507); creep | **Cause and effect:** the task card lifts out of the top as the Return card rises into the same place (f536–546). The sticky note has peeled off and fallen out of frame. | 500: swish · 510: tick · 518: tick · 523: paper |
| **b14 Nothing to do** | S10 · macro | 536–582 (17.87–19.40) | `Service confirmation · Dana Whitfield`<br>Endorsement · "Returned by the carrier, effective today"<br>ID cards · "New card sent to Dana by email and text" (thumbnail "2024 RAV4 · …4471")<br>Agency record · "Request, paperwork, and call logged in Applied Epic"<br>Producer · **Nothing to do.**<br>Tab: Return | 564–636 (72/45) | Return card (`.s3-hand` label and value rows) | Travels down the card, log push 1.0 → 2.4 (f546–562) | Continuous: same macro | 546: done · 562: music:drop |
| **b15 Notified** | S10 · macro | 582–636 (19.40–21.20) | *Notified for awareness.* | 585–636 (51/45) | Producer row | Creep 2.40 → 2.46 | **Hard cut on the beat at f636** as the full bed returns. Nothing is carried; this is the only hard cut. | 582: music:pad-in |
| **b16 Proof** † | S11 · full-ui | 636–726 (21.20–24.20) | **SG Benefit Providers cut fronter costs by**<br>**27%** (rolls 0 → 27) | 647–732 (85/85) | The Return scene's stat card (`.s3-stat`: serif paragraph plus serif counter, like the site's "Where the time goes … 0 %") | Locked; push 1.00 → 1.04 | **Camera out of the object:** a pull-back until the panel is a rounded block on the cream page, which slides away (f726–738). This shows the fallen sticky note lying on the page. | 636: music:return |
| **b17 Claim** † | S12 · statement | 726–816 (24.20–27.20) | **From first request to finished**<br>(the sticky note "Follow up · 4471" lies at the lower right) | 740–900 (160/65) | The site's hero H1 (`.h1`) on the cream page | Creep 1.00 → 1.03 | **Match on shape, the lockup grows from an object on screen:** the sticky note lifts off the page at f816 | 726: music:thin |
| **b18 See it work** † | S12 · lockup | 816–900 (27.20–30.00) | Sticky note → button **See it work**<br>Infer logo<br>`infer.so` | button 852–900 (48/45)<br>URL 868–900 (32/25) | The site's `.btn`: peach pill, aubergine dot, mono label; the site's logo | Creep continues to the last frame | Ends on the lockup; music only | 870: music:final-hit |

**Shot compositions, in order:** full-ui, stack, macro, ground, full-ui, split, quantity, macro, full-ui, macro, full-ui, statement. No two neighbours share a tag, and seven different tags are used.

---

## Frame events (30 fps)

### b01–b02 · S1, the call (f0–70)

- **f0.** Beige ground. The call card (cream, about 760 x 430 px) is centred at (50%, 58%). It shows the eyebrow `Inbound call · voice`, the title `Dana Whitfield`, a grey `Infer · off` pill and the timer `00:00`.
  - A peach pulse ring is already moving round the avatar dot, and the waveform bars are breathing, so frame 0 is already in motion.
  - The product name is legible from frame 0.
- **f0–7.** Ring.
- **f8.** Answered: the timer starts and the waveform goes live.
- **f9, 12, 15.** The bubble's words cut on: "VIN", "ending", "4471". Readable from f17.
- **f18–22.** A peach marker sweeps under "4471".
- **f28, 31, 34, 37.** **Dana said it once** cuts on word by word at (50%, 22%), serif 72 px in ink. Readable from f40.
- **f63–75.** The card shrinks (log scale 1.0 → 0.42) into the top-right corner at (84%, 18%). Its timer row now reads `On hold`. The line stays where it is.

### b03–b05 · S2–S3, the pile and the sticky note (f70–202)

- **Screens land** at f70 (S1 `Applied Epic · Policy AU-88213`), f91 (S2 `Carrier portal · Vehicle add`), f109 (S3 `Carrier portal · Lienholder`), f124 (S4 `Applied Epic · Activity`) and f136 (S5 `Outlook · To Dana Whitfield`).
  - The gaps shrink: 21, 18, 15, 12 frames.
  - Each screen is about 620 x 300 px, tilted −3° to +3°, and offset 40–60 px from the last, building a pile at (50%, 60%).
- **Typing.** A caret types into each VIN field at about 16 characters a second:

  | Screen | Frames | What is typed |
  |---|---|---|
  | S1 | 73–81 | "4471" |
  | S2 | 94–101 | "4471" |
  | S3 | 111–118 | "4471" |
  | S4 | 125–129 | "71" (the "44" is already there) |
  | S5 | 137–141 | "71" (the "44" is already there) |

  On S4 and S5 the prefix is shown pre-typed rather than speeding up the typing, as the kit asks.
- **f101.** **Typed 2 times** pushes the first line out, on the same baseline and inside a mask. Readable from f104.
- **Digit swaps.** The count changes in a fixed slot, rolling whole digits over 3 frames: "3" at f118, "4" at f129, "5" at f141.
- **Corner timer.** Runs fast from 00:09 to 06:41 in whole digits (f75–151). It reads 06:47 by f200.
- **f151–154.** The peach sticky note (230 x 230 px, tilted −4°, with a soft curl shadow) drops onto S4's top-right corner. Its text, "Follow up · 4471" in Instrument Sans 500 at 40 px, is readable from f156.
- **f154–180.** The camera nudges toward the note.
- **f161.** "5" becomes **6**, seven frames after the note lands. That gap is the punch.
- **f200.** The hold music stops dead.

### b06 · S4, the rewind and the turn (f202–222), in silence

- The corner timer rolls back from 06:47 to 00:00 in whole digits, speeding up as it goes.
- In reverse order (S5 first), each screen's "4471" deletes right to left and the screen flies back out the way it came. There is motion blur on the fast frames.
- The sticky note leaves stuck to S4.
- Line 2 is wiped by the returning card.
- The call card flies back to its exact b01 position and size and seats at f220.
- As the card grows through the centre, the aubergine panel spreads from its shadow and covers the frame edge to edge by f220.

### b07 · S5 (f222–280)

- **f222 (bar 1).** The same pill flips from grey `Infer · off` to peach `Infer · live`; this is the one precise difference from b01. The timer restarts at `00:00` and the waveform goes live. The agency side's transcript label now reads `Infer`. The bed enters.
- **f226–231.** **Infer takes the call** focus-pulls in (6 px blur to sharp over 5 frames) at (50%, 20%), cream on aubergine. Readable from f231.
- **f230.** The site's tab row appears at the panel's top left, with Engage active (peach, with its dot).

### b08–b09 · S6 (f280–350)

- **f280–284.** Dana's full bubble rises into the transcript list.
- **f288, 292, 296, 300.** Peach markers sweep under the four values.
- **f294 (bar 2).** The record card slides in from the right and the camera pans right 8%. Its eyebrow is `Vehicle add`. "Caller · Verified" fills at f302.
- **f306–324.** The four marked phrases lift out of the bubble, keeping their glyphs and growing from 30 to 36 px, and arc into their fields:
  - "2024 RAV4" lands at f315;
  - "4471" lands at f318, shown as "…4471";
  - "me" lands at f321 and rolls to **Dana** over f321–326;
  - "Harbor Lending" lands at f324.
- **f330.** "Effective · Today" fills itself.

### b10 · S7, the spectacle (f350–421)

- **f350–365.** Log pull-back from 1.0 to 0.56. The call card slides off left.
- **The five screens return**, coming back in from the edges they left by during the rewind. They settle upright at S1 (22%, 28%), S2 (50%, 18%), S3 (78%, 28%), S4 (22%, 72%) and S5 (78%, 72%). The record card stays at (50%, 52%), and the sticky note is still on S4.
- **f352.** The tab switches to Execute.
- **f356–359.** Ten arcs launch from the record card, longest first.
- **All ten values seat on f366 (bar 3):**
  - S1: Vehicle, VIN, Driver
  - S2: Vehicle, VIN, Driver
  - S3: VIN, Lienholder
  - S4: Note "Vehicle add · …4471"
  - S5: Subject "2024 RAV4 · …4471"
- **f366–370.** Every "…4471" takes a peach marker. Only the text is highlighted; there is no screen flash.
- **f372.** **Once is enough** builds up out of the record card's lower edge at (50%, 88%). Readable from f376. **Poster frame: f372.**

### b11–b12 · S8, the no-API macro (f421–495)

- **f421–436.** Log push into S2, from 0.56 to 1.8.
- **f430–434.** "No API · working the screen" settles at the top of S2 (DM Mono 500, sentence case, muted, 30 px). Readable from f433.
- **f438 (bar 4).** The site's pill cursor, labelled `Infer`, arcs in from the bottom right.
- **f444, 448, 451.** A focus ring steps through Vehicle, VIN and Driver.
- **f454.** The cursor reaches "Submit vehicle add".
- **f456.** The cursor presses (3 px dip).
- **f458.** The button reads **Submitted**, with a check.

### b13 · S9, the task list (f495–536)

- **f495–507.** Log pull-back from 1.8 to 1.0. The screens collapse into the task card's rows:
  - S1 becomes row 1;
  - S2 and S3 become row 2;
  - S4, still carrying the sticky note, becomes row 3;
  - S5 becomes the chips row.
- **Ticks** at f510 (bar 5), f515 and f518.
- **f518–533.** On row 3's tick ("set the follow-up"), the sticky note peels from its top corner, flips once and drops out the bottom of the frame.
- **f536–546.** The task card lifts out of the top as the Return card rises into the same place.

### b14–b15 · S10, the joke (f536–636)

- **f546.** The Return card seats. The tab switched to Return at f544.
- **Rows** appear at f546 (Endorsement), f550 (ID cards, with the thumbnail "2024 RAV4 · …4471"), f552 (Agency record) and f554 (Producer, value still empty).
- **f546–562.** The camera travels down the card and pushes in from 1.0 to 2.4, passing the ID thumbnail on the way.
- **f562.** The bed drops out.
- **f564 (beat).** **Nothing to do.** cuts on, deadpan, with no motion on the words.
- **f582 (bar 6).** *Notified for awareness.* cuts on beneath it in muted ink, and the pad returns.

### b16 · S11, the proof (f636–726)

- **f636, hard cut.** The stat card is already in place on the aubergine panel. It reads "SG Benefit Providers cut fronter costs by", with the counter underneath (Source Serif 4, 160 px, tabular figures).
- **f637–646.** The counter rolls from 0 to **27%**. It moves in whole, sharp digits and slows as it lands.
- **Readable from f647.** It stays readable through the first 6 frames of the pull-back, to f732.

### b17–b18 · S12, the close (f726–900)

- **f726–738.** The panel becomes a rounded block on the cream page and slides down out of frame. Lying on the page at the lower right (78%, 80%, tilted −12°) is the sticky note that fell off in b13.
- **f733–740.** **From first request to finished** rises into the H1 position at (50%, 46%), Source Serif 4 400 at 84 px. Readable from f740 to the end.
- **f798 (bar 9).** One corner of the sticky note lifts slightly, a small anticipation.
- **f816 (beat).** The note lifts off the page.
- **f816–834.** It slides to (50%, 66%) under the claim, on a path clear of the claim's ink, and its tilt settles to 0°.
- **f825–852.** It becomes the site's button:
  - the square stretches into the peach pill;
  - "4471" slides up out of the label slot as **See it work** slides in (DM Mono 500, sentence case);
  - the aubergine dot appears at the left.

  The button seats at f852.
- **f834–846.** The Infer logo (teal mark and wordmark, about 64 px tall) settles at (50%, 20%).
- **f852–868.** `infer.so` types on under the button (DM Mono, muted, 36 px, about 15 characters a second).
- **f870 (bar 10).** The final clean music hit. The lockup creeps 1.00 → 1.03 to the last frame, and the music rings out by about f892.

**Lockup and claim timing**
- Every lockup element (button, logo, URL) arrives from f825 on, which is the last 75 frames (2.5 s).
- The claim and lockup together run f726–900: 174 frames, inside the kit's limit of a fifth of the film (180 frames).

---

## Reading windows

**Rule used.** A phrase that carries the story stays fully visible and unobstructed for at least **words ÷ 3 s + 0.5 s**. This is cinetic's reading hold (`film-grammar.md` section 4.2, and the claim rule in `cinetic/SKILL.md`). It is the slow end of the brief's "3 to 4 words a second, plus a beat to notice".

At 30 fps that comes to:

| Words | Frames needed |
|---|---|
| 1 | 25 |
| 2 | 35 |
| 3 | 45 |
| 4 | 55 |
| 5 | 65 |
| 6 | 75 |
| 7 | 85 |

**How windows are counted**
- A window runs from the first frame the whole phrase is readable to the last unobstructed frame, end exclusive. This matches cinetic's `readable` / `read_until`.
- If only the end of an already-read phrase changes (the counter, "me → Dana", "Notified for awareness."), only the new words count. Cinetic's reasoning: "the reader keeps the beginning".
- A number counts as one word. The "·" separator is not a word.
- Evidence text gets no window: screen labels, field names, checklist rows, chips, tabs, timers, and Dana's full sentence (its four marked values carry it). None of these ever carries the story alone.

| Phrase | Words | Needs | Readable from | Until | Got | OK |
|---|---|---|---|---|---|---|
| Infer · off | 2 | 35 | 0 | 202 | 202 | yes |
| VIN ending 4471 | 3 | 45 | 17 | 63 | 46 | yes |
| Dana said it once | 4 | 55 | 40 | 101 | 61 | yes |
| Typed 2 times (then 3, 4, 5) | 3 | 45 | 104 | 202 | 98 | yes |
| Follow up · 4471 | 3 | 45 | 156 | 202 | 46 | yes |
| "6" in Typed 6 times | 1 new | 25 | 161 | 202 | 41 | yes |
| Infer · live | 2 | 35 | 224 | 350 | 126 | yes |
| Infer takes the call | 4 | 55 | 231 | 286 | 55 | yes |
| me → Dana | 1 new | 25 | 326 | 365 | 39 | yes |
| Once is enough | 3 | 45 | 376 | 421 | 45 | yes |
| No API · working the screen | 5 | 65 | 433 | 498 | 65 | yes |
| Submitted | 1 | 25 | 458 | 495 | 37 | yes |
| Nothing to do. | 3 | 45 | 564 | 636 | 72 | yes |
| Notified for awareness. | 3 new | 45 | 585 | 636 | 51 | yes |
| SG Benefit Providers cut fronter costs by 27% | 7 | 85 | 647 | 732 | 85 | yes |
| From first request to finished | 5 | 65 | 740 | 900 | 160 | yes |
| See it work | 3 | 45 | 852 | 900 | 48 | yes |
| infer.so | 1 | 25 | 868 | 900 | 32 | yes |

**Word counts**
- Framing lines run 2 to 5 words each.
- The proof is 7 words because it is quoted exactly and attributed. It sits as a two-line stat card with its own window.
- Story text adds up to about 45 words in 30 s, roughly 1.5 words a second.

**Muted test.** A viewer with the sound off should be able to repeat:
- With Infer off, Dana's VIN was typed six times, sticky note included.
- Infer took the call, and her words filled every screen at once, even one with no API.
- The work was checked off, and the producer had nothing to do.
- SG Benefit Providers cut fronter costs by 27%.
- Infer: from first request to finished. See it work.

---

## Join test

| Frame | Last subject of A | First subject of B | What is carried | Class | On a beat? |
|---|---|---|---|---|---|
| 63–75 | Call card with Dana's VIN | Card in the corner, screen 1 landing | The call card (shrunk to 0.42, about a fifth of the frame tall) and the line still being read | Carry the subject, plus the word still being read | No (act 1 runs on the diegetic hold music) |
| 151 | The pile, "Typed 5 times" | The sticky note lands on the pile | Same shot: the pile and the line | Continuous, no cut | n/a |
| 202–222 | Card in the corner, `On hold 06:47`, pill `Infer · off` | Card at b01's exact pose, pill `Infer · live` | The call card itself, rewound to its b01 pose; only the pill differs | Carry the subject while the place changes under it. Beige desk to aubergine stage; **reason: the turn.** | Lands f222, bar 1 |
| 280–324 | Dana's sentence | The record card | Her four values: the words lift out of the line and become the fields | The word still being read (key words lift into the next object) | Card arrives f294, bar 2 |
| 350–366 | The filled record card | The record card at the centre of five screens | The record card holds the centre through a log pull-back | Camera out of the object (the scale jump) | Values seat f366, bar 3 |
| 421–436 | Five filled screens | The carrier portal in macro | `Carrier portal · Vehicle add` grows to fill the frame | Camera into the object | Cursor enters f438, bar 4 |
| 495–507 | Portal reading "Submitted" | Task card with three rows | The screens' rectangles shrink into the card's rows, same width, same order | Match on shape | First tick f510, bar 5 |
| 536–546 | Task card, all ticked | Return card | Submitted becomes returned: the old card leaves the top as the new one rises | Cause and effect | Seats f546, beat |
| 636 | Producer row, "Nothing to do." | Proof card, counter rolling | Nothing. Both sides are moving: A creeping, B rolling | Hard cut on a music event (the bed's full return). The film's only hard cut. | f636, beat |
| 726–738 | Proof card on the aubergine panel | Website page with the claim and the sticky note | The panel, pulled back until it is a block on the page, then slid away | Camera out of the object, plus a ground change. Aubergine to cream; **reason: the call to action lives on the website.** | f726, bar 8 |
| 816–852 | The sticky note lying on the page | The "See it work" button | The peach square becomes the peach pill; "4471" gives way to the label | Match on shape; the lockup grows out of an object already on screen | Lifts f816 (beat); seats f852 (beat); final hit f870, bar 10 |

**Checks**
- No join class appears three times in a row.
- Three joins are built from the scene's own material: words become fields, screens become rows, the sticky note becomes the button.
- The ground changes twice. Each change is at a story turn, under a carried subject that covers the frame.
- There are no cross-fades and no empty frames.

---

## Sound

### Cue sheet (30 fps frames)

**Levels.** Effects are short and dry, and each transient lands on its frame.
- Clicks, ticks and keys sit 3 to 9 dB over the bed, and at least 6 dB under the loudest musical moment.
- The f366 hit is at most 12 dB over the bed.
- **Only music plays after f726**, under the claim and lockup (cinetic: the ending is music only).

| Frame | Role | What |
|---|---|---|
| 0 | ring | One short, muffled desk-phone trill (≤ 230 ms, band-limited), cut off by the answer |
| 8 | click | Call answered |
| 66 | music:hold-start | Tinny hold music coming from the corner call card (diegetic) |
| 75, 79, 96, 100, 113, 117, 127, 139 | keys | Soft key taps on every second character; S4 and S5 get one tap each |
| 154 | paper | The sticky note slaps onto the pile |
| 200 | music:hold-stop | The hold music stops dead; silence under the rewind (22 frames) |
| 222 | music:in | The bed enters (bar 1). The turn gets no sound effect |
| 326 | tick | "me" becomes "Dana" |
| 366 | hit | One muted tap for all five screens landing at once |
| 366 | music:lift | The bed lifts (bar 3) |
| 456 | click | Submit vehicle add |
| 500 | swish | Cloth swish under the fold (not an air whoosh) |
| 510 | tick | Row 1 ticked |
| 518 | tick | Row 3 ticked (the follow-up is set) |
| 523 | paper | The sticky note peels off |
| 546 | done | A dry, soft confirm tap as the Return card seats (not a chime) |
| 562 | music:drop | The bed drops out for the joke |
| 582 | music:pad-in | Only the pad returns, under "Notified for awareness." (the shrug) |
| 636 | music:return | The full bed comes back on the hard cut to the proof |
| 726 | music:thin | Drums drop out under the claim |
| 870 | music:final-hit | A clean final hit on bar 10; it rings out by about f892 |

That is 18 effects in 30 s, about 0.6 a second. The keys cluster in act 1, then the effects thin out.

### Music note

**Character**
- **Mood.** Warm, dry, confident, a little wry. Minimal and modern: a felt-piano or muted-pluck pulse, a round bass, light brushed percussion.
- **Avoid.** Vocals, risers, drops, trailer hits, electropop.

**Tempo and grid.** **100 BPM**, in 4/4. Anything from 96 to 104 BPM works; the brand brief allows 90 to 105.
- At 30 fps that is 18 frames a beat and 72 a bar.
- The bed's first downbeat is f222, so the bars fall at **222, 294, 366, 438, 510, 582, 654, 726, 798, 870**.
- If the tempo changes, re-grid every cue from f222 and f870.

**One motif, two fidelities.**
- The bed's 4-note hook first plays as the hold music (f66–200): band-limited to 300–3400 Hz, mono, with a slight wobble, at a low level, coming from the corner call card.
- At the turn (f222) the same tune returns at full range: the music is taken off hold. This is the register change at the turn that cinetic recommends.

**Where the energy lifts**
- f222: the bed enters, after 22 frames of silence under the rewind.
- f294: the bass joins.
- **f366: the main lift.** The full kit comes in on the hit, as all five screens fill.
- **f636: the second lift.** The full bed returns on the hard cut to the proof.

**Where it drops for the jokes**
- f200–222: silence under the rewind.
- **f562–582: the bed cuts out**, so "Nothing to do." (f564) lands in near silence.
- f582: only the pad returns, under "Notified for awareness."
- f636: everything comes back.

**Ending**
- The drums drop out at f726, under the claim.
- **The last 2 s land on one clean final hit at f870**, the downbeat of bar 10. By then the button has seated (f852) and `infer.so` has finished typing (f868).
- The hit rings out by about f892, and the last few frames are near silent.
- No sound effects play under the claim, the button, the logo or the URL.

**Mix**
- Web delivery: −16 LUFS integrated, true peak −1 dBTP or lower.
- Whether licensed or composed, the track must put a bar line at f222 and at f870.

---

## Kit rules this script follows (cinetic `SKILL.md`)

**Pacing**
- A new beat every 0.8–2.2 s, with three marked exceptions: the 20-frame transition b06, the reading holds b16 and b17, and the lockup b18.
- Every hold has something to read and keeps moving (creep or drift).

**Opening and story**
- Frame 0 is already moving: the ring pulse and the breathing waveform.
- The product is recognisable within 2 s: the site's call card plus the `Infer · off` pill. Infer is named in the line "Infer takes the call" at 7.4 s, and its UI fills the rest of the film.
- One artefact, Dana's one request, is followed through the call, the record, Applied Epic, the carrier portal, Outlook, the task list and the Return card. There is never a second, unrelated demo.

**Type**
- Framing copy is one centred line in sentence case, 2 to 5 words, with no ALL CAPS, no eyebrow above it and no full stops.
- Full stops appear only inside UI text quoted verbatim from the site: the transcript, "Nothing to do." and "Notified for awareness."

**Cuts and transitions**
- No cross-fades and no empty frames.
- One hard cut, on a music event (f636).
- Every other join carries a large subject.

**Ending**
- Claim plus lockup run f726–900: 174 frames, within a fifth of the film (180).
- The lockup grows out of the sticky note, which is already on screen from f726, and all its elements arrive in the last 2.5 s.
- The claim gets its 65-frame reading window and more.

**Sound**
- Effects are dry and quiet: no bells, no chimes, no whoosh anywhere and none on the turn, and nothing after f726 except music.

**Poster frame: f372.**

## Facts used and where they come from

Everything on screen comes from infer.so or the brand brief, `channel.md`. Nothing else is claimed.

| On screen | Source |
|---|---|
| Dana Whitfield; "A 2024 RAV4, VIN ending 4471. Mostly me, and the loan is with Harbor Lending." | infer.so hero transcript (the vehicle-add example) |
| Record fields Vehicle / VIN / Driver / Lienholder / Effective, with values 2024 RAV4 / …4471 / Dana / Harbor Lending / Today | infer.so Engage step |
| "Caller · Verified" | infer.so Engage step (the HO-2291-04 example). Verifying the caller is part of Engage in the brief. |
| Policy AU-88213 · change request; "Add a 2024 RAV4 and its lienholder for Dana Whitfield"; the three task rows; chips Applied Epic, Carrier portal, Outlook | infer.so Execute step |
| "No API · working the screen" | infer.so Execute step. The site shows it on PL Rating; here it is on the carrier portal, backed by the site's claim "When a system has no API, it works the screens". |
| Service confirmation rows, including "Producer · Nothing to do. Notified for awareness." | infer.so Return step |
| Engage / Execute / Return tabs; Hartwell Insurance | infer.so "How Infer works" and the transcript |
| "SG Benefit Providers … cut fronter costs by 27%" | `channel.md` proof table (case-study index). Quoted exactly; the customer is named in type, with no logo. |
| "From first request to finished"; "See it work"; infer.so | infer.so H1 and CTA; `channel.md` |
| Status pill, tab pills, pill cursor, button with dot, stat card with counter, waveform, transcript, done rows | infer.so CSS (`.pill-s`, `.tab`, `.cursor-in`, `.btn .dot`, `.s3-stat`, `.wave`, `.tx`, `.todo`) |

These are fictional demo values, not claims:
- the `Infer · off` / `Infer · live` pill wording;
- the call and hold timers (00:00 to 06:47);
- the "Typed N times" count;
- the sticky note text;
- the screen sub-labels (Policy, Vehicle add, Lienholder, Activity, To Dana Whitfield);
- the Outlook subject;
- the ID card thumbnail text.

## Deliberate departures from the kit or the brief, and why

1. **Serif framing lines and claim.** Source Serif 4 is Infer's headline face, and the kit says "a supplied brand wins". If the kit's checker insists on sans, use Instrument Sans 500 at the same sizes.
2. **UI labels use the site's wording and DM Mono, but not its CSS uppercase.** The kit rules out ALL CAPS and uppercase mono labels. Card headers such as `Policy AU-88213 · change request` are real interface headers, not editorial eyebrows.
3. **Peach on cream.** The kit lists this as its "house palette" warning sign, but it is Infer's real palette.
4. **"From … to …".** The kit warns against this formula, but it is Infer's own tagline and the brief requires it.
5. **The phone ring at f0.** The brief asks for one; the kit bans ringing effects. It is kept to one short, muffled trill cut off by the answer click. If it sounds like a notification tone, drop it and keep the click.
6. **"Done" is a dry confirm tap at f546, not a chime.** The kit bans chimes.
7. **No air whooshes.** The kit bans them. There is one cloth swish at f500, and the turn is carried by music alone.
8. **The spectacle sits at 39–47 % of the film**, not the kit's usual 80–88 %, because it is the direct answer to the hook. The late lift is musical (f636), and the closing payoff is the button gag.
9. **Third-party systems are drawn the way the site draws them:** labelled cream screens, with no product chrome and no logos. This avoids rough mocks of Applied Epic, a carrier portal or Outlook.

## Open questions for the user

- **Infer logo on screen.** The file is `infer.so/assets/brand/infer-logo.svg`: a teal arch mark plus a serif wordmark. The brief says to confirm before using it. Without it, the lockup is the claim, the button and `infer.so`, and Infer is still named by the pill and by "Infer takes the call".
- **Naming SG Benefit Providers.** The plan is the name in type only, with no logo, and the proof worded exactly as in the brief.
- **Music.** A licensed or composed track at about 100 BPM, whose motif still reads when band-limited for the hold-music opening.
