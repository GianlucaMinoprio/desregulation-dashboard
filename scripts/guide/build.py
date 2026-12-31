# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright", "pillow"]
# ///
from pathlib import Path
import base64
import json
import html
import sys
import shutil
import io
import subprocess
import re
from playwright.sync_api import sync_playwright
from PIL import Image

root = Path(__file__).resolve().parent
import tempfile

site = root.parent.parent
sys.path.insert(0, str(site / "scripts"))
from report_lib import load_current_report
from guide.metrics import sync

sync(site, load_current_report()[1], False)
work = tempfile.TemporaryDirectory()
app = Path(work.name) / "guide.html"
origin = "https://desregulacion.com"
h = html.escape
from brand import generate, links

invitation = {
    "title": "Proponé un cambio al Ministerio con IA",
    "description": "Describí la traba como se la contarías a un amigo. Tu IA arma el borrador.",
    "alt": "Dos mensajes: «Vos lo contás» y «Tu IA lo redacta».",
}
filename = "chat.jpg"
pic = (root / filename).read_bytes()
assert Image.open(root / filename).size == (1200, 630) and len(pic) < 600000
inline = generate(site)
english = json.loads((root / "stories.en.json").read_text())
labels = json.loads((root / "ui.en.json").read_text())
language_js = (root / "language.js").read_text()
language_css = (root / "language.css").read_text()


def js_data(value):
    return json.dumps(value, ensure_ascii=False).replace("<", r"\u003c")


def language_script(extra=None):
    data = js_data({**labels, **(extra or {})})
    return "<script>" + language_js.replace("__LABELS__", data) + "</script>"


raw = (
    (root / "guide.tmpl")
    .read_text()
    .replace("<!--LANGUAGE-->", language_script())
    .replace("__STORIES_EN__", js_data(english))
    .replace("</head>", f"<style>{language_css}</style></head>")
    .replace("__INVITATION__", json.dumps(invitation, ensure_ascii=False))
)
discovery = json.loads((root / "discovery.json").read_text())
citizen = json.loads((site / "data/citizen.json").read_text())
for record in citizen["entries"]:
    reviewed = record.get("reviewed_at", citizen["reviewed_at"])
    discovery["stories"][record["id"]]["reviewed"] = "/".join(
        reversed(reviewed.split("-"))
    )

font = re.search(r"data:font/woff2;base64,([^)]*)\)", raw)[1]
(site / "instrument.woff2").write_bytes(base64.b64decode(font))
app.write_text(
    raw.replace("__DISCOVERY__", "{}")
    .replace(
        "<!--METRICS-->",
        "<script>" + (site / "guide-report.js").read_text() + "</script>",
    )
    .replace("<!--ICONS-->", inline)
    .replace(
        "__COVER__",
        json.dumps("data:image/jpeg;base64," + base64.b64encode(pic).decode()),
    )
)
share_js = (root / "share.js").read_text()
share_css = (root / "share.css").read_text()
search_js = (root / "search.js").read_text()
served = raw.replace("const bundleMode=false;", "const bundleMode=true;")
# The six engraving sources are only used to print social images at build time.
served, removed = re.subn(r',motifs=\["[a-zA-Z0-9+/=",]+"\]\.map\(img64\)', "", served)
assert removed == 1, "Review the inline artwork declarations before shipping"


def metadata(
    path,
    title,
    description,
    image="guia.jpg",
    alt="Una familia, un tren, un satélite y una panadería frente a un sol dorado.",
    kind="website",
    include_description=True,
):
    props = {
        "og:type": kind,
        "og:locale": "es_AR",
        "og:site_name": "Desregulación",
        "og:url": origin + path,
        "og:title": title,
        "og:description": description,
        "og:image": origin + "/" + image,
        "og:image:width": "1200",
        "og:image:height": "630",
        "og:image:type": "image/jpeg",
        "og:image:alt": alt,
        "twitter:card": "summary_large_image",
        "twitter:title": title,
        "twitter:description": description,
        "twitter:image": origin + "/" + image,
        "twitter:image:alt": alt,
    }
    if image == "guia.jpg":
        video = origin + "/desregulacion.mp4"
        props.update({"og:video": video, "og:video:secure_url": video,
                      "og:video:type": "video/mp4", "og:video:width": "1200",
                      "og:video:height": "630"})
    if include_description:
        props["description"] = description
    return "\n".join(
        "<meta "
        + ("property" if k.startswith("og:") else "name")
        + f'="{k}" content="{h(v)}">'
        for k, v in props.items()
    )


