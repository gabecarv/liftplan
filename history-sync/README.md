# LiftPlan sync

Keeps workouts and the plan the same on every device. Runs on Cloudflare's free plan.

- Everything is locked on the device (AES-GCM) with a key made from the sync code. The code and the key never come here, so this service can't read what it stores. It can see how many records there are, their sizes and when they change.
- Each sync code gets its own Durable Object with one table of locked records. A deleted record stays as a locked "deleted" note so other devices learn about it.
- Every record has a version number. A device must name the version it last saw, or the change is refused and the device merges first. That is how two offline devices can't overwrite each other unseen.
- `/wipe` deletes everything for one code.

The app's side is the "Sync between devices" section of `index.html`.

Pushing to GitHub does not update this service. After changing `index.js`, run `npx wrangler deploy` in this folder.
