# AI-Powered Daily Brief Generator

A FastAPI + LangGraph backend that fetches a user's weather, news and
calendar context, reasons about priority order in a visible, structured
step, and composes a personalized daily brief — streamed live, token by
token, with follow-up Q&A over the same session.

## Architecture

```
┌─────────────────┐       HTTP (SSE)   ┌──────────────────────────────────────┐
│ React/Vite SPA   │ ─────────────────▶│ FastAPI                               │
│ form, brief view,│ ◀───────────────── │  POST /api/brief   POST /api/ask     │
│ ranking panel, Q&A│                   └───────────────┬──────────────────────┘
└──────────────────┘                                    │ invokes
                                                          ▼
                                   ┌─────────────────────────────────────────┐
                                   │ LangGraph graph (per thread_id)          │
                                   │                                         │
                                   │  fetch_data ──▶ rank_priorities ──▶ compose_brief │
                                   │  (weather+RSS,   (Guard.for_pydantic    (streamed,  │
                                   │   mock fallback)  on ranking schema,     guarded      │
                                   │                    auto-retry)           post-hoc)    │
                                   │                                         │
                                   │  /api/ask re-enters thread ──▶ answer_question (streamed, guarded post-hoc) │
                                   └───────────────┬─────────────────────────┘
                                                    │ checkpoints state
                                                    ▼
                                   ┌───────────────────────────┐    traces (if key set)
                                   │ AsyncSqliteSaver (SQLite)  │ ──────────────┐
                                   └───────────────────────────┘                ▼
                                                                         ┌─────────────┐
      External: OpenWeatherMap, RSS feeds, OpenAI (langchain-openai)    │  LangSmith  │
      Guardrails AI validators (PyPI packages, no key/account needed)    └─────────────┘
```

Two-stage reasoning (`fetch_data → rank_priorities → compose_brief`) makes
the AI's prioritization visible and inspectable: stage 1 produces a
structured, schema-validated ranking with a short reason per item; stage 2
turns that ranking into prose. Both the ranking and the final brief are
guarded by Guardrails AI (schema validation on the ranking, a PII content
check on the brief), and both `compose_brief` and `answer_question` stream
tokens live over Server-Sent Events, the same stream-then-guard pattern
ChatGPT/Claude use: tokens appear immediately, and the fully-accumulated
text is checked afterward, with a `flagged` SSE event carrying a safe
replacement if the check fails.

## Setup

```powershell
cd "D:\Entrata Usecase"
python -m venv venv
./venv/Scripts/pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in your keys:

```powershell
Copy-Item .env.example .env
```

- `OPENAI_API_KEY` — **required**.
- `OPENWEATHER_API_KEY` — optional; without it, weather falls back to
  deterministic mock data.
- `SERPAPI_API_KEY` — optional; adds a `search_news` tool (via SerpApi's
  Google News engine) for Q&A follow-ups the fixed RSS feeds can't answer
  (e.g. "what IPOs are opening this week in the Indian market" — a live
  fact no single RSS article carries, versus `get_news`' fixed-feed
  interest matching). Without it, `search_news` is simply not offered to
  the model.
- `LANGCHAIN_API_KEY` / `LANGCHAIN_TRACING_V2` / `LANGCHAIN_PROJECT` —
  optional, enables LangSmith tracing.

News (RSS) and Guardrails AI's PII validator need no API key at all — RSS
feeds are public, and Guardrails AI validators are plain PyPI packages.

## Running

```powershell
cd "D:\Entrata Usecase\backend"
../venv/Scripts/python -m uvicorn app.main:app --reload
```

The API serves `POST /api/brief` and `POST /api/ask`, both returning
`text/event-stream` responses (`ranking` / `token` / `flagged` / `done`
events — see the spec's "Streaming" section for the exact event sequence).

## Testing

```powershell
cd "D:\Entrata Usecase"
./venv/Scripts/python -m pytest backend/tests -v -m "not integration"
```

Tests marked `integration` make real calls to OpenAI (and, for the PII
guard, download/run a local Presidio model) and are skipped unless a real
`OPENAI_API_KEY` is present; run them with `-m integration` instead.

## Frontend

```powershell
cd "D:\Entrata Usecase\frontend"
npm install
npm run dev
```

Opens at `http://localhost:5173`, with `/api/*` proxied to the backend on
port 8000 (so run the backend first). Flow: a one-time name "login"
screen (stored in `localStorage`, no backend account) → a form that
requests the browser's Geolocation permission and falls back to a manual
city field only if it's denied/unavailable → the streamed ranking panel
and brief → a Q&A box. Calendar events are never asked for: the backend
generates a small randomized set per request.

```powershell
cd "D:\Entrata Usecase\frontend"
npm test        # unit tests (vitest)
npm run build   # typecheck + production build
```

