# The funground test site

A copy of the [funground website](https://funground-hq.github.io/) for trying changes before learners get them:
<https://funground-hq-test.github.io/>. It can be broken at any time. Learners should use the real site.

Nothing is edited here. `.github/workflows/test-site.yml` builds the website from funground's public repositories, and
`tools/make_test_copy.py` points the copy at the test addresses, adds the "Test site" strip and keeps it out of search engines.

- **Which versions it shows:** `versions.json` has one line for each part: `funground`, `web` (funground-web), `site` (the website),
  `run` (the sketch runner), and `circuits` and `physics` (for the page below). Each is `main`, a branch, a tag or a full commit. To try a version, or to hold test still while
  somebody checks it, change the line and commit: the site builds at once, and keeps that version until the line changes again.
  After a change to `run`, also start *Test runner* by hand in
  [funground-test-run](https://github.com/funground-test-run/funground-test-run.github.io/actions), then *Test site* here.
- **New things we're making** (<https://funground-hq-test.github.io/new/>): solids, circuits and physics, before they are released. The
  page is `new/index.md` here, so it can never reach the real site; its pictures come from the three projects. The 3D physics
  demo is a copy of the branch `gh-pages` of funground-physics.
- **Learner pages of the new parts** (under Learn, "New: solids, physics, circuits"): `tools/add_learn_pages.py` copies the pages of solids, physics
  and circuits to `new/` in the build and adds them to the menu of the copy it builds. Live is not touched. S-507 (learning content for
  solids, physics and circuits on the test site).
- **When it changes:** on a change here, and every three hours, so a part set to `main` stays up to date. The strip on each page
  says what is showing.
- **What passed:** after each build a check opens the site as a phone and runs a sketch. The four commits of a build that passes are
  added to `passed.jsonl` on the branch `passed`. The real site publishes only sets that are in that list.
- **Sketches** run on <https://funground-test-run.github.io/>, built by its own repository. They need a separate address from
  Play, so each is in an organisation of its own.
- **Does not work here:** signing in to GitHub.
- GitHub pauses timed builds in a public repository after 60 days without a change to it. The Actions page then shows a button to
  turn them on again.
