"""TrueRank 릴스(15초, 1080x1920, 30fps) 제작.
사용: python3 tools/reel/make_reel.py 데이터.json 결과.mp4 [--check]
--check 는 영상 대신 주요 장면 5컷을 결과.png 로 저장한다. 항상 먼저 확인하고 본편을 만든다.
막대는 3개, 마지막 막대가 강조색이다. 막대 높이는 0원부터의 실제 비율이다.
"""
import json, os, subprocess, sys, tempfile, wave
import numpy as np
from playwright.sync_api import sync_playwright
H = os.path.dirname(os.path.abspath(__file__)); data, out = sys.argv[1], sys.argv[2]
d = json.load(open(data, encoding="utf-8")); assert len(d["bars"]) == 3, "막대는 3개"
tmp = tempfile.mkdtemp()
html = open(f"{H}/template.html", encoding="utf-8").read().replace("/*DATA*/{}/*END*/", json.dumps(d, ensure_ascii=False))
open(f"{tmp}/p.html", "w", encoding="utf-8").write(html)

def sound(path):
    sr = 48000; a = np.zeros(sr * 15); rng = np.random.default_rng(1)
    def add(t, x): i = int(t * sr); a[i:i + len(x)] += x[:len(a) - i]
    def tone(f, s, v, f2=None):
        n = np.arange(int(s * sr)) / sr; fr = np.linspace(f, f2 or f, len(n))
        return v * np.sin(2 * np.pi * np.cumsum(fr) / sr) * np.exp(-n * 5 / s) * np.minimum(1, n / .004)
    def whoosh(s, v):
        x = np.convolve(rng.standard_normal(int(s * sr)), np.ones(40) / 40, "same"); return v * x * np.hanning(len(x))
    for t in (.02, .2): add(t, tone(300, .15, .3, 180))
    add(.47, tone(130, .45, .55, 60)); add(2.3, whoosh(.45, .9))
    for t in (3, 4.5): add(t, tone(235, .6, .18, 392)); add(t + .45, tone(784, .25, .22))
    add(6.4, tone(230, .6, .18, 330))
    for k, f in enumerate((659, 784, 1047)): add(6.95 + k * .09, tone(f, .5, .2))
    add(7.5, tone(300, .12, .2, 220)); add(10.55, whoosh(.45, .9))
    for t in (10.9, 11.15, 11.4): add(t, tone(520, .12, .16))
    a = np.tanh(a) * .8
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.repeat(a[:, None], 2, 1) * 32767).astype("<i2").tobytes())

with sync_playwright() as p:
    g = p.chromium.launch().new_page(viewport=dict(width=1080, height=1920)); g.goto(f"file://{tmp}/p.html"); g.wait_for_timeout(500)
    over = g.evaluate("[...document.querySelectorAll('.k,.s,#e2')].filter(e=>{const r=document.createRange();r.selectNodeContents(e);return r.getBoundingClientRect().right>1000}).map(e=>e.id+':'+e.innerText)")
    if over: print("주의 — 오른쪽 안전영역(1000px)을 넘는 글자:", over)
    if "--check" in sys.argv:
        from PIL import Image
        w = Image.new("RGB", (5 * 432, 768))
        for i, t in enumerate((.1, 1.5, 5.8, 9.5, 13)):
            g.evaluate(f"draw({t})"); g.screenshot(path=f"{tmp}/s.png"); w.paste(Image.open(f"{tmp}/s.png").resize((432, 768)), (i * 432, 0))
        w.save(os.path.splitext(out)[0] + ".png"); sys.exit()
    sound(f"{tmp}/s.wav")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", "30", "-c:v", "mjpeg", "-i", "-", "-i", f"{tmp}/s.wav",
           "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-vf", "scale=out_range=tv:out_color_matrix=bt709,format=yuv420p",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", f"{tmp}/v.mp4"]
    f = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(450): g.evaluate(f"draw({i/30})"); f.stdin.write(g.screenshot(type="jpeg", quality=92))
    f.stdin.close(); assert f.wait() == 0, "ffmpeg 실패"
import shutil; shutil.move(f"{tmp}/v.mp4", out); print("완료", out)
