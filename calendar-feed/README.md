# LiftPlan calendar

Serves the schedule as a calendar that Apple Calendar can subscribe to. Runs on Cloudflare's free plan.

- Off until it's turned on in the app. Holds workout names, dates, times, sets and weights. No history, heart rate or name.
- The phone keeps a private id. The calendar link is a one-way hash of it, so the link can read the calendar but not change it. Anyone with the link can read it.
- Turning it off in the app deletes the stored copy.

Live at https://liftplan-calendar.gabecarv.workers.dev, published through the Cloudflare connector. Pushing to GitHub does not update it: after changing `index.js`, run `npx wrangler deploy` in this folder or use the connector.
