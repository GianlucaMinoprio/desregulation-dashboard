# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright", "pillow"]
# ///
from pathlib import Path
import base64,json,html,sys,shutil,re,os
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from PIL import Image
root=Path(__file__).resolve().parent
import tempfile
site=root.parent.parent
sys.path.insert(0,str(site/'scripts'))
from report_lib import load_current_report
from guide.metrics import sync
sync(site,load_current_report()[1],False)
work=tempfile.TemporaryDirectory()
app=Path(work.name)/'guide.html'
origin='https://desregulacion.com'
h=html.escape
from brand import generate,links
invitation={'title': 'Proponé un cambio al Ministerio con IA', 'description': 'Describí la traba como se la contarías a un amigo. Tu IA arma el borrador.', 'alt': 'Dos mensajes: «Vos lo contás» y «Tu IA lo redacta».'}
filename='chat.jpg'
pic=(root/filename).read_bytes()
assert Image.open(root/filename).size==(1200,630) and len(pic)<600000
inline=generate(site)
raw=(root/'guide.tmpl').read_text().replace('__INVITATION__',json.dumps(invitation,ensure_ascii=False))
font=re.search(r'data:font/woff2;base64,([^)]*)\)',raw)[1]
(site/'instrument.woff2').write_bytes(base64.b64decode(font))
app.write_text(raw.replace('<!--METRICS-->','<script>'+(site/'guide-report.js').read_text()+'</script>').replace('<!--ICONS-->',inline).replace('__COVER__',json.dumps('data:image/jpeg;base64,'+base64.b64encode(pic).decode())))
served=raw.replace('const bundleMode=false;', 'const bundleMode=true;')
def page(prefix):
    return served.replace('<!--METRICS-->',f'<script src="{prefix}guide-report.js"></script>').replace('<!--ICONS-->',links(prefix)).replace('__COVER__',json.dumps(prefix+'proponer/'+filename)).replace('data:font/woff2;base64,'+font,prefix+'instrument.woff2')
