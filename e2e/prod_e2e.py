# Production end-to-end checks + walkthrough recording, run from GitHub Actions against the live URL.
# Usage: python e2e/prod_e2e.py <base_url> <out_dir> verify|video|persist
import json, os, sys, time
from playwright.sync_api import sync_playwright, expect

BASE, OUT, MODE = sys.argv[1].rstrip('/'), sys.argv[2], sys.argv[3]
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)
log = []
def ok(m):
    log.append('PASS ' + m); print('PASS', m, flush=True)

def tool(pg, name):
    return pg.locator('#tools').get_by_role('button', name=name, exact=True)

def login(pg, email, pw='password123'):
    pg.goto(BASE + '/')
    expect(pg.locator('#auth')).to_be_visible(timeout=30000)
    pg.fill('#email', email); pg.fill('#pw', pw); pg.click('text=Log in')

def logout(pg):
    if pg.locator('#edit').is_visible(): pg.click('text=← Back')
    pg.click('text=Log out'); expect(pg.locator('#auth')).to_be_visible()

def open_doc(pg, section, title):
    pg.locator(f'#{section} a', has_text=title).first.click()
    expect(pg.locator('#title')).to_have_value(title)

open(f'{OUT}/upload-notes.txt', 'w').write('Meeting notes\nUploaded from a .txt file <escaped>\nSecond paragraph\n')
open(f'{OUT}/diagram.png', 'wb').write(b'\x89PNG\r\n\x1a\nnot really an image')

