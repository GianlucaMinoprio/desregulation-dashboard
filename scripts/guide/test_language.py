# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright"]
# ///
"""Exercise both languages on localhost. Never send a form or open an AI provider."""

import json
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[2]
stories = json.loads(Path(__file__).with_name("stories.en.json").read_text())


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(root)))
Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_port}"
errors = []
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=shutil.which("chromium"))
    p = b.new_page(reduced_motion="reduce")
    p.set_default_timeout(3000)
    p.on("pageerror", lambda error: errors.append(str(error)))
    p.route(
        "**/*",
        lambda route: (
            route.continue_()
            if route.request.url.startswith(base + "/")
            else route.abort()
        ),
    )
    click = p.click

    def visit(path):
        p.goto(base + path)
        p.evaluate("document.fonts.ready")
        assert not errors, errors

    def fit():
        assert p.evaluate("""() => {
          const chat = document.querySelector('#chat');
          return document.documentElement.scrollWidth <= innerWidth &&
            (!chat || chat.scrollWidth <= chat.clientWidth + 1);
        }"""), p.url

    def switch(lang):
        click(f".language [lang={lang}]")
        assert p.locator(".language [aria-pressed=true]").get_attribute("lang") == lang
        assert parse_qs(urlsplit(p.url).query)["lang"] == [lang]
        assert p.get_attribute("html", "lang") == ("en" if lang == "en" else "es-AR")
        fit()

    for width in (320, 390, 720, 1280):
        p.set_viewport_size({"width": width, "height": 760})
        visit("/")
        assert "Una Argentina" in p.inner_text("#home h1")
        switch("en")
        assert p.inner_text("#home h1") == "A freer Argentina"
        assert p.evaluate("""() => {
          const group = document.querySelector('.language');
          const [es,en] = group.children;
          const style = node => getComputedStyle(node, '::before');
          return group.offsetWidth===64 && style(group).height==='28px' &&
            es.offsetHeight===44 && en.offsetHeight===44 && style(group).backgroundColor==='rgb(231, 237, 242)' &&
            style(en).backgroundColor==='rgb(16, 40, 70)' && getComputedStyle(en).color==='rgb(255, 255, 255)' &&
            getComputedStyle(es).color==='rgb(82, 98, 122)' && getComputedStyle(en).fontWeight==='620';
        }""")
        click("[data-next=benefits]")
        sample = p.get_attribute("#thread [data-story]", "data-story")
        assert stories[sample]["example"][1] == p.inner_text("#reply")
        click("#thread [data-story]")
        click(".fact summary")
        assert stories[sample]["antes"] in p.inner_text(".fact")
        switch("es")
        assert p.locator(".fact details[open]").count() == 1
        switch("en")
        assert stories[sample]["personas"] in p.inner_text(".fact")
        click("#back")
        p.wait_for_selector("#thread [data-story]")
        assert stories[sample]["example"][1] == p.inner_text("#reply")
        fit()
    visit("/?lang=es")
    switch("en")
    click("[data-next=benefits]")
    examples = {
        key: item["example"] for key, item in stories.items() if "example" in item
    }
    seen = set()
    for i in range(len(examples)):
        if i:
            click("#dock .secondary")
        sample = p.get_attribute("#thread [data-story]", "data-story")
        assert examples[sample][1] == p.inner_text("#reply")
        seen.add(sample)
    assert seen == examples.keys()
    print("Switch geometry, responsive layouts and", len(seen), "rotating examples OK")

    p.set_viewport_size({"width": 320, "height": 720})
    visit("/index.html?lang=en#buscar")
    records = p.evaluate("entries")
    assert {r["id"] for r in records} == stories.keys()
    for query, expected in {
        "how do I pay the bus without SUBE": "pago-transporte",
        "travel with kids": "viajes-menores",
        "rent": "alquileres",
        "medicines": "medicamentos",
        "car": "8",
        "high school diploma": "7",
        "trademark": "marcas",
        "child allowance": "auh-acreditacion",
        "register my car": "8",
        "renew my lease": "alquileres",
        "import cosmetics": "cosmeticos",
    }.items():
        p.fill("#dock input", query)
        assert (
            p.locator("#results button").first.get_attribute("data-story") == expected
        ), query
    p.fill("#dock input", "zzzqqq")
    assert "No results" in p.inner_text("#results")
    p.fill("#dock input", "")
    click('#topics button:text-is("Health")')
    switch("es")
    assert p.inner_text("#topics [aria-pressed=true]") == "Salud"
    switch("en")
    click('#topics button:text-is("All")')
    click(".pages button:last-child")
    assert "5–8" in p.inner_text(".pages")
    for record in records:
        k = record["id"]
        item = stories[k]
        p.fill("#dock input", item["titulo"])
        assert p.locator("#results button").first.get_attribute("data-story") == k
        click("#results button")
        click(".fact summary")
        assert p.inner_text("#reply") == item["beneficio"]
        for key in ["antes", "ahora", "personas"]:
            assert item[key] in p.inner_text(".fact"), (k, key)
        assert p.get_attribute(".source a", "href") == record["source_url"]
        assert record["norma"] in p.inner_text(".source a")
        fit()
        click("#back")
        p.wait_for_selector("#results")
    print(len(records), "English search results and expanded chat explanations OK")

    visit("/cambios/?lang=en")
    fit()
    assert set(p.locator("main a").all_text_contents()) == {
        item["titulo"] for item in stories.values()
    }
    assert p.evaluate(
        "[...document.querySelectorAll('[data-guide]')].every(a=>a.search==='?lang=en')"
    )
    for record in records:
        item = stories[record["id"]]
        visit("/cambios/" + record["slug"] + "/?lang=en")
        for key in ["titulo", "beneficio", "antes", "ahora", "personas"]:
            assert item[key] in p.inner_text("main"), (record["slug"], key)
        assert p.get_attribute(".ref a", "href") == record["source_url"]
        assert p.evaluate(
            "[...document.querySelectorAll('[data-guide]')].every(a=>a.search==='?lang=en')"
        )
        fit()
        switch("es")
        assert p.inner_text("h1") == record["titulo"]
        switch("en")
        click("#share")
        assert p.input_value("#friend-message") == item["beneficio"]
        assert p.get_attribute("#friend-link", "href").endswith(
            "/" + record["slug"] + "/?lang=en"
        )
        assert p.get_attribute("#friend-preview", "alt") == item["alt"]
        if record["id"] == "pago-transporte":
            click("#friend-story")
            p.wait_for_selector("#friend-download")
            assert "Instagram story" in p.inner_text("#friend-heading")
            assert item["titulo"] in p.get_attribute("#friend-result", "alt")
        click("#friend-close")
    click(".start")
    p.wait_for_selector("#results")
    assert p.url.endswith("/?lang=en#buscar")
    print(len(records), "standalone stories, source and share links OK")

    visit("/avances/?mes=2026-07&lang=en")
    assert "July 2026" in p.inner_text("#period")
    click("#revisions summary")
    assert "16,771" in p.inner_text("#revisions")
    switch("es")
    assert "julio de 2026" in p.inner_text("#period")
    switch("en")
    count = p.evaluate("""() => {
      months.forEach((row,i)=>{
        slider.value=i;slider.dispatchEvent(new Event('input'));
        for (const [id,key] of [['count','articulos'],['issued','normas'],['affected','normativas']]) {
          if ($(id).textContent!==row[key].toLocaleString('en-US')) throw Error(row.month+' '+key);
        }
      });
      return months.length;
    }""")
    p.locator("#month").press("ArrowLeft")
    click("#share-month")
    assert parse_qs(urlsplit(p.get_attribute("#friend-link", "href")).query) == {
        "mes": [p.evaluate("months.at(-2).month")],
        "lang": ["en"],
    }
    click("#friend-close")
    click("#dock button")
    assert "Finance and capital markets" in p.inner_text(".figures")
    fit()
    print(count, "months, three series, revisions and sectors OK")

    visit("/proponer/?lang=en")
    marker = "TEST_PRIVATE_123"
    p.fill("#case", marker)
    switch("es")
    switch("en")
    assert p.input_value("#case") == marker
    click(".shareIdea")
    assert p.evaluate("url") == base + "/proponer/?lang=en"
    click("#close")
    click("#dock .gold")
    providers = p.locator("#options button").all_text_contents()
    assert providers == ["ChatGPT", "Claude", "Grok", "Gemini", "Other"]
    for provider in providers:
        click(f'#options button:text-is("{provider}")')
        prompt = p.input_value("#prompt")
        assert "Argentine Spanish" in prompt and marker in prompt
        assert marker not in p.evaluate(
            "JSON.stringify(history.state)+location.href+Array.from(document.links,a=>a.href).join('')"
        )
        if provider == "Other":
            assert p.is_visible("#otherCopy") and p.is_hidden("#launch")
        else:
            assert provider in p.inner_text("#launch")
        click("#peek summary")
        p.evaluate(
            "() => { navigator.clipboard.writeText=async text=>{window.copied=text} }"
        )
        click("#copy")
        assert p.evaluate("window.copied") == prompt
        p.evaluate(
            '() => { navigator.clipboard.writeText=async()=>{throw Error("denied")} }'
        )
        click("#copy")
        assert "selected text" in p.inner_text("#message")
        assert marker not in p.evaluate("fetch($('llms').href).then(r=>r.text())")
        click("#back")
        p.wait_for_selector("#options")
    p.reload()
    assert p.input_value("#case") == ""
    assert not errors, errors
    print(len(providers), "AI handoffs, invitation, manual copy and draft privacy OK")
    b.close()
server.shutdown()
server.server_close()
