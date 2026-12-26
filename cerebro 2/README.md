# Cerebro product app

Dashboard, orb jars, daily tasks, morning verification, weekly journal, and emotion chatbot for [Project Cerebro](../README.md).

The LangGraph planner, job matcher, verifier, and rewarder live in [`agentic workflow`](../agentic%20workflow). This folder is the product shell around that loop. The root [README](../README.md) has the full story, the award, and how both apps fit together.

## Layout

```text
cerebro 2/
├── backend/
│   ├── app/            FastAPI app, routers, Joy / Sadness / Logic, JSON storage
│   └── journal/        Claude weekly dialogue, chatbot, Freepik motivation image
└── frontend/           Next.js App Router UI
```

## Run

Python 3.11+, Node.js 18+. The frontend proxies `/api/*` to port **8003**.

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8003
```

`backend/.env` is loaded by Pydantic. Names that matter:

| Variable | Used for |
| --- | --- |
| `CLAUDE_API_KEY` | Journal dialogue and chatbot |
| `FREEPIK_API_KEY` | Motivation image |
| `JOB_API_KEY` | Adzuna listings. Empty falls back to sample jobs. |
| `GMAIL_CREDENTIALS_PATH`, `GMAIL_TOKEN_PATH` | Real sent-mail checks. Empty falls back to a development count. |
| `ELEVENLABS_API_KEY` | Server-only key for `POST /api/tts`. Do not put this in a `NEXT_PUBLIC_` variable. |
| `AUTH0_DOMAIN`, `AUTH0_CLIENT_ID`, `AUTH0_CLIENT_SECRET`, `AUTH0_AUDIENCE` | Home-page login |
| `DATA_DIR` | JSON user state. Default `data/user_states`. |

```bash
cd frontend
npm install
npm install @auth0/nextjs-auth0
npm run dev -- -p 3001
```

`frontend/.env.local`:

```bash
NEXT_PUBLIC_API_URL=http://localhost:8003
```

- UI: http://localhost:3001
- API docs: http://localhost:8003/docs

`@auth0/nextjs-auth0` is imported by `src/app/page.tsx` and `pages/api/auth/[...auth0].js` and is not in `package.json` yet. Install it before the home page will compile. Login is `/api/auth/login`.

## Daily use

1. `POST /api/setup` with daily application and LeetCode targets. The UI setup form does this. Until a user exists, task and verification routes return 404.
2. `POST /api/tasks/generate` builds today's jobs and problems. Pass `keywords` to change the search. The default is `frontend developer`.
3. Do the work on LeetCode, LinkedIn, and Gmail. The morning check is what marks the day.
4. `GET /api/verification/check-progress` counts applications and LeetCode work, then awards gold (target met) or blue (missed) orbs and a short line from Joy, Sadness, or Logic.
5. Open `/journal` for the weekly conversation. Claude Haiku writes Anxiety, Anger, Sadness, Joy, and Logic from the week's stats. Each line is spoken through `POST /api/tts`, which keeps the ElevenLabs key on the server and applies request validation, rate limits, and character quotas.

Task routes use the `X-User-Id` header. Without it they use `demo_user`.

## Routes

| Path | Page |
| --- | --- |
| `/` | Dashboard and memory jars |
| `/onboarding` | First-run setup |
| `/signup` | Sign up |
| `/initialize` | Initialize |
| `/joblandlandingpage` | JobLand landing |
| `/journal` | Weekly emotion journal |

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/api/setup` | Create the user and save targets |
| `GET` | `/api/tasks/today` | Today's tasks |
| `POST` | `/api/tasks/generate` | Generate tasks |
| `POST` | `/api/tasks/reset` | Roll to a new day |
| `GET` | `/api/verification/check-progress` | Morning check and orbs |
| `GET` | `/api/dashboard` | Jar counts |
| `GET` | `/api/journal/summary` | Weekly stats and dialogue |
| `POST` | `/api/chatbot` | Reply as one of the five characters |
| `POST` | `/api/tts` | Speak a line as Joy, Sadness, Anxiety, Anger, or Logic |
| `GET` | `/api/motivation-image` | Freepik image |
| `POST` | `/api/war-room/decide` | Placeholder. LLM decision helper is not connected. |
| `GET` | `/api/insights/weekly` | Placeholder. Analytics are not connected. |

`PHASE1_SUMMARY.md`, `PHASE2_SUMMARY.md`, `PHASE3_SUMMARY.md`, and `PHASE4_PROGRESS.md` are notes from the original build. `QUICK_START.md` still documents port 8000; use 8003 so it matches `frontend/next.config.js`.