def page(prefix):
    fallback = f"""<noscript><style>#scene,#starts,#home>p{{display:none}}#home{{display:flex;flex-direction:column;align-items:center}}#home h1{{order:-1;margin-bottom:20px}}#home a{{display:flex;min-height:48px;align-items:center}}</style>
    <a href="{prefix}cambios/">Ver los cambios por tema</a><a href="{prefix}tablero.html">Cifras y fuentes</a>
    <a href="{prefix}llms.txt">Guía para preparar una propuesta con tu IA</a><a href="https://www.argentina.gob.ar/formularios/reportar-normativa">Formulario oficial ↗</a></noscript>"""
    tools = f"<script>{search_js}</script><script>{share_js}</script>"
    compiled = served.replace("<!--TOOLS-->", tools).replace(
        "</head>", f"<style>{share_css}</style></head>"
    )
    return (
        compiled.replace("<!--FALLBACK-->", fallback)
        .replace("<!--METRICS-->", f'<script src="{prefix}guide-report.js"></script>')
        .replace("<!--ICONS-->", links(prefix))
        .replace("__COVER__", json.dumps(prefix + "proponer/" + filename))
        .replace("data:font/woff2;base64," + font, prefix + "instrument.woff2")
    )


home_meta = metadata(
    "/",
    "¿Qué cambió para vos en Argentina?",
    "Buscá cambios en alquileres, viajes, transporte y salud. Mirá a quién le sirven y consultá las fuentes oficiales.",
)

