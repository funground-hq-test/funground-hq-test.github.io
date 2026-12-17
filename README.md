# The funground test site

A copy of the [funground website](https://funground-hq.github.io/) for trying changes before learners get them:
<https://funground-hq-test.github.io/>. It can be broken at any time. Learners should use the real site.

Nothing is edited here. `.github/workflows/test-site.yml` builds the website from funground's public repositories, and
`tools/make_test_copy.py` points the copy at the test addresses, adds the "Test site" strip and keeps it out of search engines.

- **When it changes:** every three hours, from `main` of funground, funground-web and the website.
- **To update it now, or to try a branch:** Actions, *Test site*, *Run workflow*. Leave `main`, or type a branch name. The branch
  stays until the next timed build. The strip on each page says what is showing.
- **Sketches** run on <https://funground-test-run.github.io/>, built by its own repository. They need a separate address from
  Play, so each is in an organisation of its own.
- **Does not work here:** signing in to GitHub.
- GitHub pauses timed builds in a public repository after 60 days without a change to it. The Actions page then shows a button to
  turn them on again.
