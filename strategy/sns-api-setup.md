# 인스타·스레드 게시를 Meta 공식 API + GitHub Actions로 (설정 안내, 2026-12-28)

Windsor.ai 체험판이 2026-12-31에 끝나 인스타그램·스레드 게시를 Meta 공식 무료 API로 옮긴다. 게시는 이 저장소의
`sns-publish` 워크플로가 하고, 토큰 갱신은 `sns-tokens` 워크플로가 한다. **토큰·비밀번호는 채팅에 붙여 넣지 않고
팀장님이 GitHub 저장소 설정에 직접 넣는다.** 이 저장소는 공개라 실행 기록도 공개된다(토큰은 secret이라 기록에 가려짐).

공식 문서(2026-12-28 확인): Instagram API with Instagram Login(페이스북 페이지 연결 불필요, 프로페셔널 계정 필요),
Threads API. 확인 못 한 부분은 "근거 부족"으로 적었다.

---

## 1. 인스타그램 앱 (약 10분)
1. https://developers.facebook.com 에 페이스북 계정으로 로그인한다(처음이면 개발자 등록).
2. **내 앱 → 앱 만들기** → 앱 이름 `TrueRank IG` → 사용 사례에서 **Instagram API**(영문 "Manage messaging & content on Instagram") 선택 → 비즈니스 포트폴리오는 연결하지 않아도 됨 → 만들기.
   - 공식 문서: 앱 유형은 **비즈니스**여야 한다. 선택 화면이 나오면 비즈니스로.
3. 왼쪽 메뉴 **Instagram → API setup with Instagram business login**(Instagram 비즈니스 로그인으로 API 설정).
4. **1. Generate access tokens** 칸에서 **Add account** → `ttrue_ranking` 으로 인스타 로그인 → 권한 허용.
   - 권한 목록에 `instagram_business_basic`, `instagram_business_content_publish` 가 있어야 한다. (성과 수치도 나중에 직접 받으려면 `instagram_business_manage_insights` 도 켜 두면 다시 인증할 필요가 없다 — 선택)
   - 테스터 초대 수락을 요구하면 인스타 앱 설정의 "앱 및 웹사이트"에서 수락한다(이 단계가 뜨는지는 근거 부족).
5. 계정 옆 **Generate token** → 인스타 로그인 → 나온 토큰을 복사한다. 공식 문서상 대시보드에서 만든 토큰은 **60일짜리 장기 토큰**이다.
6. GitHub 저장소 hhukis/truerank-assets → **Settings → Secrets and variables → Actions**
   - **Secrets** 탭 → New repository secret → 이름 `IG_ACCESS_TOKEN`, 값 = 5번 토큰
   - **Variables** 탭 → New repository variable → 이름 `IG_USER_ID`, 값 `17841451149957241` (비워 두면 워크플로가 토큰 주인 계정을 자동으로 씀)

## 2. 스레드 앱 (약 15분)
1. **내 앱 → 앱 만들기** → 앱 이름 `TrueRank Threads` → 사용 사례 **Threads API 액세스**(Access the Threads API) → 만들기.
2. **사용 사례 → Threads API → 맞춤 설정(Customize)** → 권한에서 `threads_basic`(기본), `threads_content_publish` 를 추가한다. (선택: `threads_manage_insights`)
3. 같은 화면의 **설정(Settings)**:
   - 리디렉션 콜백 URL: `https://true-rank.tistory.com/`
   - 제거·삭제 콜백 URL을 꼭 넣으라고 하면 같은 주소를 넣는다.
   - 화면에 **Threads 앱 ID**와 **Threads 앱 시크릿**이 있다(페이스북 앱 ID와 다름 — 스레드 것을 쓴다).
4. **앱 역할 → 역할 → 사람 추가 → Threads 테스터** → `ttrue_ranking` 초대.
   스레드 앱(또는 threads.com)에서 **설정 → 계정 → 웹사이트 권한 → 초대**에서 수락한다.
5. 브라우저 주소창에 아래를 넣는다(`앱ID` 자리에 Threads 앱 ID):
   ```
   https://threads.com/oauth/authorize?client_id=앱ID&redirect_uri=https://true-rank.tistory.com/&scope=threads_basic,threads_content_publish&response_type=code
   ```
   허용을 누르면 블로그로 넘어가고 주소창이 `https://true-rank.tistory.com/?code=긴값#_` 이 된다. `code=` 뒤부터 `#_` 앞까지가 인증 코드다. **1시간 안에 한 번만** 쓸 수 있다.
