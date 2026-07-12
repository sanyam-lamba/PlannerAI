# PlannerAI — 3-5 Minute Demo Video Script

Goal: prove the full loop works — Excel → real voice call → structured
extraction → Excel write-back — without padding. The live call is the
centerpiece and the biggest time risk, so it's scripted tightly below.

**Before recording:**
- Wear headphones (mic picking up your own speaker output causes false
  interruptions — see Phase 8 troubleshooting in the README).
- Run `python scripts/seed_sample_data.py` right before recording so
  you start from a clean, full set of Pending leads.
- Do one silent rehearsal of the "lead" lines below so the live call
  stays under 2 minutes. You don't need to memorize exact wording,
  just hit the beats in order.
- Have three terminal windows and Excel (or Numbers) already
  positioned so you can switch between them without fumbling.

---

## 0:00–0:20 — Cold open (face cam or voiceover over title card)

> "Hi, I'm [name]. This is PlannerAI — an AI voice sales agent that
> reads leads from an Excel CRM, calls them, has a real qualifying
> conversation, and writes the outcome back to the spreadsheet
> automatically. Let me show you the whole loop, live."

**Show:** title card or your face, then cut to the desktop.

---

## 0:20–0:50 — The Excel CRM (before)

**Show:** `data/leads.xlsx` open, scrolled so the `Status` column is visible.

> "Here's the CRM. Ten leads, a mix of statuses. The agent only calls
> the ones marked Pending — Completed, Opted Out, and No Answer are
> skipped automatically. I'll pick one of these Pending leads and
> we'll watch it get called live."

**Point at:** one specific Pending row you'll use for the live call
(remember the name for the narration later).

---

## 0:50–1:10 — The knowledge base (grounding, not hallucination)

**Show:** `knowledge_base/company_profile.json` briefly (pricing tiers
are the easiest thing to point at).

> "PlannerAI is a fictional wedding-vendor marketplace I built for
> this project — three pricing tiers, real FAQs. Every factual claim
> the agent makes during the call is grounded in this file, it's not
> allowed to invent pricing or features."

---

## 1:10–1:25 — The system running

**Show:** three terminals — `livekit-server --dev`, the worker
(`run_livekit_worker.py dev`), and the orchestrator
(`run_call_orchestrator.py`) already running, orchestrator showing the
printed join URL for your chosen lead.

> "This is the whole system live: a local call server, a worker that
> actually runs the conversation, and an orchestrator looping through
> every Pending lead. It just printed a link for [lead name] — I'll
> open it and role-play as the lead."

---

## 1:25–3:15 — The live call (centerpiece)

**Show:** the browser tab, click **Join Call**, allow the microphone.

Suggested "lead" lines, in order — say them naturally, don't read
robotically:

| Agent asks (roughly) | You say |
|---|---|
| Is now a good time? | "Yeah, sure." |
| When are you getting married? | "Around December, this year." |
| Which city? | *(pick a real city, say it clearly)* |
| How many guests? | "About fifty guests." |
| Budget? | "We're flexible, but not unlimited." |
| Vendor needed? | "Mainly photography and decor." |
| *(agent recommends a package, maybe asks a follow-up)* | "What's the actual price?" *(let it answer from the KB)* |
| *(agent offers a consultation)* | "Sure, how about tomorrow afternoon?" |
| *(agent proposes/confirms a specific time)* | "Yeah, that works." |
| *(agent says goodbye)* | *(let the call end naturally — don't hang up manually, let the "Call ended" banner appear)* |

> *(narrate lightly over this, don't talk over the agent)*: "Notice
> it's not reading a script; it recommends a package based on what I
> actually told it, and when I pushed on pricing it answered from the
> real knowledge base instead of making something up."

---

## 3:15–3:45 — The Excel CRM (after)

**Show:** switch to Excel, refresh/reopen `data/leads.xlsx`, scroll to
the same lead's row.

> "And the moment the call ended, no manual step at all — Status is
> Completed, Qualification is filled in, there's a real summary, the
> requirements I mentioned, and a specific meeting time, all extracted
> automatically from that conversation we just had."

**Point at:** Status, Qualification, Summary, Meeting DateTime cells
specifically — this is the payoff shot, don't rush it.

---

## 3:45–4:20 — What else it does (rapid-fire, not shown live)

> "A few things I won't take time to show live: it handles leads who
> say they're not interested and records why instead of just marking
> them dead. It handles people asking to be removed and won't call
> them again. And everything here — the speech-to-text, the
> voice, the noise handling — runs locally. Whisper for
> transcription, Piper for the voice, only the actual conversation
> reasoning calls out to an LLM."

**Show (optional, fast cuts):** a glimpse of `src/agent/prompts.py`'s
section headers, or the `Opted Out` row in Excel from an earlier test
call.

---

## 4:20–5:00 — Close

> "That's PlannerAI — Excel in, a real qualifying voice conversation,
> structured data back out, with no manual CRM work in between.
> Thanks for watching."

**Show:** face cam or a final shot of the updated Excel sheet.

---

## Recording tips / troubleshooting

- If the agent gets interrupted mid-sentence during recording, that's
  the echo issue — pause, take a breath (let VAD settle), and
  continue; it usually self-corrects (`resumed false interrupted
  speech` in the worker log is this happening automatically).
- If a take goes badly, you don't need to restart the whole system —
  just `python scripts/seed_sample_data.py` again and start over from
  a lead you haven't called yet. Sample data has 6 Pending leads by
  default, more than enough for a couple of retries.
- Keep the terminal font size large enough to read on camera before
  you start recording, not after.

## Verification checklist

- [ ] Full run-through timed once before the real recording — total under 5 minutes
- [ ] Headphones on, quiet room, mic input tested beforehand
- [ ] Fresh sample data seeded immediately before recording
- [ ] Terminal font sizes and window positions set before hitting record
- [ ] The "after" Excel shot clearly shows Status/Qualification/Summary/Meeting DateTime populated for the called lead
