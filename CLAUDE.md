# LiftPlan

`index.html` is the whole app. A push to `main` deploys it, so nothing goes there until its owner has approved a test version.

## When you change Coach, change its page

`coach.html` explains Coach's rules to the people who use it. It has to match the code, so it changes in the same commit:

1. Fetch `main` first, then run `node tools/coach_doc.mjs`. It lists the Coach code that changed since the page was last checked, what changed in it, and which parts of the page describe it. Older misses show up too. Fix those as well.
2. Read those parts of `coach.html` against the new code and correct them. Plain words, short sentences, and only what the code really does.
3. If a rule changed, add a line at the top of "What's changed", in the words a lifter would use, with this release's build number.
4. Check the worked numbers with `page-numbers.js check` (`write` updates them). It runs made-up workouts through the real Coach. It's in the project files, in `liftplan-preview/coach-tests`.
5. Bump `BUILD`, then run `node tools/coach_doc.mjs stamp`. New functions get filed as `part:name`, or `skip:name` for screens and helpers. If only screens or wording changed, add `--wording`.

The tool watches the Coach sections of `index.html`. If you change what Coach does from somewhere else, such as the exercise list or muscle tags, check the page yourself.

When someone opens the page it compares itself with the live app, and lists the parts that may be out of date at the top. Seeing that list means step 5 was missed.
