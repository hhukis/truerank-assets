"""render/queue/*.json 작업표대로 이미지·릴스 영상을 만든다. GitHub Actions(render-assets.yml)에서만 실행한다.
작업표 형식: {"jobs": [
  {"type": "html", "src": "render/20261228/diaper-chart.html", "out": "2026-12/diaper-chart-20261228.png", "width": 1680, "height": 896},
  {"type": "reel", "src": "tools/reel/diaper-20261228.json", "out": "2026-12/diaper-reel-20261228.mp4"},
  {"type": "reel-check", "src": "tools/reel/diaper-20261228.json", "out": "render/check/diaper-reel-20261228.png"}]}
out 확장자가 .jpg면 JPEG(품질 92), .png면 PNG로 저장한다. 끝난 작업표는 render/done/ 으로 옮기고 결과를 적는다.
"""
import glob, json, os, shutil, subprocess, sys, time
from playwright.sync_api import sync_playwright

manifests = sorted(glob.glob("render/queue/*.json"))
if not manifests:
    print("작업 없음"); sys.exit(0)
os.makedirs("render/done", exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch()
    for m in manifests:
        spec = json.load(open(m, encoding="utf-8")); results = []
        for j in spec.get("jobs", []):
            try:
                os.makedirs(os.path.dirname(j["out"]) or ".", exist_ok=True)
                if j["type"] == "html":
                    page = browser.new_page(viewport={"width": j["width"], "height": j["height"]})
                    page.goto("file://" + os.path.abspath(j["src"])); page.wait_for_timeout(j.get("wait_ms", 800))
                    jpg = j["out"].lower().endswith((".jpg", ".jpeg"))
                    page.screenshot(path=j["out"], type="jpeg" if jpg else "png", quality=92 if jpg else None,
                                    clip={"x": 0, "y": 0, "width": j["width"], "height": j["height"]})
                    page.close()
                elif j["type"] in ("reel", "reel-check"):
                    cmd = ["python3", "tools/reel/make_reel.py", j["src"], j["out"]] + (["--check"] if j["type"] == "reel-check" else [])
                    subprocess.run(cmd, check=True, timeout=900)
                else:
                    raise ValueError("알 수 없는 type")
                results.append({"out": j["out"], "ok": True, "bytes": os.path.getsize(j["out"])})
            except Exception as e:
                results.append({"out": j.get("out"), "ok": False, "error": str(e)[:300]})
        spec["results"] = results; spec["rendered_at_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        json.dump(spec, open(os.path.join("render/done", os.path.basename(m)), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        os.remove(m)
        print(m, "→", sum(r["ok"] for r in results), "/", len(results), "성공")
    browser.close()
