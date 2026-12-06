# AI Workflow

## Tools
- **Claude (an agentic assistant with a shell and browser control):** wrote the code, tests and docs; set up GitHub, Turso and Netlify through the candidate's own signed-in accounts (after the candidate confirmed each account); ran the tests; recorded the walkthrough video.
- **Playwright with Chromium/Chrome:** browser tests, locally and on GitHub Actions.
- **Piper TTS:** the video narration. It uses the `en-us-libritts-high` voice, whose training data is CC BY 4.0, so the narration is a synthesized voice, not the candidate's own.

## Process
1. Scoped the work to the listed requirements only, and chose the smallest stack: Express, SQLite/libSQL, and vanilla JS.
2. Generated the server, UI, and an API end-to-end test, then ran the tests locally.
3. Ran a Playwright browser test in real Chrome against a local server. It covers login, formatting, save/reopen, upload, sharing between Alice and Bob, and persistence across a server restart.
4. Moved persistence to Turso (free), so production data doesn't live on a server disk.
5. **Deployment:**
   - Render needed a payment card even for its free instance.
   - Vercel needed an email verification code that couldn't be received.
   - Netlify (free, no card) was used, with a small `serverless-http` wrapper around the unchanged Express app.
6. Tested production from GitHub Actions, because the candidate's network couldn't reach `*.netlify.app` from the browser used for automation.
7. Recorded the walkthrough on GitHub Actions against the live site, then added the narration and published the video to Google Drive.

## Issues found and fixed
- The test runner was pointed at a directory and failed; fixed by pointing it at the test file.
- The "Saved" status text ran into the "Access" label; fixed with a CSS margin.
- **Production crash (`ERR_REQUIRE_ESM`):** `sanitize-html` 2.18 `require()`s the ESM-only `htmlparser2` 12. Local Node 22 allows that, but Netlify's runtime doesn't. Pinning an older `sanitize-html` would have brought back known XSS advisories, so instead the function is bundled with esbuild at build time.
- **Netlify ignored `app/netlify.toml`:** the build log said "No config file", so the bundle step never ran. The config was moved to the repo root (`base = "app"`), and `_redirects` was added for the API route.
- The Turso token appeared in automation screenshots during setup. It was invalidated and replaced, and was never written to any file or the repo.
- Some early browser-test failures were mistakes in the test scripts (ambiguous selectors, missing waits), not app bugs.

## What was verified, and how
- `npm test`: passes locally and on every Netlify build.
- **Production (GitHub Actions, live URL):**
  - Run 47590058526 (`verify`): all 20 checks pass, covering login, formatting, save/reopen, upload, sharing, role enforcement (403 via API) and no JavaScript errors.
  - Run 47590249816 (`video`): recorded the walkthrough, with the same flows passing.
  - Run 47590933463 (`persist`): after a "deploy without cache" redeploy, the document, its formatting, Bob's edit and the sharing are all still there.
- The Turso dashboard shows reads and writes from production.

## Limitations of the verification
- The candidate's own network could not open `*.netlify.app` sites, including other public ones, so the AI couldn't use the app in the candidate's browser. Reviewers on such networks would hit the same problem.
- The narration was generated after recording and aligned to the recorded scene timestamps.

## Human responsibilities
Review the code and docs, watch the video, and submit through the candidate portal.
