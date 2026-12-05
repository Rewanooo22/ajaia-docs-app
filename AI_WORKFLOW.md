# AI Workflow

## Tools
Claude (an agentic coding assistant with a shell) wrote the code, tests, and documentation from the assignment brief. Playwright with headless Chrome was used for browser testing.

## Process
1. Scoped the work to the listed requirements only, and chose the smallest stack: Express, SQLite/libSQL, and vanilla JS.
2. Generated the server, UI, and an API end-to-end test, then ran the tests.
3. Review round: replaced local-file-only SQLite with `@libsql/client`, so that production data lives in Turso's free persistent database instead of Render's ephemeral disk.
4. Wrote a Playwright script and ran it against the live local server in real Chrome. It covers login, rich-text formatting, save/reopen, upload, sharing between Alice and Bob (view, then edit), and persistence after a server restart. Screenshots in `/screenshots` come from that run.

## Issues found and fixed
- The test runner was pointed at a directory and failed; fixed by pointing it at the test file.
- The "Saved" status text ran into the "Access" label in the editor header; fixed with a CSS margin.
- Two early browser-test failures turned out to be problems in the test script itself (an ambiguous `text=P` selector, and an assertion that didn't wait for the page). Neither was an app bug, and both were fixed in the script.

## What was verified, and how
- `npm test`: passes.
- Browser test: all 21 checks pass, plus the restart-persistence check, with no JavaScript errors.

## What was not verified by the AI
- The deployed instance. Deploying requires the candidate's own GitHub, Render, and Turso accounts, so the remote Turso connection and the live URL were not exercised. `@libsql/client` uses the same API for local files and Turso, but this specific deployment is untested until it is done. See the checklist in SUBMISSION.md.

## Human responsibilities
Review the code, create the free accounts, deploy, verify the live URL, and record the walkthrough video.
