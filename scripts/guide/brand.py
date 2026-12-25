from pathlib import Path
from PIL import Image
import io, math, json, subprocess, base64

# At tab size, keep the alternating lengths but give each ray more ink.
def sun(pairs=6, radius=26, rounding=14):
    points=[]
    for i in range(4*pairs):
        a = math.pi*i/(2*pairs)
        r = radius*(.49 if i%2 else .78 if i%4 else 1)
        points.append(f'{32+r*math.sin(a):.3f},{32-r*math.cos(a):.3f}')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">'
            f'<rect width="64" height="64" rx="{rounding}" fill="#102846"/>'
            f'<polygon fill="#ffc749" points="{" ".join(points)}"/></svg>')

def render(svg,n):
    png=subprocess.run(['rsvg-convert','-w',str(n*4),'-h',str(n*4)],input=svg.encode(),capture_output=True,check=True).stdout
    return Image.open(io.BytesIO(png)).convert('RGBA').resize((n,n),Image.Resampling.LANCZOS)

def generate(site):
    mark=sun()
    (site/'favicon.svg').write_text(mark)
    render(mark,64).save(site/'assets/favicon.png')
    icons=[render(sun(4 if n==16 else 6,28),n) for n in (16,32,48)]
    icons[-1].save(site/'favicon.ico',sizes=[im.size for im in icons],append_images=icons[:-1])
    for n,name in [(180,'apple-touch-icon'),(192,'icon-192'),(512,'icon-512')]:
        render(sun(12,23,0),n).convert('RGB').save(site/(name+'.png'))
    manifest=dict(name='Desregulación',short_name='Desregulación',lang='es-AR',start_url='./',scope='./',display='browser',theme_color='#fbfaf6',background_color='#fbfaf6',icons=[dict(src=f'icon-{n}.png',sizes=f'{n}x{n}',type='image/png',purpose='any maskable') for n in (192,512)])
    (site/'site.webmanifest').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
    return '<link rel="icon" type="image/svg+xml" href="data:image/svg+xml;base64,'+base64.b64encode(mark.encode()).decode()+'">'

def links(prefix):
    return f'''<link rel="icon" href="{prefix}favicon.ico" sizes="16x16 32x32 48x48">
<link rel="icon" href="{prefix}favicon.svg" type="image/svg+xml" sizes="any">
<link rel="apple-touch-icon" href="{prefix}apple-touch-icon.png" sizes="180x180">
<link rel="manifest" href="{prefix}site.webmanifest">'''
