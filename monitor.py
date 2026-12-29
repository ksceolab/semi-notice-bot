"""반도체 공정실습 모집공고 알림봇.

사이트 목록(sites.py)의 게시판을 열어 새 글이 올라왔는지 확인하고,
반도체 공정실습/교육 모집 관련 글이면 상세페이지에서 모집일정·교육기간 등을 뽑아
텔레그램 또는 ntfy 로 휴대폰에 알림을 보냅니다.

사용법
  python monitor.py                 # 평소 실행 (새 글만 알림)
  python monitor.py --dry-run       # 알림/저장 없이 결과만 화면에 출력
  python monitor.py --notify-existing  # 처음 등록되는 사이트의 기존 관련 글도 알림
  python monitor.py --test          # 알림이 잘 오는지 테스트 메시지 1개 전송
  python monitor.py --only SPTA     # 이름에 'SPTA' 가 들어간 사이트만 실행
"""

from __future__ import annotations

import argparse
import asyncio
from difflib import SequenceMatcher
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote, urljoin

import requests
from playwright.async_api import async_playwright, Page

from sites import SITES, DEFAULT_RELEVANT, DEFAULT_EXCLUDE, STATUS_MARKS, AI_TERMS, SEMI_JOB, \
    CONTEST_WORDS, CONTEST_TOPIC, CONTEST_EXCLUDE, FIELD_RULES, CARD_WORDS

BASE = Path(__file__).resolve().parent
STATE_FILE = BASE / "state.json"
KST = timezone(timedelta(hours=9))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
FAIL_ALERT_AFTER = 3          # 연속 몇 번 실패하면 '사이트 확인 필요' 알림
MAX_SEEN_PER_SITE = 500

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


# ---------------------------------------------------------------- 설정/상태
def load_dotenv() -> None:
    env = BASE / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"seen": {}, "fail": {}}


def save_state(state: dict) -> None:
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")


ARCHIVE_FILE = BASE / "docs" / "announcements.json"
MAX_ARCHIVE = 600
CARD_CLOSED_RE = re.compile(r"모집\s*마감|접수\s*마감|모집\s*종료|신청\s*마감|\bClosed\b")
CLOSED_RE = re.compile(r"마감|모집\s*완료|접수\s*완료|모집\s*종료|종료")


def load_archive() -> dict:
    if ARCHIVE_FILE.exists():
        return json.loads(ARCHIVE_FILE.read_text(encoding="utf-8"))
    return {"items": []}


def save_archive(arc: dict) -> None:
    ARCHIVE_FILE.parent.mkdir(exist_ok=True)
    arc["items"] = sorted(arc["items"], key=lambda x: x["found"], reverse=True)[:MAX_ARCHIVE]
    ARCHIVE_FILE.write_text(json.dumps(arc, ensure_ascii=False, indent=1), encoding="utf-8")


DATE_PARTS = re.compile(
    r"(?:(20\d{2}|(?<![\d.])2\d(?=\.\d{1,2}\.\d{1,2}))\s*[.\-/년]\s*)?(\d{1,2})\s*[.\-/월]\s*(\d{1,2})(?!\d)")


def parse_dates(text: str, found: datetime, ref_year: int | None = None) -> list[datetime]:
    """글 속 날짜들을 datetime 으로. 연도가 없으면 앞에 나온 연도 → 글에 적힌 연도 → 수집한 해 순으로 가정.
    수집한 해로 가정했는데 6개월 넘게 과거면(12월에 본 '1월 5일' 등) 다음 해로 본다."""
    out, year = [], None
    for y, mo, d in DATE_PARTS.findall(text):
        if y:
            year = int(y) if len(y) == 4 else 2000 + int(y)   # '27.01.07' → 2027
        base = year or ref_year
        try:
            dt = datetime(base or found.year, int(mo), int(d), tzinfo=KST)
        except ValueError:
            continue
        if not base and dt < found - timedelta(days=180):
            dt = dt.replace(year=dt.year + 1)
        out.append(dt)
    return out


def _ref_year(texts: list[str], found: datetime) -> int | None:
    years = [int(y) for t in texts for y in re.findall(r"(20\d{2})\s*[.\-/년]", t)
             if found.year - 1 <= int(y) <= found.year + 1]
    return max(years) if years else None


def guess_last_date(info: list[str], found: datetime) -> str | None:
    """본문에 나온 날짜 중 가장 늦은 날짜. 마감일을 못 찾은 글이 지났는지 판단하는 용도."""
    ref = _ref_year(info, found)
    dates = [d for l in info for d in parse_dates(l.split("|", 1)[-1], found, ref)
             if 2000 < d.year < found.year + 3]
    return max(dates).strftime("%Y-%m-%d") if dates else None


def guess_deadline(title: str, info: list[str], found: datetime) -> str | None:
    """모집(신청)기간 줄이나 제목의 '(~12/18)'에서 마감일을 추정. 못 찾으면 None."""
    ref = _ref_year(info + [title], found)
    cands = [l.split("|", 1)[-1] for l in info if l.startswith("📝")]
    m = re.search(r"~\s*([\d./월일\s]+)\)", title)
    if m:
        cands.append(m.group(1))
    for i, text in enumerate(cands):
        # 제목의 '(~11/14)' 는 본문 연도(교육 연도)보다 수집한 해 기준이 맞다
        is_title = m is not None and i == len(cands) - 1
        dates = parse_dates(text, found, None if is_title else ref)
        # 모집기간이 270일 넘게 남았다면 연도를 잘못 읽은 것으로 보고 버림
        dates = [d for d in dates if d <= found + timedelta(days=270)]
        if dates:
            return max(dates).strftime("%Y-%m-%d")
    return None


