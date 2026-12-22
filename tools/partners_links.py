"""수집 JSON(data/coupang/**/{slug}.json)마다 쿠팡파트너스 링크 파일({slug}.links.json)을 만든다.
GitHub Actions(partners-links.yml)에서만 실행한다. 키는 환경변수 CP_ACCESS·CP_SECRET(Actions secret)에서만 읽고,
이 저장소는 공개이므로 키·서명을 파일이나 로그에 절대 남기지 않는다.
이미 링크가 있는 URL은 다시 만들지 않는다(여러 번 돌아도 같은 결과).
"""
import glob, hashlib, hmac, json, os, sys, time, urllib.error, urllib.request

PATH = "/v2/providers/affiliate_open_api/apis/openapi/v1/deeplink"
TOP_PER_KEYWORD = 20   # 키워드마다 리뷰 수 상위 N개 + 광고 카드까지 링크를 만든다
BATCH = 10             # 한 번 호출에 넣는 URL 수
PAUSE = 2              # 호출 간격(초)

ak, sk = os.environ.get("CP_ACCESS", ""), os.environ.get("CP_SECRET", "")
if not (ak and sk):
    print("CP_ACCESS/CP_SECRET secret 없음"); sys.exit(1)

def deeplink(urls):
    t = time.strftime("%y%m%dT%H%M%SZ", time.gmtime())
    sig = hmac.new(sk.encode(), (t + "POST" + PATH).encode(), hashlib.sha256).hexdigest()
    req = urllib.request.Request("https://api-gateway.coupang.com" + PATH,
        data=json.dumps({"coupangUrls": urls}).encode(), method="POST",
        headers={"Content-Type": "application/json;charset=UTF-8",
                 "Authorization": f"CEA algorithm=HmacSHA256, access-key={ak}, signed-date={t}, signature={sig}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode()[:300]}

calls = 0
for src in sorted(glob.glob("data/coupang/**/*.json", recursive=True)):
    if src.endswith(".links.json"):
        continue
    d = json.load(open(src, encoding="utf-8"))
    want = []
    for kw in d.get("keywords", []):
        items = [i for i in kw.get("items", []) if i.get("url")]
        top = sorted(items, key=lambda i: -(i.get("reviews") or 0))[:TOP_PER_KEYWORD]
        for i in top + [i for i in items if i.get("is_ad")]:
            if i["url"] not in want:
                want.append(i["url"])
    out_path = src[:-5] + ".links.json"
    out = json.load(open(out_path, encoding="utf-8")) if os.path.exists(out_path) else {"links": {}, "failed": {}}
    todo = [u for u in want if u not in out["links"]]
    if not todo:
        continue
    for k in range(0, len(todo), BATCH):
        chunk = todo[k:k + BATCH]
        if calls:
            time.sleep(PAUSE)
        status, res = deeplink(chunk); calls += 1
        got = {x.get("originalUrl"): x.get("shortenUrl") for x in (res.get("data") or []) if isinstance(x, dict)}
        for u in chunk:
            if got.get(u):
                out["links"][u] = got[u]; out["failed"].pop(u, None)
            else:
                out["failed"][u] = f"HTTP {status} {res.get('rMessage') or res.get('error', '')}"[:200]
    out["updated_at_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    out["source"] = os.path.basename(src)
    json.dump(out, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{src}: 링크 {len(out['links'])}개, 실패 {len(out['failed'])}개")
print(f"API 호출 {calls}회")
