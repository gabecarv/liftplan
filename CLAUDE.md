# LiftPlan

`index.html` is the whole app. A push to `main` deploys it, so nothing goes there until its owner has approved a test version.

## When you change Coach, change its page

`coach.html` explains Coach's rules to the people who use it. It has to match the code, so it changes in the same commit:

1. Fetch `main` first, then run `node tools/coach_doc.mjs`. It lists the Coach code that changed since the page was last checked, what changed in it, and which parts of the page describe it. Older misses show up too. Fix those as well.
2. Read those parts of `coach.html` against the new code and correct them. Plain words, short sentences, and only what the code really does.
3. If a rule changed, add a line at the top of "What's changed", in the words a lifter would use, with this release's build number.
4. Check the worked numbers with `page-numbers.js check` (`write` updates them), and what the page tells people about their own plans with `page-real.js 1 12`. Both run made-up workouts through the real Coach. They're in the project files, in `liftplan-preview/coach-tests`.
5. Bump `BUILD`, then run `node tools/coach_doc.mjs stamp`. New functions get filed as `part:name`, or `skip:name` for screens and helpers. If only screens or wording changed, add `--wording`.

The page shows one short part at a time, and each `<section>` is a part. A new one needs an `id`, an `<h2>` and a `data-step` (1 to 5, or `about`). The list on the first page, the Next link and the count fill themselves in. Keep a part under about three phone screens.

People see their own numbers in it. `coachPage()` in `index.html` runs the real Coach on a copy of their data when they tap How Coach works, and leaves the result in `sessionStorage` for `coach.html` to read on the same phone. Without a plan, the page shows the made-up lifter in its `coachNumbers` block. A new quiz question needs a line in `out.you` in `coachPage()`, and `data-a` on its row under "What your answers change".

The tool watches the Coach sections of `index.html`. If you change what Coach does from somewhere else, such as the exercise list or muscle tags, check the page yourself.

When someone opens the page it compares itself with the live app, and lists the parts that may be out of date at the top. Seeing that list means step 5 was missed.

## Every release: check the privacy policy

`privacy.html` tells people what LiftPlan saves and sends. GitHub won't release the app while the two disagree, so check before pushing to `main`:

1. Run `node tools/privacy_doc.mjs`. If it says up to date, there's nothing to do. The release puts the new build and date on the page by itself.
2. If it lists something, read those parts of `privacy.html` against the new code and correct them. Plain words, and only what the code really does.
3. If people's data is handled differently, add a dated line at the top of "What's changed".
4. Run `node tools/privacy_doc.mjs stamp`. File each new thing as `part:name`, or `skip:name` if it isn't about the person, such as a color setting. If nothing about people's data changed, add `--wording`.

Never skip something just to get a release out. A new place that receives data, a new kind of data or a new online service always belongs in the policy. An outside script can load more scripts of its own, which the tool can't see, so check those by hand.