(site/'index.html').write_text(page('./').replace('</head>', '<link rel="canonical" href="https://desregulacion.com/"></head>'))
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium') or None,args=['--no-sandbox']);p=b.new_page(reduced_motion='reduce');p.goto(app.as_uri());p.evaluate('Promise.all([...motifs.map(i=>i.decode()),document.fonts.ready])');entries=p.evaluate('entries');(site/'llms.txt').write_text(p.evaluate('briefing'));brand=p.eval_on_selector('#sun','s=>s.outerHTML');sun=p.eval_on_selector('#sun','s=>s.outerHTML');ids=[]
 for i,e in enumerate(entries):
  slug=e['slug'];assert re.fullmatch('[a-z0-9-]+',slug) and slug not in ids;ids.append(slug)
  path=f'cambios/{slug}/';folder=site/path;folder.mkdir(parents=True,exist_ok=True);url=origin+'/'+path;image=url+'portada.jpg';pic=base64.b64decode(p.evaluate("i=>og(entries[i]).toDataURL('image/jpeg',.91).split(',')[1]",i));(folder/'portada.jpg').write_bytes(pic);assert len(pic)<600000 and Image.open(folder/'portada.jpg').size==(1200,630)
  title=e['titulo'];desc=e['ahora'] if len(e['ahora'])<195 else e['resumen'];props={'og:type':'article','og:locale':'es_AR','og:site_name':'Desregulación','og:url':url,'og:title':title,'og:description':desc,'og:image':image,'og:image:width':'1200','og:image:height':'630','og:image:type':'image/jpeg','og:image:alt':title+' · '+e['categoria'],'twitter:card':'summary_large_image','twitter:title':title,'twitter:description':desc,'twitter:image':image,'twitter:image:alt':title,'description':desc};meta='\n'.join('<meta '+('property' if k.startswith('og:') else 'name')+f'="{k}" content="{h(v)}">' for k,v in props.items());extra=f'<a href="{h(e["extra"])}">{h(e["extraLabel"])} ↗</a>' if 'extra' in e else ''
  body=f"""<!doctype html><html lang="es-AR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="no-referrer"><title>{h(title)} · Desregulación</title><link rel="canonical" href="{h(url)}">
{meta}
<style> @font-face{{font-family:Instrument;src:url(../../instrument.woff2) format('woff2');font-weight:400 700;font-display:swap}}*{{box-sizing:border-box}}body{{margin:0;background:#fbfaf6;color:#102846;font:500 17px/1.5 Instrument,Arial,sans-serif;letter-spacing:-.015em}}a{{color:inherit;text-underline-offset:4px}}header,main,footer{{width:min(100% - 40px,680px);margin:auto}}header{{padding:24px 0 36px}}header a{{display:inline-flex;align-items:center;gap:8px;text-decoration:none;font:26px 'Times New Roman',serif;letter-spacing:-.04em}}svg{{width:30px}}p,h1,h2{{margin:0;text-wrap:pretty}}h1{{font:400 clamp(41px,6vw,65px)/1.02 'Times New Roman',serif;letter-spacing:-.05em;text-wrap:balance;margin:12px 0 18px}}small,footer,.ref{{font-size:14px;color:#52627a}}.intro{{font-size:20px;margin-bottom:26px}}section{{border-top:1px solid #10284628;padding:16px 0}}h2{{font-size:16px;margin:0 0 6px}}.ref a{{display:block;margin:6px 0}}button,.start{{display:inline-flex;justify-content:center;align-items:center;min-height:50px;padding:11px 21px;font:600 16px Instrument,sans-serif;letter-spacing:-.02em;border:0;border-radius:30px;background:#facc64;color:inherit;text-decoration:none;cursor:pointer}}.start{{background:none;text-decoration:underline}}nav{{display:flex;flex-wrap:wrap;margin-top:26px;gap:10px}}footer{{text-align:center;padding:52px 0 30px}}footer a{{color:#102846;font-weight:700;text-decoration:none}}:focus-visible{{outline:3px solid #11579c;outline-offset:4px}}input{{width:100%;font-size:16px;padding:8px}}#note{{font-size:14px}}</style></head><body>
<header><a href="../../">{brand}Desregulación</a></header><main><small>{h(e['categoria'])} · Publicación: {h(p.evaluate('s=>date(s)',e['date']))}</small><h1>{h(title)}</h1><p class="intro">{h(e.get('reply',e['beneficio']))}</p><section><h2>Antes</h2><p>{h(e['antes'])}</p></section><section><h2>Qué cambió</h2><p>{h(e['ahora'])}</p></section><section><h2>A quién le sirve</h2><p>{h(e['personas'])}</p></section><div class="ref"><a href="{h(e['source_url'])}">{h(e['norma'])} ↗</a>{extra}</div><nav><button id="share">Compartir este cambio</button><a class="start" href="../../">Ver otros cambios</a></nav><p id="note" role="status"></p><input id="copy" readonly hidden aria-label="Enlace para copiar"></main><footer>Guía independiente hecha por <a href="https://x.com/gminoprio" rel="noopener noreferrer" target="_blank">G. Minoprio</a></footer>"""
  body+="""<script>const btn=document.getElementById('share'),note=document.getElementById('note'),box=document.getElementById('copy');if(!navigator.share)btn.textContent='Copiar enlace';btn.onclick=async()=>{const url=new URL('./',location.href).href;try{if(navigator.share)await navigator.share({title:document.querySelector('h1').textContent,url});else{await navigator.clipboard.writeText(url);note.textContent='Enlace copiado.'}}catch(e){if(e.name==='AbortError')return;box.hidden=false;box.value=url;box.select();note.textContent='Copiá el enlace seleccionado.'}}</script></body></html>""";(folder/'index.html').write_text(body.replace('</head>',links('../../')+'</head>'))
 dest=site/'proponer';dest.mkdir(exist_ok=True);url=origin+'/proponer/';image=url+filename;shutil.copyfile(root/filename,dest/filename)
 title=invitation['title'];desc=invitation['description'];props={'og:type':'website','og:locale':'es_AR','og:site_name':'Desregulación','og:url':url,'og:title':title,'og:description':desc,'og:image':image,'og:image:width':'1200','og:image:height':'630','og:image:type':'image/jpeg','og:image:alt':invitation['alt'],'twitter:card':'summary_large_image','twitter:title':title,'twitter:description':desc,'twitter:image':image,'twitter:image:alt':invitation['alt'],'description':desc};meta='\n'.join('<meta '+('property' if k.startswith('og:') else 'name')+f'="{k}" content="{h(v)}">' for k,v in props.items())
 entry=page('../').replace('<title>Desregulación · Una Argentina más libre</title>',f'<title>{h(title)}</title><link rel="canonical" href="{h(url)}">{meta}');assert 'og:image' in entry;(dest/'index.html').write_text(entry)
 b.close()
print('Generated',len(ids),'stories plus invitation, each with an image for',origin)