from pathlib import Path
import functools, http.server, threading, json, os, tempfile, shutil
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
WORK=Path(os.environ.get('NEOMAP_TEST_ARTIFACTS', tempfile.mkdtemp(prefix='neomap-ui-')))
WORK.mkdir(parents=True,exist_ok=True)
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT/'frontend')))
threading.Thread(target=server.serve_forever,daemon=True).start()
def node(i,tag,text='',attrs='',children=None):
 return {'id':i,'tag':tag,'text':text,'attrs':attrs,'color':'indigo','enabled':True,'collapsed':False,'children':children or []}
fixture={'root':{'id':'root','tag':'prompt','children':[node('parent','wrapper',children=[node('target1','topic','alpha needle'),node('target2','other','beta','id="needle"')]),node('system','system','Example')]+[node(f'n{i}',f'block_{i}','content') for i in range(12)]},'links':[],'options':{'outlineOpen':True,'minimap':'on','theme':'dark','xmlCollapsed':False}}
checks=[]
def check(name,condition):
 assert condition,name
 checks.append(name);print('PASS',name,flush=True)
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as pw:
 chrome=os.environ.get('NEOMAP_TEST_BROWSER') or shutil.which('chrome') or shutil.which('chromium')
 if not chrome and Path(r'C:\Program Files\Google\Chrome\Application\chrome.exe').exists(): chrome=r'C:\Program Files\Google\Chrome\Application\chrome.exe'
 browser=pw.chromium.launch(executable_path=chrome,headless=True,args=['--disable-gpu'])

 context=browser.new_context(viewport={'width':1380,'height':860},device_scale_factor=1)
 page=context.new_page();errors=[]
 page.on('pageerror',lambda e: errors.append(str(e)))
 page.add_init_script(script=f"if(!localStorage.getItem('neomap_xml_state_v1')) localStorage.setItem('neomap_xml_state_v1', {json.dumps(json.dumps(fixture,ensure_ascii=False))});")
 page.goto(url);page.wait_for_timeout(800)
 print('initial errors',errors,flush=True)
 check('initial rendering',page.locator('.mm-node').count()==17 and not errors)
 check('checklist fully removed',page.locator('#btn-checklist, #checklist-drawer, #score-badge').count()==0)
 page.screenshot(path=str(WORK/'before-interaction.png'))
 check('HUD and dock are inside actual pane',page.evaluate("""()=>{const p=document.querySelector('#mindmap-pane').getBoundingClientRect();return ['.canvas-hud','.canvas-dock'].every(s=>{const r=document.querySelector(s).getBoundingClientRect();return r.left>=p.left&&r.right<=p.right+1;});}"""))
 page.locator('.dock-more-wrap>button').click()
 check('compact menu contains hidden main presets',page.locator('.dock-primary-menu-item:visible').count()>0)
 page.keyboard.press('Escape')
 # Search actual descendants and attributes
 search=page.locator('#outline-search');search.fill('needle')
 check('two actual matches',page.locator('.outline-item.search-match').count()==2)
 search.press('Enter');page.wait_for_timeout(300)
 check('Enter selects actual match not ancestor',page.locator('.outline-item.active').get_attribute('data-node-id')=='target1')
 search.press('Enter');page.wait_for_timeout(250)
 check('Enter cycles to attribute match',page.locator('.outline-item.active').get_attribute('data-node-id')=='target2')
 search.press('Shift+Enter');check('Shift+Enter cycles backward',page.locator('.outline-item.active').get_attribute('data-node-id')=='target1')
 search.fill('');search.blur()
 # Resize both panels, save, reload
 def width(sel):return page.locator(sel).evaluate('(el)=>el.offsetWidth')
 ow=width('#outline-pane');xw=width('#xml-pane')
 page.locator('#outline-splitter').focus();page.keyboard.press('Shift+ArrowRight')
 page.wait_for_timeout(200)
 check('left panel keyboard resize',width('#outline-pane')>=ow+35)
 page.locator('#splitter').focus();page.keyboard.press('Shift+ArrowLeft')
 page.wait_for_timeout(200)
 check('right panel keyboard resize',width('#xml-pane')>=xw+35)
 saved=(width('#outline-pane'),width('#xml-pane'));page.reload();page.wait_for_timeout(650)
 check('panel widths persisted on reload', (width('#outline-pane'),width('#xml-pane'))==saved)
 # Pointer resizing on visible separator
 box=page.locator('#splitter').bounding_box();page.mouse.move(box['x']+box['width']/2,box['y']+100);page.mouse.down();page.mouse.move(box['x']-24,box['y']+100,steps=6);page.mouse.up()
 check('pointer resizing right panel',width('#xml-pane')>saved[1]+15)
 # Select via outline and pan over node without losing selection.
 page.locator('#outline-search').fill('needle');page.locator('#outline-search').press('Enter');page.wait_for_timeout(350)
 n=page.locator('.mm-node[data-id=target1] .node-head');n.scroll_into_view_if_needed();box=n.bounding_box()
 before=page.locator('#mindmap-viewport').evaluate('(el)=>el.style.transform')
 page.mouse.move(box['x']+box['width']*.75,box['y']+box['height']/2);page.mouse.down(button='middle');page.mouse.move(box['x']+box['width']*.75+55,box['y']+box['height']/2+20,steps=7);page.mouse.up(button='middle');page.wait_for_timeout(100)
 after=page.locator('#mindmap-viewport').evaluate('(el)=>el.style.transform')
 check('middle drag over node pans',before!=after)
 check('middle drag preserves selection',page.locator('.mm-node[data-id=target1]').evaluate("(el)=>el.classList.contains('selected')"))
 check('pan cursor released',not page.locator('#mindmap-pane').evaluate("(el)=>el.classList.contains('panning')"))
 # Incomplete XML draft survives navigation and formatting.
 editor=page.locator('#xml-editor-textarea')
 editor.fill('<broken>unfinished');page.wait_for_timeout(300)
 check('invalid draft warning',page.locator('#xml-sync-status').evaluate("(el)=>el.classList.contains('warn')"))
 check('invalid draft recovery visible',page.locator('#btn-revert-xml').is_visible())
 page.locator('#btn-layout-mode').click();page.wait_for_timeout(200)
 check('layout preserves incomplete draft',editor.input_value()=='<broken>unfinished')
 page.locator('#btn-format-xml').click()
 check('format refuses to discard draft',editor.input_value()=='<broken>unfinished')
 page.locator('#btn-clear').click()
 check('clear refuses to discard draft & map',editor.input_value()=='<broken>unfinished' and page.locator('.mm-node').count()>2)
 page.locator('#btn-revert-xml').click();page.locator('#btn-file-confirm-primary').click();page.wait_for_timeout(200)
 check('explicit recovery restores valid XML',not editor.input_value().startswith('<broken>') and not page.locator('#btn-revert-xml').is_visible())
 editor.fill('<system>valid and editable</system><task>new task</task>');page.wait_for_timeout(500)
 check('valid bidirectional XML sync',page.locator('.mm-node:not(.mm-hub)').count()==2)
 page.locator('#outline-search').fill('');page.locator('#btn-fit').click();page.wait_for_timeout(350)
 # Existing linker and undo retain semantics.
 page.locator('#btn-tool-link').click()
 page.locator('.mm-node:not(.mm-hub) .node-card').nth(0).click()
 page.locator('.mm-node:not(.mm-hub) .node-card').nth(1).click()
 page.wait_for_timeout(250)
 check('semantic link created',page.locator('.link-pill').count()==1)
 check('semantic link serializes into XML', any(x in editor.input_value() for x in ('<next','<ref','<loop')))
 page.locator('#link-ed-done').click()
 page.wait_for_timeout(750)
 # Cancel a moved semantic link: curve must return exactly to its prior geometry.
 pill=page.locator('.link-pill').first
 curve=page.locator('.link-path').first
 path_before=curve.get_attribute('d')
 pill.hover();box=pill.bounding_box();center=(box['x']+box['width']/2,box['y']+box['height']/2)
 page.mouse.move(*center);page.mouse.down();page.mouse.move(center[0]+30,center[1]+35,steps=6)
 check('link bend drag moves geometry',curve.get_attribute('d')!=path_before)
 page.keyboard.press('Escape');page.mouse.up();page.wait_for_timeout(100)
 print('curve before',path_before,'curve after',curve.get_attribute('d'),flush=True)
 check('Escape rolls back link bend',curve.get_attribute('d')==path_before)
 check('link drag visual state cleared',not page.locator('#mindmap-pane').evaluate("(el)=>el.classList.contains('dragging-link-handle')"))
 page.locator('#btn-undo').click();page.wait_for_timeout(180)
 check('undo removes semantic link',page.locator('.link-pill').count()==0)
 page.locator('#btn-redo').click();page.wait_for_timeout(180)
 check('redo restores semantic link',page.locator('.link-pill').count()==1)
 page.locator('#btn-toggle-xml').click();page.wait_for_timeout(120)
 check('XML pane collapses',width('#xml-pane')==0)
 page.locator('#btn-toggle-xml').click();page.wait_for_timeout(120)
 check('XML pane restores size',width('#xml-pane')>300)
 page.set_viewport_size({'width':900,'height':580});page.wait_for_timeout(300)
 check('minimum window retains canvas',width('#mindmap-pane')>=260)
 page.wait_for_timeout(2500)
 page.screenshot(path=str(WORK/'narrow-window.png'))
 check('narrow HUD buttons fit pane',page.evaluate("""()=>{const p=document.querySelector('#mindmap-pane').getBoundingClientRect();return [...document.querySelectorAll('.canvas-hud>button,.canvas-dock>button:not(.dock-primary-preset)')].filter(e=>e.getClientRects().length).every(e=>{const r=e.getBoundingClientRect();return r.left>=p.left&&r.right<=p.right+1;});}"""))
 # Independent fixture for automatic dock targeting; keep previous scenarios intact.
 context.close()
 context=browser.new_context(viewport={'width':1380,'height':860},device_scale_factor=1)
 page=context.new_page();page.on('pageerror',lambda e: errors.append(str(e)))
 dock_fixture={'root':{'id':'root','tag':'prompt','children':[node('a','alpha'),node('b','beta')]},'links':[],'options':{'outlineOpen':True,'minimap':'off','theme':'dark','xmlCollapsed':False}}
 page.add_init_script(script=f"if(!localStorage.getItem('neomap_xml_state_v1')) localStorage.setItem('neomap_xml_state_v1', {json.dumps(json.dumps(dock_fixture,ensure_ascii=False))});")
 page.goto(url);page.wait_for_timeout(650)
 target=page.locator('#dock-target-pill')
 def dock_mode():return target.get_attribute('aria-pressed')
 def xml_count(selector):
  return page.locator('#xml-editor-textarea').evaluate('(el,selector)=>new DOMParser().parseFromString("<testroot>"+el.value+"</testroot>","text/xml").querySelectorAll(selector).length',selector)
 check('dock defaults to root without selection',dock_mode()=='false')
 page.locator('.outline-item[data-node-id=a]').click();page.wait_for_timeout(400)
 check('selecting a node automatically targets it',dock_mode()=='true')
 page.locator('.block-pill-custom').click();page.wait_for_timeout(300)
 check('custom block actually added inside selected node',xml_count('alpha > section')==1)
 check('repeated insertion keeps selected parent',dock_mode()=='true')
 target.click();check('manual root override remains available',dock_mode()=='false')
 page.locator('#btn-layout-mode').click();page.wait_for_timeout(300)
 check('manual override survives unrelated layout rebuild',dock_mode()=='false')
 page.locator('.outline-item[data-node-id=b]').click();page.wait_for_timeout(400)
 check('changing selection restores automatic target',dock_mode()=='true')
 # Add the other card through the selection tool without focusing a text field.
 page.locator('#btn-tool-select').click();page.locator('.mm-node[data-id=a] .select-check').click();page.wait_for_timeout(250)
 check('multiselection targets all chosen blocks',dock_mode()=='true' and page.locator('.mm-node.multi-selected:not(.mm-hub)').count()==2)
 page.locator('.block-pill-custom').click();page.wait_for_timeout(300)
 check('bulk dock insertion adds to both parents',xml_count('alpha > section')==2 and xml_count('beta > section')==1)
 target.focus();page.keyboard.press('Escape')
 check('clearing selection restores root target',dock_mode()=='false')
 page.locator('.block-pill-custom').click();page.wait_for_timeout(300)
 check('unselected insertion actually adds at root',xml_count('testroot > section')==1 or xml_count('testroot > prompt > section')==1)
 check('newly selected block becomes next target',dock_mode()=='true')
 check('no JS runtime errors',not errors)
 print('TOTAL',len(checks),'passed',flush=True)
 browser.close()
server.shutdown()

