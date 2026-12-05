# Browser end-to-end test. Usage: python3 test/ui_test.py <base_url> <screenshot_dir> main|restart
# Needs: pip install playwright, and Chrome (path via CHROME env, default /usr/bin/google-chrome).
import sys, os
from playwright.sync_api import sync_playwright, expect
BASE = sys.argv[1]; SHOTS = sys.argv[2]; PHASE = sys.argv[3]
open('/tmp/upload.txt','w').write('Uploaded line one\nSecond line <with brackets>\n')
log = []
def ok(m): log.append('PASS ' + m); print('PASS', m, flush=True)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox'])
    errors = []
    def page_for(ctx):
        pg = ctx.new_page(); pg.on('pageerror', lambda e: errors.append(str(e))); pg.on('dialog', lambda d: d.accept()); return pg
    def login(pg, email):
        pg.goto(BASE); pg.fill('#email', email); pg.fill('#pw', 'password123'); pg.click('text=Log in')
        expect(pg.locator('#me')).to_have_text(email); ok(f'login {email}')

    if PHASE == 'main':
        A = page_for(b.new_context(viewport={'width':1000,'height':800}))
        A.goto(BASE); A.fill('#email','alice@example.com'); A.fill('#pw','wrong'); A.click('text=Log in')
        expect(A.locator('#err')).to_have_text('Invalid email or password'); ok('bad login shows error')
        login(A, 'alice@example.com'); A.screenshot(path=f'{SHOTS}/01-dashboard.png')

        A.click('text=New document'); expect(A.locator('#edit')).to_be_visible(); ok('new document opens editor')
        ed = A.locator('#editor'); ed.click()
        A.locator('#tools').get_by_role('button', name='H1', exact=True).click(); A.keyboard.type('Project Plan'); A.keyboard.press('Enter')
        A.locator('#tools').get_by_role('button', name='P', exact=True).click(); A.locator('#tools').get_by_role('button', name='B', exact=True).click(); A.keyboard.type('Bold text'); A.locator('#tools').get_by_role('button', name='B', exact=True).click()
        A.keyboard.type(' normal '); A.locator('#tools').get_by_role('button', name='I', exact=True).click(); A.keyboard.type('italic'); A.locator('#tools').get_by_role('button', name='I', exact=True).click()
        A.keyboard.press('Enter'); A.locator('#tools').get_by_role('button', name='• List', exact=True).click(); A.keyboard.type('item one'); A.keyboard.press('Enter'); A.keyboard.type('item two')
        A.fill('#title', 'Project Plan'); A.click('#rename'); expect(A.locator('#status')).to_have_text('Saved'); ok('rename saved')
        A.click('#tools >> text=Save'); expect(A.locator('#status')).to_have_text('Saved'); ok('content saved')
        A.screenshot(path=f'{SHOTS}/02-editor-formatting.png')
        A.click('text=← Back'); expect(A.locator('#owned')).to_contain_text('Project Plan'); ok('renamed doc listed on dashboard')
        A.click('#owned >> text=Project Plan')
        html = A.inner_html('#editor')
        for tag in ['<h1>', '<b>', '<i>', '<ul>', '<li>item two</li>']:
            assert tag in html, (tag, html)
        ok('reopen shows h1/bold/italic/list: ' + html[:120])

        A.click('text=← Back'); A.set_input_files('#file', '/tmp/upload.txt'); A.click('text=Upload .txt/.md')
        expect(A.locator('#title')).to_have_value('upload'); expect(A.locator('#editor')).to_contain_text('Second line <with brackets>'); ok('upload .txt creates doc')
        A.click('text=← Back'); open('/tmp/bad.exe','w').write('x'); A.set_input_files('#file','/tmp/bad.exe'); A.click('text=Upload .txt/.md')
        expect(A.locator('#err')).to_have_text('Only .txt and .md files are supported'); ok('bad file type rejected')

        A.click('#owned >> text=Project Plan')
        A.fill('#shareEmail','nobody@example.com'); A.click('#sharing >> text=Share'); expect(A.locator('#err')).to_have_text('No user with that email'); ok('share unknown email -> error')
        A.fill('#shareEmail','bob@example.com'); A.select_option('#shareRole','view'); A.click('#sharing >> text=Share')
        expect(A.locator('#shareList')).to_contain_text('bob@example.com (view)'); ok('shared with bob as view')
        A.screenshot(path=f'{SHOTS}/03-sharing.png')

        B = page_for(b.new_context(viewport={'width':1000,'height':800}))
        login(B, 'bob@example.com'); expect(B.locator('#shared')).to_contain_text('alice@example.com (view)'); ok('bob sees doc under Shared with me')
        expect(B.locator('#owned')).not_to_contain_text('Project Plan'); ok('not in bob owned list')
        B.screenshot(path=f'{SHOTS}/04-bob-shared-list.png')
        B.click('#shared >> text=Project Plan')
        expect(B.locator('#edit')).to_be_visible(); expect(B.locator('#editor')).to_have_attribute('contenteditable','false'); expect(B.locator('#tools')).to_be_hidden(); expect(B.locator('#title')).to_be_disabled()
        expect(B.locator('#sharing')).to_be_hidden(); ok('bob view-only: not editable, no toolbar/rename/share')
        B.screenshot(path=f'{SHOTS}/05-bob-view-only.png')

        A.select_option('#shareRole','edit'); A.fill('#shareEmail','bob@example.com'); A.click('#sharing >> text=Share')
        expect(A.locator('#shareList')).to_contain_text('bob@example.com (edit)'); ok('upgraded bob to edit')
        B.click('text=← Back'); B.click('#shared >> text=Project Plan')
        expect(B.locator('#role')).to_have_text('Access: edit'); expect(B.locator('#editor')).to_have_attribute('contenteditable','true'); expect(B.locator('#title')).to_be_disabled()
        B.locator('#editor').click(); B.keyboard.press('Control+End'); B.keyboard.press('Enter'); B.keyboard.type('Edited by Bob')
        B.click('#tools >> text=Save'); expect(B.locator('#status')).to_have_text('Saved'); ok('bob (edit) saved content')
        A.click('text=← Back'); A.click('#owned >> text=Project Plan'); expect(A.locator('#editor')).to_contain_text('Edited by Bob'); ok('alice sees bob edit')
        expect(A.locator('#title')).to_have_value('Project Plan'); ok('title unchanged after bob save')

        A.click('text=← Back'); A.click('text=Log out'); expect(A.locator('#auth')).to_be_visible(); ok('logout')
    else:  # after server restart
        A = page_for(b.new_context()); login(A, 'alice@example.com')
        A.click('#owned >> text=Project Plan'); expect(A.locator('#editor')).to_contain_text('Edited by Bob'); ok('data persisted across server restart')
    assert not errors, errors; ok('no JS errors')
    b.close()
