# LiftPlan notifications

Sends alerts to the phone while LiftPlan is closed: set-timer rounds, and the next set when a rest ends. An Apple Watch shows them while the iPhone is locked. Runs on Cloudflare's free plan.

- Each phone gets its own Durable Object, which holds its push address and upcoming alert times, and wakes itself with an alarm.
- The signing keys are made on first use and stay inside Cloudflare. There are no secrets in this repo.
- It holds alert times and wording. With "Next set when rest ends" on, the wording is the next lift, weight and reps; each rest replaces the last, and it is deleted once sent. Workout history and heart rate are never sent here.

Live at https://liftplan-push.gabecarv.workers.dev. First published 2026-12-24 through the Cloudflare connector. Pushing to GitHub does not update it: after changing `push/src/index.js`, publish it again with `npx wrangler deploy` or the connector.
