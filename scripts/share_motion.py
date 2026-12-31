# /// script
# dependencies = ["playwright"]
# ///
"""Render the optional six-second Open Graph video using Chromium and FFmpeg."""

import base64, shutil, subprocess, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
import re

site = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
    a = Path(folder)
    s = (site / "index.html").read_text()
    (a / "city.webp").write_bytes(
        base64.b64decode(re.search("city=img64\\('([^']+)'", s)[1])
    )
    s = (site / "scripts/guide/guide.tmpl").read_text()
    s = s[s.index("const pi=Math.PI,seeded=") : s.index("function ground(")]
    s = (
        s.replace(
            "layer(sat,-30-13*(1-sstep(b,.045,.49)),-9+12*(1-sstep(b,.045,.49)),-.12,415,98)",
            "layer(sat,-1+travel,-10+.0028*travel*travel-.08*travel,-.12+.0035*travel,415,98)",
        )
        .replace(
            "layer(family,7-8*(1-k),5*(1-k),-.035",
            "layer(family,7-7*drift,3*drift,-.035+.018*drift",
        )
        .replace(
            "layer(baker,-7+7*(1-k),10*(1-k),.026",
            "layer(baker,-7+8*drift,4*drift,.026-.018*drift",
        )
    )
    assert "travel" in s and "drift" in s
    (a / "scene.js").write_text(s)
    (a / "blank.html").write_text(
        '<!DOCTYPE html><meta charset="utf-8"><canvas width="1200" height="630"></canvas>'
    )
    browser = pw.chromium.launch(
        executable_path=shutil.which("chromium"),
        args=["--allow-file-access-from-files"],
    )
    page = browser.new_page()
    page.goto((a / "blank.html").as_uri())
    page.add_script_tag(path=a / "scene.js")
    page.add_script_tag(path=site / "scripts/share_motion.js")
    page.evaluate("start")
    out = a / "preview.mp4"
    with subprocess.Popen(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-framerate",
            "24",
            "-f",
            "image2pipe",
            "-vcodec",
            "mjpeg",
            "-i",
            "-",
            "-vf",
            "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-preset",
            "medium",
            "-crf",
            "23",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-movflags",
            "+faststart",
            str(out),
        ],
        stdin=subprocess.PIPE,
    ) as proc:
        for i in range(144):
            proc.stdin.write(
                base64.b64decode(page.evaluate("frame", i / 144).split(",")[1])
            )
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg failed")
    browser.close()
    shutil.copyfile(out, site / "desregulacion.mp4")