def flow(pg, title, pace):
    """The full feature flow. pace(scene_id) marks scene boundaries (no-op in verify mode)."""
    pace('login_error')
    login(pg, 'alice@example.com', 'wrong-password')
    expect(pg.locator('#err')).to_have_text('Invalid email or password'); ok('wrong password rejected with message')
    pace('dashboard')
    login(pg, 'alice@example.com'); expect(pg.locator('#me')).to_have_text('alice@example.com'); ok('alice logged in')
    pace('editor')
    pg.click('text=New document'); expect(pg.locator('#edit')).to_be_visible(); ok('new document opens editor')
    pg.locator('#editor').click()
    tool(pg, 'H1').click(); pg.keyboard.type(title, delay=35); pg.keyboard.press('Enter')
    tool(pg, 'P').click(); tool(pg, 'B').click(); pg.keyboard.type('Bold goals', delay=35); tool(pg, 'B').click()
    pg.keyboard.type(' and ', delay=35); tool(pg, 'I').click(); pg.keyboard.type('italic notes', delay=35); tool(pg, 'I').click()
    pg.keyboard.press('Enter'); tool(pg, '• List').click()
    pg.keyboard.type('Draft the spec', delay=35); pg.keyboard.press('Enter'); pg.keyboard.type('Review with Bob', delay=35)
    pace('save')
    pg.fill('#title', title); pg.click('#rename'); expect(pg.locator('#status')).to_have_text('Saved'); ok('renamed')
    pg.locator('#tools').get_by_role('button', name='Save').click(); expect(pg.locator('#status')).to_have_text('Saved'); ok('saved')
    pace('reopen')
    pg.click('text=← Back'); expect(pg.locator('#owned')).to_contain_text(title); ok('listed under My documents')
    open_doc(pg, 'owned', title)
    html = pg.inner_html('#editor')
    for tag in ['<h1>', '<b>', '<i>', '<ul>', '<li>Review with Bob</li>']: assert tag in html, (tag, html)
    ok('reopened with heading/bold/italic/list intact')
    pace('upload')
    pg.click('text=← Back'); pg.set_input_files('#file', f'{OUT}/upload-notes.txt'); pg.click('text=Upload .txt/.md')
    expect(pg.locator('#title')).to_have_value('upload-notes'); expect(pg.locator('#editor')).to_contain_text('Uploaded from a .txt file <escaped>')
    ok('txt upload became a document')
    upload_id = pg.evaluate('cur.id')
    pace('upload_reject')
    pg.click('text=← Back'); pg.set_input_files('#file', f'{OUT}/diagram.png'); pg.click('text=Upload .txt/.md')
    expect(pg.locator('#err')).to_have_text('Only .txt and .md files are supported'); ok('png upload rejected')
    pace('share')
    open_doc(pg, 'owned', title)
    pg.fill('#shareEmail', 'nobody@example.com'); pg.click('#sharing >> text=Share')
    expect(pg.locator('#err')).to_have_text('No user with that email'); ok('unknown share email rejected')
    pg.fill('#shareEmail', 'bob@example.com'); pg.select_option('#shareRole', 'view'); pg.click('#sharing >> text=Share')
    expect(pg.locator('#shareList')).to_contain_text('bob@example.com (view)'); ok('shared with bob as viewer')
    doc_id = pg.evaluate('cur.id')
    pace('bob_list')
    logout(pg); login(pg, 'bob@example.com'); expect(pg.locator('#me')).to_have_text('bob@example.com')
    expect(pg.locator('#shared')).to_contain_text('alice@example.com (view)'); expect(pg.locator('#owned')).not_to_contain_text(title)
    ok('bob sees it under Shared with me with owner and role')
    pace('bob_view')
    open_doc(pg, 'shared', title)
    expect(pg.locator('#editor')).to_have_attribute('contenteditable', 'false'); expect(pg.locator('#tools')).to_be_hidden()
    expect(pg.locator('#title')).to_be_disabled(); expect(pg.locator('#sharing')).to_be_hidden(); ok('viewer UI is read-only')
    r = pg.request.put(f'{BASE}/api/docs/{doc_id}', data={'content': '<p>hack</p>'}); assert r.status == 403, r.status
    ok('server rejects viewer save with 403')
    pace('upgrade')
    logout(pg); login(pg, 'alice@example.com'); open_doc(pg, 'owned', title)
    pg.fill('#shareEmail', 'bob@example.com'); pg.select_option('#shareRole', 'edit'); pg.click('#sharing >> text=Share')
    expect(pg.locator('#shareList')).to_contain_text('bob@example.com (edit)'); ok('bob upgraded to editor')
    pace('bob_edit')
    logout(pg); login(pg, 'bob@example.com'); open_doc(pg, 'shared', title)
    expect(pg.locator('#editor')).to_have_attribute('contenteditable', 'true'); expect(pg.locator('#title')).to_be_disabled()
    pg.locator('#editor').click(); pg.keyboard.press('Control+End'); pg.keyboard.press('Enter'); pg.keyboard.type('Edited by Bob', delay=35)
    pg.locator('#tools').get_by_role('button', name='Save').click(); expect(pg.locator('#status')).to_have_text('Saved'); ok('editor saved content')
    r = pg.request.put(f'{BASE}/api/docs/{doc_id}', data={'title': 'renamed by bob'}); assert r.status == 403, r.status
    r = pg.request.delete(f'{BASE}/api/docs/{doc_id}'); assert r.status == 403, r.status; ok('editor cannot rename or delete (403)')
    pace('alice_sees')
    logout(pg); login(pg, 'alice@example.com'); open_doc(pg, 'owned', title)
    expect(pg.locator('#editor')).to_contain_text('Edited by Bob'); expect(pg.locator('#title')).to_have_value(title); ok('alice sees bob edit')
    return doc_id, upload_id

SLIDE = '''<html><body style="margin:0;font-family:system-ui,sans-serif;background:#fafaf8;color:#1d1d1f">
<div style="padding:70px 90px"><h1 style="font-size:40px;margin:0 0 28px">{h}</h1>{body}</div></body></html>'''
def bullets(items): return '<ul style="font-size:24px;line-height:1.55">' + ''.join(f'<li>{i}</li>' for i in items) + '</ul>'

