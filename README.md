# PlannerAI — AI Voice Sales Agent with Excel CRM

An AI voice sales agent that reads leads from an Excel CRM, calls only
`Pending` leads, conducts a natural sales conversation (qualifies the
lead, answers questions from a company knowledge base, handles
objections, books a meeting if interested), and writes the result back
to the same Excel file after every call.

Built for a fictional company, **PlannerAI** — a wedding-vendor
marketplace and concierge for couples planning weddings in India. All
company data (pricing, services, FAQs) is invented; no real business
data is used anywhere in this project.

> This is a demo/assignment project. Calling is **simulated**
> (LiveKit Agents, local only) — no real phone numbers are dialed, no
> Twilio account is used.

## What's actually working

- Excel CRM with a locked schema (Lead ID, Name, Phone, Status,
  Qualification, Summary, Requirements, Objections, Follow-up Date,
  Meeting DateTime, Last Contacted)
- Reads and filters to `Pending` leads only; skips `Completed` /
  `Opted Out` / `No Answer`
- A fictional company knowledge base (services, pricing, FAQs) the
  agent grounds every factual claim in
- A conversational sales agent (system prompt + stage-based flow)
  that qualifies, answers questions, handles objections, and books
  meetings — testable as plain text first
- Structured JSON extraction from a finished call transcript, using
  OpenAI's native JSON-schema structured outputs
- Automatic Excel write-back after every call (only the 8 relevant
  columns change; identity columns are never touched)
- Local voice I/O: Whisper (STT) + Piper (TTS), both fully offline,
  no per-call API cost
- Real-time simulated calling over LiveKit Agents: a persistent
  worker joins a room per lead, a browser client lets you role-play
  the lead and talk to the agent live, with proper voice-activity-based
  turn detection (not a fixed recording window)

## Tech stack (locked)

Python 3.11, pandas, openpyxl, OpenAI Responses API, Whisper, Piper
TTS, LiveKit Agents. No pydantic (project uses plain dataclasses), no
n8n/Supabase (pure Python), no real telephony (no Twilio).

## Prerequisites

