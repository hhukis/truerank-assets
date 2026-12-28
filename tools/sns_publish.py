"""sns/queue/*.json 게시표대로 인스타그램(Instagram API with Instagram Login)과 스레드(Threads API)에 게시한다.
GitHub Actions(sns-publish.yml)에서만 실행한다. 토큰은 Actions secret IG_ACCESS_TOKEN·THREADS_ACCESS_TOKEN에서만 읽고,
로그·결과 파일에 토큰·요청 주소를 남기지 않는다(저장소가 공개라 실행 기록도 공개).

게시표 형식 (sns/queue/{이름}.json):
{
  "dry_run": false,                       # true면 검사만 하고 게시하지 않는다(기본 false)
  "not_before": "2026-12-30T08:10:00+09:00",  # 선택. 이 시각 전이면 대기열에 그대로 둔다
  "posts": [
    {"platform": "instagram", "type": "reels", "video": "2026-12/diaper-reel-20261227.mp4",
     "caption_from": {"file": "html/2026-12/sns-diaper-20261227.md", "section": "인스타그램"},
     "share_to_feed": true, "thumb_offset": 1500},
    {"platform": "threads", "type": "image", "image": "2026-12/diaper-02.jpg",
     "text_from": {"file": "html/2026-12/sns-diaper-20261227.md", "section": "스레드"}}
  ]
}
- instagram type: image(JPEG 1장) | carousel(images 2~10장) | reels(video)
- threads type: text | image | carousel(images 2~20장)
- 문구는 caption/text로 직접 넣거나 *_from 으로 sns md 파일의 '## {section}' 아래 본문을 쓴다.
- dedupe_key(선택): 최근 dedupe_hours(기본 20)시간 안 게시물에 이 문자열이 있으면 건너뛴다.
  비우면 문구 안의 첫 'true-rank.tistory.com/숫자'를 쓴다. 건너뛰지 않으려면 "dedupe_key": "".
끝난 게시표는 sns/done/ 으로 옮기고 결과(media id, permalink, 오류)를 적는다.
"""
import glob, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

IG_HOST = "https://graph.instagram.com/" + os.environ.get("IG_API_VERSION", "v26.0")
TH_HOST = "https://graph.threads.com/" + os.environ.get("THREADS_API_VERSION", "v1.0")
REPO = os.environ.get("GITHUB_REPOSITORY", "hhukis/truerank-assets")
SHA = os.environ.get("GITHUB_SHA", "main")
KST = timezone(timedelta(hours=9))


class ApiError(Exception):
    pass


def call(method, url, token, params=None):
    """Graph API 호출. 토큰은 POST 본문 또는 쿼리에만 넣고 주소·토큰은 출력하지 않는다."""
    params = dict(params or {})
    params["access_token"] = token
    data = urllib.parse.urlencode(params).encode()
    if method == "GET":
        req = urllib.request.Request(url + "?" + data.decode(), method="GET")
    else:
        req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read().decode()).get("error", {})
            msg = f"HTTP {e.code} {err.get('type','')} code={err.get('code')} sub={err.get('error_subcode')}: {err.get('message','')}"
        except Exception:
            msg = f"HTTP {e.code}"
        raise ApiError(msg[:400].replace(token, "***"))
    except urllib.error.URLError as e:
        raise ApiError(f"연결 실패: {e.reason}")


def raw_url(path):
    if path.startswith("https://"):
        return path
    return f"https://raw.githubusercontent.com/{REPO}/{SHA}/{path.lstrip('/')}"


def check_media(path, kinds):
    """저장소 파일이 있고 공개 주소가 200인지 확인한다."""
    if not path.startswith("https://") and not os.path.exists(path):
        raise ApiError(f"파일 없음: {path}")
    url = raw_url(path)
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=30) as r:
                if r.status == 200:
                    ctype = r.headers.get("Content-Type", "")
                    return url, ctype
        except Exception:
            pass
        time.sleep(5)
    raise ApiError(f"공개 주소 200 아님: {path}")


