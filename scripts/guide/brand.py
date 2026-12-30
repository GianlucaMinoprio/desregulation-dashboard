import base64
import io
import json
import math
import subprocess

from PIL import Image


def monogram(pairs=6, *, maskable=False):
    # The white edge follows the D on dark tabs. App launchers need a solid
    # background and a mark entirely within the central 80% safe circle.
    points = []
    for i in range(4 * pairs):
        a = math.pi * i / (2 * pairs)
        r = 21 * (0.51 if i % 2 else 0.83 if i % 4 else 1)
        points.append(f"{30 + r * math.sin(a):.3f},{32 - r * math.cos(a):.3f}")
    base = '<rect width="64" height="64" fill="white"/>' if maskable else ""
    transform = "translate(12.8 12.8) scale(.6)" if maskable else "translate(0 0)"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">'
        f'{base}<g transform="{transform}">'
        '<path d="M4 4H31A28 28 0 0 1 31 60H4Z" fill="white" stroke="white" '
        'stroke-width="6" stroke-linejoin="round"/>'
        '<path d="M4 4H31A28 28 0 0 1 31 60H4Z" fill="#102846"/>'
        f'<polygon fill="#ffc749" points="{" ".join(points)}"/></g></svg>'
    )


def render(svg, n):
    png = subprocess.run(
        ["rsvg-convert", "-w", str(n * 4), "-h", str(n * 4)],
        input=svg.encode(),
        capture_output=True,
        check=True,
    ).stdout
    return (
        Image.open(io.BytesIO(png))
        .convert("RGBA")
        .resize((n, n), Image.Resampling.LANCZOS)
    )


def generate(site):
    mark = monogram()
    (site / "favicon.svg").write_text(mark)
    render(mark, 64).save(site / "assets/favicon.png")
    icons = [render(monogram(5 if n == 16 else 6), n) for n in (16, 32, 48)]
    icons[-1].save(
        site / "favicon.ico", sizes=[im.size for im in icons], append_images=icons[:-1]
    )
    for n, name in [(180, "apple-touch-icon"), (192, "icon-192"), (512, "icon-512")]:
        render(monogram(maskable=True), n).convert("RGB").save(site / (name + ".png"))
    manifest = dict(
        name="Desregulación",
        short_name="Desregulación",
        lang="es-AR",
        start_url="./",
        scope="./",
        display="browser",
        theme_color="#fbfaf6",
        background_color="#fbfaf6",
        icons=[
            dict(
                src=f"icon-{n}.png",
                sizes=f"{n}x{n}",
                type="image/png",
                purpose="any maskable",
            )
            for n in (192, 512)
        ],
    )
    (site / "site.webmanifest").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2)
    )
    return (
        '<link rel="icon" type="image/svg+xml" href="data:image/svg+xml;base64,'
        + base64.b64encode(mark.encode()).decode()
        + '">'
    )


def links(prefix):
    return f'''<link rel="icon" href="{prefix}favicon.ico" sizes="16x16 32x32 48x48">
<link rel="icon" href="{prefix}favicon.svg" type="image/svg+xml" sizes="any">
<link rel="apple-touch-icon" href="{prefix}apple-touch-icon.png" sizes="180x180">
<link rel="manifest" href="{prefix}site.webmanifest">
<script defer src="{prefix}counts.js" referrerpolicy="no-referrer"></script>'''
