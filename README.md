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

## Deploy for free (Render + Turso)
Render's free web services have an ephemeral filesystem, so the app stores data in Turso (free plan, no credit card, persistent hosted SQLite). The app code is identical in both places; only `DATABASE_URL` changes.

1. **Create the database (Turso):** sign up at https://app.turso.tech, then create a database (dashboard "Create Database", or CLI `turso db create docs-app`).
   Copy the **database URL** (`libsql://docs-app-<you>.turso.io`) and create an **auth token** (dashboard "Generate Token", or `turso db tokens create docs-app`). Tables are created automatically on first start.
2. **Push the code to GitHub:** create a new repository whose root is the contents of the `app/` folder (so `package.json` and `render.yaml` are at the repo root):
   ```
   cd app && git init && git add . && git commit -m "Docs app" && git branch -M main
   git remote add origin https://github.com/<you>/docs-app.git && git push -u origin main
   ```
3. **Deploy (Render):** sign up at https://render.com, then New, Blueprint, select the repo (it reads `render.yaml`, free plan).
   When prompted, set `DATABASE_URL` and `DATABASE_AUTH_TOKEN` to the values from step 1, then click Apply/Deploy.
   (Alternative: New, Web Service, Build `npm install`, Start `npm start`, Instance type Free, and add the two environment variables.)
4. Open the `https://<name>.onrender.com` URL and log in as `alice@example.com` / `password123`.

Free-tier note: Render spins a free service down after 15 minutes of no traffic; the first request afterwards takes up to about a minute. Data is unaffected because it lives in Turso.

## Tech
Node 20+, Express, `@libsql/client` (SQLite / Turso), multer (upload), sanitize-html. Vanilla HTML/JS front end with `contenteditable`; no build step.

## Out of scope
Real-time co-editing, version history, comments, password reset, email verification, non-text uploads.