## Scaling for real users with different preferences

This MVP is intentionally single-user-at-a-time and in-process. Moving it
to serve many concurrent users with distinct preferences needs:

- **Cache shared external fetches.** Weather and news are the same for
  every user asking about the same city/interest in the same few minutes.
  Keying a short-TTL cache (Redis, or even an in-process LRU) by
  `(location, interests)` avoids redundant OpenWeatherMap/RSS calls across
  users who overlap — the LLM reasoning stays per-user, but the raw data
  fetch doesn't need to be.
- **Move user preferences out of the request.** Right now `location`,
  `interests`, `tone`, and `user_name` are supplied on every `/api/brief`
  call (a deliberate non-goal for this MVP — no account system). The
  frontend currently also hardcodes a single default city (`Pune` in
  `SettingsBar.tsx`) rather than asking for one on every visit. A real
  multi-user deployment adds a small preferences table (Postgres) keyed by
  a real user id — default location included — so the frontend only sends
  a user id and the backend resolves the rest, with location/interests
  editable without resending them every time.
- **Swap the checkpointer, not the graph.** The graph is checkpointed via
  LangGraph's SQLite checkpointer (`AsyncSqliteSaver`) for this MVP.
  `backend/app/graph/checkpointer.py` is the single place that
  constructs it — switching to `PostgresSaver` (or `AsyncPostgresSaver`)
  for a multi-instance deployment is a one-file change; no graph or node
  code changes, since every node only reads/writes `BriefState` keys.
- **Pre-generate briefs on a schedule instead of synchronously.** For
  users with a known schedule (e.g. "send my brief at 7am"), running
  `fetch_data → rank_priorities → compose_brief` on a cron/worker ahead of
  time and caching the result turns the user-facing request into a cache
  read, removing LLM latency from the request path entirely. The
  streaming SSE path stays for on-demand "regenerate now" and all Q&A.
- **Manage LLM cost and rate limits.** At scale: batch/dedupe identical
  ranking or brief requests within a short window, apply per-user
  rate limiting at the API layer, track spend via LangSmith's usage
  dashboards (already wired for tracing), and consider a cheaper model
  for the scope-classification call (`is_on_topic`) and the ranking stage,
  reserving the more capable model for the user-facing prose.
- **Voice-to-voice.** Not built for this MVP (not part of the original
  scope, and it's a real net-new feature — speech-to-text input plus
  text-to-speech playback — with browser-compatibility and reliability
  risk of its own). The architecture doesn't block it: `/api/ask` already
  streams plain text token-by-token, so a voice front-end would add
  browser `SpeechRecognition` for input and pipe the streamed answer
  through a TTS engine (browser `speechSynthesis` for a free/offline
  option, or a hosted TTS API for better voices) without changing the
  backend at all.
- **Revisiting past briefs/conversations.** The LangGraph SQLite
  checkpointer already persists each thread's full state (brief, fetched
  data, Q&A history) indefinitely, keyed by `thread_id` — that part needs
  no new storage. What's missing is *discovery*: the frontend only ever
  holds the current `thread_id` in memory (lost on refresh), and there's
  no concept of "this user's threads" since there's no account system.
  The scaling path is additive, not a rework: tie `thread_id`s to the
  one-time login name (a small `{user_name, thread_id, date}` table, or
  even just a client-side list in `localStorage` for this MVP's no-auth
  model), and add a `GET /api/threads` endpoint to list them — resuming
  one is already just passing its `thread_id` into the existing `/api/ask`
  flow, unchanged.
- **Editing the calendar through chat.** Today, asking the assistant to
  add/move a meeting (e.g. "add a call at 6") is correctly out of scope —
  calendar events are simulated, randomized per `/api/brief` call, and
  there's no persistence or write path for them (see the Calendar section
  above). A real build would back calendar events with actual storage (or
  a real calendar integration) and give the Q&A agent a `create_event`/
  `update_event` tool, scoped so it only ever modifies *this user's*
  simulated calendar, never a real one, without further permission.

## Project layout

```
backend/
  app/
    api/          FastAPI routers (routes_brief.py, routes_ask.py)
    data_sources/ Weather + news fetchers (live + mock, via a DataSource protocol)
    graph/        LangGraph state, nodes, wiring, checkpointer
    guards/       Guardrails AI wrappers (ranking schema, PII content, Q&A scope)
    prompts/      Prompt templates, including shared safety instructions
    schemas/      Pydantic models (ranking schema, API request bodies)
    streaming/    SSE event framing and the stream_brief/stream_answer generators
    tools/        LangChain @tool wrappers over the data sources
    config.py     Typed, fail-fast settings (pydantic-settings)
    main.py       FastAPI app, lifespan-built AppContext, router mounting
  tests/          pytest suite (mirrors the app/ layout)
```
