"""쿠팡파트너스 검색 API로 키워드별 상품(이름·가격·로켓배송·파트너스 링크)을 받아 JSON으로 저장한다.
GitHub Actions(coupang-search.yml)에서만 실행한다. 키는 환경변수 CP_ACCESS·CP_SECRET(Actions secret)에서만 읽고,
이 저장소는 공개이므로 키·서명을 파일이나 로그에 절대 남기지 않는다.
입력: data/lego-rank/*.keywords.txt (한 줄에 키워드 하나) → 출력: 같은 이름의 .results.json
"""
import glob, hashlib, hmac, json, os, sys, time, urllib.error, urllib.parse, urllib.request

PATH = "/v2/providers/affiliate_open_api/apis/openapi/v1/products/search"
PAUSE = 4
ak, sk = os.environ.get("CP_ACCESS", ""), os.environ.get("CP_SECRET", "")
if not (ak and sk):
    print("CP_ACCESS/CP_SECRET secret 없음"); sys.exit(1)

def search(kw):
    q = urllib.parse.urlencode({"keyword": kw, "limit": 10})
    t = time.strftime("%y%m%dT%H%M%SZ", time.gmtime())
    sig = hmac.new(sk.encode(), (t + "GET" + PATH + q).encode(), hashlib.sha256).hexdigest()
    req = urllib.request.Request("https://api-gateway.coupang.com" + PATH + "?" + q, method="GET",
        headers={"Authorization": f"CEA algorithm=HmacSHA256, access-key={ak}, signed-date={t}, signature={sig}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode()[:300]}

for src in sorted(glob.glob("data/lego-rank/*.keywords.txt")):
    out_path = src[:-len(".keywords.txt")] + ".results.json"
    if os.path.exists(out_path):
        continue
    kws = [l.strip() for l in open(src, encoding="utf-8") if l.strip()]
    out = {"checked_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "results": {}}
    for i, kw in enumerate(kws):
        if i:
            time.sleep(PAUSE)
        status, res = search(kw)
        items = ((res.get("data") or {}).get("productData") or []) if isinstance(res.get("data"), dict) else []
        out["results"][kw] = {"status": status, "rCode": res.get("rCode"), "error": res.get("error"),
            "items": [{k: it.get(k) for k in ("productId", "productName", "productPrice", "isRocket", "isFreeShipping", "productUrl", "rank")} for it in items]}
        print(f"{kw}: HTTP {status}, {len(items)}개")
    json.dump(out, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
