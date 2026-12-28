"""인스타·스레드 토큰 점검·갱신·(스레드) 코드 교환. GitHub Actions(sns-tokens.yml)에서만 실행한다.
새 토큰은 화면에 출력하지 않고 $RUNNER_TEMP 파일에만 쓴 뒤, 워크플로가 gh secret set으로 저장한다.

사용: python3 tools/meta_tokens.py check | refresh | threads-code
- check: 두 토큰으로 /me를 불러 살아 있는지만 본다.
- refresh: 두 토큰을 갱신(만료 전·발급 24시간 뒤부터 가능, 갱신하면 그날부터 60일)해 파일로 남긴다.
- threads-code: 입력 THREADS_AUTH_CODE(1시간·1회용)를 단기 → 장기 토큰으로 바꿔 파일로 남긴다.
"""
import json, os, sys, urllib.error, urllib.parse, urllib.request

IG = "https://graph.instagram.com"
TH = "https://graph.threads.com"
OUT = os.environ.get("RUNNER_TEMP", "/tmp")


def req(method, url, params):
    data = urllib.parse.urlencode(params)
    r = urllib.request.Request(url + ("?" + data if method == "GET" else ""), data=None if method == "GET" else data.encode(), method=method)
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read().decode()).get("error", {})
            msg = f"HTTP {e.code} code={err.get('code')}: {err.get('message','')}"
        except Exception:
            msg = f"HTTP {e.code}"
        for v in params.values():
            msg = msg.replace(str(v), "***") if len(str(v)) > 20 else msg
        raise SystemExit(msg[:300])


def save(name, token, days):
    print(f"::add-mask::{token}")
    open(os.path.join(OUT, name), "w").write(token)
    print(f"{name}: 새 토큰 준비됨(약 {days}일 유효)")


def main(cmd):
    ig, th = os.environ.get("IG_ACCESS_TOKEN", "").strip().strip("\"'"), os.environ.get("THREADS_ACCESS_TOKEN", "").strip().strip("\"'")
    if cmd == "check":
        bad = 0
        for n, t in (("IG_ACCESS_TOKEN", ig), ("THREADS_ACCESS_TOKEN", th)):
            if t:  # 값은 보이지 않고 형태만: 앞 2글자 종류와 길이
                kind = {"IG": "인스타 로그인 토큰(IG…)", "EA": "페이스북 토큰(EA…)", "TH": "스레드 토큰(TH…)"}.get(t[:2], "알 수 없는 형태")
                print(f"{n}: {kind}, {len(t)}자")
        if ig.startswith("EA"):
            # 페이스북 로그인 방식 토큰: 개인 이름은 출력하지 않고 권한·연결된 인스타 계정만 본다
            FB = "https://graph.facebook.com/v26.0"
            perms = req("GET", FB + "/me/permissions", {"access_token": ig}).get("data", [])
            print("페이스북 토큰 권한:", ", ".join(p["permission"] for p in perms if p.get("status") == "granted"))
            acc = req("GET", FB + "/me/accounts", {"fields": "instagram_business_account{id,username}", "access_token": ig}).get("data", [])
            igs = [a["instagram_business_account"] for a in acc if a.get("instagram_business_account")]
            print("연결된 페이지 수:", len(acc), "/ 페이지 연결 인스타 계정:", ", ".join(f"{x.get('username')} {x.get('id')}" for x in igs) or "없음")
            # 통합 로그인(Unified login) 토큰이면 배정된 인스타 계정이 여기 나온다
            try:
                asg = req("GET", FB + "/me/assigned_instagram_accounts", {"fields": "id,username", "access_token": ig}).get("data", [])
                print("통합 로그인 배정 인스타 계정:", ", ".join(f"{x.get('username')} {x.get('id')}" for x in asg) or "없음")
                if not asg and not igs:
                    bad += 1
            except SystemExit as e:
                print("통합 로그인 배정 계정 조회 실패:", e)
                if not igs:
                    bad += 1
            uid = os.environ.get("IG_USER_ID") or "17841451149957241"
            try:  # 게시하지 않고 게시 한도만 읽어 계정 접근 여부를 본다
                lim = req("GET", f"{FB}/{uid}/content_publishing_limit", {"fields": "quota_usage,config", "access_token": ig})
                print("인스타 계정", uid, "게시 한도 조회 성공:", json.dumps(lim.get("data", lim), ensure_ascii=False)[:200])
            except SystemExit as e:
                print("인스타 계정", uid, "게시 한도 조회 실패:", e)
        elif ig:
            me = req("GET", IG + "/v26.0/me", {"fields": "user_id,username", "access_token": ig})
            print("인스타 토큰 정상:", me.get("username"), me.get("user_id"))
        else:
            print("IG_ACCESS_TOKEN 없음"); bad += 1
        if th:
            me = req("GET", TH + "/v1.0/me", {"fields": "id,username", "access_token": th})
            print("스레드 토큰 정상:", me.get("username"), me.get("id"))
        else:
            print("THREADS_ACCESS_TOKEN 없음"); bad += 1
        return 1 if bad else 0
    if cmd == "refresh":
        if ig.startswith("EA"):
            print("인스타 토큰이 페이스북(통합 로그인) 토큰이라 ig_refresh_token 갱신 대상이 아님 — 건너뜀(근거 부족: 이 토큰의 만료·갱신 방식은 대시보드 구성 미리 보기에서 확인)")
        elif ig:
            r = req("GET", IG + "/refresh_access_token", {"grant_type": "ig_refresh_token", "access_token": ig})
            save("IG_ACCESS_TOKEN", r["access_token"], r.get("expires_in", 0) // 86400)
        if th:
            r = req("GET", TH + "/refresh_access_token", {"grant_type": "th_refresh_token", "access_token": th})
            save("THREADS_ACCESS_TOKEN", r["access_token"], r.get("expires_in", 0) // 86400)
        return 0
    if cmd == "threads-code":
        code = os.environ.get("THREADS_AUTH_CODE", "").strip()
        if code.endswith("#_"):
            code = code[:-2]
        app_id, secret = os.environ.get("THREADS_APP_ID", ""), os.environ.get("THREADS_APP_SECRET", "")
        redirect = os.environ.get("THREADS_REDIRECT_URI", "")
        if not (code and app_id and secret and redirect):
            raise SystemExit("THREADS_AUTH_CODE·THREADS_APP_ID·THREADS_APP_SECRET·THREADS_REDIRECT_URI 중 빠진 값이 있음")
        print(f"::add-mask::{code}")
        short = req("POST", TH + "/oauth/access_token", {"client_id": app_id, "client_secret": secret, "code": code,
                                                         "grant_type": "authorization_code", "redirect_uri": redirect})
        print("스레드 사용자 ID:", short.get("user_id"))
        long = req("GET", TH + "/access_token", {"grant_type": "th_exchange_token", "client_secret": secret,
                                                  "access_token": short["access_token"]})
        save("THREADS_ACCESS_TOKEN", long["access_token"], long.get("expires_in", 0) // 86400)
        return 0
    raise SystemExit("알 수 없는 명령")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "check"))