CURSOR = '''(() => { const add = () => { if (document.getElementById('__c')) return; const c = document.createElement('div'); c.id='__c';
c.style.cssText='position:fixed;z-index:99999;width:18px;height:18px;border-radius:50%;background:rgba(220,38,38,.55);border:2px solid #fff;pointer-events:none;transform:translate(-50%,-50%);left:-50px;top:-50px;transition:left .15s,top .15s';
document.body.appendChild(c); document.addEventListener('mousemove', e => { c.style.left=e.clientX+'px'; c.style.top=e.clientY+'px'; }, true); };
if (document.body) add(); else document.addEventListener('DOMContentLoaded', add); })()'''

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None)
    errors = []
    if MODE == 'verify':
        ctx = b.new_context(viewport={'width': 1280, 'height': 720}); pg = ctx.new_page()
        pg.on('pageerror', lambda e: errors.append(str(e))); pg.on('dialog', lambda d: d.accept())
        shots = iter(range(1, 100))
        def pace(sid): pg.screenshot(path=f'{OUT}/verify-{next(shots):02d}-{sid}.png')
        doc_id, upload_id = flow(pg, f'E2E check {int(time.time())}', pace)
        for i in (doc_id, upload_id):  # clean up test documents
            assert pg.request.delete(f'{BASE}/api/docs/{i}').status == 200
        ok('test documents deleted')
    elif MODE == 'video':
        dur = json.load(open(f'{HERE}/durations.json'))
        ctx = b.new_context(viewport={'width': 1280, 'height': 720}, record_video_dir=OUT, record_video_size={'width': 1280, 'height': 720})
        ctx.add_init_script(CURSOR)
        pg = ctx.new_page(); pg.on('pageerror', lambda e: errors.append(str(e))); pg.on('dialog', lambda d: d.accept())
        t0 = time.monotonic(); marks = []; state = {'end': 0.0}
        def pace(sid):
            now = time.monotonic() - t0
            if now < state['end']: time.sleep(state['end'] - now); now = state['end']
            marks.append({'id': sid, 'start': round(now, 2)}); state['end'] = now + dur.get(sid, 0) + 1.0
        pace('title')
        pg.set_content(SLIDE.format(h='Document Editor: AJAIA AI-Native Full Stack Developer Assignment', body=bullets([
            'Candidate: Rewan Hany', 'Live app: rewan-ajaia-docs.netlify.app', 'Stack: Express + Turso (libSQL), vanilla JS, Netlify Functions',
            'Reviewer logins: alice@example.com / bob@example.com, password123', 'Narration: synthesized voice'])))
        flow(pg, 'Project Plan', pace)
        pace('architecture')
        pg.set_content(SLIDE.format(h='Implementation decisions', body=bullets([
            'One Express app: local Node server + SQLite file; production = one Netlify Function + Turso', 'Same SQL via @libsql/client, so data survives redeploys',
            'Every document request resolves the caller role: owner / edit / view; no access = 404', 'Rename, share, delete: owner only; view role cannot save (403)',
            'HTML sanitized server-side with an allow-list (no stored XSS)', 'scrypt password hashes, HttpOnly SameSite cookie sessions',
            'npm test (API end-to-end) runs on every Netlify build; Playwright browser tests'])))
        pace('scope')
        pg.set_content(SLIDE.format(h='Intentionally out of scope', body=bullets([
            'Real-time collaborative editing (saving is explicit, last write wins)', 'Version history and comments', 'Password reset and email verification',
            'Uploads other than .txt / .md (1 MB limit)']) + '<p style="font-size:22px;margin-top:30px">Code and docs: github.com/Rewanooo22/ajaia-docs-app</p>'))
        pace('end')
        ctx.close()
        json.dump(marks, open(f'{OUT}/marks.json', 'w'), indent=1)
        os.rename(pg.video.path(), f'{OUT}/walkthrough.webm'); ok('video recorded')
    elif MODE == 'persist':
        ctx = b.new_context(viewport={'width': 1280, 'height': 720}); pg = ctx.new_page()
        pg.on('pageerror', lambda e: errors.append(str(e)))
        login(pg, 'alice@example.com'); expect(pg.locator('#me')).to_have_text('alice@example.com')
        open_doc(pg, 'owned', 'Project Plan'); expect(pg.locator('#editor')).to_contain_text('Edited by Bob')
        expect(pg.locator('#shareList')).to_contain_text('bob@example.com (edit)')
        pg.screenshot(path=f'{OUT}/persist-after-redeploy.png'); ok('document, formatting, Bob edit and sharing persisted after redeploy')
    assert not errors, errors; ok('no JavaScript errors')
    b.close()
open(f'{OUT}/{MODE}-log.txt', 'w').write('\n'.join(log) + '\n')
