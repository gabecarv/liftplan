# LiftPlan notifications

Sends set-timer alerts to the phone while LiftPlan is closed. Runs on Cloudflare's free plan.

- Each phone gets its own Durable Object, which holds its push address and upcoming alert times, and wakes itself with an alarm.
- The signing keys are made on first use and stay inside Cloudflare. There are no secrets in this repo.
- Workouts, reps and heart rate are never sent here.

Deploy: Cloudflare dashboard, import this repo with the project name `liftplan-push`. Settings are in `wrangler.jsonc` at the top of the repo.
