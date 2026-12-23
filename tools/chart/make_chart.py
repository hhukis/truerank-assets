"""TrueRank 본문 TOP 3 차트(1680x896 PNG).
사용: python3 tools/chart/make_chart.py data.json out.png
data: {"title":"아기세제 랭킹 TOP 3","sub":"...","foot":"쿠팡 실데이터 · TrueRank 2026.12.23",
       "rows":[{"name":"...","spec":"1.5L · 100ml당 466원","price":"6,990원","meta":"가중 74,115 · 리뷰 64,448","ad":false}]}
"""
import json, sys, html
from playwright.sync_api import sync_playwright
d = json.load(open(sys.argv[1], encoding="utf-8")); out = sys.argv[2]
rows = ""
for i, r in enumerate(d["rows"], 1):
    ad = ' <span class="ad">[광고]</span>' if r.get("ad") else ""
    rows += f'''<div class="row"><div class="bar {'b1' if i==1 else ''}"></div><div class="no {'n1' if i==1 else ''}">{i}</div>
<div class="mid"><div class="nm">{html.escape(r["name"])}{ad}</div><div class="sp">{html.escape(r["spec"])}</div></div>
<div class="rt"><div class="pr">{r["price"]}</div><div class="mt">{html.escape(r["meta"])}</div></div></div>'''
page = f'''<html><head><style>
body{{margin:0;width:1680px;height:896px;background:#F8F5EE;font-family:"Noto Sans CJK KR";}}
h1{{margin:0;padding-top:72px;text-align:center;color:#1F4A42;font-size:64px;font-weight:900;letter-spacing:-1px}}
.sub{{text-align:center;color:#6E6A64;font-size:24px;margin-top:18px}}
.rows{{margin:42px 90px 0}}
.row{{position:relative;display:flex;align-items:center;height:156px;background:#fff;border-radius:22px;margin-bottom:22px;overflow:hidden;box-shadow:0 2px 6px rgba(0,0,0,.03)}}
.bar{{position:absolute;left:0;top:0;bottom:0;width:18px;background:#9BC0B6}} .b1{{background:#2F6E63}}
.no{{width:128px;text-align:center;font-size:64px;font-weight:900;color:#9BC0B6;padding-left:18px}} .n1{{color:#2F6E63}}
.mid{{flex:1;min-width:0}} .nm{{font-size:36px;font-weight:900;color:#242322;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.ad{{color:#8A5A00;font-size:28px}} .sp{{font-size:24px;color:#6E6A64;margin-top:10px}}
.rt{{text-align:right;padding-right:44px;padding-left:24px;flex:none}} .pr{{font-size:54px;font-weight:900;color:#1F4A42}} .mt{{font-size:23px;color:#6E6A64;margin-top:6px}}
.foot{{position:absolute;bottom:34px;width:100%;text-align:center;color:#8A8680;font-size:23px}}
</style></head><body><h1>{html.escape(d["title"])}</h1><div class="sub">{html.escape(d["sub"])}</div><div class="rows">{rows}</div><div class="foot">{html.escape(d["foot"])}</div></body></html>'''
with sync_playwright() as p:
    g = p.chromium.launch().new_page(viewport=dict(width=1680, height=896))
    g.set_content(page); g.wait_for_timeout(300)
    over = g.evaluate("[...document.querySelectorAll('.nm')].filter(e=>e.scrollWidth>e.clientWidth).map(e=>e.innerText)")
    if over: print("넘침:", over)
    g.screenshot(path=out)
print("완료", out)