- macOS with [Homebrew](https://brew.sh)
- Python 3.11+
- An OpenAI API key (for the conversation LLM and structured
  extraction — Whisper/Piper themselves are free and local)

## One-time setup

```bash
# 1. System dependencies
brew install ffmpeg          # needed for Whisper's audio decoding
brew install livekit          # local LiveKit dev server, for Phase 8 calling

# 2. Python environment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. API keys
cp .env.example .env
# then edit .env and add your real OPENAI_API_KEY
# (LIVEKIT_URL / LIVEKIT_API_KEY / LIVEKIT_API_SECRET are already
#  filled with the standard local-dev placeholder values, no need to
#  change them unless you're pointing at a real LiveKit deployment)

# 4. Piper voice model (~60MB, not committed to the repo)
python -m piper.download_voices --download-dir voice_models en_US-lessac-medium

# 5. Sample CRM data
python scripts/seed_sample_data.py
```

You should now have `data/leads.xlsx` with 10 sample leads (6
`Pending`, plus examples of `Completed`, `Opted Out`, and `No Answer`
so the filtering logic has real cases to prove itself against).

## Project structure

```
PlannerAI/
├── .env                        # your real API keys (gitignored)
├── .env.example
├── requirements.txt
├── config/
│   ├── settings.py             # shared paths, .env loader
│   └── logging_config.py
├── data/
│   ├── leads.xlsx               # the Excel CRM
│   └── backups/                  # auto-backup before every write
├── knowledge_base/
│   ├── company_profile.json     # fictional company: services, pricing
│   └── faqs.json
├── voice_models/                 # downloaded Piper voice (not committed)
├── web_client/
│   └── index.html                # browser client for simulated calls
├── src/
│   ├── crm/                      # Lead schema, Excel reader/writer
│   ├── knowledge/                 # knowledge base loader
│   ├── llm/                       # OpenAI client, structured output schema
│   ├── agent/                     # prompts, conversation state machine,
│   │                                  qualification questions, output parser
│   ├── voice/                     # Whisper STT, Piper TTS, mic/speaker I/O
│   └── calling/                   # LiveKit worker, orchestrator, adapters
└── scripts/                       # runnable entry points (see below)
```

## How to run each demo

### Text-only (fastest way to test conversation quality)

```bash
python scripts/run_text_demo.py
```
Role-plays the first `Pending` lead in the terminal. Type replies,
watch the conversation, then see the extracted JSON and the Excel
write-back at the end.

### Voice, no phone/room infrastructure (mic + speaker)

```bash
python scripts/run_voice_demo.py
```
Same flow, but you talk into your mic and hear Aanya's voice through
your speakers. Uses a fixed recording window per turn (not real
voice-activity detection — that's what Phase 8's LiveKit setup adds).

### Full simulated calling (real-time, browser-based)

Needs three terminals running at once:

```bash
# Terminal 1
livekit-server --dev

# Terminal 2 (leave running — this is the agent worker, handles calls
# as they're dispatched)
python scripts/run_livekit_worker.py dev

# Terminal 3 (loops over every Pending lead)
python scripts/run_call_orchestrator.py
```
Terminal 3 prints a browser URL per lead. Open it, click **Join
Call**, allow microphone access, and talk. The page shows a clear
**"Call ended"** banner when Aanya hangs up — come back to Terminal 3
for the next lead's URL (each call is a separate room with its own
link; the tab doesn't auto-advance).

**Wear headphones if you can.** Without them, your mic can pick up
Aanya's own voice through your speakers, which can cause false
interruptions and (rarely) confused transcripts. The code mitigates
this (echo cancellation constraints, higher interruption thresholds,
English-only transcription) but headphones remove the problem
entirely.

To reset and try again with a full set of Pending leads:
```bash
python scripts/seed_sample_data.py
```

## Excel CRM columns

| Column | Set by | Notes |
|---|---|---|
| Lead ID, Name, Phone | seed script | identity, never modified by a call |
| Status | call result | `Pending` / `Completed` / `Opted Out` / `No Answer` |
| Qualification | call result | `Qualified` / `Not Qualified` / `Unclear` |
| Summary | call result | 1-2 sentence outcome, for a human skimming the CRM |
| Requirements | call result | what the lead said they actually need |
| Objections | call result | pushback raised during the call |
| Follow-up Date | call result | only set if interested but undecided; null if a meeting was booked |
| Meeting DateTime | call result | only set if both sides explicitly confirmed a specific time |
| Last Contacted | write-back | stamped by code (`datetime.now()`), never guessed by the LLM |

## Troubleshooting

**`OPENAI_API_KEY is not set`** — copy `.env.example` to `.env` and
add your real key.

**`ffmpeg not found` / Whisper errors on load** — `brew install ffmpeg`.

**`Piper voice model not found`** — run the `python -m
piper.download_voices ...` command from setup step 4.

**`listen udp ...: bind: address already in use`** when starting
`livekit-server --dev`** — a server is already running (maybe from an
earlier terminal you forgot about). Either reuse it or `pkill -f
livekit-server` first.

**The call orchestrator terminal seems to hang / typing does
nothing** — this is expected. The orchestrator terminal is
output-only; all interaction happens in the browser tab it links to.
It automatically detects when a call finishes (by polling the Excel
file) and moves to the next lead.

**Aanya's speech gets cut off mid-sentence, or transcripts look like
gibberish/wrong language** — acoustic echo (your mic hearing your own
speakers). Use headphones. See the note under "Full simulated
calling" above.

**A lead I already called shows up as `Pending` again** — it won't;
`Pending` leads that were called become `Completed`/`Opted
Out`/etc. and are excluded going forward. Run
`python scripts/seed_sample_data.py` to reset all sample leads back
to their original state if you want a clean slate.

## Verification checklist

- [ ] `python scripts/seed_sample_data.py` creates `data/leads.xlsx` with 10 leads
- [ ] `python scripts/run_text_demo.py` completes a full conversation and writes a result to Excel
- [ ] `python scripts/run_voice_demo.py` works with your mic/speakers
- [ ] `livekit-server --dev` + `run_livekit_worker.py dev` + `run_call_orchestrator.py` together let you complete one real browser call end to end, with the result appearing in `data/leads.xlsx`
