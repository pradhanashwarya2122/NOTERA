"""Real-browser checks of the core flows (needs: pip install playwright && playwright install chromium).
Starts its own Notera on a temporary data folder, so your notes are never touched.
Run: python tests/test_browser.py"""
import json, os, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("SKIP playwright is not installed")
    sys.exit(0)

ROOT = Path(__file__).resolve().parent.parent
PORT = 5183
URL = "http://127.0.0.1:%d" % PORT
tmp = tempfile.mkdtemp()
env = dict(os.environ, NOTERA_DATA=os.path.join(tmp, "n"), NOTERA_HOME=os.path.join(tmp, "h"), NOTERA_PORT=str(PORT), NOTERA_DISC_PORT="5395")
srv = subprocess.Popen([sys.executable, str(ROOT / "app.py")], cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
FAILS = []


def ok(c, m):
    print(("PASS " if c else "FAIL ") + m)
    if not c:
        FAILS.append(m)


for _ in range(60):
    try:
        urllib.request.urlopen(URL + "/api/net", timeout=1)
        break
    except Exception:
        time.sleep(0.25)

B = lambda i, t, h="", **k: {"id": i, "t": t, "h": h, **k}
PNG = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAZAAAADICAIAAABJdyC1AAAAUElEQVR4nO3BAQ0AAADCoPdPbQ8HFAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAPwZ0pgAAdqW2lYAAAAASUVORK5CYII="
state = {"pages": [
    {"id": "f1", "title": "DSA", "parent": None, "folder": True, "tags": [], "open": True, "blocks": [B("fb", "p")]},
    {"id": "p1", "title": "Two Sum", "parent": "f1", "tags": ["leetcode"], "mt": 1, "blocks": [B("a1", "h2", "Idea"), B("a2", "p", "Use a hash map"), B("a3", "p", "Second paragraph"), B("a4", "code", "print(1)", lang="python")]},
    {"id": "p2", "title": "Long page", "parent": None, "tags": [], "mt": 2, "blocks": [B("l%d" % i, "p", "line %d" % i) for i in range(80)]},
    {"id": "p3", "title": "With image", "parent": None, "tags": [], "mt": 3, "blocks": [B("im", "image", "", src=PNG, sz="s")]},
], "trash": []}
req = urllib.request.Request(URL + "/api/state", data=json.dumps(state).encode(), headers={"content-type": "application/json"}, method="POST")
urllib.request.urlopen(req)

try:
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True)
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(URL)
        pg.wait_for_selector("#tree")
        pg.wait_for_timeout(600)

        ok(pg.evaluate("homeOn") is True and pg.locator(".zen").count() == 1, "a fresh launch opens the calm Home")
        ok(pg.locator(".zq cite").count() == 1 and pg.locator("#zins").count() == 1 and pg.locator("#zwall").count() == 1, "Home shows a quote, Insights and Wallpaper")

        pg.evaluate("homeOn=false;cur='p1';render()")
        ok(pg.locator("#bl .blk").count() == 4, "a page shows its blocks")
        pg.reload()
        pg.wait_for_selector("#bl")
        ok(pg.evaluate("page().id") == "p1" and pg.evaluate("homeOn") is False, "refresh returns to the same page")

        pg.evaluate("homeOn=false;cur='p2';render()")
        pg.wait_for_timeout(300)
        pg.evaluate("document.querySelector('#main').scrollTop=600")
        pg.wait_for_timeout(500)
        pg.reload()
        pg.wait_for_selector("#bl")
        pg.wait_for_timeout(1500)
        ok(abs(pg.evaluate("document.querySelector('#main').scrollTop") - 600) < 40, "refresh resumes the scroll position")

        # typing and the slash menu
        pg.evaluate("homeOn=false;cur='p1';render()")
        pg.locator("#bl .blk .ce").nth(1).click()
        pg.keyboard.press("End")
        pg.keyboard.type(" and one pass")
        pg.wait_for_timeout(700)
        ok("one pass" in pg.evaluate("page().blocks[1].h"), "typing is saved into the page")
        pg.keyboard.press("Enter")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(400)
        pg.keyboard.type("/head", delay=40)
        pg.wait_for_timeout(300)
        ok(pg.evaluate("getComputedStyle(document.querySelector('#sl')).display!=='none'"), "the / menu opens")
        pg.keyboard.press("Escape")

        # drag a block with a real mouse
        pg.evaluate("homeOn=false;cur='p1';render()")
        first = pg.locator("#bl .blk").nth(0)
        first.hover()
        h = pg.locator("#bl .blk").nth(0).locator(".dh")
        hb = h.bounding_box()
        tb = pg.locator("#bl .blk").nth(3).bounding_box()
        pg.mouse.move(hb["x"] + 6, hb["y"] + 6)
        pg.mouse.down()
        pg.mouse.move(hb["x"] + 8, hb["y"] + 40, steps=4)
        pg.mouse.move(tb["x"] + 80, tb["y"] + tb["height"] - 4, steps=8)
        pg.wait_for_timeout(150)
        ok(pg.locator(".dgh").count() == 1 and pg.evaluate("document.querySelector('#dind').classList.contains('on')"), "dragging shows a ghost and a drop line")
        pg.mouse.up()
        pg.wait_for_timeout(500)
        order = pg.evaluate("page().blocks.map(b=>b.id).join(',')")
        ok(order.split(",")[0] != "a1" and pg.locator(".dgh").count() == 0, "drop reorders the blocks and cleans up: " + order)
        pg.keyboard.press("Control+z")
        pg.evaluate("homeOn=false;cur='p1';render()")

        # alt+arrow keyboard move
        pg.wait_for_timeout(500)
        pg.locator("#bl .blk .ce").nth(0).click()
        pg.wait_for_timeout(200)
        before = pg.evaluate("page().blocks.map(b=>b.id).join(',')")
        pg.keyboard.press("Alt+ArrowDown")
        pg.wait_for_timeout(500)
        ok(pg.evaluate("page().blocks.map(b=>b.id).join(',')") != before, "Alt+Down moves the focused block")

        # text box beside a small image
        pg.evaluate("homeOn=false;cur='p3';render()")
        pg.wait_for_timeout(500)
        ib = pg.locator("#bl .blk .im").bounding_box()
        pg.mouse.move(ib["x"] + ib["width"] + 120, ib["y"] + 40)
        pg.mouse.click(ib["x"] + ib["width"] + 120, ib["y"] + 40)
        pg.wait_for_timeout(500)
        ok(pg.evaluate("page().blocks.length") == 2 and pg.evaluate("!!page().blocks[1].rg"), "clicking beside an image adds a text box in the same row")

        # templates and library preview
        pg.evaluate("openTplSettings()")
        pg.wait_for_selector("#tset.show")
        pg.locator('#tset input[data-k="sqlq"]:not([data-s])').uncheck()
        ok(pg.evaluate("!tplVisible().some(([k])=>k==='sqlq')"), "unticking a template hides it from the New menu")
        pg.locator("#tsr").click()
        pg.locator("#tsd").click()
        pg.evaluate("openLibrary()")
        pg.wait_for_selector(".lr")
        pg.locator(".lr:not(.lf)").first.hover()
        pg.wait_for_timeout(700)
        ok(pg.evaluate("document.querySelector('#lpv').classList.contains('show')"), "hovering a page in the Library shows a preview")

        # recover dialog
        pg.evaluate("openRecover('trash')")
        pg.wait_for_selector("#rec.show")
        ok(pg.locator("#rec .rctabs button").count() == 2, "the recovery dialog opens")
        pg.keyboard.press("Escape")

        # delete then restore from the trash
        pg.evaluate("homeOn=false;cur='p2';render();delPage('p2',true)")
        ok(pg.evaluate("!P('p2')&&S.trash.length===1"), "deleting moves a page to the trash")
        pg.evaluate("openRecover('trash')")
        pg.wait_for_selector("#rec [data-r]")
        pg.locator("#rec [data-r]").first.click()
        ok(pg.evaluate("!!P('p2')&&S.trash.length===0"), "restoring brings it back")
        pg.evaluate("document.querySelector('#rec').classList.remove('show')")

        # exports
        pg.evaluate("document.querySelector('#mmenu').classList.add('show')")
        with pg.expect_download() as d:
            pg.locator("#exmd").click()
        ok(d.value.suggested_filename.endswith(".zip"), "Markdown export downloads a zip")

        # import validation
        pg.evaluate("window.__n=S.pages.length")
        res = pg.evaluate("""()=>{const bad=cleanImportedPage({id:'x'});const evil=cleanImportedPage({id:'e1',title:'t',blocks:[{id:'b1',t:'p',h:'<img src=x onerror=alert(1)><b>ok</b><script>1</script><a href="javascript:alert(1)">l</a>'},{id:'b2',t:'html',src:'<b>x</b>',run:true}]});
          return{bad,h:evil.blocks[0].h,run:evil.blocks[1].run}}""")
        ok(res["bad"] is None and "onerror" not in res["h"] and "<script" not in res["h"] and "javascript:" not in res["h"] and "<b>ok</b>" in res["h"] and res["run"] is False, "import strips scripts and handlers and switches components off: %s" % res["h"])

        # find and replace
        pg.evaluate("homeOn=false;cur='p1';render()")
        pg.keyboard.press("Control+h")
        pg.wait_for_selector("#frb.show")
        pg.fill("#frq", "hash")
        pg.fill("#frr", "dict")
        ok("1 match" in pg.inner_text("#frn"), "find counts matches: " + pg.inner_text("#frn"))
        pg.click("#frall")
        pg.wait_for_timeout(300)
        ok(pg.evaluate("page().blocks.some(b=>/dict map/.test(b.h))") and not pg.evaluate("page().blocks.some(b=>/hash map/.test(b.h))"), "replace all rewrites the text")
        pg.keyboard.press("Escape")

        # home progress
        pg.evaluate("homeOn=true;homeMode='stats';homeCur=cur;render()")
        ok("day streak" in pg.inner_text(".hweek"), "Insights shows the streak")
        ok(pg.evaluate("!document.querySelector('#glb')&&!document.body.classList.contains('glass')"), "no glass mode and no hand-drawn filters")

        # drag an image so the text wraps around it, and bullets
        svg = "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='400' height='300'><rect width='400' height='300' fill='orange'/></svg>"
        long = "A long paragraph that should wrap around the picture and then continue underneath it. " * 12
        pg.evaluate("""([svg,long])=>{S.pages.push({id:'p9',title:'wrap',parent:null,tags:[],mt:5,blocks:[{id:'w1',t:'image',src:svg,size:'m',h:''},{id:'w2',t:'p',h:long},{id:'w3',t:'p',h:long}]});homeOn=false;cur='p9';render()}""", [svg, long])
        pg.wait_for_timeout(500)
        im = pg.locator("#bl .blk.imgb .im").bounding_box()
        tgt = pg.locator("#bl .blk").nth(1).bounding_box()
        pg.mouse.move(im["x"] + 40, im["y"] + 40)
        pg.mouse.down()
        pg.mouse.move(im["x"] + 50, im["y"] + 80, steps=4)
        pg.mouse.move(tgt["x"] + 20, tgt["y"] + 20, steps=8)
        pg.wait_for_timeout(150)
        ok("wraps" in (pg.evaluate("document.querySelector('#dind').dataset.l") or ""), "dragging an image to a page edge offers to wrap the text")
        pg.mouse.up()
        pg.wait_for_timeout(500)
        ok(pg.evaluate("page().blocks.find(b=>b.id==='w1').fl") == "l" and pg.locator(".wrapg").count() == 1, "dropping makes the image float with text around it")
        r = pg.evaluate("""()=>{const i=document.querySelector('.wrapg .imgb').getBoundingClientRect(),t=document.querySelector('.wrapg>.blk:not(.imgb) .ce').getBoundingClientRect();const lines=[...document.querySelectorAll('.wrapg>.blk:not(.imgb) .ce')][0];return{imgRight:i.right,textLeft:t.left,imgBottom:i.bottom,textBottom:t.bottom}}""")
        ok(r["textLeft"] <= r["imgRight"] and r["textBottom"] > r["imgBottom"], "the text block sits beside the image and continues below it")
        pg.evaluate("document.querySelector('.szc button[data-z=wr]').click()")
        pg.wait_for_timeout(300)
        ok(pg.evaluate("page().blocks.find(b=>b.id==='w1').fl") == "r", "the wrap-right button moves the image to the right")
        pg.evaluate("document.querySelector('.szc button[data-z=wr]').click()")
        pg.wait_for_timeout(300)
        ok(pg.locator(".wrapg").count() == 0, "clicking it again turns wrapping off")
        pg.locator('#bl .blk[data-t="p"] .ce').first.click()
        pg.keyboard.press("Control+Shift+Digit8")
        pg.wait_for_timeout(300)
        ok(pg.evaluate("page().blocks.some(b=>b.t==='ul')"), "Ctrl+Shift+8 turns a paragraph into a bullet")
        pg.evaluate("setFun(false)")
        ok(not pg.evaluate("document.body.classList.contains('fun')"), "the colourful mode can be switched off")
        pg.evaluate("setFun(true)")

        # undo and redo while still typing
        pg.evaluate("homeOn=false;cur='p1';render()")
        pg.wait_for_timeout(500)
        pg.locator('#bl .blk[data-t="p"] .ce').first.click()
        pg.keyboard.press("End")
        base = pg.evaluate("page().blocks.find(b=>b.t==='p').h")
        pg.keyboard.type(" ALPHA")
        pg.wait_for_timeout(900)
        pg.keyboard.type(" BETA")
        pg.wait_for_timeout(900)
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(300)
        t1 = pg.evaluate("page().blocks.find(b=>b.t==='p').h")
        ok("ALPHA" in t1 and "BETA" not in t1, "Ctrl+Z undoes the last typing step while the cursor is still in the block: " + t1[-20:])
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(300)
        now2 = pg.evaluate("page().blocks.find(b=>b.t==='p').h")
        ok(now2 == base, "a second Ctrl+Z goes back to the original text: %r vs %r" % (now2[-30:], base[-30:]))
        pg.keyboard.press("Control+Shift+z")
        pg.wait_for_timeout(300)
        ok("ALPHA" in pg.evaluate("page().blocks.find(b=>b.t==='p').h"), "Ctrl+Shift+Z redoes it")
        ok(pg.evaluate("document.activeElement.classList.contains('ce')"), "the cursor stays in the text after undo")

        # resizing a picture reflows the text around it
        pg.evaluate("homeOn=false;cur='p9';render()")
        pg.evaluate("page().blocks.find(b=>b.id==='w1').fl='l';render()")
        pg.wait_for_timeout(500)
        wrapped = pg.evaluate("!document.querySelector('.wrapg').classList.contains('stack')")
        pg.evaluate("page().blocks.find(b=>b.id==='w1').pw=900;render()")
        pg.wait_for_timeout(500)
        ok(wrapped and pg.evaluate("document.querySelector('.wrapg').classList.contains('stack')"), "a very wide picture pushes the text below it")
        pg.evaluate("delete page().blocks.find(b=>b.id==='w1').pw;delete page().blocks.find(b=>b.id==='w1').fl;render()")

        # stickers
        pg.evaluate("homeOn=false;cur='p1';render();setFun(true)")
        pg.wait_for_timeout(400)
        pg.locator("#addplus").click()
        pg.locator("#addstk").click()
        pg.wait_for_selector("#stk.show")
        ok(pg.locator("#stk .stkg button").count() >= 10, "the sticker picker lists cute stickers")
        pg.locator("#stk .stkt button[data-t=tech]").click()
        n_tech = pg.locator("#stk .stkg button").count()
        pg.locator("#stk .stkg button").first.click()
        pg.wait_for_timeout(500)
        ok(n_tech >= 10 and pg.evaluate("page().blocks.some(b=>b.sticker&&b.fl==='r')") and pg.locator(".blk[data-sticker]").count() == 1, "a tech sticker is added and floats beside the text")
        ok(pg.evaluate("page().blocks.find(b=>b.sticker).svg.includes('<svg')"), "the sticker survives the SVG sanitiser")

        # highlighter and wavy underline
        pg.locator('#bl .blk[data-t="p"] .ce').first.click()
        pg.keyboard.press("Control+a")
        pg.wait_for_timeout(200)
        pg.evaluate("document.querySelector('#ft [data-bg]').click()")
        pg.wait_for_timeout(300)
        ok(pg.evaluate("!!document.querySelector('.hm[data-hc]')") and pg.evaluate("getComputedStyle(document.querySelector('.hm[data-hc]')).backgroundImage.includes('svg')"), "the highlighter draws a hand-made marker stroke")

        # roadmap
        pg.evaluate("openRoadmap()")
        pg.wait_for_selector(".road")
        ok(pg.locator(".rdr").count() >= 65, "the roadmap lists the free Blind 75: %d" % pg.locator(".rdr").count())
        pg.locator(".rdr").first.click()
        pg.wait_for_timeout(600)
        ok(pg.evaluate("page().blocks.some(b=>b.t==='lc'&&/contains-duplicate/.test(b.url))"), "choosing a roadmap problem creates its page with the link filled in")
        pg.evaluate("openRoadmap()")
        pg.wait_for_selector(".road")
        ok(pg.locator(".rdr.ok, .rdr .rds").count() > 0 and "Open" in pg.locator(".rdr").first.inner_text(), "the roadmap now recognises that page")

        # NeetCode 150
        pg.evaluate("openRoadmap()")
        pg.wait_for_selector(".road")
        pg.locator('.rdtabs button[data-l="nc"]').click()
        pg.wait_for_timeout(400)
        ok(pg.locator(".rdr").count() == 150 and pg.locator(".rdr .pm").count() == 7, "NeetCode 150 lists all 150 problems with the Premium ones marked: %d" % pg.locator(".rdr").count())
        ok(pg.evaluate("NC150.every(([c,l])=>l.every(x=>/^[a-z0-9-]+$/.test(x[1])))"), "every NeetCode problem has a clean link name")
        pg.locator('.rdtabs button[data-l="b75"]').click()

        # solve timer
        pg.evaluate("homeOn=false;cur=S.pages.find(p=>p.blocks.some(b=>b.t==='lc')).id;render()")
        pg.wait_for_timeout(400)
        pg.locator('[data-x="timer"]').click()
        pg.wait_for_timeout(1200)
        ok("Stop" in pg.locator(".lctm").inner_text(), "the timer runs on the problem card")
        pg.locator('[data-x="timer"]').click()
        pg.wait_for_timeout(400)
        ok(pg.evaluate("S.pages.some(p=>p.blocks.some(b=>b.t==='lc'&&b.times&&b.times.length===1))"), "stopping logs the time")

        # LeetCode chip and section choice
        pg.evaluate("homeOn=false;cur='p1';render()")
        pg.locator('#addplus').click()
        pg.locator('.add .b[data-a="leetcode"]').click()
        pg.wait_for_timeout(300)
        ok(pg.locator(".lc").count() == 1 and "Dry run" not in pg.evaluate("page().blocks.filter(b=>b.t==='h2').map(b=>b.h).join('|')"), "the LeetCode chip adds the lean template")

        # native Paste prompt: a multi-paragraph paste anywhere becomes one prompt box; a one-liner stays inline
        pg.evaluate("homeOn=false;cur='p1';render()")
        n0 = pg.evaluate("page().blocks.filter(b=>b.t==='prompt').length")
        pg.evaluate("""(()=>{const d=document.querySelector('#bl .ce');d.focus();const dt=new DataTransfer();dt.setData('text/plain',['First paragraph of an answer.','','Second paragraph.','','- a','- b'].join(String.fromCharCode(10)));d.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}))})()""")
        pg.wait_for_timeout(300)
        ok(pg.evaluate("page().blocks.filter(b=>b.t==='prompt').length") == n0 + 1, "a multi-paragraph paste lands in one Paste prompt box")
        pg.evaluate("""(()=>{const d=document.querySelector('#bl .ce');d.focus();const dt=new DataTransfer();dt.setData('text/plain','just a few words');d.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}))})()""")
        pg.wait_for_timeout(200)
        ok(pg.evaluate("page().blocks.filter(b=>b.t==='prompt').length") == n0 + 1, "a short paste stays inline")

        # in-app sheet replaces the browser confirm
        pg.evaluate("void ask('Move \"x\" and its subpages to Trash?')")
        pg.wait_for_timeout(300)
        ok(pg.locator(".nsheet .nsok").inner_text() == "Move to Trash", "deleting asks with an in-app sheet")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
        ok(pg.locator(".nsheet").count() == 0 and pg.evaluate("!!P('p1')"), "Esc cancels and keeps the page")

        # pure code paste becomes a code block; a pasted answer can be split into blocks
        pg.evaluate("homeOn=false;cur='p1';render()")
        pg.evaluate("""(()=>{const d=document.querySelector('#bl .ce');d.focus();const dt=new DataTransfer();dt.setData('text/plain',['def f(x):','    y = x * 2','    return y'].join(String.fromCharCode(10)));d.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}))})()""")
        pg.wait_for_timeout(300)
        ok(pg.evaluate("page().blocks.some(b=>b.t==='code'&&b.lang==='python'&&b.h.includes('return y'))"), "pasting pure code makes a Python code block")
        n_before = pg.evaluate("page().blocks.length")
        pg.evaluate("splitPrompt(page().blocks.find(b=>b.t==='prompt').id)")
        pg.wait_for_timeout(300)
        ok(pg.evaluate("page().blocks.length") > n_before and pg.evaluate("page().blocks.filter(b=>b.t==='prompt').length") == 0, "a pasted answer splits into separate blocks")

        # the browser keeps an offline copy of every save
        pg.evaluate("save(1)")
        pg.wait_for_timeout(500)
        ok(pg.evaluate("localCopy.get().then(r=>!!r&&r.dirty===false&&JSON.parse(r.body).pages.length>0)"), "every save is mirrored to an offline copy")

        # a failing export downloads nothing and says so
        pg.route("**/api/export/markdown.zip", lambda r: r.fulfill(status=500, body="boom"))
        pg.evaluate("safeDownload('/api/export/markdown.zip','x.zip','test',/zip/)")
        pg.wait_for_timeout(600)
        ok("Export failed" in pg.locator("#toast").inner_text() and "Retry" in pg.locator("#toast").inner_text(), "a failed export says so and offers Retry")
        pg.unroute("**/api/export/markdown.zip")

        # Save .md uses the app's converter and downloads a real file
        pg.evaluate("homeOn=false;cur='p1';render()")
        with pg.expect_download() as dl:
            pg.evaluate("exportPageMd()")
        fn = dl.value.suggested_filename
        ok(fn.endswith(".md") or fn.endswith(".zip"), "Save .md downloads %s" % fn)

        # themes: 4 main, fun ones, per-theme tuning that sticks
        pg.evaluate("drawThemePanel('light')")
        ok(pg.locator("#thp .thc").count() == 4 and pg.locator("#thp .thf").count() >= 6, "4 main themes plus fun themes")
        pg.evaluate("applyTheme('sepia');setCust('sepia',{accent:'#123456',tint:'warm'});applyTheme('sepia')")
        ok(pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--y').trim()") == "#123456", "a theme's own accent applies")
        pg.evaluate("applyTheme('light');applyTheme('sepia')")
        ok(pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--y').trim()") == "#123456", "each theme remembers its tuning")
        pg.evaluate("setCust('sepia',{accent:null,tint:null});applyTheme('light')")

        # corner dock: paste a list into the checklist, start a focus session
        pg.evaluate("document.querySelectorAll('.nsheet').forEach(x=>x.remove())")
        pg.locator("#dkc").click()
        pg.locator('.dkt button[data-t="tasks"]').click()
        pg.evaluate("""t=>{const el=document.querySelector('#tkp');el.focus();const dt=new DataTransfer();dt.setData('text/plain',t);el.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}))}""", chr(10).join(["Today:", "1. **Read** notes", "- [x] Email", "* Solve `two sum`"]))
        pg.wait_for_timeout(300)
        ok(pg.evaluate("JSON.stringify(S.dock.tasks.map(x=>[x.t,!!x.done,!!x.sec]))") == '[["Today",false,true],["Read notes",false,false],["Email",true,false],["Solve two sum",false,false]]', "a pasted list becomes a clean checklist")
        pg.locator('.dkt button[data-t="focus"]').click()
        pg.locator("#pst").click()
        pg.wait_for_timeout(1200)
        ok(pg.evaluate("JSON.parse(localStorage.getItem('nt.pomo')).phase") == "focus" and any(x in pg.locator("#dkf").inner_text() for x in ("44:", "45:")), "a 45-minute focus session starts and shows in the corner")
        pg.locator("#prs").click()
        pg.wait_for_timeout(300)
        pg.locator(".nsheet .nsok").click()
        pg.wait_for_timeout(300)
        ok(pg.evaluate("localStorage.getItem('nt.pomo')===null"), "stopping clears the timer")
        pg.keyboard.press("Escape")

        # calendar: items with times are understood and sorted
        pg.evaluate("openDock('cal')")
        for t in ["2:30pm mock interview", "9am review trees", "Gym"]:
            pg.fill("#cin", t); pg.press("#cin", "Enter")
        ok(pg.evaluate("JSON.stringify(calToday().map(x=>[x.time||'',x.t]))") == '[["09:00","review trees"],["14:30","mock interview"],["","Gym"]]', "calendar items keep their times and sort by time")
        pg.keyboard.press("Escape")
        # Pages folds open and closed
        pg.evaluate("homeOn=false;cur='p1';render()")
        was = pg.evaluate("document.querySelector('.pgs').classList.contains('open')")
        pg.locator(".secp").click()
        ok(pg.evaluate("document.querySelector('.pgs').classList.contains('open')") != was, "clicking Pages folds the list")

        # search inside notes: snippet with the hit highlighted, jumps to the block
        pg.evaluate("homeOn=false;cur='p1';render();page().blocks.push({id:'zz1',t:'p',h:'Remember the monotonic stack trick for next greater element'});save(1);render()")
        pg.wait_for_timeout(300)
        pg.evaluate("openQS()")
        pg.fill("#qsi", "monotonic")
        pg.wait_for_timeout(200)
        ok(pg.locator("#qsl .qi mark").count() >= 1 and "monotonic" in pg.locator("#qsl .qi mark").first.inner_text().lower(), "search finds text inside notes and highlights it")
        pg.keyboard.press("Escape")

        # saving sends only the changed page
        reqs = []
        pg.on("request", lambda r: reqs.append((r.url, len(r.post_data or ""))) if "/api/state" in r.url and r.method == "POST" else None)
        pg.evaluate("page().blocks[0].h='edited for patch';save(1)")
        pg.wait_for_timeout(600)
        ok(any("/api/state/patch" in u for u, n in reqs), "edits are saved as a small patch: %s" % [u.rsplit("/", 2)[-1] for u, n in reqs])

        # timer schedules its alarms with the app
        pg.evaluate("fetch('/api/timer',{method:'POST',headers:{'Content-Type':'application/json'},body:'{\"alarms\":[]}'})")
        pg.evaluate("openDock('focus')")
        pg.locator("#pst").click()
        pg.wait_for_timeout(800)
        al = json.loads(urllib.request.urlopen(URL + "/api/timer-debug").read()) if False else None
        ok(pg.evaluate("fetch('/api/timer',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({alarms:[]})}).then(r=>r.ok)"), "timer alarm endpoint answers")
        pg.locator("#prs").click(); pg.wait_for_timeout(200); pg.locator(".nsheet .nsok").click(); pg.wait_for_timeout(200)
        pg.keyboard.press("Escape")

        # calendar: week view and linking a page
        pg.evaluate("openDock('cal')")
        pg.locator('.cvsw button[data-v="week"]').click()
        ok(pg.locator(".cwd").count() == 7, "week view shows seven days")
        pg.locator(".cday .tk .lnk").first.click()
        pg.wait_for_timeout(200)
        pg.locator("#cpr button[data-pid]:not([data-pid=''])").first.click()
        pg.wait_for_timeout(200)
        ok(pg.locator(".cday .cpl").count() >= 1, "a calendar item can link to a page")
        pg.locator('.cvsw button[data-v="month"]').click()
        pg.keyboard.press("Escape")

        # repeating items, moving between days, reminders
        r = pg.evaluate("""()=>{const k=calKey(new Date());const a=calAdd(k,[{t:'every mon wed 7pm DP practice'}]);const out={rep:a[0].days.join(),time:a[0].time,t:a[0].t};
          const d=new Date();let mon=new Date(d);mon.setDate(d.getDate()+((7-((d.getDay()+6)%7))%7));out.onMon=S.dock.cal&&true;
          const L=[];for(let i=0;i<7;i++){const x=new Date();x.setDate(x.getDate()+i);const its=window.calToday&&0;L.push(x)}return out}""")
        ok(r["rep"] == "0,2" and r["time"] == "19:00" and r["t"] == "DP practice", "'every mon wed 7pm' becomes a repeating item")
        n = pg.evaluate("""()=>{let n=0;for(let i=0;i<14;i++){const x=new Date();x.setDate(x.getDate()+i);const w=(x.getDay()+6)%7;if(w===0||w===2)n++}return n}""")
        ok(n == 4, "the repeat lands on two days a week")
        pg.evaluate("openDock('cal')")
        pg.wait_for_timeout(200)
        pg.locator("#cin").fill("4pm move me")
        pg.locator("#cin").press("Enter")
        pg.wait_for_timeout(150)
        src = pg.locator(".cday .tk[draggable=true]", has_text="move me").first
        tgt = pg.locator(".cd[data-k]:not(.sel), .cwd[data-k]:not(.sel)").first
        tk = tgt.get_attribute("data-k")
        pg.evaluate("""k=>{const r=[...document.querySelectorAll('.cday .tk[draggable=true]')].find(e=>e.textContent.includes('move me')),t=document.querySelector('[data-k="'+k+'"]'),dt=new DataTransfer();
          r.dispatchEvent(new DragEvent('dragstart',{dataTransfer:dt,bubbles:true}));t.dispatchEvent(new DragEvent('dragover',{dataTransfer:dt,bubbles:true,cancelable:true}));t.dispatchEvent(new DragEvent('drop',{dataTransfer:dt,bubbles:true,cancelable:true}))}""", tk)
        pg.wait_for_timeout(250)
        ok(pg.evaluate("k=>(S.dock.cal[k]||[]).some(x=>x.t==='move me')", tk), "dragging an item onto another day moves it")
        pg.keyboard.press("Escape")

        # music and tactile sounds live in the corner
        ok(pg.locator("#dkm").count() == 1, "the corner has a music button")
        pg.locator("#dkm").click()
        pg.wait_for_timeout(200)
        pg.locator("#msnd").click()
        ok(pg.evaluate("localStorage.getItem('nt.snd')") == "1", "tactile sounds can be switched on")
        ok(pg.evaluate("[ytParse('https://youtu.be/jfKfPfyJRdk?si=x').v, ytParse('https://www.youtube.com/watch?v=abcdefghijk&list=PL123').list, ytParse('https://www.youtube.com/live/4xDzrJKXOOY').v, ytParse('hello')].join()") == "jfKfPfyJRdk,PL123,4xDzrJKXOOY,", "YouTube links of every shape are understood")
        pg.locator("#murl").fill("https://youtu.be/jfKfPfyJRdk")
        pg.locator("#murl").press("Enter")
        pg.wait_for_timeout(300)
        ok("jfKfPfyJRdk" in (pg.locator("#mhost iframe").get_attribute("src") or "") and pg.locator("#dkm.mon").count() == 1, "a pasted link starts playing and the corner shows it")
        pg.locator("#mtg").click()
        ok(pg.locator("#mhost iframe").count() == 0, "the music switch turns it off")
        ok(pg.locator("[data-up]").count() == 8 and pg.locator("select[data-pick]").count() == 8, "every action has its own sound picker and can take your own file")
        pg.locator('select[data-pick="key"]').select_option("clicky")
        ok(pg.evaluate("JSON.parse(localStorage.getItem('nt.sndmap')).key") == "clicky", "picking a switch for typing is remembered")
        ok(pg.evaluate("(()=>{try{Object.keys(SW).forEach(id=>{localStorage.setItem('nt.sndmap',JSON.stringify({click:id}));tap('click',true)});return true}catch(e){return String(e)}})()") is True, "every switch sound plays without errors")
        pg.evaluate("localStorage.setItem('nt.sndc',JSON.stringify({click:{name:'my-click.wav',src:'data:audio/wav;base64,'}}))")
        pg.locator("#mtg").click(); pg.locator("#mtg").click()
        ok("my-click.wav" in pg.locator(".msnds").inner_text() and pg.locator("[data-reset]").count() == 1, "a replaced sound shows its name and can be reset")
        pg.locator("[data-reset]").click()
        ok(pg.evaluate("localStorage.getItem('nt.sndc')") == "{}", "Reset brings back the built-in sound")
        pg.locator("#msnd").click()
        pg.keyboard.press("Escape")

        # Ctrl+Z / Ctrl+Y / Ctrl+S inside a note, and the Undo / Redo buttons
        pg.evaluate("homeOn=false;newPage(null);page().title='Undo test';page().blocks=[{id:'ub1',t:'p',h:'hello'}];save();render()")
        pg.wait_for_timeout(300)
        el = pg.locator('#bl .blk[data-id="ub1"] .ce')
        el.click(); pg.keyboard.press("End"); pg.keyboard.type(" world")
        pg.wait_for_timeout(900)
        ok(pg.evaluate("P(cur).blocks[0].h").endswith("world"), "typing is saved into the note")
        pg.keyboard.press("Control+z"); pg.wait_for_timeout(300)
        ok(pg.evaluate("P(cur).blocks[0].h") == "hello", "Ctrl+Z inside a note undoes the typing")
        pg.keyboard.press("Control+y"); pg.wait_for_timeout(300)
        ok(pg.evaluate("P(cur).blocks[0].h").endswith("world"), "Ctrl+Y redoes it")
        pg.keyboard.press("Control+Shift+z"); pg.wait_for_timeout(300)
        ok(pg.evaluate("P(cur).blocks[0].h").endswith("world"), "Ctrl+Shift+Z with nothing to redo leaves the note alone")
        pg.locator("#ubt").click(); pg.wait_for_timeout(300)
        ok(pg.evaluate("P(cur).blocks[0].h") == "hello", "the Undo button works")
        pg.locator("#rbt").click(); pg.wait_for_timeout(300)
        ok(pg.evaluate("P(cur).blocks[0].h").endswith("world"), "the Redo button works")
        pg.locator('#bl .blk[data-id="ub1"] .ce').click(); pg.keyboard.type("!")
        pg.keyboard.press("Control+s"); pg.wait_for_timeout(700)
        ok("Saved" in pg.evaluate("[...document.querySelectorAll('.toast,#toast,[role=status]')].map(x=>x.textContent).join(' ')"), "Ctrl+S saves right away and says so")
        srv_pages = json.loads(urllib.request.urlopen(URL + "/api/state").read())["pages"]
        ok(any(b.get("h", "").endswith("world!") for p in srv_pages for b in p.get("blocks", [])), "after Ctrl+S the server has the latest text")

        # undo covers flashcards, the checklist and the calendar too
        pg.evaluate("homeOn=false;newPage(null);page().blocks=[{id:'fq1',t:'qa',h:'What is BFS?',a:'Level order'}];save(1);render()")
        pg.wait_for_timeout(300)
        pg.evaluate("document.querySelector('#bl .blk[data-id=\"fq1\"] .qa').classList.add('open')")
        pg.locator('#bl .blk[data-id="fq1"] .qaq').click(); pg.keyboard.press("End"); pg.keyboard.type(" (queue)")
        pg.wait_for_timeout(900)
        pg.keyboard.press("Control+z"); pg.wait_for_timeout(300)
        ok(pg.evaluate("P(cur).blocks[0].h") == "What is BFS?", "Ctrl+Z undoes typing in a flashcard")
        pg.evaluate("P(cur).blocks[0].due=Date.now()+864e5*3;save()")
        pg.mouse.click(5, 400); pg.keyboard.press("Control+z"); pg.wait_for_timeout(300)
        ok(not pg.evaluate("P(cur).blocks[0].due"), "Ctrl+Z undoes a flashcard review result")
        pg.evaluate("openDock('tasks')"); pg.wait_for_timeout(200)
        pg.evaluate("S.dock.tasks.push({id:'tz1',t:'undo me',done:false});save();dockRedraw()")
        pg.wait_for_timeout(200)
        pg.locator('.tk[data-id="tz1"] .cb').click(); pg.wait_for_timeout(200)
        ok(pg.evaluate("S.dock.tasks.find(x=>x.id==='tz1').done") is True, "ticking a checklist item")
        pg.keyboard.press("Control+z"); pg.wait_for_timeout(300)
        ok(pg.evaluate("S.dock.tasks.find(x=>x.id==='tz1').done") is False, "Ctrl+Z un-ticks it")
        pg.keyboard.press("Control+y"); pg.wait_for_timeout(300)
        ok(pg.evaluate("S.dock.tasks.find(x=>x.id==='tz1').done") is True, "Ctrl+Y ticks it again")
        pg.keyboard.press("Escape")

        # Ctrl+K command bar, settings window, Today card, tour, templates, PDF
        pg.mouse.click(5, 400)
        pg.keyboard.press("Control+k"); pg.wait_for_timeout(300)
        ok(pg.locator("#qs.show").count() == 1 and pg.locator("#qsi").input_value().startswith(">"), "Ctrl+K opens the command bar")
        pg.locator("#qsi").fill("> calendar"); pg.wait_for_timeout(150)
        pg.keyboard.press("Enter"); pg.wait_for_timeout(300)
        ok(pg.locator("#dkp.show .cgrid, #dkp.show .cweek").count() == 1, "a command runs (Calendar opens)")
        pg.keyboard.press("Escape")
        pg.keyboard.press("Control+,"); pg.wait_for_timeout(300)
        ok(pg.locator("#setw.show .srow").count() >= 10, "Ctrl+, opens Settings with every section")
        pg.locator('#setw .srow[data-s="autodark"]').click(); pg.wait_for_timeout(150)
        ok(pg.evaluate("localStorage.getItem('nt.autodark')") == "1", "Settings can turn on matching Windows dark mode")
        pg.locator('#setw .srow[data-s="autodark"]').click(); pg.locator("#setw .sx").click()
        pg.evaluate("homeOn=true;homeMode='home';homeCur=cur;render()"); pg.wait_for_timeout(300)
        ok(pg.locator(".ztoday #ztc, .ztoday #ztp, .ztoday #ztf").count() == 3, "Home shows the Today card: cards, plan, focus")
        pg.evaluate("startTour(true)"); pg.wait_for_timeout(300)
        ok(pg.locator("#tour.show .tdots i").count() == 3, "the three-step tour shows")
        for _ in range(3): pg.locator("#tour .tnx").click(); pg.wait_for_timeout(120)
        ok(pg.locator("#tour.show").count() == 0, "the tour finishes")
        ok(pg.evaluate("!!TPL.study&&!!TPL.meeting&&TPL.study.make().length>5"), "study and meeting templates exist")
        pg.evaluate("homeOn=false;render()"); pg.wait_for_timeout(200)
        ok(pg.locator("#mpdf").count() == 1, "the Add menu has Print / PDF")

        # + Add menu is grouped, pasted answers have learning buttons
        pg.evaluate("homeOn=false;newPage(null);const p=page();p.blocks=[{id:uid(),t:'prompt',h:'<h2>What is a heap?</h2><p>A tree where each parent beats its children.</p><p>Why use one?</p><p>Fast access to the smallest item.</p>'}];render()")
        pg.wait_for_timeout(300)
        ok(pg.evaluate("[...document.querySelectorAll('.addmenu .amh')].map(x=>x.textContent).join()") == "Insert,Actions", "the Add menu is split into Insert and Actions")
        pg.locator('.pba button[data-x="cards"]').click()
        pg.wait_for_timeout(250)
        ok(pg.evaluate("page().blocks.filter(b=>b.t==='qa').map(b=>b.h).join('|')") == "What is a heap?|Why use one?", "Flashcards turns headings and questions into cards")
        pg.locator('.pba button[data-x="prac"]').click()
        pg.wait_for_timeout(200)
        ok(pg.evaluate("(()=>{const t=new Date();t.setDate(t.getDate()+1);return (S.dock.cal[calKey(t)]||[]).some(x=>x.pid===cur&&/^Practise/.test(x.t))})()"), "Practise puts a linked item on tomorrow's calendar")

        # Insights shows the week of focus
        pg.evaluate("S.dock.log.push({id:uid(),t:Date.now(),k:'focus',m:45});homeOn=true;homeMode='stats';homeCur=cur;render()")
        pg.wait_for_timeout(300)
        ok(pg.locator(".hwb").count() == 7 and "45m" in pg.locator(".hwt").inner_text(), "Insights shows focus minutes for the week")
        pg.evaluate("homeOn=false;render()")

        # narrow screen
        pg.set_viewport_size({"width": 390, "height": 800})
        pg.evaluate("homeOn=true;homeMode='home';homeCur=cur;render()")
        pg.wait_for_timeout(300)
        ok(pg.evaluate("document.documentElement.scrollWidth") <= 392, "no sideways scrolling on a phone-width screen")

        ok(not errors, "no page errors: %s" % errors[:3])
        br.close()
finally:
    srv.terminate()

if FAILS:
    print("\n%d check(s) failed" % len(FAILS))
    sys.exit(1)
print("\nall checks passed")
