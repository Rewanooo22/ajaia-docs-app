# Architecture

## Shape
One Express app (`app/server.js`) serves a JSON API under `/api`. The UI is a single static page (`app/public/index.html`) with vanilla JavaScript.

- **Local:** `npm start` runs the app as a normal Node server, with a SQLite file (`file:data.db`).
- **Production:** the same app runs as one Netlify Function. `app/netlify/handler.js` wraps it with `serverless-http`, and esbuild bundles it at build time. Netlify serves `app/public` statically, and `_redirects` routes `/api/*` to the function. Data lives in Turso (hosted libSQL), so nothing depends on the function's disk and data survives redeploys.

The same SQL runs in both environments through `@libsql/client`: the native client for local files, and the HTTP client (`@libsql/client/web`) for Turso.

## Data model
- `users(id, email UNIQUE, pw)`: password stored as scrypt `salt:hash`
- `sessions(token, user_id)`: random 48-hex-char token
- `docs(id, owner_id, title, content HTML, updated_at)`
- `shares(doc_id, user_id, role 'view'|'edit')`, primary key (doc_id, user_id)

## API
`POST /api/register|login|logout`, `GET /api/me`, `GET|POST /api/docs`, `GET|PUT|DELETE /api/docs/:id`, `POST|DELETE /api/docs/:id/share`, `POST /api/upload`.

## Ownership and access control
Every document route first resolves the caller's role: `owner`, `edit`, `view`, or none. No access returns 404, so a document's existence isn't leaked.

| Action | owner | edit | view |
|---|---|---|---|
| Read | yes | yes | yes |
| Edit content / save | yes | yes | no (403) |
| Rename, share, unshare, delete | yes | no (403) | no (403) |

The rules are enforced on the server; the UI only hides controls to match. The production tests call the API directly to confirm the 403 responses.

## Rich text
A `contenteditable` div using `document.execCommand`. Content is stored as HTML and sanitized on the server with an allow-list (formatting tags only, no attributes, no scripts) on every save and upload. This prevents stored XSS between users who share documents.

## File upload
`multer` with in-memory storage and a 1 MB limit. Only `.txt` and `.md` files are accepted. The text is HTML-escaped, each line becomes a paragraph, and the result is saved as a new document owned by the uploader, titled after the file name.

## Auth
scrypt hashing from Node's `crypto` module, with no extra dependency. The session token is stored in an `HttpOnly; SameSite=Lax` cookie with a 7-day lifetime.

## Validation and errors
Email format, password length of 6 or more, duplicate email (409), empty title, role values, file type and size, and unknown share target are all validated. Every handler is wrapped so an unexpected error returns `500 {error}`. The UI shows API error messages in a red banner.

## Trade-offs
- Saving is manual and last-write-wins; there is no real-time merge.
- `execCommand` is deprecated but supported by all major browsers, and it keeps the editor dependency-free.
- CSRF protection relies on `SameSite=Lax` cookies with JSON bodies.
- Demo accounts are re-seeded on start (`INSERT OR IGNORE`) so reviewers can always log in.
- The function is bundled with esbuild because the latest `sanitize-html` depends on an ESM-only `htmlparser2`, which Netlify's runtime would not `require()`. Bundling keeps the latest, patched `sanitize-html`.
- Serverless cold starts add some latency to the first request after a period of no traffic.

## Tests
- `app/test/app.test.js` (`npm test`, also on every Netlify build): an API end-to-end test against a temporary SQLite file. It covers seeded login, registration validation, bad login, unauthenticated access, create/rename/edit, HTML sanitization, view/edit/none roles, owner-only actions, and both valid and invalid uploads.
- `app/test/ui_test.py`: a Playwright browser test against a local server.
- `e2e/prod_e2e.py` with `.github/workflows/e2e.yml`: production browser tests against the live URL from GitHub Actions, including a persistence check after a redeploy. This run also records the walkthrough video.
