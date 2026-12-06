# Architecture

## Shape
One Express app serves a static single-page UI (`app/public/index.html`) and a JSON API under `/api` (`app/server.js`). The database is SQLite accessed through `@libsql/client`:
- local development and tests: a SQLite file (`file:data.db`)
- production: Turso hosted libSQL (`libsql://...` with an auth token), which is persistent and free

The same SQL runs in both, so there is a single code path.

## Hosting
Production runs on Vercel (Hobby, free). `app/api/index.js` wraps the Express app as one serverless function: the app, schema check and demo-account seed are created once per cold start and reused. `app/vercel.json` rewrites `/api/*` to that function, and Vercel serves `app/public/` statically. Locally, `npm start` runs the same app as a normal Node server. Because serverless instances keep no disk, all state lives in Turso, which is what makes data survive redeploys and restarts.

## Data model
- `users(id, email UNIQUE, pw)`: password stored as scrypt salt:hash
- `sessions(token, user_id)`: random 48-hex-char token
- `docs(id, owner_id, title, content HTML, updated_at)`
- `shares(doc_id, user_id, role 'view'|'edit')`, primary key (doc_id, user_id)

## API
`POST /api/register|login|logout`, `GET /api/me`, `GET|POST /api/docs`, `GET|PUT|DELETE /api/docs/:id`, `POST|DELETE /api/docs/:id/share`, `POST /api/upload`.

## Ownership and access control
Every document route resolves the caller's role: `owner`, `edit`, `view`, or none. No access returns 404, so a document's existence isn't leaked.

| Action | owner | edit | view |
|---|---|---|---|
| Read | yes | yes | yes |
| Edit content / save | yes | yes | no (403) |
| Rename, share, unshare, delete | yes | no (403) | no (403) |

The rules are enforced on the server; the UI only hides controls to match.

## Rich text
A `contenteditable` div using `document.execCommand` (bold, italic, underline, headings, lists). Content is stored as HTML and sanitized on the server with an allow-list (formatting tags only, no attributes, no scripts) on every save and upload. This prevents stored XSS between users who share documents.

## File upload
`multer` with in-memory storage and a 1 MB limit. Only `.txt` and `.md` files are accepted. The text is HTML-escaped, each line becomes a paragraph, and the result is saved as a new document owned by the uploader, titled after the file name.

## Auth
scrypt hashing from Node's `crypto` module, with no extra dependency. The session token is stored in an `HttpOnly; SameSite=Lax` cookie with a 7-day lifetime.

## Validation and errors
Email format, password length of 6 or more, duplicate email (409), empty title, role values, file type and size, and unknown share target are all validated. Every handler is wrapped so an unexpected error returns `500 {error}` instead of crashing. The UI shows API error messages in a red banner.

## Trade-offs
- Saving is manual and last-write-wins; there is no real-time merge.
- `execCommand` is deprecated but supported by all major browsers, and it keeps the editor dependency-free.
- CSRF protection relies on `SameSite=Lax` cookies with JSON bodies.
- Demo accounts are re-seeded on start (`INSERT OR IGNORE`) so reviewers can always log in.
- Serverless cold starts add some latency to the first request after idle; there is no sleeping server to wake.

## Tests
- `app/test/app.test.js` (`npm test`): an API end-to-end test against a temporary SQLite file. It covers seeded login, registration validation, bad login, unauthenticated access, create/rename/edit, HTML sanitization, view/edit/none roles, owner-only actions, and both valid and invalid uploads.
- `app/test/ui_test.py`: a Playwright browser test in real Chrome. It covers login, formatting, save/reopen, upload, sharing between Alice and Bob, and persistence across a server restart.