with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=shutil.which("chromium") or None, args=["--no-sandbox"]
    )
    p = b.new_page(reduced_motion="reduce")
    p.goto(app.as_uri())
    p.evaluate("Promise.all([...motifs.map(i=>i.decode()),document.fonts.ready])")
    entries = p.evaluate("entries")
    (site / "llms.txt").write_text(p.evaluate("briefing"))
    brand = p.eval_on_selector("#sun", "s=>s.outerHTML")
    sun = p.eval_on_selector("#sun", "s=>s.outerHTML")
    ids = []
    p.add_script_tag(content=(root / "art.js").read_text())
    for e, alt in zip(entries, p.evaluate("entries.map(e=>storyAlt(e))"), strict=True):
        assert alt, e["slug"]
        discovery["stories"][e["id"]]["alt"] = alt
    served = served.replace(
        "__DISCOVERY__",
        json.dumps(discovery, ensure_ascii=False).replace("<", r"\u003c"),
    )
    (site / "index.html").write_text(
        page("./").replace(
            "</head>",
            home_meta
            + '<link rel="canonical" href="https://desregulacion.com/"></head>',
        )
    )
    by_id = {e["id"]: e for e in entries}
    assert len(entries) == len(by_id) and by_id.keys() == discovery[
        "stories"
    ].keys() == set(k for row in discovery["topics"].values() for k in row)

    assert english.keys() == by_id.keys(), "Review English copy for each story ID"
    for key, translation in english.items():
        assert {
            "categoria",
            "titulo",
            "beneficio",
            "antes",
            "ahora",
            "personas",
            "alt",
            "keywords",
        } <= translation.keys(), key
        assert ("extraLabel" in by_id[key]) == ("extraLabel" in translation), key
    assert {key for key, item in english.items() if "example" in item} == set(
        p.evaluate("examples.map(([id]) => id)")
    )
    assert discovery["topics"].keys() <= labels.keys()
    assert all(row["name"] in labels for row in p.evaluate("sectors"))
    titles = {e["titulo"]: english[e["id"]]["titulo"] for e in entries}
    intro_es = f"Una guía independiente con {len(entries)} cambios y sus fuentes. Un cambio puede aparecer en más de un tema."
    intro_en = f"An independent guide to {len(entries)} changes and their sources. A change may appear under more than one topic."
    topic_labels = {**titles, intro_es: intro_en}

    def story_link(k, prefix):
        e = by_id[k]
        return f'<a data-guide href="{prefix}{e["slug"]}/">{h(e["titulo"])}</a>'

    groups = "".join(
        "<section><h2>"
        + h(label)
        + "</h2>"
        + "".join(story_link(k, "./") for k in keys)
        + "</section>"
        for label, keys in discovery["topics"].items()
    )
    (site / "cambios").mkdir(exist_ok=True)
    (
        site / "cambios/index.html"
    ).write_text(f"""<!doctype html><html lang="es-AR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Cambios por tema · Desregulación</title>{links("../")}
 <link rel="canonical" href="{origin}/cambios/">{metadata("/cambios/", "Cambios por tema", "Recorré los cambios por tema, con ejemplos y fuentes oficiales.")}
 <style>@font-face{{font-family:Instrument;src:url('../instrument.woff2');font-weight:400 700;font-display:swap}}body{{margin:24px auto;padding:0 20px;max-width:680px;color:#102846;background:#fbfaf6;font:500 17px/1.4 Instrument,Arial,sans-serif}}a{{color:inherit;display:flex;align-items:center;min-height:44px;padding:4px 0;text-underline-offset:4px}}h1{{font:48px/1 'Times New Roman',serif;letter-spacing:-.04em}}h2{{font-size:20px;margin-bottom:6px}}section{{border-top:1px solid #10284630;margin-top:24px}}a:focus-visible{{outline:3px solid #11579c}}{language_css}</style></head>
 <body><header><a data-guide href="../">Desregulación · Inicio</a></header><main><h1>Cambios por tema</h1><p>{intro_es}</p>{groups}</main>{language_script(topic_labels)}</body></html>""")
    for i, e in enumerate(entries):
        info = discovery["stories"][e["id"]]
        assert (
            len(info["related"]) == len(set(info["related"])) == 2
            and e["id"] not in info["related"]
        )
        related = "".join(story_link(k, "../") for k in info["related"])
        slug = e["slug"]
        assert re.fullmatch("[a-z0-9-]+", slug) and slug not in ids
        ids.append(slug)
        path = f"cambios/{slug}/"
        folder = site / path
        folder.mkdir(parents=True, exist_ok=True)
        url = origin + "/" + path
        approved = root / "approved" / (slug + ".jpg")
        pic = (
            approved.read_bytes()
            if approved.exists()
            else base64.b64decode(
                p.evaluate(
                    "i=>storyCover(entries[i]).toDataURL('image/jpeg',.93).split(',')[1]",
                    i,
                )
            )
        )
        (folder / "portada.jpg").write_bytes(pic)
        assert len(pic) < 600000 and Image.open(folder / "portada.jpg").size == (
            1200,
            630,
        )
        title = e["titulo"]
        desc = e["ahora"] if len(e["ahora"]) < 195 else e["resumen"]
        meta = metadata(
            "/" + path, title, desc, path + "portada.jpg", info["alt"], "article"
        )
        extra = (
            f'<a href="{h(e["extra"])}">{h(e["extraLabel"])} ↗</a>'
            if "extra" in e
            else ""
        )
        details = "<section><h2>Qué cambió</h2><p>" + h(e["ahora"]) + "</p></section>"
        intro = e.get("reply", e["beneficio"])
        if intro == e["ahora"]:
            details = ""
        translated = english[e["id"]]
        publication = p.evaluate("s=>date(s)", e["date"])
        month = p.evaluate(
            "s=>new Date(s.slice(0,7)+'-01T12:00:00Z').toLocaleDateString('en',{month:'long',year:'numeric',timeZone:'UTC'})",
            e["date"],
        )
        story_labels = {
            **{by_id[k]["titulo"]: english[k]["titulo"] for k in info["related"]},
            **{
                e[key]: translated[key]
                for key in ("titulo", "antes", "ahora", "personas")
            },
            intro: translated["beneficio"],
            f"{title} · Desregulación": f"{translated['titulo']} · Desregulación",
            f"{e['categoria']} · Publicación: {publication}": f"{translated['categoria']} · Published: {month}",
            f"Revisión editorial: {info['reviewed']}": f"Editorial review (DD/MM/YYYY): {info['reviewed']}",
        }
        if extra:
            story_labels[e["extraLabel"] + " ↗"] = translated["extraLabel"] + " ↗"
        body = f"""<!doctype html><html lang="es-AR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="no-referrer"><title>{h(title)} · Desregulación</title><link rel="canonical" href="{h(url)}">
{meta}
<style>{share_css}</style><style> @font-face{{font-family:Instrument;src:url(../../instrument.woff2) format('woff2');font-weight:400 700;font-display:swap}}*{{box-sizing:border-box}}body{{margin:0;background:#fbfaf6;color:#102846;font:500 17px/1.5 Instrument,Arial,sans-serif;letter-spacing:-.015em}}a{{color:inherit;text-underline-offset:4px}}header,main,footer{{width:min(100% - 40px,680px);margin:auto}}header{{padding:24px 0 36px}}header a{{display:inline-flex;align-items:center;gap:8px;text-decoration:none;font:26px 'Times New Roman',serif;letter-spacing:-.04em}}svg{{width:30px}}p,h1,h2{{margin:0;text-wrap:pretty}}h1{{font:400 clamp(41px,6vw,65px)/1.02 'Times New Roman',serif;letter-spacing:-.05em;text-wrap:balance;margin:12px 0 18px}}small,footer,.ref{{font-size:14px;color:#52627a}}.intro{{font-size:20px;margin-bottom:26px}}section{{border-top:1px solid #10284628;padding:16px 0}}h2{{font-size:16px;margin:0 0 6px}}.ref a{{display:block;margin:6px 0}}#share[hidden]{{display:none}}#share,.start{{display:inline-flex;justify-content:center;align-items:center;min-height:50px;padding:11px 21px;font:600 16px Instrument,sans-serif;letter-spacing:-.02em;border:0;border-radius:30px;background:#facc64;color:inherit;text-decoration:none;cursor:pointer}}.start{{background:none;text-decoration:underline}}nav{{display:flex;flex-wrap:wrap;margin-top:26px;gap:10px}}footer{{text-align:center;padding:52px 0 30px}}footer a{{color:#102846;font-weight:700;text-decoration:none}}:focus-visible{{outline:3px solid #11579c;outline-offset:4px}}header a,footer a,.ref a,.related a{{display:inline-flex;align-items:center;min-height:44px;overflow-wrap:anywhere}}.ref a,.related a{{display:flex;margin:0;padding:6px 0}}.related{{margin-top:28px}}h1{{overflow-wrap:anywhere}}button,a{{touch-action:manipulation}}input{{width:100%;font-size:16px;padding:8px}}#note{{font-size:14px}}{language_css}</style></head><body>
<header><a data-guide href="../../">{brand}Desregulación</a></header><main><small>{h(e["categoria"])} · Publicación: {h(publication)}</small><h1>{h(title)}</h1><p class="intro">{h(intro)}</p><section><h2>Antes</h2><p>{h(e["antes"])}</p></section>{details}<section><h2>A quién le sirve</h2><p>{h(e["personas"])}</p></section><div class="ref"><a data-source lang="es" href="{h(e["source_url"])}">{h(e["norma"])} ↗</a>{extra}<p>Revisión editorial: {info["reviewed"]}</p></div><nav><button hidden id="share">Compartir este cambio</button><a class="start" data-guide href="../">Ver otros cambios</a></nav><section class="related"><h2>También te puede servir</h2>{related}</section></main><footer>Guía independiente hecha por <a href="https://x.com/gminoprio" rel="noopener noreferrer" target="_blank">G. Minoprio</a></footer>"""
        data = json.dumps(
            dict(url=url, title=title, alt=info["alt"], description=info["message"]),
            ensure_ascii=False,
        ).replace("<", r"\u003c")
        en_share = js_data(
            dict(
                title=translated["titulo"],
                alt=translated["alt"],
                description=translated["beneficio"],
            )
        )
        body += f"""<script>document.querySelector('.start').href='../../#buscar';</script>
  {language_script(story_labels)}<script>{share_js}</script><script>
  const trigger=document.getElementById('share');trigger.hidden=false;
  trigger.onclick=()=>openStoryShare({{...{data}, ...(language.english ? {en_share} : {{}}),
    url:language.url({js_data(url)}).href, image:new URL('portada.jpg',location.href).href}});
  </script></body></html>"""
        (folder / "index.html").write_text(
            body.replace("</head>", links("../../") + "</head>")
        )
    # A stable preview can circulate even after a new report replaces the latest one.
    timeline = site / "avances"
    timeline.mkdir(exist_ok=True)
    title = "¿Cuánto avanzamos? Mes a mes"
    meta = metadata(
        "/avances/",
        title,
        "Compará mes a mes cuántos artículos y normas se modificaron o eliminaron en Argentina desde diciembre de 2023.",
        "avances/portada.jpg",
        "Un calendario con barras azules y doradas.",
    )
    png = subprocess.check_output(
        ["rsvg-convert", "-z", "2", str(root / "avances.svg")]
    )
    Image.open(io.BytesIO(png)).convert("RGB").resize(
        (1200, 630), Image.Resampling.LANCZOS
    ).save(timeline / "portada.jpg", quality=94, optimize=True)
    timeline_html = (
        page("../")
        .replace(
            "<title>Desregulación · Una Argentina más libre</title>",
            f'<title>{title} · Desregulación</title><link rel="canonical" href="{origin}/avances/">{meta}',
        )
        .replace(
            'href="../tablero.html">Cifras y fuentes',
            'href="../tablero.html#historial">Evolución mes a mes y fuentes',
        )
    )
    (timeline / "index.html").write_text(timeline_html)
    dest = site / "proponer"
    dest.mkdir(exist_ok=True)
    url = origin + "/proponer/"
    image = url + filename
    shutil.copyfile(root / filename, dest / filename)
    title = invitation["title"]
    desc = invitation["description"]
    meta = metadata(
        "/proponer/", title, desc, "proponer/" + filename, invitation["alt"]
    )
    entry = page("../").replace(
        "<title>Desregulación · Una Argentina más libre</title>",
        f'<title>{h(title)}</title><link rel="canonical" href="{h(url)}">{meta}',
    )
    assert "og:image" in entry
    (dest / "index.html").write_text(entry)
    b.close()
print(
    "Generated",
    len(ids),
    "stories, monthly chart and invitation with previews for",
    origin,
)
