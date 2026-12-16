"""감시할 사이트 목록.

각 항목 설명
- name      : 알림에 표시될 기관 이름
- category  : 분류 (공정실습 / AI교육 / 부트캠프 / 온라인). 앱의 분류 탭과 알림 머리말에 쓰임
- url       : 공지/모집 목록 페이지 주소
- item      : 목록에서 '글 하나'를 가리키는 CSS 선택자 (기본값 "a")
- title     : item 안에서 제목만 뽑을 선택자 (없으면 item 전체 글자)
- link_attr : 링크가 href 가 아닌 다른 속성에 있을 때 (예: SEMI 의 about)
- row_detail: True 면 상세페이지 대신 목록의 그 줄(표의 행) 내용을 그대로 상세정보로 사용
- relevant  : 이 정규식에 맞는 제목만 알림 (없으면 DEFAULT_RELEVANT 사용)
- wait_for  : 페이지가 자바스크립트로 그려질 때 기다릴 선택자

새 사이트를 추가하려면 아래 리스트에 dict 하나만 더 넣으면 됩니다.
"""

# 반도체 공정실습/교육 모집으로 볼 만한 제목
DEFAULT_RELEVANT = (
    r"반도체|공정|실습|클린룸|팹|fab|웨이퍼|패키징|소자|나노|"
    r"교육생|수강생|훈련생|교육\s*(과정|신청|모집|안내|일정|프로그램)|과정.*모집|모집.*과정|"
    r"아카데미|부트캠프|양성|hands[- ]?on|spt"
)

# 이런 제목은 모집공고가 아니므로 무시
DEFAULT_EXCLUDE = (
    r"수료증|선발\s*결과|합격자|결과\s*(안내|발표|공지)|입찰|채용|기숙사|서약서|설문|"
    r"고장|수리|정상화|shut\s*down|정전|공사|출입\s*금지|사용\s*불가|뉴스레터|보도자료|"
    r"수요\s*(및|조사)|활용도\s*조사|약관|개인정보|faq|q&a|로그인|회원가입|"
    r"현금영수증|강사|기고|칼럼|인터뷰|보류|입주|참가기업|기업\s*모집|과제|경진대회|공모전|"
    r"진행중인 교육이 없습니다|게시물이 없습니다|"
    r"마감|모집\s*완료|접수\s*완료|종료"
)

# 제목 앞뒤에 붙었다 떨어졌다 하는 상태표시. 같은 글인지 비교할 때는 지우고 비교한다
# (예: '[마감]2026년 12월 장비교육' 과 '2026년 12월 장비교육' 은 같은 글)
STATUS_MARKS = (
    r"[\[\(【<]\s*(마감|모집\s*완료|모집\s*마감|접수\s*마감|모집중|접수중|진행중|종료|new|hot|공지|수정)\s*[\]\)】>]|^\s*(new|hot)\b|[■□●◆★☆📣🔥]"
)

# 교육 전문 기관은 거의 모든 글이 관련 있으므로 조건을 넓게
TRAINING_RELEVANT = r".{6,}"

CATEGORIES = ["공정실습", "부트캠프", "AI교육", "온라인"]

SITES = [
    # ---------------- 사용자가 지정한 곳 ----------------
    {
        "name": "렛유인 공지",
        "category": "공정실습",
        "url": "https://www.letuin.com/support/Notice/list",
        "item": "a[href*='Notice/view']",
    },
    {
        "name": "렛유인 국비교육(내일도)",
        "category": "공정실습",
        "url": "https://naeildo-letuinedu.com/",
        "item": "a[href*='NtcView']",
    },
    {
        "name": "서울대 반도체공동연구소 공지",
        "category": "공정실습",
        "url": "https://isrc.snu.ac.kr/hm/board/notice/list",
        "item": ".request_list a.text_ellipsis",
        "wait_for": ".request_list a.text_ellipsis",
        # 연구소 이름에 '반도체'가 들어가 시설공지까지 걸리므로 교육 관련 단어로만
        "relevant": r"교육|실습|강좌|과정|교육생|수강생|아카데미",
    },
    {
        "name": "KSTI 한국반도체교육원",
        "category": "공정실습",
        "url": "https://ksti.co.kr/notice",
        "item": "a[href*='/notice/']",
        "relevant": TRAINING_RELEVANT,
    },
    {
        # semi.org 는 해외 서버(GitHub)에서 봇 확인 화면으로 막혀서,
        # SEMI Korea 의 교육 등록 사이트를 대신 본다 (차수별 사전등록기간이 바로 나옴)
        "name": "SEMI 코리아 교육(공정실습 등)",
        "category": "공정실습",
        "url": "https://semikrprogram.com/",
        "item": "li.height_li",
        "title": ".pr_big_title",
        "row_detail": True,
        "relevant": r"교육|실습|tutorial|hands",
    },
    {
        "name": "SPTA 반도체공정기술교육원",
        "category": "공정실습",
        "url": "https://www.sptakorea.com/",
        "item": "a[href*='/post/']",
        "static": True,   # 브라우저로 열면 글 목록이 늦게 그려져서, 원본 HTML 을 읽는다
        "relevant": TRAINING_RELEVANT,
    },
    {
        "name": "나노종합기술원(나종기) 교육일정",
        "category": "공정실습",
        "url": "https://www.nnfc.re.kr/prog/edu/kor/sub01_03_04_02/list_year.do",
        "item": "table tbody tr",
        "title": "td",
        "row_detail": True,
        "relevant": TRAINING_RELEVANT,
    },
    {
        "name": "KSIA 한국반도체산업협회 공지",
        "category": "공정실습",
        "url": "https://www.ksia.or.kr/bbs/board.php?bo_table=notice",
        "item": "a[href*='wr_id']",
        "relevant": r"교육|실습|아카데미|과정|부트캠프|양성",
    },
    {
        "name": "KSIA 반도체아카데미 공지",
        "category": "공정실습",
        "url": "https://academy.ksia.or.kr/insights/notice",
        "item": "a[href*='/insights/notice/']",
    },
    {
        "name": "수원대 취업공지(반도체공정교육)",
        "category": "공정실습",
        "url": "https://www.suwon.ac.kr/index.html?menuno=677",
        "item": ".subject a",
        "relevant": r"반도체|공정|클린룸|팹|fab",
    },
    # ---------------- 추가로 찾은 곳 ----------------
    {
        "name": "한국나노기술원(KANC) 교육",
        "category": "공정실습",
        "url": "https://css.kanc.re.kr/cgnb02/snb05.do",
        "item": "a[href*='mode=view']",
        "relevant": TRAINING_RELEVANT,
    },
]
