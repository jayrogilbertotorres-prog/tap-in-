# TapIn free-mode execution playbook

This playbook is designed to make progress using the existing GitHub + Render setup and organic channels. It does not authorize new spending, paid services, or production data migrations.

## Operating constraints

- Keep the current Render free service; do not upgrade or add paid infrastructure without Jayro's approval.
- Keep the existing repository and app. No rewrite.
- Preserve saved clips, reviews, visitor counts, and customer data.
- No paid ads, creator fees, or new subscriptions during this preparation phase.
- Treat any unverified deployment, account, payment, or analytics behavior as unverified.

## Verified baseline (Dec 25, 2026)

- Repository: `jayrogilbertotorres-prog/tap-in-`.
- Render service: `tap-in-coach`, free plan, connected to the repository's `main` branch with auto-deploy on commits.
- Latest observed deploy: live after the README accuracy update.
- Current product behavior is described in the root README. It is a development prototype, not production-ready.
- Anonymous browser UUIDs receive two free reviews; this is not secure account-level entitlement enforcement.
- AI analysis samples up to 12 frames from the first two minutes; it is not continuous match tracking.
- Durable persistence across deploys/restarts and cross-device account history remain to be verified.

## First work sequence

### A. Safety and reliability
1. Inspect Render service storage/disk configuration and current database path.
2. Confirm whether a persistent disk is attached and mounted. Do not infer persistence from SQLite alone.
3. If the database contains live customer data, take a verified backup before any schema or storage changes.
4. Run a controlled persistence test only in a safe test environment: create a test review, read it back, restart/redeploy only with approval and backup, then read it back again.
5. Add an operational health check and a simple release checklist.

### B. Product readiness
1. Use the approved middle screenshot as the main desktop design target; combine the first screenshot's navigation and third screenshot's analytics.
2. Keep existing upload, playback, review-save, review-delete, and coaching workflows intact.
3. Make report tabs (Mistakes, Strengths, Tips, Next Steps) show only supported analysis output.
4. Never fabricate K/D, win rate, player positions, heat maps, or game events. Show “not available from this clip” where data is not available.
5. Make unavailable features visibly marked as preview rather than implying they are connected.
6. Test Android and desktop layouts, large uploads, invalid files, API failures, saved review retrieval/deletion, and two-review limit behavior.

### C. No-cost launch preparation
- Create short, authentic demonstration clips using footage we have permission to publish.
- Show one real coaching observation, the timestamp, and a practical next step; do not claim guaranteed rank gains.
- Publish organically to TikTok, YouTube Shorts, and relevant gaming communities where self-promotion is allowed.
- Build a small feedback group of 10–20 players before broad promotion.
- Ask testers to complete one clear task: upload a clip, review the feedback, save it, and return later.
- Collect structured feedback: usefulness, accuracy, clarity, time-to-result, upload issues, and whether they would use it again.
- Do not publish user clips, usernames, voice, or match details without explicit permission.

## Organic content schedule (repeat weekly)

| Day | Content | Goal |
|---|---|---|
| Monday | 20–40 second “one mistake, one fix” clip | Demonstrate coaching value |
| Wednesday | Short product walkthrough with real, consented footage | Explain the workflow |
| Friday | Before/after practice reflection from a volunteer tester | Build trust without promising outcomes |
| Sunday | Community question or feedback summary | Learn what players need |

## Early funnel metrics

Track weekly, even if initially in a simple spreadsheet:
- Visits to the TapIn landing page
- New registrations (once account signup is actually live)
- First clip uploads
- Completed AI reviews
- Saved reviews
- Returning players within 7 days
- Paid conversions and revenue (only after payment flow is live and tested)
- Support issues and analysis failures

Do not report vanity metrics as customers. Separate visitors, registered accounts, active players, paying subscribers, and microtransaction buyers.

## Initial learning targets (not forecasts)

- Recruit 10–20 testers.
- Get at least 10 complete clip-to-saved-review journeys.
- Interview 5 testers about accuracy and usefulness.
- Fix the top three friction points before expanding acquisition.
- Only then test a small paid campaign, and only with Jayro's explicit budget approval.

## Monetization guardrails

- Preserve free browsing and the approved two free AI clips.
- Optional one-off coaching purchases, the planned $2/month subscription, and cosmetic/utility microtransactions are separate revenue hypotheses.
- Do not enable payments, change prices, or create paid entitlements until the payment implementation, refund handling, and access rules are tested and Jayro approves.
- Avoid pay-to-win mechanics. Cosmetics and convenience are safer early experiments than competitive advantages.

## Release checklist

- [ ] Existing data backup verified before risky changes.
- [ ] Storage persistence confirmed on the actual deployed service.
- [ ] Desktop and Android smoke tests passed.
- [ ] Upload, playback, analysis, save, and delete tested.
- [ ] AI limitations clearly disclosed.
- [ ] No fake match statistics or heat maps.
- [ ] Privacy/consent for uploaded footage documented.
- [ ] Payments remain disabled until explicitly approved and tested.
- [ ] Latest deploy status checked after every code change.
