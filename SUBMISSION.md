# Submission: AJAIA AI-Native Full Stack Developer Assignment

**Candidate:** Rewan Hany

| Item | Value |
|---|---|
| Live application URL | https://rewan-ajaia-docs.netlify.app |
| Test account 1 | `alice@example.com` / `password123` |
| Test account 2 | `bob@example.com` / `password123` |
| GitHub repository | https://github.com/Rewanooo22/ajaia-docs-app |
| Walkthrough video (about 3.5 min) | https://drive.google.com/file/d/1mZfKpM2ICkWuf9DaX_Q--Z_3ruhV6tcf/view?usp=sharing (also in `VIDEO_LINK.txt`) |
| Submission folder (Google Drive) | https://drive.google.com/drive/folders/1nUT4Ivv9tGJbkqHmiXrH8wYMx4FvIrJU |

Both test accounts are created automatically by the app, so they always exist. In production, Alice owns a sample document, "Project Plan", which is shared with Bob as an editor.

## Included deliverables
| # | Path | What it is |
|---|---|---|
| 1 | `app/` | Complete source code: `server.js` (API), `public/index.html` (UI), `public/_redirects`, `netlify/handler.js` (Netlify Function wrapper), `test/app.test.js` (automated API test), `test/ui_test.py` (local browser test), `package.json`, `package-lock.json` |
| 2 | `netlify.toml` | Free deployment config (Netlify) |
| 3 | `e2e/` and `.github/workflows/e2e.yml` | Production browser tests and walkthrough recording, run on GitHub Actions |
| 4 | `README.md` | Features, how to run, test and deploy |
| 5 | `ARCHITECTURE.md` | Design, data model, access control, trade-offs |
| 6 | `AI_WORKFLOW.md` | How AI was used, issues found, what was verified |
| 7 | `SUBMISSION.md` | This file |
| 8 | `VIDEO_LINK.txt` | Walkthrough video link |
| 9 | `screenshots/` | 11 screenshots of the live production app, taken by the automated production test |
| 10 | `AJAIA_walkthrough_video.mp4` | The walkthrough video (Google Drive folder only) |

## Requirements coverage
| Requirement | Where | Verified on production |
|---|---|---|
| Create, edit, rename, save, reopen documents | UI and `/api/docs` | Yes (run 47590058526) |
| Rich-text formatting | Editor toolbar | Yes: heading, bold, italic and list still there after reopen |
| File upload flow | `.txt`/`.md` to new document; other types rejected | Yes |
| User accounts | Register / login / logout | Yes: Alice and Bob |
| Sharing with clear ownership and access | view/edit roles; owner-only rename, share, delete | Yes: UI and API (403) checks |
| Persistence | Turso database | Yes: after a redeploy without cache (run 47590933463) |
| Validation and error handling | Server checks and UI error banner | Yes: bad login, bad upload, unknown share email |
| Automated test | `npm test` (also runs on every Netlify build) and production E2E | Passes |
| Free deployment | Netlify free plus Turso free | Live |

Production test runs: https://github.com/Rewanooo22/ajaia-docs-app/actions (results and screenshots are on the `e2e-results` branch).

## Notes for reviewers
- The first request after a period of no traffic can take a few seconds while the serverless function starts.
- The app is hosted on `*.netlify.app`. A network that blocks that domain won't be able to open it; the candidate's own home network blocked it during testing, while GitHub's servers reached it normally.
- The video narration is a synthesized voice. See AI_WORKFLOW.md.
