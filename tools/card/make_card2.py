"""TrueRank 스레드용 카드 ②(TOP 3, 1080x1350 JPEG).
사용: python3 tools/card/make_card2.py data.json out.jpg
data: {"date":"2026.12.23","title":"아기세제 TOP 3","sub":"리뷰수 × 노출 가중치(2개 키워드 +10% · 3개 +15%)",
       "rows":[{"name":"...","l1":"100ml당 466원 · 유아 전용","l2":"가중 74,115 · 리뷰 64,448","price":"6,990원","ad":false}]}
"""
import json, sys, html
from playwright.sync_api import sync_playwright
d = json.load(open(sys.argv[1], encoding="utf-8")); out = sys.argv[2]
rows = ""
for i, r in enumerate(d["rows"], 1):
    ad = ' <span class="ad">[광고]</span>' if r.get("ad") else ""
    rows += f'''<div class="row"><div class="no {'n1' if i==1 else ''}">{i}</div><div class="mid"><div class="nm">{html.escape(r["name"])}{ad}</div>
<div class="l">{html.escape(r["l1"])}</div><div class="l">{html.escape(r["l2"])}</div></div><div class="pr">{r["price"]}</div></div>'''
page = f'''<html><head><style>
body{{margin:0;width:1080px;height:1350px;background:#F8F5EE;font-family:"Noto Sans CJK KR";position:relative}}
.top{{background:#1F4A42;height:284px;padding:62px 64px 0;box-sizing:border-box}}
.ey{{color:#9BC0B6;font-size:24px;font-weight:800;letter-spacing:4px}} h1{{margin:10px 0 0;color:#fff;font-size:66px;font-weight:900}}
.sub{{color:#E3DCCF;font-size:25px;margin-top:14px}}
.rows{{padding:52px 56px 0}} .row{{display:flex;align-items:center;background:#fff;border-radius:24px;min-height:236px;margin-bottom:30px;padding:24px 40px 24px 0;box-sizing:border-box}}
.no{{width:120px;text-align:center;font-size:66px;font-weight:900;color:#9BC0B6}} .n1{{color:#2F6E63}}
.mid{{flex:1;min-width:0}} .nm{{font-size:33px;font-weight:900;color:#242322;line-height:1.38;margin-bottom:8px}} .ad{{color:#8A5A00;font-size:23px}}
.l{{font-size:25px;color:#6E6A64;line-height:1.5}} .pr{{flex:none;font-size:48px;font-weight:900;color:#1F4A42;padding-left:18px}}
.foot{{position:absolute;bottom:36px;left:56px;color:#8A8680;font-size:23px}}
</style></head><body><div class="top"><div class="ey">TOP 3 · {d["date"]}</div><h1>{html.escape(d["title"])}</h1><div class="sub">{html.escape(d["sub"])}</div></div>
<div class="rows">{rows}</div><div class="foot">TrueRank · 쿠팡 실데이터</div></body></html>'''
with sync_playwright() as p:
    g = p.chromium.launch().new_page(viewport=dict(width=1080, height=1350))
    g.set_content(page); g.wait_for_timeout(300)
    b = g.evaluate("(()=>{const r=[...document.querySelectorAll('.row')].pop().getBoundingClientRect();return r.bottom})()")
    if b > 1290: print("주의: 카드가 하단 문구와 겹침", b)
    g.screenshot(path=out, type="jpeg", quality=92)
print("완료", out)