def section_text(spec):
    """sns md 파일에서 '## {section}...' 줄 다음부터 다음 '## ' 전까지."""
    t = open(spec["file"], encoding="utf-8").read()
    lines, out, inside = t.splitlines(), [], False
    for ln in lines:
        if ln.startswith("## "):
            if inside:
                break
            inside = ln[3:].strip().startswith(spec["section"])
            continue
        if inside:
            out.append(ln)
    text = "\n".join(out).strip()
    if not text:
        raise ApiError(f"문구 없음: {spec['file']} / {spec['section']}")
    return text


def text_of(post, key):
    if post.get(key) is not None:
        return post[key].strip()
    if post.get(key + "_from"):
        return section_text(post[key + "_from"])
    return ""


def threads_len(s):
    # 공식 문서: 500자 제한, 이모지는 UTF-8 바이트 수로 센다
    return sum(len(c.encode()) if ord(c) > 0xFFFF else 1 for c in s)


def validate(post):
    p, ty = post["platform"], post["type"]
    if p == "instagram":
        cap = text_of(post, "caption")
        if len(cap) > 2200:
            raise ApiError(f"인스타 캡션 {len(cap)}자(2,200자 넘음)")
        if cap.count("#") > 30:
            raise ApiError("인스타 해시태그 30개 넘음")
        if ty == "image" and not post["image"].lower().endswith((".jpg", ".jpeg")):
            raise ApiError("인스타 이미지는 JPEG만 됨")
        if ty == "carousel" and not 2 <= len(post["images"]) <= 10:
            raise ApiError("인스타 캐러셀은 2~10장")
        if ty not in ("image", "carousel", "reels"):
            raise ApiError(f"알 수 없는 인스타 type {ty}")
        return cap
    if p == "threads":
        txt = text_of(post, "text")
        if threads_len(txt) > 500:
            raise ApiError(f"스레드 본문 {threads_len(txt)}자(500자 넘음)")
        if ty == "carousel" and not 2 <= len(post["images"]) <= 20:
            raise ApiError("스레드 캐러셀은 2~20장")
        if ty not in ("text", "image", "carousel"):
            raise ApiError(f"알 수 없는 스레드 type {ty}")
        if ty == "text" and not txt:
            raise ApiError("스레드 텍스트 글인데 본문 없음")
        return txt
    raise ApiError(f"알 수 없는 platform {p}")


def dedupe_key(post, text):
    if "dedupe_key" in post:
        return post["dedupe_key"]
    m = re.search(r"true-rank\.tistory\.com/\d+", text)
    return m.group(0) if m else ""


