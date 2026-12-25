# TapIn AI Coaching — development package

TapIn is a gameplay-coaching prototype with a responsive player workspace, a multi-game coaching selector, video upload, sampled-frame AI feedback, timestamped review markers, saved review retrieval/deletion, and tournament endpoints.

## Current verified behavior

- The browser workspace is served by the FastAPI application.
- Video uploads are limited to **250 MB** in the current server code.
- Each anonymous browser UUID receives **two free AI reviews**. This is a browser-level prototype limit, not verified person-level account enforcement; clearing browser storage or using another device can create a different visitor ID.
- The analysis service samples up to 12 images from the first two minutes of an uploaded clip. It does not continuously inspect every frame, track live matches, or independently verify match statistics.
- Saved coaching reviews, review counts, and tournament records are stored in SQLite.
- The interface includes a game selector, five coaching styles, selectable fundamentals, a coaching report area, timestamp markers, and saved-review controls.
- Some areas (including live streaming, quests/rewards, player identity/cross-device history, and parts of the analytics display) are previews or not connected to production services. Do not present demo content as real player or match data.

## Local development

Requires Python 3.10+.

1. Install dependencies: `python -m pip install -r requirements.txt`
2. Set `OPENAI_API_KEY` as a server environment variable. Keep it private; never put it in browser code or commit it.
3. Start the app: `python -m uvicorn server:app --host 127.0.0.1 --port 8000`
4. Open `http://127.0.0.1:8000`.

## Deployment and data safety

- Deploy behind HTTPS on a trusted host. Route the website and `/api/*` to the FastAPI service.
- The server uses SQLite at `TAPIN_DB` when configured, otherwise `reviews.sqlite3` beside the application. **A durable mounted disk or managed database must be verified on the deployed host before treating saved data as persistent across deploys or restarts.** The repository alone does not establish the current Render disk configuration.
- Before changing schemas, storage, authentication, or deployment configuration, take a verified backup and perform a read-back check. Never delete or overwrite existing customer data as part of a UI refresh.
- Add account authentication, cross-device history, abuse controls, rate limits, origin restrictions, privacy policy, encryption/storage controls, usage monitoring, and spending caps before a public launch.
- Each successful AI analysis incurs API usage costs paid by the project owner. Configure provider-side spending limits and monitor usage.
- The current anonymous UUID limit is not robust account-level enforcement. Do not describe it as secure per-person entitlement enforcement.

## Product and monetization guardrails

The approved direction is free browsing, two free AI coaching clips, then optional individual purchases. A planned $2/month subscription and optional microtransactions are additional revenue ideas; payment activation, pricing changes, and new paid infrastructure require owner approval.

## Production readiness

This is a development starter, **not a production-ready service**. The UI and endpoints must be tested with real configuration and representative users. Verify backups, durable storage, account security, privacy controls, payments, Android/desktop behavior, and deployment recovery before public launch.
