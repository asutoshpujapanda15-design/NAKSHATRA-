# Nakshatra — Vedic Astrology App

This is your full-stack app: your teammate's React frontend (chart casting + UI)
plus a Python backend that talks to an LLM (OpenAI's GPT API) securely.
Below is everything you need to run it locally, then ship it to AWS.

## How it fits together

```
Browser (frontend/index.html)
   │  computes the birth chart itself (no AI needed for this part)
   │  POST /api/reading  { name, dob, ... , placementsText, nakshatra }
   ▼
FastAPI backend (backend/main.py)
   │  builds the astrologer prompt
   │  calls OpenAI's API using YOUR secret key (kept server-side only)
   │  streams the reply back to the browser as it's generated
   ▼
OpenAI (GPT API)
```

This satisfies the project's core requirements: a real frontend, a backend
that keeps the API key off the client, live LLM responses, and progressive
(streaming) text rendering instead of a single blocking response. The
assignment brief explicitly allows "Anthropic Claude, OpenAI GPT, or
equivalent" — this build uses OpenAI.

## Project structure

```
nakshatra-app/
├── Dockerfile
├── .env.example
├── .gitignore
├── .dockerignore
└── backend/
    ├── main.py           ← FastAPI app + /api/reading endpoint
    ├── requirements.txt
    └── frontend/
        └── index.html    ← the React UI, served by the backend
```

## 1. Get an OpenAI API key

1. Go to https://platform.openai.com and sign in / sign up.
2. Create an API key under **Settings → API keys**.
3. New accounts get a small free trial credit — plenty for building and
   demoing this project. Keep the key secret: never paste it into the
   frontend or commit it to git.

## 2. Run it locally

### Windows — easiest way (double-click launcher)

1. Copy `.env.example` to a new file named `.env` (same folder, top level —
   next to `run_windows.bat`).
2. Open `.env` in Notepad and replace `your_api_key_here` with your real
   OpenAI key. Save.
3. Double-click **`run_windows.bat`**.

That's it — it installs everything it needs the first time (may take a
minute), then starts the server and opens your browser automatically. Leave
that black window open while you use the app; closing it stops the server.
If something's wrong (missing Python, bad key, etc.) it'll print a clear
message and wait for you to read it before closing.

### Manual way (any OS, if you prefer the terminal)

```bash
cd nakshatra-app
cp .env.example .env
# open .env and paste your real key in place of "your_api_key_here"

cd backend
pip install -r requirements.txt
export OPENAI_API_KEY=$(grep OPENAI_API_KEY ../.env | cut -d '=' -f2)
uvicorn main:app --reload --port 8000
```

Open **http://localhost:8000** — you should see the astrology form. Fill it
in and submit; the reading should stream in below the chart.

Quick check that the key is picked up: visit http://localhost:8000/api/health
— it should show `"api_key_configured": true`.

## 3. Build and run with Docker

```bash
cd nakshatra-app
docker build -t nakshatra-app .
docker run --rm -p 8000:8000 --env-file .env nakshatra-app
```

Open http://localhost:8000 again — same app, now running from the container
exactly as it will run on AWS.

## 4. Deploy to AWS (App Runner — simplest path)

App Runner builds/runs your container and gives you a public HTTPS URL
without you having to manage servers, load balancers, or Kubernetes. Free
tier / low cost is enough for this project.

### 4a. Push the image to Amazon ECR

```bash
# one-time setup
aws configure                     # enter your AWS access key, secret, region

export AWS_REGION=us-east-1       # or your preferred region
export AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

aws ecr create-repository --repository-name nakshatra-app --region $AWS_REGION

aws ecr get-login-password --region $AWS_REGION \
  | docker login --username AWS --password-stdin $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com

docker build -t nakshatra-app .
docker tag nakshatra-app:latest $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/nakshatra-app:latest
docker push $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/nakshatra-app:latest
```

### 4b. Create the App Runner service

Easiest via the console:

1. Open **AWS Console → App Runner → Create service**.
2. Source: **Container registry** → **Amazon ECR** → pick the
   `nakshatra-app:latest` image you just pushed.
3. Deployment trigger: **Manual** (fine for a class project).
4. Port: `8000`.
5. Under **Environment variables**, add:
   - `OPENAI_API_KEY` = your real key
   - `OPENAI_MODEL` = `gpt-5-mini`
6. CPU/memory: smallest option is enough.
7. Create & deploy. App Runner gives you a URL like
   `https://xxxxxxxx.us-east-1.awsapprunner.com` — that's your public HTTPS
   URL for the concept note and report.

(You can do the same thing with the `aws apprunner create-service` CLI
command if you prefer scripting it — the console is faster for a one-off.)

### 4c. Cost control

- Set a **budget alert** in AWS Billing → Budgets (e.g. alert at $1) so you
  get an email if anything unexpected starts charging.
- Also worth checking your usage limits/alerts at platform.openai.com —
  a class demo's worth of requests is tiny (a few hundred tokens each), so
  you should stay comfortably within the free trial credit.
- App Runner's smallest instance + low traffic for a class demo should stay
  within a few cents to a couple dollars; delete the service after grading
  if you want zero ongoing cost.

## 5. Security checklist (matches the assignment's requirements)

- [x] API key lives only in the backend's environment variable, never in
      frontend code or git history (`.env` is git-ignored).
- [x] Frontend calls your own `/api/reading` endpoint, not OpenAI directly —
      so the key is never exposed to the browser.
- [x] Streaming response (text renders progressively, not all at once).
- [x] Dockerized with a working Dockerfile.
- [x] Deployable to AWS with a public HTTPS URL.

## 6. What to write in your Concept Note / Report

Since you already have the requirements PDF, here's how this app maps onto it:

- **LLM model & API used:** OpenAI's GPT API (`gpt-5-mini`), via the Chat
  Completions endpoint with `stream: true`.
- **Tech stack:** React (via CDN + Babel, no build step) for the frontend;
  Python FastAPI for the backend; Docker for containerization; AWS App
  Runner for hosting.
- **Architecture:** Browser computes the astronomical chart locally (pure
  math, no AI) → sends the computed placements to the backend → backend
  builds a grounded prompt and streams the model's interpretation back.
- **Prompting strategy:** The prompt pins the model to the *exact* computed
  chart data (signs, houses, nakshatra) so it can't hallucinate placements,
  and enforces a fixed Markdown heading structure for consistent output —
  worth describing in your report as your prompt-engineering approach.

If you'd like, I can also help you draft the actual Concept Note or Project
Report text next.
