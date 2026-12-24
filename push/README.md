# LiftPlan notifications

Sends set-timer alerts to the phone while LiftPlan is closed. Runs on Cloudflare's free plan.

- Each phone gets its own Durable Object, which holds its push address and upcoming alert times, and wakes itself with an alarm.
- The signing keys are made on first use and stay inside Cloudflare. There are no secrets in this repo.
- Workouts, reps and heart rate are never sent here.

Live at https://liftplan-push.gabecarv.workers.dev. First published 2026-12-24 through the Cloudflare connector. Pushing to GitHub does not update it: after changing `push/src/index.js`, publish it again with `npx wrangler deploy` or the connector.