def recent_has(platform, uid, token, key, hours):
    """최근 게시물 문구에 key가 있으면 그 게시물 permalink를 돌려준다."""
    if not key:
        return None
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    if platform == "instagram":
        r = call("GET", f"{IG_HOST}/{uid}/media", token, {"fields": "id,caption,timestamp,permalink", "limit": 25})
        field = "caption"
    else:
        r = call("GET", f"{TH_HOST}/{uid}/threads", token, {"fields": "id,text,timestamp,permalink", "limit": 25})
        field = "text"
    for m in r.get("data", []):
        ts = datetime.strptime(m["timestamp"].replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S%z")
        if ts >= since and key in (m.get(field) or ""):
            return m.get("permalink") or m.get("id")
    return None


def wait_ig(cid, token, limit_s=600):
    t0 = time.time()
    while time.time() - t0 < limit_s:
        s = call("GET", f"{IG_HOST}/{cid}", token, {"fields": "status_code,status"})
        code = s.get("status_code")
        if code == "FINISHED":
            return
        if code in ("ERROR", "EXPIRED"):
            raise ApiError(f"인스타 컨테이너 {code}: {s.get('status','')}"[:300])
        time.sleep(15)
    raise ApiError("인스타 컨테이너 처리 시간 초과(10분)")


def wait_th(cid, token, limit_s=300):
    time.sleep(30)  # 공식 문서: 게시 전 평균 30초 기다리기
    t0 = time.time()
    while time.time() - t0 < limit_s:
        try:
            s = call("GET", f"{TH_HOST}/{cid}", token, {"fields": "status,error_message"})
        except ApiError:
            time.sleep(10); continue
        st = s.get("status")
        if st in (None, "FINISHED"):
            return
        if st in ("ERROR", "EXPIRED"):
            raise ApiError(f"스레드 컨테이너 {st}: {s.get('error_message','')}"[:300])
        time.sleep(10)
    raise ApiError("스레드 컨테이너 처리 시간 초과")


def publish_instagram(post, uid, token, caption):
    ty = post["type"]
    if ty == "image":
        url, _ = check_media(post["image"], "image")
        cid = call("POST", f"{IG_HOST}/{uid}/media", token, {"image_url": url, "caption": caption})["id"]
    elif ty == "carousel":
        kids = []
        for path in post["images"]:
            url, _ = check_media(path, "image")
            kids.append(call("POST", f"{IG_HOST}/{uid}/media", token, {"image_url": url, "is_carousel_item": "true"})["id"])
        for k in kids:
            wait_ig(k, token)
        cid = call("POST", f"{IG_HOST}/{uid}/media", token,
                   {"media_type": "CAROUSEL", "children": ",".join(kids), "caption": caption})["id"]
    else:  # reels
        url, _ = check_media(post["video"], "video")
        params = {"media_type": "REELS", "video_url": url, "caption": caption,
                  "share_to_feed": "true" if post.get("share_to_feed", True) else "false"}
        if post.get("thumb_offset") is not None:
            params["thumb_offset"] = str(post["thumb_offset"])
        if post.get("cover"):
            params["cover_url"] = check_media(post["cover"], "image")[0]
        cid = call("POST", f"{IG_HOST}/{uid}/media", token, params)["id"]
    wait_ig(cid, token)
    mid = call("POST", f"{IG_HOST}/{uid}/media_publish", token, {"creation_id": cid})["id"]
    info = call("GET", f"{IG_HOST}/{mid}", token, {"fields": "permalink,timestamp"})
    return {"media_id": mid, "permalink": info.get("permalink"), "timestamp": info.get("timestamp")}


def publish_threads(post, uid, token, text, key):
    ty = post["type"]
    if ty == "text":
        cid = call("POST", f"{TH_HOST}/{uid}/threads", token, {"media_type": "TEXT", "text": text})["id"]
    elif ty == "image":
        url, _ = check_media(post["image"], "image")
        cid = call("POST", f"{TH_HOST}/{uid}/threads", token, {"media_type": "IMAGE", "image_url": url, "text": text})["id"]
    else:
        kids = []
        for path in post["images"]:
            url, _ = check_media(path, "image")
            kids.append(call("POST", f"{TH_HOST}/{uid}/threads", token,
                             {"media_type": "IMAGE", "image_url": url, "is_carousel_item": "true"})["id"])
        for k in kids:
            wait_th(k, token)
        cid = call("POST", f"{TH_HOST}/{uid}/threads", token,
                   {"media_type": "CAROUSEL", "children": ",".join(kids), "text": text})["id"]
    wait_th(cid, token)
    try:
        mid = call("POST", f"{TH_HOST}/{uid}/threads_publish", token, {"creation_id": cid})["id"]
    except ApiError as e:
        # Windsor 시절 5번 본 'resource does not exist' 대비: 이미 올라갔는지 보고 아니면 30초 뒤 1번만 다시
        time.sleep(30)
        done = recent_has("threads", uid, token, key, 1) if key else None
        if done:
            return {"media_id": None, "permalink": done, "note": f"첫 게시 호출 오류 후 확인해 보니 이미 게시됨({e})"}
        mid = call("POST", f"{TH_HOST}/{uid}/threads_publish", token, {"creation_id": cid})["id"]
    info = call("GET", f"{TH_HOST}/{mid}", token, {"fields": "permalink,timestamp"})
    return {"media_id": mid, "permalink": info.get("permalink"), "timestamp": info.get("timestamp")}


def main():
    queue = sorted(glob.glob("sns/queue/*.json"))
    if not queue:
        print("게시표 없음"); return 0
    tokens = {k: os.environ.get(v, "").strip().strip("\"'") for k, v in (("instagram", "IG_ACCESS_TOKEN"), ("threads", "THREADS_ACCESS_TOKEN"))}
    uids = {"instagram": os.environ.get("IG_USER_ID", ""), "threads": os.environ.get("THREADS_USER_ID", "")}
    global IG_HOST
    if tokens["instagram"].startswith("EA"):
        # 페이스북·통합 로그인 토큰: 같은 게시 엔드포인트를 graph.facebook.com에서 쓴다(인스타 사용자 ID 필요)
        IG_HOST = "https://graph.facebook.com/" + os.environ.get("IG_API_VERSION", "v26.0")
        if not uids["instagram"]:
            try:
                a = call("GET", f"{IG_HOST}/me/assigned_instagram_accounts", tokens["instagram"], {"fields": "id,username"}).get("data", [])
                if a:
                    uids["instagram"] = str(a[0]["id"])
            except ApiError:
                pass
        if not uids["instagram"]:  # 페이스북 페이지에 연결된 인스타 비즈니스 계정
            try:
                acc = call("GET", f"{IG_HOST}/me/accounts", tokens["instagram"], {"fields": "instagram_business_account"}).get("data", [])
                ids = [a["instagram_business_account"]["id"] for a in acc if a.get("instagram_business_account")]
                if ids:
                    uids["instagram"] = str(ids[0])
            except ApiError:
                pass
    os.makedirs("sns/done", exist_ok=True)
    failed = 0
    for qpath in queue:
        spec = json.load(open(qpath, encoding="utf-8"))
        nb = spec.get("not_before")
        if nb and datetime.fromisoformat(nb) > datetime.now(timezone.utc):
            print(qpath, "→ 예정 시각 전이라 대기:", nb); continue
        dry = bool(spec.get("dry_run"))
        results = []
        for post in spec.get("posts", []):
            p = post.get("platform")
            res = {"platform": p, "type": post.get("type")}
            try:
                text = validate(post)
                key = dedupe_key(post, text)
                res["dedupe_key"] = key
                tok = tokens.get(p)
                if not tok:
                    raise ApiError(f"{p} 토큰 secret이 없음")
                if not uids[p] and p == "instagram" and IG_HOST.startswith("https://graph.facebook.com"):
                    raise ApiError("페이스북 토큰인데 인스타 계정 ID를 못 찾음 — 변수 IG_USER_ID 필요")
                if not uids[p]:  # 사용자 ID 변수가 없으면 토큰 주인 계정으로
                    me = call("GET", f"{IG_HOST}/me" if p == "instagram" else f"{TH_HOST}/me", tok,
                              {"fields": "user_id,username" if p == "instagram" else "id,username"})
                    uids[p] = str(me.get("user_id") if p == "instagram" else me.get("id"))
                    res["account"] = me.get("username")
                for path in ([post["video"]] if post.get("video") else []) + ([post["image"]] if post.get("image") else []) + post.get("images", []):
                    check_media(path, "")
                dup = recent_has(p, uids[p], tok, key, post.get("dedupe_hours", 20))
                if dup:
                    res.update(ok=True, status="skipped_duplicate", existing=dup)
                elif dry:
                    res.update(ok=True, status="dry_run_ok", chars=len(text))
                elif p == "instagram":
                    res.update(ok=True, status="published", **publish_instagram(post, uids[p], tok, text))
                else:
                    res.update(ok=True, status="published", **publish_threads(post, uids[p], tok, text, key))
            except Exception as e:
                failed += 1
                res.update(ok=False, status="failed", error=str(e)[:400])
            print(qpath, p, post.get("type"), "→", res["status"], res.get("permalink") or res.get("existing") or res.get("error") or "")
            results.append(res)
        spec["results"] = results
        spec["ran_at_kst"] = datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S")
        json.dump(spec, open(os.path.join("sns/done", os.path.basename(qpath)), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        os.remove(qpath)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
