"""QSN-001 review: look at the page. usage: python3 look.py SITE OUT_DIR   Serves SITE on a private port; needs playwright and Chromium."""
import functools, http.server, json, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
site, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(exist_ok=True)
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=site)); threading.Thread(target=srv.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{srv.server_port}/"; res = {}
VIEWS = {"desktop-1440": dict(viewport=dict(width=1440, height=900)), "desktop-1280": dict(viewport=dict(width=1280, height=800)),
 "tablet-768": dict(viewport=dict(width=768, height=1024)), "phone-390": dict(viewport=dict(width=390, height=844), device_scale_factor=2, is_mobile=True, has_touch=True),
 "phone-320": dict(viewport=dict(width=320, height=568), device_scale_factor=2, is_mobile=True, has_touch=True),
 "phone-landscape": dict(viewport=dict(width=844, height=390), device_scale_factor=2, is_mobile=True, has_touch=True)}
JS = """()=>{const r=e=>e.getBoundingClientRect(),q=s=>[...document.querySelectorAll(s)];
return {scrollWidth:document.documentElement.scrollWidth,innerWidth,pageHeight:document.documentElement.scrollHeight,
clipped:q('#record *').filter(e=>r(e).right>innerWidth+.5||r(e).left<-.5).length,
lanes:q('[data-lane]').map(e=>({lane:e.dataset.lane,top:Math.round(r(e).top+scrollY),h3:e.querySelector('h3').textContent,h3px:getComputedStyle(e.querySelector('h3')).fontSize,statuses:q(`[data-lane=${e.dataset.lane}] .status`).map(x=>x.textContent)})),
statusColours:[...new Set(q('.status').map(e=>getComputedStyle(e).color+' '+getComputedStyle(e).borderColor))],
smallTargets:q('a,summary').map(e=>[e.textContent.slice(0,40),Math.round(r(e).width),Math.round(r(e).height)]).filter(x=>x[2]<24),
minFont:Math.min(...q('#record *').map(e=>parseFloat(getComputedStyle(e).fontSize))),
headings:q('h1,h2,h3').map(e=>e.tagName+' '+e.textContent),landmarks:q('main,footer,section,article').map(e=>e.tagName).join(' ')}}"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for n, v in VIEWS.items():
        c = b.new_context(**v); g = c.new_page(); msgs = []; g.on("console", lambda m: msgs.append(m.text)); g.on("pageerror", lambda e: msgs.append(str(e)))
        g.goto(url); g.wait_for_selector("#record[data-ready]"); r = g.evaluate(JS); r["console"] = msgs
        g.screenshot(path=out / f"{n}-top.png"); g.screenshot(path=out / f"{n}-full.png", full_page=True)
        g.evaluate("document.querySelectorAll('details').forEach(e=>e.open=true)"); r["openScrollWidth"] = g.evaluate("document.documentElement.scrollWidth")
        g.evaluate("document.body.style.fontSize='200%'"); r["textDoubledScrollWidth"] = g.evaluate("document.documentElement.scrollWidth"); res[n] = r; c.close()
    c = b.new_context(**VIEWS["desktop-1280"]); g = c.new_page(); g.goto(url); g.wait_for_selector("#record[data-ready]"); (out / "text.txt").write_text(g.inner_text("body"))
    g.emulate_media(media="print", color_scheme="light"); g.pdf(path=out / "print.pdf"); g.emulate_media(media="print"); g.screenshot(path=out / "print.png", full_page=True)
    res["browser"] = b.version; b.close()
(out / "measured.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
