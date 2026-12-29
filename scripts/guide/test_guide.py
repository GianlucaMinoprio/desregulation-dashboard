# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright", "beautifulsoup4", "pillow"]
# ///
import io
import threading
import shutil
import hashlib
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.request import urlopen, Request
from urllib.parse import urlsplit
from bs4 import BeautifulSoup
from PIL import Image
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[2]


class Silent(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(Silent, directory=str(root)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:" + str(srv.server_port)


def get(path):
    with urlopen(
        Request(base + path, headers={"User-Agent": "facebookexternalhit/1.1"})
    ) as r:
        assert r.status == 200
        return r.read(), r.headers["Content-Type"]


errors = []
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=shutil.which("chromium") or None, args=["--no-sandbox"]
    )
    p = b.new_page(
        viewport={"width": 390, "height": 844},
        has_touch=True,
        is_mobile=True,
        reduced_motion="reduce",
    )
    p.set_default_timeout(3000)
    p.on("pageerror", lambda e: errors.append(str(e)))

    def visit(path="/"):
        p.goto(base + path)
        p.evaluate("document.fonts.ready")

    def fit():
        assert p.get_by_role("heading", level=1).count() == 1, p.url
        assert p.evaluate(
            "document.documentElement.scrollWidth<=innerWidth && chat.scrollWidth<=chat.clientWidth+1"
        )

    click = p.click
    visit()
    click("[data-next=benefits]")
    click("#dock>.choice")
    p.fill("#dock input", "viajar con chicos")
    click("#results button")
    p.go_back()
    assert (
        p.url.startswith(base) and p.input_value("#dock input") == "viajar con chicos"
    ), "browser back lost the search"
    fit()
    assert p.evaluate('document.activeElement.matches("#results button")')
    p.go_forward()
    p.wait_for_selector(".fact")
    fit()
    assert "viajar con chicos" not in p.evaluate(
        "JSON.stringify(history.state)+location.href"
    )
    click("#back")
    p.wait_for_selector("#results")
    click(".brand")
    p.wait_for_selector("#home")
    visit("/proponer/")
    p.fill("#case", "TEST_PRIVATE")
    click("#dock .gold")
    click("#options button")
    assert "TEST_PRIVATE" not in p.evaluate(
        "JSON.stringify(history.state)+location.href"
    )
    p.go_back()
    p.go_back()
    assert p.input_value("#case") == "TEST_PRIVATE"
    p.reload()
    assert p.input_value("#case") == ""
    assert not errors, errors
    print("History, focus, privacy OK")
    visit("/")
    click("[data-next=benefits]")
    click("#dock>.choice")
    assert p.locator("#topics button").count() >= 7, "missing filters"
    click('#topics button:text-is("Salud")')
    assert "medicamentos" in p.locator("#results button").evaluate_all(
        "els=>els.map(e=>e.dataset.story)"
    )
    click("#results button")
    assert "Revisión" in p.inner_text(".fact")
    p.go_back()
    assert p.get_by_role("button", name="Salud", pressed=True).count() == 1
    visit("/cambios/pagar-sin-sube/")
    assert p.locator(".related a").count() == 2
    click(".start")
    p.wait_for_selector("#results button")
    fit()
    visit("/index.html#buscar")
    p.wait_for_selector("#results button")
    cases = {
        "permiso-de-viaje": [
            "viajo con mi hijo",
            "viajar con chicos",
            "me voy de viaje con mi hija",
            "¿Puedo viajar con mis nenes?",
            "viajar con niños",
            "pasaporte",
            "permiso de viaje",
            "viajar con chcios",
            "pasaprte",
            "pasaporte para mi bebé",
        ],
        "pagar-sin-sube": [
            "me olvidé la SUBE",
            "pagar el bondi",
            "¿Cómo pago el colectivo sin SUBE?",
            "sube",
            "bondi",
            "colectivo",
            "boleto",
            "me olvidé la SUEB",
            "pagar el bonid",
            "colectibo",
            "suve",
            "cómo hago para pagar el bondi",
        ],
        "alquileres": [
            "alquilo",
            "renovar el alquiler",
            "alquilar",
            "alquiler",
            "soy inquilina",
            "quiero alquilar un depto",
            "alqiler",
            "alqulier",
            "alqulio",
            "alqui",
            "busco alquiler",
            "aumento del alquiler",
        ],
        "medicamentos": [
            "remedios",
            "remedio",
            "medicina",
            "medicamentos",
            "medicamentos de venta libre",
            "remdios",
            "medicamnetos",
        ],
        "receta-digital": [
            "receta del médico",
            "receta médica",
            "receta del doctor",
            "recetas electrónicas",
            "receta digital",
            "recetaa del medico",
        ],
        "registro-automotor": [
            "auto",
            "autos",
            "papeles del auto",
            "trámites del vehículo",
            "automotor",
            "coche",
        ],
        "auh-acreditacion": ["AUH", "anses", "libreta de la AUH"],
        "registrar-una-marca": ["INPI", "registrar mi marca"],
        "financiamiento-colectivo": ["financiamiento colectivo"],
        "secundario-del-exterior": ["convalidar el secundario"],
        "depositario-fiel": ["auto-archivo"],
        "igj-digital": ["IGJ"],
        "certificacion-gas": ["gas"],
        "micros": ["viajar en micro"],
        None: [
            "asdfghjkl",
            "me gusta el fútbol",
            "receta de cocina",
            "de la con",
            "!!!",
            "x",
            "olvidé",
            "me voy",
            "pagar el unicornio",
            "viajar a marte",
            "pizza",
            "gatos",
            "dinosaurio",
            "casa de muñecas",
            "to",
            "🚀",
        ],
    }
    queries = {q: key for key, qs in cases.items() for q in qs}
    result = p.evaluate(
        """qs=>{
   const before=JSON.stringify(entries), lookup=q=>rankChanges(q,entries,tags,examples);
   for(const query of ['', '  \t ']) {
     const blank=lookup(query);
     if(blank.length!==entries.length||blank.some((e,i)=>e!==entries[i])) throw Error('blank order');
   }
   const hits=Object.fromEntries(qs.map(q=>[q,lookup(q).map(e=>{
     if(!entries.includes(e)) throw Error('cloned entry'); return e.slug;
   })]));
   const misses=entries.filter(e=>lookup(e.titulo)[0]!==e).map(e=>e.slug);
   if(JSON.stringify(entries)!==before) throw Error('mutated entries');
   return {hits,misses,size:entries.length};
 }""",
        list(queries),
    )
    failed = {
        q: h
        for q, h in result["hits"].items()
        if (h or [None])[0] != queries[q]
        or (q in ["viajar con chicos", "auto"] and len(h) != 1)
    }
    print(
        len(queries),
        "queries,",
        result["size"],
        "titles. Failed:",
        failed,
        result["misses"],
    )
    assert not failed and not result["misses"]
    for text, slug in [
        ("me olvidé la sube", "pagar-sin-sube"),
        ("viajo con mi hijo", "permiso-de-viaje"),
        ("alquilo", "alquileres"),
        ("renovar el alquiler", "alquileres"),
        ("remedios", "medicamentos"),
        ("receta del médico", "receta-digital"),
        ("auto", "registro-automotor"),
        ("pagar el bondi", "pagar-sin-sube"),
        ("medicamenots", "medicamentos"),
    ]:
        p.fill("#dock input", text)
        actual = p.evaluate(
            "Array.from(document.querySelectorAll('#results button'),el=>entries.find(e=>e.id===el.dataset.story).slug)"
        )
        assert actual and actual[0] == slug, (text, actual)
    p.fill("#dock input", "zzzznada")
    assert not p.locator("#results button").count()
    p.fill("#dock input", "sube")
    click("#results button")
    click("#send")
    assert (
        p.locator("dialog[open] textarea:visible").count()
        or p.locator("dialog[open]").get_by_text("WhatsApp", exact=False).count()
    )
    p.evaluate("window.open=value=>window.payload=value")
    p.fill("#friend-message", "EDITADO & 123")
    click("#friend-whatsapp")
    from urllib.parse import parse_qs

    outbound = urlsplit(p.evaluate("window.payload"))
    assert outbound.netloc == "wa.me" and parse_qs(outbound.query)["text"] == [
        "EDITADO & 123\n\nhttps://desregulacion.com/cambios/pagar-sin-sube/"
    ]
    click("#friend-story")
    p.wait_for_selector("#friend-download")
    assert "EDITADO" not in p.get_attribute("#friend-result", "alt")
    with p.expect_download() as dl:
        click("#friend-download")
    assert Image.open(dl.value.path()).size == (1080, 1920)
    p.keyboard.press("Escape")
    assert p.evaluate("document.activeElement.id") == "send"
    print("Argentina search and contextual sharing OK")
    visit()
    click("[data-next=numbers]")
    click("#dock button:first-child")
    assert p.locator("#share-month").is_visible()
    p.locator("#month").press("ArrowLeft")
    click("#share-month")
    expected = p.evaluate("months.at(-2)")
    link = p.get_attribute("#friend-link", "href")
    assert link == "https://desregulacion.com/avances/?mes=" + expected["month"]
    assert p.evaluate(
        "$('friend-preview').decode().then(()=> $('friend-preview').naturalWidth===1200)"
    )
    assert p.inner_text("#count") in p.input_value("#friend-message")
    assert p.url == base + "/avances/?mes=" + expected["month"]
    p.keyboard.press("Escape")
    assert p.evaluate("document.activeElement.id") == "share-month"
    visit("/avances/?mes=" + expected["month"] + "&q=PRIVADO")
    p.wait_for_selector("#report")
    assert p.evaluate("months[+slider.value].month") == expected["month"]
    fit()
    p.locator("#month").press("Home")
    assert p.url == base + "/avances/?mes=2023-12"
    p.reload()
    assert p.input_value("#month") == "0"
    click("#share-month")
    assert (
        p.get_attribute("#friend-link", "href")
        == "https://desregulacion.com/avances/?mes=2023-12"
    )
    p.keyboard.press("Escape")
    click("#dock button:first-child")
    p.go_back()
    assert p.input_value("#month") == "0"
    click("#back")
    assert p.locator("#starts").is_visible()
    for path in ("/avances/", "/avances/?mes=9999-99"):
        visit(path)
        assert p.evaluate("home.hidden && slider.value===slider.max")
    assert not errors, errors
    print("Monthly link, selected month, focus and navigation OK")

    p = b.new_page(java_script_enabled=False, viewport={"width": 320, "height": 620})
    p.goto(base + "/")
    assert p.locator('a[href*="cambios/"]:visible').count() >= 1
    p.goto(base + "/cambios/")
    assert p.locator('main a[href$="/"]').count() >= 32
    print("Topics, related links, accessible fallback OK")
    seen = set()
    for route in [
        "/",
        "/proponer/",
        "/avances/",
        "/cambios/",
        "/archivo/",
        "/tablero.html",
    ] + [
        "/cambios/" + f.name + "/" for f in (root / "cambios").iterdir() if f.is_dir()
    ]:
        s = BeautifulSoup(get(route)[0], "html.parser")
        meta = {
            x.get("property") or x.get("name"): x.get("content")
            for x in s.find_all("meta")
        }
        assert (
            meta.get("og:url")
            == s.select_one("link[rel=canonical]")["href"]
            == "https://desregulacion.com" + route
        ), route
        assert (
            meta["og:title"]
            and meta["og:description"]
            and meta["og:image:alt"]
            and meta["twitter:card"] == "summary_large_image"
        )
        img = urlsplit(meta["og:image"])
        assert img.netloc == "desregulacion.com" and img.scheme == "https"
        jpg, mime = get(img.path)
        assert (
            mime == "image/jpeg"
            and len(jpg) < 600000
            and Image.open(io.BytesIO(jpg)).size == (1200, 630)
        )
        if route.startswith("/cambios/") and route != "/cambios/":
            assert len(s.select(".related a")) == 2
            seen.add(hashlib.sha256(jpg).hexdigest())
    story_dirs = [f for f in (root / "cambios").iterdir() if f.is_dir()]
    assert len(seen) == len(story_dirs)
    print("Metadata, images and distinct story artwork OK")
    b.close()
srv.shutdown()
