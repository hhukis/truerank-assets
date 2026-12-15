"""쿠팡파트너스 API로 상품 URL을 파트너스 링크로 바꾼다. 키는 환경변수에서만 읽는다.
이 저장소는 공개이므로 키를 파일·커밋·로그에 절대 남기지 않는다.
사용: CP_ACCESS, CP_SECRET 설정 후 python3 tools/coupang_deeplink.py URL [URL ...]
"""
import hashlib, hmac, json, os, sys, time, urllib.error, urllib.request
PATH = "/v2/providers/affiliate_open_api/apis/openapi/v1/deeplink"
ak, sk = os.environ["CP_ACCESS"], os.environ["CP_SECRET"]
t = time.strftime("%y%m%dT%H%M%SZ", time.gmtime())
sig = hmac.new(sk.encode(), (t + "POST" + PATH).encode(), hashlib.sha256).hexdigest()
req = urllib.request.Request("https://api-gateway.coupang.com" + PATH, json.dumps({"coupangUrls": sys.argv[1:]}).encode(),
    {"Content-Type": "application/json;charset=UTF-8",
     "Authorization": f"CEA algorithm=HmacSHA256, access-key={ak}, signed-date={t}, signature={sig}"})
try:
    d = json.load(urllib.request.urlopen(req, timeout=30))
except urllib.error.HTTPError as e:
    sys.exit(f"HTTP {e.code}: {e.read().decode()[:300]}")
found = {x["originalUrl"]: x["shortenUrl"] for x in d.get("data") or []}
for u in sys.argv[1:]:
    print(u, found.get(u, "실패"), sep="\t")
if any(u not in found for u in sys.argv[1:]):
    sys.exit(f"일부 실패: {d.get('rCode')} {d.get('rMessage')}")