6. 인증 코드를 60일짜리 장기 토큰으로 바꾸는 방법은 둘 중 하나:
   - **A. 깃허브에서(권장, 이후 갱신도 자동)** — 먼저 3번 항목의 GH_SECRETS_PAT와 아래 값을 등록한다.
     Variables: `THREADS_APP_ID` = Threads 앱 ID, `THREADS_REDIRECT_URI` = `https://true-rank.tistory.com/`
     Secrets: `THREADS_APP_SECRET` = Threads 앱 시크릿
     그다음 **Actions → sns-tokens → Run workflow** → action `threads-code`, code 칸에 인증 코드 → 실행.
     성공하면 `THREADS_ACCESS_TOKEN` secret이 저장된다. (실행 입력값은 공개 실행 기록에서 보일 수 있지만, 코드는 1회용이라 교환하는 순간 쓸 수 없게 된다.)
   - **B. Mac 터미널에서** — 아래 두 줄을 차례로 실행(대문자 자리 바꿔 넣기)하고, 두 번째 결과의 `access_token` 값을 secret `THREADS_ACCESS_TOKEN` 으로 넣는다.
     ```
     curl -s -X POST https://graph.threads.com/oauth/access_token -d client_id=앱ID -d client_secret=앱시크릿 -d grant_type=authorization_code -d redirect_uri=https://true-rank.tistory.com/ -d code=인증코드
     curl -s "https://graph.threads.com/access_token?grant_type=th_exchange_token&client_secret=앱시크릿&access_token=첫번째결과의access_token"
     ```
7. Variables: `THREADS_USER_ID` = `29387229164275509` (비워 두면 자동)

## 3. 토큰 자동 갱신용 GH_SECRETS_PAT (선택이지만 권장, 5분)
장기 토큰은 60일이 지나면 끝나고, 끝난 토큰은 갱신할 수 없다(공식 문서). 갱신은 발급 24시간 뒤부터 가능하고, 갱신하면 그날부터 다시 60일이다.
`sns-tokens` 워크플로가 매달 1일·15일 09:17에 두 토큰을 갱신해 secret에 다시 저장하려면 깃허브 토큰이 하나 필요하다.
1. https://github.com/settings/personal-access-tokens/new (Fine-grained token)
2. Repository access: **Only select repositories → hhukis/truerank-assets**
3. Permissions → Repository permissions → **Secrets: Read and write** (다른 권한은 주지 않음)
4. 만료: 1년 → 생성 → 값 복사 → 저장소 secret `GH_SECRETS_PAT` 로 등록
- 등록하지 않으면 `sns-tokens` 는 점검만 한다. 그때는 50일 안에 1-5(인스타), 2-5~6(스레드)을 다시 해 secret을 바꿔 넣는다.
- 토큰이 죽으면 점검이 실패하고 깃허브가 저장소 주인 메일로 실패를 알린다.

## 4. 등록 확인
Actions → **sns-tokens** → Run workflow → action `check` → 로그에 "인스타 토큰 정상: ttrue_ranking …", "스레드 토큰 정상: ttrue_ranking …" 이 나오면 끝.

---

## 게시 방법 (세션이 하는 일)
`sns/queue/{이름}.json` 게시표를 push하면 `sns-publish` 가 게시하고, 결과(게시물 ID·permalink·오류)를 `sns/done/{이름}.json` 으로 커밋한다.
```json
{"dry_run": false,
 "posts": [
  {"platform": "instagram", "type": "reels", "video": "2026-12/diaper-reel-20261227.mp4",
   "caption_from": {"file": "html/2026-12/sns-diaper-20261227.md", "section": "인스타그램"},
   "share_to_feed": true, "thumb_offset": 1500},
  {"platform": "threads", "type": "image", "image": "2026-12/diaper-02.jpg",
   "text_from": {"file": "html/2026-12/sns-diaper-20261227.md", "section": "스레드"}}]}
```
- 인스타 type: `image`(JPEG만) · `carousel`(images 2~10장) · `reels`(video). 스레드 type: `text` · `image` · `carousel`(2~20장).
- `dry_run: true` 면 파일·문구 길이·중복만 검사하고 게시하지 않는다.
- `not_before: "2026-12-30T08:10:00+09:00"` 을 넣으면 그 시각 전에는 대기열에 그대로 두고, 매시 7분·37분 정기 실행 때 처리한다(예약 가이드 글 공개 뒤 게시용).
- 중복 방지: 최근 20시간 게시물에 같은 블로그 주소(`true-rank.tistory.com/숫자`)가 있으면 올리지 않고 `skipped_duplicate` 로 남긴다.
- 미디어 주소는 커밋 SHA로 고정한 raw 주소를 써서, 같은 경로의 파일을 다시 렌더링해도 옛 캐시가 올라가지 않는다.
- 스레드는 공식 권장대로 컨테이너 생성 후 30초 이상 기다렸다 게시한다(Windsor 때 5번 나온 "resource does not exist" 대비). 게시 호출이 실패하면 이미 올라갔는지 확인한 뒤 1번만 다시 한다.
- 한도(공식): 인스타 24시간 100건, 스레드 24시간 250건. 스레드 본문 500자, 이미지 JPEG/PNG 8MB.
- 근거 부족: 릴스의 `share_to_feed`·`thumb_offset` 파라미터는 이번에 연 공식 문서 페이지에서 직접 확인하지 못했다(Windsor 때와 같은 이름). 첫 시험 게시로 확인한다.
