# Docs App (AJAIA assignment MVP)

A minimal document editor with user accounts, rich-text documents, a file upload flow, and sharing.

- **Live app:** https://rewan-ajaia-docs.netlify.app
- **Reviewer logins:** `alice@example.com` / `password123` and `bob@example.com` / `password123`

## Features
- Register / log in / log out (email + password, cookie session)
- Create, rename, edit, save, and reopen documents
- Rich text: bold, italic, underline, H1, H2, paragraph, bullet list, numbered list
- Upload a `.txt` or `.md` file (max 1 MB); it becomes a new editable document
- Share a document with another registered user as **view** or **edit**; the owner can change or remove access, or delete the document
- The dashboard separates "My documents" (owned) from "Shared with me" (shows owner and your role)
- Data persists in a database: a local SQLite file in development, Turso (hosted SQLite/libSQL) in production

The two demo accounts are created automatically on start if they don't exist.

## Run locally
Requires Node.js 20+.
```
cd app
npm install
npm start          # http://localhost:3000 (data stored in app/data.db)
npm test           # API end-to-end test
```

## Tests
- `app/test/app.test.js` (`npm test`): API end-to-end test (auth, validation, CRUD, sanitization, roles, upload). It also runs on every Netlify build.
- `app/test/ui_test.py`: Playwright browser test for a local server (`python3 app/test/ui_test.py http://localhost:3000 screenshots main`).
- `e2e/prod_e2e.py`: production check against the live URL, run from GitHub Actions (`.github/workflows/e2e.yml`, manual trigger). Modes: `verify` (all flows, then deletes its test documents), `video` (records the walkthrough), `persist` (checks data after a redeploy). Results are pushed to the `e2e-results` branch.

## Deployment (free: Netlify + Turso)
- **Hosting:** Netlify free plan. `netlify.toml` (repo root, `base = "app"`) runs `npm test`, then `npm run build`, which bundles `app/netlify/handler.js` (a `serverless-http` wrapper around the same Express app) with esbuild into one Netlify Function. `app/public/_redirects` sends `/api/*` to that function, and `app/public` is served as static files.
- **Database:** Turso free plan. Environment variables on Netlify: `DATABASE_URL` (`libsql://<db>.turso.io`) and `DATABASE_AUTH_TOKEN` (stored as a secret value). Tables and demo accounts are created on first request.
- Render and Vercel were tried first. Render asked for a payment card even for its free instance, and Vercel required an email verification code that couldn't be received.

To deploy your own copy: create a Turso database and token, import the GitHub repo into Netlify (the settings come from `netlify.toml`), add the two environment variables, and deploy. Never commit the token: `.gitignore` excludes `.env*` and local `*.db` files.

## Tech
Node 20+, Express 5, `@libsql/client`, multer (upload), sanitize-html, serverless-http, esbuild (build only). Vanilla HTML/JS front end with `contenteditable`.

## Out of scope
Real-time co-editing, version history, comments, password reset, email verification, non-text uploads.
