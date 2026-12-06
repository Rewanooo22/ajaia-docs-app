# Docs App (AJAIA assignment MVP)

A minimal document editor with user accounts, rich-text documents, a file upload flow, and sharing.

## Features
- Register / log in / log out (email + password, cookie session)
- Create, rename, edit, save, and reopen documents
- Rich text: bold, italic, underline, H1, H2, paragraph, bullet list, numbered list
- Upload a `.txt` or `.md` file (max 1 MB); it becomes a new editable document
- Share a document with another registered user as **view** or **edit**; the owner can change or remove access, or delete the document
- The dashboard separates "My documents" (owned) from "Shared with me" (shows owner and your role)
- Data persists in a database (local SQLite file in development, Turso hosted SQLite in production)

## Demo accounts
Created automatically on every server start, if missing:
- `alice@example.com` / `password123`
- `bob@example.com` / `password123`

## Run locally
Requires Node.js 20+.
```
cd app
npm install
npm start          # http://localhost:3000 (data stored in app/data.db)
npm test           # API end-to-end test
```
Optional browser test (needs Python `playwright` and Chrome): start the server, then
`python3 test/ui_test.py http://localhost:3000 ../screenshots main`.

## Deployment (free: Vercel Hobby + Turso Free)
The live app runs on **Vercel** (Hobby plan, no card) with data in **Turso** (free hosted SQLite/libSQL, persistent). Vercel was chosen over Render because Render now asks for a payment card even for its free instance.

- `app/api/index.js` wraps the same Express app as a single Vercel serverless function; `app/vercel.json` routes `/api/*` to it and serves `app/public/` as static files.
- Locally the app uses a SQLite file; in production `DATABASE_URL` points to Turso. Tables and the two demo accounts are created automatically on start.

To deploy your own copy:
1. **Turso:** create a database at https://app.turso.tech, copy its URL (`libsql://...turso.io`) and create a database token.
2. **Vercel:** New Project, import the GitHub repo, set **Root Directory = `app`** and **Framework Preset = Other**.
3. Add environment variables `DATABASE_URL` and `DATABASE_AUTH_TOKEN` (mark the token as sensitive), then Deploy.

Never commit the token: `.gitignore` excludes `.env*` and local `*.db` files.

## Tech
Node 20+, Express, `@libsql/client` (SQLite / Turso), multer (upload), sanitize-html. Vanilla HTML/JS front end with `contenteditable`; no build step. Hosted on Vercel (serverless function) with Turso.

## Out of scope
Real-time co-editing, version history, comments, password reset, email verification, non-text uploads.
