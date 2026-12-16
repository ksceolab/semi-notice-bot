# 반도체 공정실습 모집공고 알림봇

여러 기관 게시판을 하루 6번(08·11·14·17·20·22시) 확인합니다. 반도체 공정실습·교육 모집글이 새로 올라오면
**모집기간, 교육기간, 대상, 장소, 교육비, 인원**을 뽑아 휴대폰으로 알림을 보냅니다.

```
🔔 [SPTA 반도체공정기술교육원] 새 공고
📌 [추가모집] 12월 포토공정실습

💰 비용 | ■ 교육비 : 재학생, 구직자 25만 / 재직자 40만
📅 포토 공정 실습 2026.12.20(일)
📅 11.18 (수) 오전 9시 00분~ 온라인 예약 선착순 마감
🔗 https://www.sptakorea.com/post/...
```

## 공고 모아보기 앱
`docs/index.html`은 수집한 공고를 모아 보여주는 페이지예요. GitHub Pages로 `https://<아이디>.github.io/semi-notice-bot/`에 올라갑니다.
- **모집 중 / 전체 / 마감** 탭, 기관별 필터, 검색, 마감 임박 순 정렬(D-day)
- 휴대폰 브라우저에서 **홈 화면에 추가**하면 앱처럼 쓸 수 있어요.
- 데이터는 봇이 실행될 때마다 `docs/announcements.json`에 쌓입니다.

## 감시하는 곳 (`sites.py`)

| 기관 | 게시판 |
|---|---|
| 렛유인 | 공지사항, 내일도 렛유인(국비교육) 공지 |
| 서울대 반도체공동연구소(ISRC) | 공지사항 |
| KSTI 한국반도체교육원 | 공지 |
| SEMI | SEMI 코리아 교육 등록 사이트 (대학생 공정실습교육 차수별 사전등록기간) |
| SPTA 반도체공정기술교육원 | 홈 게시글 |
| 나노종합기술원(나종기) | 연간 교육일정 표 |
| KSIA 한국반도체산업협회 | 협회 공지, 반도체아카데미 공지 |
| 수원대 | 취업공지(반도체공정교육) |
| **추가** 한국나노기술원(KANC) | 교육 게시판 |

처음 보는 사이트는 지금 있는 글을 '이미 본 글'로만 저장하고 알림을 보내지 않습니다. 그 뒤로 **새로 올라온 글만** 알림이 옵니다.
같은 글에 `[마감]`이나 `(모집완료)`만 붙은 경우는 새 글로 치지 않습니다.
한 사이트를 3번 연속 확인하지 못하면 "사이트 확인 필요" 알림이 한 번 옵니다.

---

## 1단계: 휴대폰 알림 받을 곳 정하기 (둘 중 하나)

### A. 텔레그램 (추천)
1. 텔레그램에서 **@BotFather**에게 `/newbot`을 보내고, 이름을 정하면 **토큰**(`123456:ABC...`)을 받습니다.
2. 방금 만든 봇과 대화방을 열어 아무 메시지나 보냅니다.
3. 브라우저에서 `https://api.telegram.org/bot<토큰>/getUpdates`를 열고 `"chat":{"id":숫자` 부분의 숫자를 적어 둡니다. 이 숫자가 **CHAT_ID**입니다.

### B. ntfy (가입 필요 없음)
1. 휴대폰에 **ntfy** 앱을 설치합니다(안드로이드/아이폰).
2. 앱에서 `+`를 눌러 남이 추측하기 어려운 주제 이름(예: `semi-alert-x8f2k1q9`)을 구독합니다.
3. 그 이름이 **NTFY_TOPIC**입니다.

---

## 2단계: 실행 방법 (둘 중 하나)

### 방법 1. GitHub Actions: PC를 꺼도 돌아감 (추천)
1. GitHub에 **Private** 저장소를 만들고 이 폴더 전체를 올립니다(`.env`는 올리지 마세요).
2. 저장소 → **Settings → Secrets and variables → Actions → New repository secret**에서 다음 값을 등록합니다.
   - `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` (텔레그램을 쓸 때)
   - `NTFY_TOPIC` (ntfy를 쓸 때)
3. **Actions** 탭 → "반도체 공정실습 공고 확인" → **Run workflow**를 눌러 첫 실행을 합니다. 첫 실행에서는 기준만 저장합니다.
4. 그 뒤로는 하루 6번 자동으로 실행됩니다.

> ⚠ GitHub 서버는 해외에 있어서, 일부 국내 사이트가 해외 접속을 막으면 그 사이트만 실패할 수 있습니다.
> Actions 실행 기록에서 `✗` 표시된 사이트가 계속 실패하면 방법 2(내 PC)를 함께 쓰세요.

### 방법 2. 내 PC에서 실행
```powershell
pip install -r requirements.txt
python -m playwright install chromium
copy .env.example .env      # 그다음 .env 를 메모장으로 열어 값 입력
python monitor.py --test    # 휴대폰에 테스트 알림이 오는지 확인
python monitor.py           # 첫 실행(기준 저장)
```
자동 실행: **작업 스케줄러 → 기본 작업 만들기 → 매일, 반복 간격 3시간**으로 설정하고, 동작에 `run_local.bat`를 지정합니다.

---

## 유용한 옵션
| 명령 | 설명 |
|---|---|
| `python monitor.py --dry-run` | 알림이나 저장 없이 결과만 화면에 출력 |
| `python monitor.py --dry-run --notify-existing` | 지금 올라와 있는 관련 글로 알림 내용을 미리 보기 |
| `python monitor.py --notify-existing` | 처음 등록하는 사이트의 기존 관련 글까지 알림 |
| `python monitor.py --only SPTA` | 특정 사이트만 실행 |
| `python monitor.py --test` | 테스트 알림 보내기 |

## 사이트 추가·수정
`sites.py`의 `SITES` 리스트에 `{"name": ..., "url": 목록주소, "item": 글링크 CSS선택자}`를 추가하면 됩니다.
어떤 제목을 알림 대상으로 볼지는 `DEFAULT_RELEVANT`와 `DEFAULT_EXCLUDE` 정규식으로 조절합니다.
