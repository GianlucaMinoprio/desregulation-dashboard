# /// script
# dependencies = ["playwright"]
# ///
"""Exercise the actual canvas timeline, controlling only frame delivery and visibility."""

from pathlib import Path
from playwright.sync_api import sync_playwright
import shutil, sys

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from threading import Thread
import atexit


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


root = (
    Path(sys.argv[1]).resolve()
    if len(sys.argv) > 1
    else Path(__file__).resolve().parents[2]
)
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(root)))
Thread(target=server.serve_forever, daemon=True).start()
atexit.register(server.server_close)
atexit.register(server.shutdown)
base = f"http://127.0.0.1:{server.server_port}/"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    for width, mode in [
        (390, "hidden"),
        (1280, "slow"),
        (320, "visible"),
        (390, "reduce"),
        (1280, "invite"),
    ]:
        errors = []
        p = browser.new_page(
            viewport={"width": width, "height": 810},
            reduced_motion="reduce" if mode == "reduce" else "no-preference",
        )
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.add_init_script(
            "window.underCover="
            + str(mode == "hidden").lower()
            + ";"
            + """
        Object.defineProperty(document,'hidden',{get:()=>underCover});
        Object.defineProperty(document,'visibilityState',{get:()=>underCover?'hidden':'visible'});
        window.hideTab=v=>{window.underCover=v;document.dispatchEvent(new Event('visibilitychange'))};
        const jobs=new Map();let id=0,now;
        window.requestAnimationFrame=fn=>{jobs.set(++id,fn);return id};window.cancelAnimationFrame=n=>jobs.delete(n);
        window.pass=ms=>{now=(now??performance.now())+ms;const batch=[...jobs.values()];jobs.clear();batch.forEach(f=>f(now))};
        """
        )
        p.goto(base + ("proponer/index.html" if mode == "invite" else "index.html"))
        p.evaluate("ready")
        assert p.locator("#home h1").text_content().strip() == "Una Argentina más libre"

        def check(expr):
            assert p.evaluate(expr), (
                width,
                mode,
                expr,
                p.evaluate("[playing,playCount,state]"),
            )

        if mode == "reduce":
            check("!playing && playCount===0 && state.every(x=>x===1)")
            assert not errors, errors
            print(width, mode, "ok")
            p.close()
            continue
        if mode == "invite":
            check("home.hidden && !playing")
            p.evaluate("document.querySelector('.brand').click()")
        if mode == "hidden":
            p.evaluate("pass(9000);hideTab(false)")
        p.evaluate("pass(9500);for(let i=0;i<6;i++)pass(100)")
        check("playing && playCount===1 && state[0]>0 && state[0]<.4")
        p.evaluate(
            "window.last=state[0];hideTab(true);pass(30000);hideTab(false);pass(8000)"
        )
        check("playing && state[0]===last")
        p.evaluate("for(let i=0;i<25;i++)pass(100)")
        check("state[0]===1 && state[1]>0 && state[1]<1")
        p.evaluate("for(let i=0;i<43;i++)pass(100);hideTab(true);hideTab(false)")
        check(
            "!playing && playCount===1 && !replayButton.hidden && state.every(x=>x===1)"
        )
        p.evaluate("replayButton.click();pass(10);pass(180)")
        check("playing && playCount===2")
        p.evaluate("document.querySelector('[data-next=idea]').click();pass(25)")
        check("home.hidden && !playing")
        assert not errors, errors
        print(width, mode, "ok")
        p.close()
    browser.close()
