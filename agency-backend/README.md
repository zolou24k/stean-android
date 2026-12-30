# BMO Agency Backend — M1 Foundation

This is the first backend foundation for BMO's AI Agency Builder. It provides a versioned API, SQLAlchemy relational records, basic bearer-token protection, audit events, prospect CRUD/listing, and idempotent queued-job records.

**Important:** jobs are only recorded as queued. There is no worker, internet discovery, AI model, website generator, demo host, email integration, or live agency automation in M1.

## Local setup

Use Python 3.11+ in a local development environment.

```bash
cd agency-backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Set `BMO_AGENCY_API_TOKEN` to a long random secret in your local environment or .env file. Never commit .env or put this token in the Android APK/WebView. The current API requires a bearer token for prospect and job routes.

Run:
```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Health: `GET http://127.0.0.1:8000/health`
Interactive API docs: `http://127.0.0.1:8000/docs`

Use `Authorization: Bearer YOUR_LOCAL_TOKEN` for protected API requests.

## Database

SQLite is the default local-development database. Configure `BMO_AGENCY_DATABASE_URL` to a PostgreSQL SQLAlchemy URL for a hosted environment. M1 uses SQLAlchemy metadata creation for the initial schema; production deployment needs versioned migrations, managed PostgreSQL, backup/restore, and access controls.

## Tests

```bash
pytest -q
```

Tests use an in-memory SQLite database and mock dependency overrides; they do not call external services or send messages.

## Security and current limitations

- Keep secrets in server-side environment/secrets storage only.
- Do not expose this service directly to the public internet until TLS, production auth, CORS policy, rate limiting, migration, monitoring, and threat review are completed.
- API token is a simple initial bearer gate, not production identity/role-based auth.
- Prospect deduplication is currently a normalized name check; stronger domain/location matching and user review are needed.
- Job records do not execute. A worker and explicit approval workflow are later milestones.
- No external provider is configured, and no paid service is enabled.


## Creator public research discovery

The authenticated `GET /api/v1/creator/research/discover` endpoint collects Google Trends US daily RSS signals and optional configured public RSS feeds. To attach results to a Creator job, pass its `job_id`; the API records source URLs and metadata in the research provenance ledger, skips duplicate URLs for that job, and adds an audit event.

Optional feed configuration uses `BMO_RESEARCH_FEED_URLS`, containing newline-separated HTTPS URLs. Supported feed shapes are:
- YouTube public channel RSS: `https://www.youtube.com/feeds/videos.xml?channel_id=PUBLIC_CHANNEL_ID`
- Reddit public community RSS: `https://www.reddit.com/r/COMMUNITY/.rss`

Only those host/path patterns are accepted. At most eight configured feeds are read; redirects are disabled, requests time out, and each response is size-limited. This does not provide platform-wide search, comments ingestion, or fact-checking. Treat results as idea-discovery signals and independently verify factual claims before scripting. Tests mock feed responses and do not access external services.


## Scheduled research workflow

The repository workflow `.github/workflows/research-discovery.yml` runs every six hours or by manual dispatch. After a backend is deployed and the repository secrets `BMO_BACKEND_URL` and `BMO_AGENCY_API_TOKEN` are configured, it creates or reuses an idempotent Creator research record and attaches up to 30 discovered signals to that record. The workflow only discovers and records leads; it does not generate a script, verify facts, publish content, or connect a YouTube account. Without both secrets, it skips without making a network request.



## Retrieved research evidence snapshots

For a recorded source, call the authenticated `POST /api/v1/creator/research/fetch-source` endpoint with its `source_id`. The bounded reader accepts public HTTPS HTML pages only, resolves the hostname and rejects non-public IP answers, disables redirects and environment proxy inheritance, uses an eight-second timeout, and caps each response at 1 MB. It extracts readable text (up to 30,000 characters), stores a SHA-256 hash and retrieval timestamp, and exposes snapshot metadata through `GET /api/v1/creator/research/snapshots?job_id=...`.

The claim-support screen now includes retrieved page text when available, while still grouping evidence by distinct hostname. It remains lexical/heuristic screening: page retrieval, hashes, source scores, and multi-host text overlap do not establish source authenticity, context, independence, or factual truth. Pages may contain misleading or adversarial content; treat extracted text as untrusted input. No browser execution, JavaScript, PDF parsing, redirect following, or automatic publication occurs. DNS is checked before retrieval, but this initial adapter is not a substitute for production-grade egress controls and network isolation. Existing deployments need a versioned database migration for the new snapshot table before rollout.



## YouTube channel identity connection

The authenticated `POST /api/v1/youtube/connect` endpoint starts Google OAuth with PKCE and requests only the `youtube.readonly` scope. The callback confirms exactly one channel through the YouTube Data API, stores access/refresh tokens encrypted with a server-side Fernet key, and records an audit event. `GET /api/v1/youtube/status` returns channel identity and connection status without returning credentials. `POST /api/v1/youtube/disconnect` removes the stored connection.

Configure `BMO_YOUTUBE_CLIENT_ID`, `BMO_YOUTUBE_CLIENT_SECRET`, `BMO_YOUTUBE_REDIRECT_URI`, and `BMO_YOUTUBE_TOKEN_ENCRYPTION_KEY` only in the backend deployment's secret manager. The redirect URI must exactly match the HTTPS callback registered in the Google Cloud OAuth client. Generate the Fernet key securely and retain it: losing it makes stored tokens undecryptable. Never place these values in the Android app or commit them to source.

This milestone connects and confirms channel identity only. Upload, private video transfer, public publishing, comments, and analytics are not implemented or enabled. Google OAuth consent-screen setup, authorized domains, policy review, deployment secrets, and the account owner's sign-in/permission approval are still required before a real connection can occur. Existing deployments should run the backend so SQLAlchemy creates the two new OAuth tables; production deployments still need formal versioned migrations and managed database operations.


## ElevenLabs speech synthesis

The authenticated `POST /api/v1/speech/elevenlabs/synthesize` endpoint turns reviewed text into MP3 audio and returns it to the Android dashboard for playback. `GET /api/v1/speech/status` reports whether the server-side speech configuration is present without exposing credentials.

Configure `BMO_ELEVENLABS_API_KEY` and `BMO_ELEVENLABS_VOICE_ID` only in the backend deployment's secret manager. Never place the ElevenLabs API key in the Android APK, source control, or chat. The dashboard's ElevenLabs test control uses the existing backend address and session-only API token. The uploaded voice sample is a reference/demo asset only; it is not a trained voice or provider voice ID. This adapter calls the configured ElevenLabs voice for new speech, is bounded to 5,000 characters per request and 12 MB response audio, disables redirects, and does not publish or send anything externally. Account quota and provider setup are required. The route is covered by mocked tests; live ElevenLabs playback and physical Android device behavior have not been verified.
