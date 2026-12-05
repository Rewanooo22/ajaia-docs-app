# Submission: AJAIA AI-Native Full Stack Developer Assignment

| Item | Value |
|---|---|
| Live application URL | **TO DO BEFORE UPLOAD:** paste your `https://<name>.onrender.com` URL here after deploying (README, "Deploy for free") |
| Test account 1 | `alice@example.com` / `password123` |
| Test account 2 | `bob@example.com` / `password123` |
| Walkthrough video | See `VIDEO_LINK.txt` |

Both test accounts are created automatically when the server starts, so they exist on a fresh deployment.

## Included deliverables
| # | Path | What it is |
|---|---|---|
| 1 | `app/` | Complete source code: `server.js` (API), `public/index.html` (UI), `test/app.test.js` (automated API test), `test/ui_test.py` (browser test), `package.json`, `package-lock.json`, `render.yaml` (free deploy config) |
| 2 | `README.md` | Features, how to run locally, how to deploy for free |
| 3 | `ARCHITECTURE.md` | Design, data model, access control, trade-offs |
| 4 | `AI_WORKFLOW.md` | How AI was used, what was verified, issues found |
| 5 | `SUBMISSION.md` | This file |
| 6 | `VIDEO_LINK.txt` | Walkthrough video link |
| 7 | `screenshots/` | 5 screenshots from the automated browser run (dashboard, editor formatting, sharing, Bob's shared list, Bob's view-only access) |

## Requirements coverage
| Requirement | Where | Verified |
|---|---|---|
| Create, edit, rename, save, reopen documents | UI and `/api/docs` | Browser test and API test |
| Rich-text formatting | Editor toolbar | Browser test (H1, bold, italic, list persisted after reopen) |
| File upload flow | `.txt`/`.md` to new document | Browser test and API test (including rejecting `.exe`) |
| User accounts | Register / login / logout | Browser test and API test |
| Sharing with clear ownership and access | view/edit roles; owner-only rename, share, delete | Browser test (Alice to Bob) and API test |
| Persistence | SQLite locally; Turso in production | Local restart persistence tested; deployed Turso not yet tested |
| Validation and error handling | Server checks and UI error banner | Both tests |
| Automated test | `npm test` | Passes |
| Free deployment | Render free plus Turso free | Config ready; **deployment is your manual step** |

## Before you upload (manual checklist)
1. Deploy, following README "Deploy for free" (about 10 minutes, free accounts, no card).
2. On the live URL, log in as Alice, create and save a document, and share it with Bob. Log in as Bob in a private window and confirm he sees it. Redeploy or wait for spin-down, then confirm the document is still there.
3. Paste the live URL into the table above.
4. Record the 3–5 minute video (script below), then put the link in `VIDEO_LINK.txt`.

## Walkthrough video script (3–5 min)
1. **(0:30) Intro:** open the live URL. Explain the stack (Express, libSQL/Turso, vanilla JS) and the folder layout.
2. **(1:00) Documents:** log in as Alice. New document, type a heading, some bold and italic text, and a bullet list. Rename it, Save, go Back, and reopen it to show the formatting persisted.
3. **(0:45) Upload:** upload a `.txt` file to show it opens as a new document. Try another file type to show the validation error.
4. **(1:00) Sharing:** share with `bob@example.com` as view. In a private window, log in as Bob: the document is under "Shared with me" with the owner shown, and it is read-only. As Alice, switch Bob to edit. Bob edits and saves, and can't rename, share, or delete. Alice reopens and sees Bob's edit.
5. **(0:45) Quality:** run `npm test` (passes). Point to the access-control table and sanitization in ARCHITECTURE.md, and to AI_WORKFLOW.md.
6. **(0:20) Limitations:** manual save with no real-time co-editing; free tier cold start of up to about a minute.
