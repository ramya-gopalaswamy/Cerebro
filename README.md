# Project Cerebro

**An autonomous system for goals. From goals to achievement.**

2nd place Winner, Best Overall — [Agentic Orchestration Hack](https://agentic-orchestration-hack.devpost.com/)

[Devpost submission](https://devpost.com/software/project-cerebro) · Built by [Ramya Gopalaswamy](https://devpost.com/ramya-gopalaswamy)

Cerebro turns a goal into a daily plan, checks whether the work actually happened, and reflects the week back as a conversation between emotions. A checklist can record intention. Cerebro is built to close the loop: plan, verify against the outside world, adapt, and explain the result in a way a person can feel.

The demo is a job search. Upload a resume, get a day of LeetCode, applications, and learning, then let agents read LeetCode and Gmail and mark the day from what they find. Progress becomes memory orbs. At the end of the week, Joy, Sadness, Anxiety, Anger, and Logic talk through what happened.

## Inspiration

Resolutions fade, and a flat to-do list never created much accountability. *Inside Out* supplied the other half of the idea: emotions sit inside decisions, stalls, and restarts. Cerebro treats that as a design constraint. A missed target can be sadness. An interview can be joy and anxiety at once. The feedback should be honest, and it should stay short of punishment.

## What it does

1. **Read the person.** A resume PDF is parsed into skills, experience level, strengths, gaps, and fitting roles.
2. **Break the goal into one day.** The planner sets a LeetCode mix, an application target, and short learning tasks aimed at the gaps. The demo defaults are 5 problems and 2 applications.
3. **Find real work to do.** Yutori browses job boards and returns roles with a match reason and the skills still missing. TinyFish can pull LeetCode problems for the same plan.
4. **Verify without a checkbox.** The verifier reads the LeetCode profile and the Gmail inbox for applications, interviews, and rejections. An interview on the calendar is a reason to change the plan, not another static task.
5. **Award orbs.** Results become Inside Out emotions. Joy for a target met, sadness for a miss or a rejection, anxiety when an interview is coming, anger when the pattern is avoidance, logic for the clear next step. Freepik can draw the orb.
6. **Tell the week back.** Claude writes a short boardroom scene from the week's stats. ElevenLabs speaks each character. Freepik art is used on the JobLand landing page and in the journal.

## Architecture

Two apps share this repository. JobLand is the agent runtime. The product app is the dashboard, orb jars, journal, and chatbot.

```text
.
├── agentic workflow/          JobLand — LangGraph agents and the live demo UI
│   ├── backend/               FastAPI, LangGraph, resume parsing, tool clients
│   └── frontend/              Next.js (Pages Router)
└── cerebro 2/                 Product shell — onboarding, jars, journal, chatbot
    ├── backend/               FastAPI, emotion agents, journal, JSON storage
    └── frontend/              Next.js (App Router)
```

```mermaid
flowchart LR
  Resume[Resume PDF] --> Planner
  Planner --> Matcher[Job Matcher]
  Matcher --> Day[Daily plan, jobs, skill gaps]
  Day --> Work[LeetCode and applications]
  Work --> Verifier
  Verifier --> Rewarder
  Rewarder --> Orbs[Emotion orbs]
  Orbs --> Journal[Weekly journal]
```

### JobLand agents

LangGraph picks a path from the request type.

```text
plan:    Planner → Job Matcher → end
verify:  Verifier → Rewarder → end
```

| Agent | Model | Responsibility |
| --- | --- | --- |
| Resume parser | Claude Sonnet | Structured resume from PDF text (`pdfplumber` / `PyPDF2`), validated with Pydantic |
| Planner | Claude Sonnet | Daily LeetCode mix, application target, and learning tasks from the profile |
| Job Matcher | Claude Sonnet | Roles through Yutori browsing, TinyFish as backup, plus LeetCode problems |
| Verifier | Claude Haiku | LeetCode submissions and Gmail job mail through TinyFish |
| Rewarder | Claude Haiku | Which emotion fits, and an optional Freepik orb image |

Agent thoughts stream over SSE on `/api/plan/stream` and `/api/verify/stream`. `/api/browse/start` returns a Yutori `view_url` so a demo can show the browser moving.

`DEMO_MODE` in `agentic workflow/backend/main.py` is on by default. Upload, plan, and verify then replay cached files in `agentic workflow/backend/db/data/` (`resume_06ec6d61.json`, `plan_06ec6d61.json`, `leetcode_1.json`, `gmail_job_emails.json`). Set `DEMO_MODE = False` to run the graph against Claude, Yutori, and TinyFish. Export the API keys in the shell before starting the server. The API process reads the environment directly.

### Product app

`cerebro 2` is the surface around that loop: onboarding, memory jars, a morning check, a weekly journal, and a chatbot.

| Piece | Where | Behavior |
| --- | --- | --- |
| Joy, Sadness, Logic | `cerebro 2/backend/app/agents/` | Short lines after verification. Joy and Sadness use message banks. Logic scores completion and suggests a smaller next step. |
| Orbs | `orb_service.py` | Gold when the target is met, blue when it is missed. Red is reserved for a run of misses. |
| Tasks | job and LeetCode services | Adzuna when `JOB_API_KEY` is set. Otherwise sample listings. LeetCode tasks come from a curated list. |
| Gmail | `gmail_service.py` | Gmail API when credential files are present. Otherwise a development count. |
| Journal | `backend/journal/journal_api.py` | Claude Haiku writes the five-character dialogue from weekly stats. |
| Chatbot | `POST /api/chatbot` | Routes the message to Joy, Sadness, Anxiety, Anger, or Logic and answers in that persona. |
| Narration | journal UI | ElevenLabs, one voice per character. |
| Motivation image | `GET /api/motivation-image` | Freepik search. |
| Storage | JSON files | `DATA_DIR`, default `data/user_states`. |

`POST /api/war-room/decide` and `GET /api/insights/weekly` are mounted and still return placeholders. Auth0 is configured on the home page, and task routes fall back to `demo_user` when no `X-User-Id` header is sent.

The five journal characters:

| Character | Color | Role |
| --- | --- | --- |
| Joy | yellow / gold | Targets met, momentum, an interview landing |
| Sadness | blue | A miss or a rejection, named without a lecture |
| Anxiety | purple | An interview on the calendar |
| Anger | red | Avoidance, and the push to change it |
| Logic | cyan | The week's numbers and a concrete directive |

## Run JobLand

Python 3.11+ and Node.js 18+.

```bash
cd "agentic workflow"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cd backend
export ANTHROPIC_API_KEY=your-key
export YUTORI_API_KEY=your-key
export TINYFISH_API_KEY=your-key
export FREEPIK_API_KEY=your-key
python main.py
```

- API: http://localhost:8000
- Docs: http://localhost:8000/docs

With `DEMO_MODE` left on, the cached files are enough to walk the UI. Export the keys before turning demo mode off.

```bash
cd "agentic workflow/frontend"
npm install
npm run dev
```

Open http://localhost:3000. Upload a PDF, enter a LeetCode username, create the plan, then verify. The page shows agent thoughts, matched jobs, skill gaps, and the orb jar.

`NEXT_PUBLIC_API_URL` overrides the API base. The default is `http://localhost:8000`.

### JobLand API

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/api/resume/upload` | Parse a resume PDF |
| `GET` | `/api/resume/{resume_id}` | Fetch a parsed resume |
| `POST` | `/api/plan` | Planner and job matcher |
| `POST` | `/api/plan/stream` | Same flow as server-sent events |
| `POST` | `/api/verify` | Verifier and rewarder |
| `POST` | `/api/verify/stream` | Same flow as server-sent events |
| `GET` | `/api/orbs/{user_id}` | Orb jar |
| `POST` | `/api/browse/start` | Start a Yutori browse and return a live view URL |
| `GET` | `/api/browse/status/{task_id}` | Poll that browse |
| `POST` | `/api/demo/search-jobs-live` | Live job search |
| `POST` | `/api/demo/verify-leetcode-live` | Live LeetCode profile check |
| `POST` | `/api/demo/trigger?action=plan\|verify` | Run plan or verify in one call |

## Run the product app

The Next.js app proxies `/api/*` to **port 8003**. Use a second port for this UI if JobLand is already on 3000.

```bash
cd "cerebro 2/backend"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8003
```

Pydantic reads `cerebro 2/backend/.env`:

```bash
CLAUDE_API_KEY=
FREEPIK_API_KEY=
ELEVENLABS_API_KEY=
JOB_API_KEY=
OPENAI_API_KEY=
AUTH0_DOMAIN=
AUTH0_CLIENT_ID=
AUTH0_CLIENT_SECRET=
AUTH0_AUDIENCE=
GMAIL_CREDENTIALS_PATH=
GMAIL_TOKEN_PATH=
DATA_DIR=data/user_states
```

`CLAUDE_API_KEY` is what the journal and chatbot call. `FREEPIK_API_KEY` is what the motivation image calls. Empty job and Gmail settings use sample data.

```bash
cd "cerebro 2/frontend"
npm install
npm install @auth0/nextjs-auth0
npm run dev -- -p 3001
```

`frontend/.env.local` (see `.env.local.example`):

```bash
NEXT_PUBLIC_API_URL=http://localhost:8003
```

Keep `ELEVENLABS_API_KEY` in `cerebro 2/backend/.env` only. The browser calls `POST /api/tts`, and the backend adds the provider key.

`@auth0/nextjs-auth0` is imported by the home page and by `pages/api/auth/[...auth0].js`, and it is not listed in `package.json` yet. Install it, and set the Auth0 variables, before `/` will compile. The login route is `/api/auth/login`.

Open http://localhost:3001.

| Route | Page |
| --- | --- |
| `/` | Dashboard and orb jars. Requires a signed-in Auth0 user. |
| `/onboarding` | Goal setup |
| `/signup` | Sign up |
| `/initialize` | Initialize |
| `/joblandlandingpage` | JobLand landing |
| `/joblandlandingpage/jobonboarding` | Job onboarding |
| `/journal` | Weekly dialogue, with per-character ElevenLabs playback |

Journal and chatbot narration call `POST /api/tts`. That endpoint validates the agent and text, applies per-client rate limits and character quotas, and forwards the request to ElevenLabs with the server-only `ELEVENLABS_API_KEY`.

### Product API

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/api/setup` | Save daily targets and create the user |
| `GET` | `/api/tasks/today` | Today's jobs and problems |
| `POST` | `/api/tasks/generate` | New tasks. `keywords` defaults to `frontend developer`. |
| `POST` | `/api/tasks/reset` | Archive the day and generate the next one |
| `GET` | `/api/verification/check-progress` | Morning check. Awards orbs and agent lines. |
| `GET` | `/api/dashboard` | Jar counts for the UI |
| `GET` | `/api/journal/summary` | Weekly stats and the Claude dialogue |
| `POST` | `/api/chatbot` | Reply in one emotion's voice |
| `POST` | `/api/tts` | Speak a journal or chatbot line. Body: `{ "text", "agent" }`. |
| `GET` | `/api/motivation-image` | Freepik image |
| `GET` | `/api/health` | Health check |

Docs: http://localhost:8003/docs

Task routes read `X-User-Id`. With the header absent they use `demo_user`. Finish setup before asking for today's tasks, or the API returns 404.

Older build notes live in `cerebro 2/` as `PHASE1_SUMMARY.md` through `PHASE4_PROGRESS.md`, plus `QUICK_START.md`. Those notes describe the phased build. This README matches the tree as it is now. `QUICK_START.md` still says port 8000; this app's frontend expects 8003.

## Stack

Python, FastAPI, Uvicorn, Pydantic, LangChain, LangGraph, Claude Sonnet, Claude Haiku, Next.js, React, TypeScript, Tailwind CSS, Yutori, TinyFish, ElevenLabs, Freepik. Auth0 and the Gmail API are wired into the product app.

## What the build taught

Plans that moved after a real signal, such as an interview already booked, felt supportive. Plans that repeated the same checklist did not. Giving planning, verification, emotion, and reflection their own agents made each decision easier to trace in the UI.

The brittle part was verification. LeetCode pages and Gmail permissions both have to be handled carefully, which is why JobLand can replay a recorded TinyFish pass during a demo. The emotional copy had the same kind of constraint: Sadness, Anxiety, and Anger need to mark a miss clearly enough to be useful, and gently enough that the next day still feels possible.

## What's next

- Goals other than the job search, on the same plan → verify → reflect loop
- Richer proof of work: GitHub commits, portfolio updates, and learning platforms, alongside Gmail and LeetCode
- A confidence score built from several signals at once
- A finished War Room and weekly insights API, with Auth0 user ids on every route
