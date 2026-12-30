"""Exercise the actual file menu and browser/native bridge without touching user files."""
from pathlib import Path
import functools
import http.server
import json
import os
import shutil
import threading
import xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
server = http.server.ThreadingHTTPServer(
    ('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT / 'frontend')))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}/'

MOCK = r"""
const fake = window.fake = { calls: [], files: {}, nextName: null, cancel: false, seq: 100000 };
window.__TAURI__ = { core: { invoke: async (cmd, args = {}) => {
  fake.calls.push({cmd, args});
  if (cmd === 'load_desktop_meta') return {recentFiles: [], activeFilePath: null};
  if (cmd === 'get_startup_file') return null;
  if (cmd === 'save_file_dialog') {
    if (fake.cancel) { fake.cancel = false; return null; }
    const name = fake.nextName || args.suggestedName;
    fake.nextName = null;
    return {path: 'C:/isolated-test/' + name, name};
  }
  if (cmd === 'write_text_file') {
    fake.files[args.path] = {content: args.content, mtimeMs: fake.seq += 3000};
    return {mtimeMs: fake.seq};
  }
  if (cmd === 'read_text_file') {
    const f = fake.files[args.path];
    if (!f) throw 'NOT_FOUND';
    return {path: args.path, name: args.path.split('/').pop(), ...f};
  }
  if (cmd === 'stat_file') {
    const f = fake.files[args.path];
    return {exists: !!f, mtimeMs: f?.mtimeMs || 0};
  }
  return null;
}}};
"""
checks = []
def check(name, passed):
    assert passed, name
    checks.append(name)
    print('PASS', name, flush=True)

def menu(page):
    if not page.locator('#file-menu').evaluate("(el)=>el.classList.contains('open')"):
        page.locator('#btn-file-menu').click()

def choose(page, kind):
    menu(page)
    page.locator(f'[data-save-kind={kind}]').click()
    check(f'{kind} selected', page.locator(f'[data-save-kind={kind}]').get_attribute('aria-pressed') == 'true')
    page.keyboard.press('Escape')

def pick(page, key='Control+s'):
    page.keyboard.press(key)
    page.wait_for_timeout(450)
    return page.evaluate("fake.calls.filter(c=>c.cmd==='save_file_dialog').at(-1)?.args")

def has_task(content, text):
    try:
        return any(''.join(n.itertext()).strip() == text for n in ET.fromstring('<root>' + content + '</root>').iter('task'))
    except (TypeError, ET.ParseError):
        return False

def disk(page, name):
    return page.evaluate("name=>fake.files['C:/isolated-test/'+name]?.content", name)

def new_prompt(page):
    menu(page)
    page.locator('[data-file-action=new]').click()
    page.wait_for_timeout(400)
    if page.locator('#file-confirm-modal').evaluate("(el)=>el.classList.contains('open')"):
        page.locator('#btn-file-confirm-secondary').click()
        page.wait_for_timeout(400)

def fill(page, text):
    page.locator('#xml-editor-textarea').fill(text)
    page.wait_for_timeout(350)
    page.locator('#xml-editor-textarea').blur()

try:
    with sync_playwright() as pw:
        chrome = os.environ.get('NEOMAP_TEST_BROWSER') or shutil.which('chrome') or shutil.which('chromium')
        if not chrome and Path(r'C:\Program Files\Google\Chrome\Application\chrome.exe').exists():
            chrome = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
        browser = pw.chromium.launch(executable_path=chrome, headless=True, args=['--disable-gpu'])
        errors = []
        context = browser.new_context(viewport={'width': 1380, 'height': 860})
        page = context.new_page()
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.add_init_script(MOCK)
        page.goto(url)
        page.wait_for_timeout(650)
        menu(page)
        check('old profile defaults to JSON', page.locator('[data-save-kind=json]').get_attribute('aria-pressed') == 'true')
        choose(page, 'xml')
        page.reload()
        page.wait_for_timeout(650)
        menu(page)
        check('XML preference persists after reload', page.locator('[data-save-kind=xml]').get_attribute('aria-pressed') == 'true')
        page.keyboard.press('Escape')
        new_prompt(page)
        fill(page, '<task>portable</task>')
        args = pick(page)
        check('Ctrl+S new draft suggests XML', args['preferXml'] and args['suggestedName'] == 'prompt.xml')
        check('native bridge receives clean XML', has_task(disk(page, 'prompt.xml'), 'portable') and not disk(page, 'prompt.xml').startswith('{'))
        choose(page, 'json')
        count = page.evaluate("fake.calls.filter(c=>c.cmd==='save_file_dialog').length")
        page.keyboard.press('Control+s')
        page.wait_for_timeout(450)
        check('changing preference does not convert an open XML', page.evaluate("fake.calls.filter(c=>c.cmd==='save_file_dialog').length") == count and has_task(disk(page, 'prompt.xml'), 'portable'))
        args = pick(page, 'Control+Shift+s')
        check('Save As suggests selected JSON format', not args['preferXml'] and args['suggestedName'] == 'prompt.neomap.json')
        doc = json.loads(disk(page, 'prompt.neomap.json'))
        check('JSON retains project schema', doc['format'] == 'neomap-project' and 'links' in doc and 'root' in doc)
        check('original XML still exists unchanged', has_task(disk(page, 'prompt.xml'), 'portable'))
        choose(page, 'xml')
        page.evaluate("fake.nextName = 'chosen.json'")
        args = pick(page, 'Control+Shift+s')
        check('explicit alternative extension wins over default', args['preferXml'] and json.loads(disk(page, 'chosen.json'))['format']=='neomap-project')
        page.evaluate("fake.cancel = true")
        args = pick(page, 'Control+Shift+s')
        check('cancel does not change active document', page.locator('#file-name-label').inner_text() == 'chosen.json')
        menu(page)
        page.locator('[data-file-action=download-copy]').click()
        page.wait_for_timeout(350)
        check('full project copy still suggests JSON', not page.evaluate("fake.calls.filter(c=>c.cmd==='save_file_dialog').at(-1).args.preferXml"))
        check('native bridge has no runtime errors', not errors)
        context.close()

        context = browser.new_context(accept_downloads=True)
        page = context.new_page()
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.add_init_script("window.showSaveFilePicker = undefined; window.showOpenFilePicker = undefined;")
        page.goto(url)
        page.wait_for_timeout(650)
        choose(page, 'xml')
        new_prompt(page)
        fill(page, '<task>fallback</task>')
        with page.expect_download() as downloaded:
            page.keyboard.press('Control+s')
        d = downloaded.value
        check('browser fallback filename XML', d.suggested_filename == 'prompt.xml')
        check('browser fallback content XML', has_task(Path(d.path()).read_text(encoding='utf-8'), 'fallback'))
        choose(page, 'json')
        with page.expect_download() as downloaded:
            page.keyboard.press('Control+Shift+s')
        d = downloaded.value
        check('browser Save As filename JSON', d.suggested_filename == 'prompt.neomap.json')
        check('browser Save As content JSON', json.loads(Path(d.path()).read_text(encoding='utf-8'))['format'] == 'neomap-project')
        check('browser fallback no runtime errors', not errors)
        print('TOTAL', len(checks), 'passed', flush=True)
        browser.close()
finally:
    server.shutdown()