def site_deadline(site: dict, title: str, info: list[str], text: str, now: datetime) -> str | None:
    """모집 마감일. 사이트에 deadline_regex 가 있으면 그것을 우선한다 (info 에 모집 줄이 없으면 채워 넣음)."""
    dl = guess_deadline(title, info, now)
    if site.get("deadline_regex") and not (dl and re.search(r"~\s*\d{1,2}\s*[./월]\s*\d", title)):   # 제목의 '(~12/3)' 이 우선
        m = re.search(site["deadline_regex"], text or "")
        got = parse_dates(m.group(1), now) if m else []
        if got and not any(l.startswith("📝") for l in info):
            info.insert(0, f"📝 모집 | {site.get('deadline_label', '기간')} " + norm(m.group(1)))
        dl = max(got).strftime("%Y-%m-%d") if got else dl
    return dl


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def key_of(title: str) -> str:
    """같은 글 판별용 키: [마감]/(모집완료)/NEW 같은 상태표시와 공백을 지운 제목."""
    return re.sub(r"\s+", "", re.sub(STATUS_MARKS, "", title, flags=re.I)).lower()


# ---------------------------------------------------------------- 알림 전송
def send(text: str, url: str | None = None, dry: bool = False) -> None:
    if dry:
        print("\n[알림 미리보기]\n" + text + (f"\n{url}" if url else "") + "\n")
        return
    sent = False
    tok, chat = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if tok and chat:
        body = text + (f"\n\n🔗 {url}" if url else "")
        r = requests.post(f"https://api.telegram.org/bot{tok}/sendMessage",
                          data={"chat_id": chat, "text": body[:4000],
                                "disable_web_page_preview": "true"}, timeout=20)
        if not r.ok:
            print("텔레그램 전송 실패:", r.status_code, r.text[:200])
        sent = True
    topic = os.getenv("NTFY_TOPIC")
    if topic:
        server = os.getenv("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
        title, _, rest = text.partition("\n")
        headers = {"Title": title.encode("utf-8"), "Tags": "bell"}
        if url:
            headers["Click"] = url
        r = requests.post(f"{server}/{topic}", data=(rest or title).encode("utf-8"),
                          headers=headers, timeout=20)
        if not r.ok:
            print("ntfy 전송 실패:", r.status_code, r.text[:200])
        sent = True
    if not sent:
        print("⚠ 알림 설정이 없습니다(.env 또는 환경변수). 화면에만 출력합니다.\n" + text)


# ---------------------------------------------------------------- 상세정보 추출
FIELD_PATTERNS = [
    ("📝 모집", r"(모집|접수|신청|원서|등록)\s*(기간|일정|마감|기한)|모집\s*일정|신청\s*방법"),
    ("📅 교육", r"(교육|실습|훈련|과정|강의|수강)\s*(기간|일정|일시|날짜)|일\s*시|개강"),
    ("👥 대상", r"(교육|모집|지원|신청)?\s*대상|지원\s*자격|자격\s*요건"),
    ("📍 장소", r"(교육)?\s*장\s*소|교육장"),
    ("💰 비용", r"교육비|수강료|참가비|비\s*용|부담금"),
    ("🔢 인원", r"(?<!올)(모집|교육)?\s*인원|정\s*원"),
]
DATE_RE = re.compile(r"(20\d{2}|\d{2})\s*[.\-/년]\s*\d{1,2}\s*[.\-/월]\s*\d{1,2}|\d{1,2}\s*[./월]\s*\d{1,2}\s*일?\s*\(?[월화수목금토일]")


def extract_info(text: str) -> list[str]:
    """상세페이지 본문에서 모집기간/교육기간 등 핵심 줄만 뽑는다."""
    lines = [norm(l) for l in re.split(r"[\r\n]+", text)]
    lines = [l for l in lines if 2 < len(l) < 400
             and not re.search(r"조회\s*수?|작성일|등록일|작성자|^날짜\s*:", l)]
    out, used = [], set()
    for label, pat in FIELD_PATTERNS:
        rx = re.compile(pat)
        for i, l in enumerate(lines):
            if i in used or not rx.search(l[:25]):
                continue
            val = l
            # '모집기간' 처럼 라벨만 있고 값이 다음 줄에 있는 경우
            if len(l) < 14 and i + 1 < len(lines):
                val = f"{l} {lines[i + 1]}"
            # 실제 값(숫자나 '라벨: 값')이 없는 줄은 제목/메뉴일 가능성이 높아 건너뜀
            if not re.search(r"\d|:|：", val):
                continue
            if val != l:
                used.add(i + 1)
            used.add(i)
            out.append(f"{label} | {val[:160]}")
            break
    if not any(DATE_RE.search(o) for o in out):
        dates = [l for l in lines if DATE_RE.search(l) and len(l) < 160][:3]
        out += [f"📅 {d}" for d in dates]
    return out


async def page_main_text(page: Page) -> str:
    return await page.evaluate("""() => {
      const sels = ['#bo_v','.board_view','.bbs_view','.view_cont','.view-content','.board-view',
                    '.viewArea','.view','article','.content','#content','main'];
      for (const s of sels) {
        const e = document.querySelector(s);
        if (e && e.innerText && e.innerText.trim().length > 150) return e.innerText;
      }
      return document.body ? document.body.innerText : '';
    }""")


# ---------------------------------------------------------------- 목록 읽기
LIST_JS = """([itemSel, titleSel, linkAttr, titleAttr]) => {
  const out = [];
  document.querySelectorAll(itemSel).forEach((el, idx) => {
    const tEl = titleSel ? el.querySelector(titleSel) : el;
    const title = ((titleAttr && (tEl || el).getAttribute(titleAttr)) || (tEl || el).innerText || '').replace(/\\s+/g, ' ').trim();
    let link = '';
    if (linkAttr) link = el.getAttribute(linkAttr) || '';
    if (!link) {
      const a = el.tagName === 'A' ? el : el.querySelector('a[href]');
      link = a ? (a.getAttribute('href') || '') : '';
    }
    if (/^(#|javascript)/i.test(link)) link = '';
    // 표의 한 줄이면 머리글과 짝지어 '모집기간: ...' 형태로
    let row = el.tagName === 'TR' ? '' : (el.innerText || '');
    if (el.tagName === 'TR') {
      const table = el.closest('table');
      let hs = table ? [...table.querySelectorAll('thead th')] : [];
      if (!hs.length && table) { const r0 = table.querySelector('tr'); hs = r0 ? [...r0.querySelectorAll('th')] : []; }
      const heads = hs.map(t => t.innerText.replace(/\\s+/g, ' ').trim());
      const cells = [...el.querySelectorAll('td')].map(t => t.innerText.replace(/\\s+/g, ' ').trim());
      const off = heads.length - cells.length;
      row = cells.map((c, i) => (heads[i + off] ? heads[i + off] + ': ' : '') + c).join('\\n');
    }
    out.push({idx, title, link, row});
  });
  return out;
}"""


async def open_list(page: Page, site: dict) -> list[dict]:
    """목록 읽기. pages 가 있으면 뒤쪽 목록까지 이어 읽는다 (뒤쪽 실패는 무시)."""
    res = await _open_one(page, site)
    have = {it["title"] for it in res}
    for url in site.get("pages", []):
        try:
            more = await _open_one(page, {**site, "url": url})
        except Exception as e:
            print(f"   {site['name']}: 뒤쪽 목록 읽기 실패 - {str(e).splitlines()[0][:80]}")
            break
        res += [it for it in more if it["title"] not in have]
        have |= {it["title"] for it in more}
    return res


WORK24_LIST = "https://www.work24.go.kr/hr/a/a/1100/trnnCrsInf.do"
WORK24_VIEW = "https://www.work24.go.kr/hr/a/a/3100/selectTracseDetl.do"
WORK24_JS = """() => [...document.querySelectorAll('div.list[data-tracseid]')].map(d => {
  const a = d.querySelector('h3 a'), q = s => { const e = d.querySelector(s); return e ? e.innerText.replace(/\\s+/g, ' ').trim() : ''; };
  return {call: a ? a.getAttribute('onclick') : '', title: a ? a.innerText.replace(/\\s+/g, ' ').trim() : '',
    org: q('.company_title a'), kind: [...d.querySelectorAll('.hashtag_wrap .clr_blue')].map(e => e.innerText.trim()).join(', '),
    period: q('.info_area .time'), place: q('.info_area .site'), hours: q('.info_area .info a'),
    state: q('.right_btn_area > .t3_sb'), pay: q('.right_btn_area [aria-label^="할인 금액"]')};
})"""


async def open_work24(page: Page, site: dict) -> list[dict]:
    """고용24 훈련 통합검색 (국민내일배움카드·K-디지털 등). 같은 과정의 여러 회차는
    아직 모집 중인 가장 빠른 회차 하나로 묶는다."""
    now = datetime.now(KST)
    a, b = now, now + timedelta(days=180)
    params = {"dghtSe": "A", "traingMthCd": "A", "trng_prd": "A", "totamtSuptYn": "A", "srchType": "all_type",
              "keywordType": "1", "crseTracseSe": "A|훈련유형 전체", "trng_type": "A", "totTraingTime": "A", "i2": "A",
              "area": "00|전국 전체", "orderKey": "2", "orderBy": "ASC", "pageOrder": "2ASC", "currentTab": "1",
              "pageId": "2", "pageIndex": "1", "pageSize": "100", "pageRow": "100", "noTrngPay": "Y",
              "programMenuIdentification": "EBG020000510010", "action": "trnnCrsInfPost.do",
              "startDate": a.strftime("%Y%m%d"), "endDate": b.strftime("%Y%m%d"),
              "startDate_datepicker": a.strftime("%Y-%m-%d"), "endDate_datepicker": b.strftime("%Y-%m-%d")}
    best: dict[str, dict] = {}
    rows = 0
    for kw in site["work24"]:
        r = requests.get(WORK24_LIST, params={**params, "keyword": kw}, headers={"User-Agent": UA}, timeout=60)
        r.raise_for_status()
        html = re.sub(r"<script\b[^>]*>.*?</script>|<link\b[^>]*>", "", r.text, flags=re.S | re.I)
        await page.set_content(html, wait_until="domcontentloaded")
        for x in await page.evaluate(WORK24_JS):
            rows += 1
            ids = re.findall(r"'([^']*)'", x["call"] or "")
            days = re.findall(r"20\d\d-\d\d-\d\d", x["period"])
            if len(ids) < 4 or len(days) < 2 or "모집중" not in x["state"]:
                continue
            title = norm(x["title"])
            k = f"{key_of(title)}@{key_of(x['org'])}"
            # 온라인 강의는 매주 새 회차가 열리므로 한 과정으로, 대면 과정은 회차마다 새 공고로 본다
            online = "원격" in x["kind"] or "인터넷" in x["kind"]
            if not online:
                k += "#" + ids[1]
            if days[0] <= now.strftime("%Y-%m-%d"):   # 오늘 이미 개강한 회차
                continue
            last_day = (datetime.fromisoformat(days[0]) - timedelta(days=1)).strftime("%Y-%m-%d")
            if k in best and best[k]["deadline"] <= last_day:
                continue
            info = [f"📝 모집 | 모집중 · 개강 {days[0]} 전까지 신청", f"📅 교육 | {days[0]} ~ {days[1]} ({x['hours']})",
                    f"👥 유형 | {x['kind'] or '국민내일배움카드'}", f"📍 장소 | {'온라인' if online else x['place'].split('(')[0].strip()} · {x['org']}",
                    f"💰 비용 | 본인부담 {x['pay'] or '원문 확인'} (내일배움카드)"]
            best[k] = {"idx": 0, "title": title, "row": "\n".join(info), "info": info, "ckey": k, "deadline": last_day,
                       "cat": "온라인" if online else None, "org": x["org"],
                       "link": f"{WORK24_VIEW}?tracseId={quote(ids[0])}&tracseTme={quote(ids[1])}"
                               f"&crseTracseSe={quote(ids[2])}&trainstCstmrId={quote(ids[3])}"}
    if not rows:
        return []
    return list(best.values())


async def _open_one(page: Page, site: dict) -> list[dict]:
    if site.get("work24"):
        return await open_work24(page, site)
    if site.get("static"):
        r = requests.get(site["url"], headers={"User-Agent": UA}, timeout=30)
        r.raise_for_status()
        r.encoding = r.apparent_encoding if r.encoding in (None, "ISO-8859-1") else r.encoding
        # 목록 HTML만 필요하니 외부 스크립트·스타일은 빼고 넣는다 (해외 서버에서 스크립트 로딩이 멈추는 경우 방지)
        html = re.sub(r"<script\b[^>]*>.*?</script>|<link\b[^>]*>", "", r.text, flags=re.S | re.I)
        await page.set_content(html, wait_until="domcontentloaded")
    else:
        await page.goto(site["url"], wait_until="domcontentloaded", timeout=45000)
        try:
            await page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            pass
    if site.get("snapshot"):
        # 사이트 자체 스크립트가 읽기를 방해하는 경우: 다 그려진 화면을 스크립트 없이 복사해서 읽는다
        await page.wait_for_timeout(2000)
        html = re.sub(r"<script\b[^>]*>.*?</script>|<link\b[^>]*>", "", await page.content(), flags=re.S | re.I)
        await page.goto("about:blank")
        await page.set_content(html, wait_until="domcontentloaded")
    if site.get("wait_for"):
        await page.wait_for_selector(site["wait_for"], timeout=15000)
    items = await page.evaluate(LIST_JS, [site.get("item", "a"), site.get("title"), site.get("link_attr"), site.get("title_attr")])
    res, keys = [], set()
    for it in items:
        # 모음 사이트의 광고 머리말 제거 (예: '추천[마감임박] …')
        t = it["title"] = re.sub(r"^\s*(추천|AD|광고|HOT|NEW)(?:\s+|(?=[\[\(【❗!]))", "", it["title"]).strip()
        if site.get("category") == "공모전":   # '추천2027 …' 처럼 붙어 있는 경우 (【기관】 표시도 정리)
            t = it["title"] = re.sub(r"^추천(?=\S)", "", t).replace("【", "[").replace("】", "]").strip()
        if site.get("title_strip"):   # 제목에 늘 붙는 군더더기 제거
            t = it["title"] = re.sub(site["title_strip"], "", t).strip()
        if not (5 <= len(t) <= 200) or t in keys:
            continue
        keys.add(t)
        it["link"] = urljoin(site["url"], it["link"]) if it["link"] else ""
        res.append(it)
    return res


def contest_name(title: str) -> str:
    """여러 사이트에 올라온 같은 공모전을 알아보기 위한 이름: 괄호·주최·회차·흔한 말을 지운다."""
    t = re.sub(r"\[[^\]]*\]|\([^)]*\)", " ", title)
    if len(re.sub(r"\W", "", t)) < 6:   # 이름이 통째로 괄호 안에 있던 경우
        t = title
    t = re.sub(r"제\s*\d+\s*회|참가(자|팀)?|모집|안내|공고|대회|개최|접수|기간\s*연장|20\d\d년?도?", " ", t)
    return re.sub(r"[\W_]", "", t).lower()


def same_contest(a: str, b: str) -> bool:
    ya, yb = set(re.findall(r"20\d\d", a)), set(re.findall(r"20\d\d", b))
    if ya and yb and not ya & yb:   # 2026년 대회와 2027년 대회는 다른 대회
        return False
    x, y = contest_name(a), contest_name(b)
    if not x or not y:
        return False
    short, long = sorted((x, y), key=len)
    return x == y or (len(short) >= 10 and short in long) or SequenceMatcher(None, x, y).ratio() >= 0.88


TARGET_LABEL = re.compile(r"^\W*(?:\d+[.)]\s*)?((참여|응모|참가|지원|신청|모집|공모)\s*(대상|자격)|대상(?=\s*[.:：]|$))\W*(.*)$")
STUDENT_OK = re.compile(r"대학|누구나|제한\s*없|국민|일반인?|성인|만\s*1[89]\s*세|휴학|재학\s*중|학\s*[,·]?\s*석\s*[,·]?\s*박사")
STUDENT_NO = re.compile(r"초등|중학|고등|중[·・,/]\s*고|청소년|어린이|유치원|직장인|재직자|기업|교사|교원")


def student_target(text: str) -> tuple[bool | None, str]:
    """공모전 본문의 '참가 대상' 을 읽어 (대학생 참가 가능 여부, 대상 문구). 못 찾으면 (None, '')."""
    lines = [norm(l) for l in text.splitlines() if l.strip()]
    for i, l in enumerate(lines):
        m = TARGET_LABEL.match(l)
        if not m or "|" in l:
            continue
        # 라벨 옆에 값이 없으면 바로 아래 두 줄까지 본다
        for cand in [m.group(4).strip()] if m.group(4).strip() else lines[i + 1:i + 3]:
            if STUDENT_OK.search(cand):
                return True, cand[:100]
            if STUDENT_NO.search(cand):
                return False, cand[:100]
    # 올콘처럼 목록에 '대학생' '제한없음' 꼬리표만 있는 경우 (짧은 글에서만)
    if len(text) < 400:
        tags = re.findall(r"대학생|제한없음|일반인|초등학생|중학생|고등학생|청소년|어린이|직장인", text)
        if tags:
            return any(STUDENT_OK.search(t) for t in tags), ", ".join(dict.fromkeys(tags))
    return None, ""


def contest_ok(title: str) -> bool:
    return bool(re.search(CONTEST_TOPIC, title, re.I)) and not re.search(CONTEST_EXCLUDE, title, re.I)


def is_relevant(site: dict, title: str) -> bool:
    has_word = bool(re.search(CONTEST_WORDS, title, re.I))
    if site.get("category") == "공모전":
        return contest_ok(title) and (has_word or not site.get("contest_only"))
    if has_word and contest_ok(title):   # 렛유인·KSIA·대학 게시판에 올라온 공모전도 받는다
        return True
    inc = site.get("relevant", DEFAULT_RELEVANT)
    if re.search(DEFAULT_EXCLUDE, title, re.I):
        return False
    if site.get("exclude") and re.search(site["exclude"], title, re.I):   # 사이트별 추가 제외
        return False
    if (not site.get("ai_ok") and site.get("category") != "공정실습" and re.search(AI_TERMS, title)
            and not re.search(SEMI_JOB, title, re.I)):   # 반도체 직무와 관계없는 AI 강의
        return False
    return bool(re.search(inc, title, re.I))


async def get_detail(ctx, list_page: Page, site: dict, item: dict) -> tuple[str, str]:
    """(본문 텍스트, 링크) 반환."""
    if site.get("row_detail") and item["row"]:
        return item["row"], item["link"] or site["url"]
    if item["link"]:
        p = await ctx.new_page()
        try:
            await p.goto(item["link"], wait_until="domcontentloaded", timeout=40000)
            try:
                await p.wait_for_load_state("networkidle", timeout=10000)
            except Exception:
                pass
            text = await p.inner_text("body") if site.get("full_text") else await page_main_text(p)
            return text, item["link"]
        finally:
            await p.close()
    # 링크가 자바스크립트(onclick)인 게시판: 목록에서 직접 클릭해서 들어간다
    await open_list(list_page, site)
    el = list_page.locator(site.get("item", "a")).nth(item["idx"])
    async with list_page.expect_navigation(timeout=20000):
        await el.click()
    try:
        await list_page.wait_for_load_state("networkidle", timeout=10000)
    except Exception:
        pass
    return await page_main_text(list_page), list_page.url


AUTO_RULES = [   # category 가 'auto' 인 모음 사이트(링커리어 등)는 제목으로 분류
    ("온라인", r"온라인|VOD|MOOC|이러닝|e-?러닝|웨비나|비대면"),
    ("공정실습", r"공정|실습|클린룸|팹|fab|장비|소자\s*제작|패키징|웨이퍼"),
    ("부트캠프", r"부트캠프|아카데미|양성\s*과정|K-?디지털|KDT|취업\s*연계|캠퍼스|트랙|스쿨|기수|\d+\s*기"),
    ("AI교육", r"AI|인공지능|데이터|머신\s*러닝|딥\s*러닝|LLM"),
]


def category_of(site: dict, title: str, forced: str | None = None) -> str:
    if forced:
        return forced
    cat = site.get("category", "공정실습")
    if cat != "공모전" and re.search(CONTEST_WORDS, title, re.I) and contest_ok(title):
        return "공모전"
    if cat != "auto":
        return cat
    for c, rx in AUTO_RULES:
        if re.search(rx, title, re.I):
            return c
    return "부트캠프"


CAT_ICON = {"공정실습": "🔬", "부트캠프": "🏕", "AI교육": "🤖", "온라인": "💻", "공모전": "🏆"}


def fields_of(title: str, category: str, site: str = "") -> list[str]:
    """제목으로 세부 분야(전공정·후공정·설계 …)를 정한다. 여러 개일 수 있다."""
    out = [f for f, rx in FIELD_RULES if re.search(rx, title, re.I)]
    if "공정 전반" in out and ("전공정" in out or "후공정" in out):
        out.remove("공정 전반")
    if not out and category == "공정실습":
        out = ["공정 전반"]
    if not out and "IDEC" in site:
        out = ["설계"]
    return out or ["기타"]


def uses_card(site: dict, text: str) -> bool:
    """국민내일배움카드로 들을 수 있는 과정인지."""
    if site.get("card_regex"):
        return bool(re.search(site["card_regex"], norm(text)))
    return bool(site.get("card") or re.search(CARD_WORDS, text, re.I))


# ---------------------------------------------------------------- 중복 합치기
AGGREGATOR = re.compile(r"링커리어|캠퍼스픽|씽유|올콘|온오프믹스|부트텐트|요즘것들|위비티|콘테스트코리아|데브이벤트|소통24|고용24")
VARIANT = re.compile(r"전\s*공정|후\s*공정|이론|실습|초급|중급|고급|기초|심화|입문|상반기|하반기|주말|평일|재직자|"
                     r"온라인|오프라인|서울|대전|울산|경기|개요|레이아웃|검증|단기|장기")
FILLER = re.compile(r"\d+\s*(기|차|회차|기수)(?![가-힣])|제\s*\d+\s*(기|차|회)|20\d\d\s*(년도?|학년도)?|"
                    r"(교육|수강|훈련|참여|참가|신입)?(생|자)\s*(추가\s*)?모집|모집|안내|공고|신청|접수|추가|선착순|\d+명|"
                    r"무료|전액|국비(지원)?|취업\s*연계|채용\s*연계(형)?|과정|교육|프로그램|신규|함께하는|개강|\d+\s*월|상세\s*보기")


def cohort_of(title: str) -> str | None:
    m = re.search(r"(?<!\d)(\d{1,3})\s*(?:기(?![가-힣])|기\s*(?:모집|교육)|회차|차(?![가-힣]))", title)
    return m.group(1) if m else None


def course_name(title: str) -> str:
    core = re.sub(r"\[[^\]]*\]|\([^)]*\)|【[^】]*】", " ", title)
    if len(re.sub(r"\W", "", core)) < 6:
        core = title
    core = re.split(r"[｜|]", core)[0]
    return re.sub(r"[\W_]", "", FILLER.sub(" ", core)).lower()


UNIV_AI = re.compile(r"온디바이스|임베디드|피지컬|로봇|컴퓨터\s*비전|부트캠프|취업|국비|무료")


def _campaign(title: str, info: list[str]) -> str | None:
    """같은 대학이 제목만 바꿔 여러 번 올리는 AI 취업과정 광고를 하나로 묶기 위한 이름."""
    if re.search(r"반도체\s*(공정|소자|설계|장비)", title) or not re.search(AI_TERMS, title) or not UNIV_AI.search(title):
        return None
    m = re.search(r"([가-힣]{2,5}대)(?:학교)?(?![가-힣]*상|기업|회)", title) or re.search(r"([가-힣]{2,5}대)학교", " ".join(info))
    return m.group(1) if m else None


def same_post(a: dict, b: dict) -> bool:
    """두 글(title, site, category, deadline, info)이 같은 모집인지."""
    if (a["category"] == "공모전") != (b["category"] == "공모전"):
        return False
    if a["category"] == "공모전":
        return same_contest(a["title"], b["title"])
    ta, tb = a["title"], b["title"]
    agg = bool(AGGREGATOR.search(a["site"]) or AGGREGATOR.search(b["site"]))
    gap = None
    if a.get("deadline") and b.get("deadline"):
        gap = abs((datetime.fromisoformat(a["deadline"]) - datetime.fromisoformat(b["deadline"])).days)
    ca, cb = cohort_of(ta), cohort_of(tb)
    if ca and cb and ca != cb:
        return False
    brand = lambda t: {b for b in re.findall(r"(?<![A-Za-z])[A-Z]+-[A-Z]{2,}(?![a-z])", t) if not b.startswith("K-")}
    if agg and brand(ta) & brand(tb) and (gap is None or gap <= 14):   # 'S-PASS' 같은 고유 이름이 같음
        return True
    if agg:
        x, y = _campaign(ta, a.get("info") or []), _campaign(tb, b.get("info") or [])
        if x and x == y:
            return True
    for rx in (r"20\d\d", r"(\d{1,2})\s*월"):   # 연도·월이 다르면 다른 모집
        p, q = set(re.findall(rx, ta)), set(re.findall(rx, tb))
        if p and q and not p & q:
            return False
    if set(VARIANT.findall(re.sub(r"\s", "", ta))) != set(VARIANT.findall(re.sub(r"\s", "", tb))) and not agg:
        return False
    if {"전공정", "후공정"} & set(re.findall("전공정|후공정", re.sub(r"\s", "", ta))) != \
            {"전공정", "후공정"} & set(re.findall("전공정|후공정", re.sub(r"\s", "", tb))):
        return False
    x, y = course_name(ta), course_name(tb)
    if not x or not y:
        return False
    short, long = sorted((x, y), key=len)
    if a["site"] == b["site"] and "대한상의" in a["site"] and x == y and not (ca and cb):   # 기수만 빼고 다시 올린 글
        return True
    if a["site"] == b["site"] and not agg:   # 한 기관 게시판에서는 이름이 똑같고 월·기수 표시도 같을 때만
        months = lambda t: re.findall(r"\d{1,2}\s*월|\d+\s*차|\d+\s*기", t)
        return x == y and len(x) >= 6 and months(ta) == months(tb) and (gap is None or gap <= 7)
    if gap is not None and gap > 30:
        return False
    if x == y:
        return len(x) >= 5
    return agg and ((len(short) >= 9 and short in long) or
                    (len(short) >= 8 and SequenceMatcher(None, x, y).ratio() >= 0.92))


def _rank(x: dict, today: str) -> tuple:
    """대표로 남길 글: 모집 중 > 마감일 있음 > 주관기관·고용24 원문 > 먼저 본 글"""
    dl = x.get("deadline")
    agg = AGGREGATOR.search(x["site"])
    return (bool(x.get("closed")) or bool(dl and dl < today), not dl,
            1 if agg and "고용24" in x["site"] else 2 if agg else 0, x["found"])


def merge_into(keep: dict, other: dict) -> None:
    also = keep.setdefault("also", [])
    have = {keep["site"]} | {o["site"] for o in also}
    for o in [{"site": other["site"], "link": other["link"]}] + other.get("also", []):
        if o["site"] not in have:
            also.append(o)
            have.add(o["site"])
    keep["always"] = bool(keep.get("always") or other.get("always"))
    if not keep.get("deadline") and other.get("deadline"):
        for f in ("deadline", "last_date", "info"):
            keep[f] = other[f] or keep.get(f)
    if other["category"] == "온라인" and AGGREGATOR.search(keep["site"]) and keep["category"] != "공모전":
        keep["category"] = "온라인"   # 모음 사이트는 온라인 강의인지 모르고 올리는 경우가 많다
    keep["card"] = bool(keep.get("card") or other.get("card"))
    if not other.get("closed"):
        keep["found"] = min(keep["found"], other["found"])


def title_is_past(title: str, today: str) -> bool:
    """제목에 적힌 연·월이 이미 지났는지 ('2025년 6월 교육 일정', '8월 교육 안내')."""
    y, mth = int(today[:4]), int(today[5:7])
    years = [int(v) for v in re.findall(r"(20\d\d)", title)]
    months = [int(v) for v in re.findall(r"(?<!\d)(\d{1,2})\s*월", title) if 1 <= int(v) <= 12]
    if years and max(years) < y:
        return True
    if not months:
        return False
    if years:
        return max(years) == y and max(months) < mth
    return all((m - mth) % 12 > 4 for m in months)   # 연도가 없으면 앞으로 넉 달 안의 달만 '예정'


def merge_duplicates(arc: dict, today: str) -> int:
    kept: list[dict] = []
    for x in sorted(arc["items"], key=lambda x: _rank(x, today)):
        twin = next((k for k in kept if same_post(k, x)), None)
        if twin:
            merge_into(twin, x)
        else:
            kept.append(x)
    # 같은 과정의 새 기수가 올라와 있으면, 마감일을 모르는 이전 기수 글은 마감으로 본다
    newest: dict[str, int] = {}
    for x in kept:
        c = cohort_of(x["title"])
        if c and x["category"] != "공모전":
            nm = course_name(x["title"])
            newest[nm] = max(newest.get(nm, 0), int(c))
    for x in kept:
        c = cohort_of(x["title"])
        if c and not x.get("deadline") and x["category"] != "공모전" and int(c) < newest.get(course_name(x["title"]), 0):
            x["closed"] = True
        if not x.get("deadline") and title_is_past(x["title"], today):
            x["closed"] = True
    n = len(arc["items"]) - len(kept)
    arc["items"] = kept
    return n


def format_msg(site: dict, title: str, info: list[str], forced: str | None = None, card: bool = False) -> str:
    cat = category_of(site, title, forced)
    tags = [f for f in fields_of(title, cat, site["name"]) if f != "기타"] + (["💳내일배움카드"] if card else [])
    lines = [f"{CAT_ICON.get(cat, '🔔')} [{cat}] {site['name']} · 새 공고", f"📌 {title}"]
    if tags:
        lines.append("🏷 " + " · ".join(tags))
    if info:
        lines.append("")
        lines += info
    else:
        lines.append("(본문에서 일정을 찾지 못했어요. 링크에서 확인하세요)")
    return "\n".join(lines)


# ---------------------------------------------------------------- 메인
async def run(args) -> None:
    state = load_state()
    arc = load_archive()
    cat_of = {x["name"]: x.get("category", "공정실습") for x in SITES}
    for x in arc["items"]:
        x.setdefault("category", cat_of.get(x["site"], "공정실습"))
        x["card"] = bool(x.get("card") or uses_card({}, " ".join([x["title"]] + (x.get("info") or []))))
    arc_keys = {(x["site"], x["key"]) for x in arc["items"]}
    site_status = []
    only = [o.strip() for o in (args.only or "").split(",") if o.strip()]
    sites = [s for s in SITES if not only or any(o.lower() in s["name"].lower() or o == s.get("category") for o in only)]
    total_new = 0
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        ctx = await browser.new_context(user_agent=UA, locale="ko-KR", ignore_https_errors=True)
        page = await ctx.new_page()
        for site in sites:
            name = site["name"]
            try:
                items = await open_list(page, site)
                if not items:
                    title = (await page.title())[:60]
                    raise RuntimeError(f"목록에서 글을 하나도 찾지 못함 (사이트 구조 변경 또는 접속 차단 가능) "
                                       f"[페이지 제목: {title} / 주소: {page.url[:80]}]")
            except Exception as e:
                n = state["fail"].get(name, 0) + 1
                state["fail"][name] = n
                print(f"✗ {name}: 실패 {n}회 - {str(e).splitlines()[0][:150]}")
                site_status.append({"name": name, "url": site["url"], "ok": False,
                                    "category": site.get("category", "공정실습")})
                if n == FAIL_ALERT_AFTER:
                    send(f"⚠ [{name}] {n}회 연속 확인 실패\n사이트 주소/구조가 바뀌었을 수 있어요.\n{e}"[:500],
                         site["url"], args.dry_run)
                continue
            state["fail"][name] = 0
            site_status.append({"name": name, "url": site["url"], "ok": True,
                                "category": site.get("category", "공정실습")})
            # 제목에 [마감] 등이 붙으면 앱에서 마감으로 표시
            for it in items:
                if CLOSED_RE.search(it["title"]) or (site.get("row_detail") and CARD_CLOSED_RE.search(it.get("row") or "")):
                    for a in arc["items"]:
                        if a["site"] == name and a["key"] == key_of(it["title"]):
                            a["closed"] = True

            if site.get("cohort"):
                # 같은 강의가 기수마다 같은 제목으로 다시 열리므로 '제목#모집마감' 을 키로 쓴다
                for it in items:
                    if not is_relevant(site, it["title"]):
                        continue
                    try:
                        text, link = await get_detail(ctx, page, site, it)
                        info = extract_info(text)
                        dl = guess_deadline(it["title"], info, datetime.now(KST))
                        it["ckey"] = key_of(it["title"]) + ("#" + dl if dl else "")
                        it["pre"] = (text, link, info)
                    except Exception as e:
                        print("   상세페이지 읽기 실패:", it["title"], "-", str(e).splitlines()[0][:100])
            kf = lambda it: it.get("ckey") or key_of(it["title"])

            # 매주 새 회차가 열리는 과정: 앱에 있는 카드의 모집일정을 최신 회차로 갱신 (알림은 보내지 않음)
            if site.get("work24") or site.get("refresh"):
                today = datetime.now(KST).strftime("%Y-%m-%d")
                byk = {a["key"]: a for a in arc["items"] if a["site"] == name}
                left = 15
                for it in items:
                    a = byk.get(kf(it))
                    if not a or not is_relevant(site, it["title"]):
                        continue
                    if it.get("deadline"):
                        a.update(info=it["info"], link=it["link"], deadline=it["deadline"], last_date=it["deadline"], closed=False)
                    elif a.get("deadline") and a["deadline"] < today and left:
                        left -= 1
                        try:
                            text, link = await get_detail(ctx, page, site, it)
                            info = extract_info(text)
                            dl = site_deadline(site, it["title"], info, text, datetime.now(KST))
                            if dl and dl >= today:
                                a.update(info=info, deadline=dl, last_date=guess_last_date(info, datetime.now(KST)), closed=False)
                        except Exception as e:
                            print("   일정 갱신 실패:", it["title"][:40], "-", str(e).splitlines()[0][:80])

            first_time = name not in state["seen"]
            seen = set(state["seen"].get(name, []))
            new = [it for it in items if kf(it) not in seen]
            relevant = [it for it in new if is_relevant(site, it["title"])]
            print(f"✓ {name}: 글 {len(items)}개, 새 글 {len(new)}개, 관련 {len(relevant)}개"
                  + (" (첫 실행: 기준만 저장)" if first_time and not args.notify_existing else ""))

            notify = not first_time or args.notify_existing
            # 알림 대상(새 글) + 앱에 아직 없는 관련 글(첫 실행 때 기존 글 채우기)
            # 새 관련 글 + (사이트 첫 실행이면) 앱에 아직 없는 기존 관련 글
            todo = [it for it in items if is_relevant(site, it["title"]) and (
                it in relevant or (first_time and (name, kf(it)) not in arc_keys))]
            # 상세페이지는 5개씩 동시에 미리 읽는다
            gate = asyncio.Semaphore(5)

            async def prefetch(it):
                async with gate:
                    try:
                        text, link = await get_detail(ctx, page, site, it)
                        it["pre"] = (text, link, extract_info(text))
                    except Exception:
                        pass   # 아래에서 한 번 더 시도한다
            await asyncio.gather(*[prefetch(it) for it in todo
                                   if it["link"] and not it.get("pre") and not it.get("info") and not site.get("row_detail")])
            for it in todo:
                try:
                    if it.get("info"):   # 고용24: 목록에 모든 정보가 있음
                        text, link, info = it["row"], it["link"], it["info"]
                    elif it.get("pre"):
                        text, link, info = it["pre"]
                    else:
                        try:
                            text, link = await get_detail(ctx, page, site, it)
                        except Exception:
                            if not it["link"]:
                                raise
                            text, link = await get_detail(ctx, page, site, it)   # 탭이 죽는 등 일시 오류는 한 번 더
                        info = extract_info(text)
                except Exception as e:
                    print("   상세페이지 읽기 실패:", it["title"], "-", str(e).splitlines()[0][:100])
                    text, info, link = "", [], it["link"] or site["url"]
                k = kf(it)
                cat = category_of(site, it["title"], it.get("cat"))
                contest = cat == "공모전"
                if site.get("category") == "auto" and not contest and re.search(r"온라인[^\n]{0,20}진행되는", norm(text)[:8000]):
                    cat = it["cat"] = "온라인"
                card = uses_card(site, it["title"] + " " + (text or "")[:6000]) and not contest
                if contest:   # 대학생이 참가할 수 있는 공모전만
                    skip = state.setdefault("contest_skip", [])
                    if any(same_contest(x, it["title"]) for x in skip):
                        continue   # 다른 사이트에서 이미 '대학생 불가' 로 확인됨
                    ok, target = student_target(text)
                    if ok is False:
                        print(f"   대학생 대상 아님: {it['title'][:40]} ({target[:40]})")
                        skip.append(it["title"])
                        del skip[:-300]
                        continue
                    info = [l for l in info if not l.startswith("👥")]
                    info.append("👥 대상 | " + (target or "원문에서 확인 필요"))
                for label, rx in site.get("extra", {}).items():
                    got = re.search(rx, norm(text))
                    if got and not any(l.startswith(label[0]) for l in info):
                        info.append(f"{label} | {got.group(1)}")
                baseline_only = first_time and not args.notify_existing
                if (name, k) not in arc_keys:
                    now = datetime.now(KST)
                    dl = it.get("deadline") or site_deadline(site, it["title"], info, text, now)
                    # 상시 과정: 본문의 다른 날짜(후기·안내문)는 일정이 아니므로 지운다
                    always = bool(site.get("always") and (not dl or dl < now.strftime("%Y-%m-%d"))
                                  and re.search(site["always"], norm(text)))
                    if always:
                        dl = None
                        info = ["📝 모집 | 상시 모집 (언제든 신청 가능)"] + [
                            f"{label} | {got.group(1)}" for label, rx in site.get("extra", {}).items()
                            if (got := re.search(rx, norm(text)))]
                    last = guess_last_date(info, now)
                    today = now.strftime("%Y-%m-%d")
                    post = {
                        "site": name, "category": cat, "key": k, "title": it["title"], "link": link, "info": info,
                        "found": now.strftime("%Y-%m-%d %H:%M"), "deadline": dl, "last_date": last, "card": card, "always": always,
                        # 카드/표 형태 목록에 '모집마감'·'Closed' 배지가 붙어 있으면 마감으로
                        "closed": bool(site.get("row_detail") and CARD_CLOSED_RE.search(text or "")),
                    }
                    # 다른 곳에서 이미 본 모집: 알림·카드는 생략하고 '다른 출처'와 빠진 마감일만 채운다.
                    # 단, 이미 끝난 지난 모집과 이름이 같은 새 모집은 새 공고로 본다
                    dup = next((a for a in arc["items"] if (a["site"], a["key"]) != (name, k) and same_post(a, post)
                                and not ((a.get("closed") or (a.get("deadline") or "9999") < today) and dl and dl >= today)),
                               None)
                    if dup:
                        merge_into(dup, post)
                        arc_keys.add((name, k))
                        print(f"   중복 생략: {it['title'][:40]} (= {dup['site']})")
                        continue
                    # 처음 등록하는 사이트의 기존 글은 아직 모집 중이거나 앞으로 일정이 있는 것만 앱에 넣는다
                    if baseline_only and not (always or
                            (dl and dl >= today) or (not dl and last and last >= today)):
                        arc_keys.add((name, k))
                        continue
                    arc["items"].append(post)
                    arc_keys.add((name, k))
                if it in relevant and notify:
                    send(format_msg(site, it["title"], info, it.get("cat"), card), link, args.dry_run)
                    total_new += 1

            cur = [kf(it) for it in items]
            merged = cur + [k for k in state["seen"].get(name, []) if k not in set(cur)]
            state["seen"][name] = merged[:MAX_SEEN_PER_SITE]
        await browser.close()

    state["last_run"] = datetime.now(KST).strftime("%Y-%m-%d %H:%M")
    if not args.dry_run:
        save_state(state)
        n = merge_duplicates(arc, state["last_run"][:10])
        if n:
            print(f"중복 카드 {n}개 합침")
        for x in arc["items"]:
            x["fields"] = fields_of(x["title"], x["category"], x["site"])
        arc["updated"] = state["last_run"]
        arc["sites"] = site_status if not args.only else arc.get("sites", site_status)
        save_archive(arc)
    print(f"완료: 알림 {total_new}건 ({state['last_run']} KST)")


def main() -> None:
    load_dotenv()
    ap = argparse.ArgumentParser(description="반도체 공정실습 모집공고 알림봇")
    ap.add_argument("--dry-run", action="store_true", help="알림/저장 없이 화면 출력만")
    ap.add_argument("--notify-existing", action="store_true", help="처음 보는 사이트의 기존 관련 글도 알림")
    ap.add_argument("--test", action="store_true", help="테스트 알림 1개 전송")
    ap.add_argument("--only", help="이름에 이 글자가 들어간 사이트(또는 이 분류)만 실행")
    args = ap.parse_args()
    if args.test:
        send("✅ 반도체 공정실습 알림봇 테스트\n알림이 정상적으로 도착했어요!", "https://www.sptakorea.com/")
        return
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
