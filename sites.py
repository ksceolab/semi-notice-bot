"""감시할 사이트 목록.

각 항목 설명
- name      : 알림에 표시될 기관 이름
- category  : 분류 (공정실습 / AI교육 / 부트캠프 / 온라인 / 공모전). 앱의 분류 탭과 알림 머리말에 쓰임
- url       : 공지/모집 목록 페이지 주소
- item      : 목록에서 '글 하나'를 가리키는 CSS 선택자 (기본값 "a")
- title     : item 안에서 제목만 뽑을 선택자 (없으면 item 전체 글자)
- link_attr : 링크가 href 가 아닌 다른 속성에 있을 때 (예: SEMI 의 about)
- row_detail: True 면 상세페이지 대신 목록의 그 줄(표의 행) 내용을 그대로 상세정보로 사용
- relevant  : 이 정규식에 맞는 제목만 알림 (없으면 DEFAULT_RELEVANT 사용)
- wait_for  : 페이지가 자바스크립트로 그려질 때 기다릴 선택자
- static    : True 면 브라우저 대신 HTML 만 받아서 읽음 (빠름)
- snapshot  : True 면 화면을 다 그린 뒤 스크립트를 뺀 사본으로 읽음
- pages     : 목록 2쪽, 3쪽… 주소 리스트 (글이 많은 사이트용)
- contest_only: True 면 제목에 공모전·경진대회 같은 말이 있는 글만 (정부부처 공지처럼 다른 글이 섞인 게시판)
- title_attr: 제목이 글자가 아니라 속성(aria-label 등)에 있을 때 그 속성 이름
- title_strip: 제목에서 지울 정규식
- card      : True 면 국민내일배움카드로 듣는 과정
- card_regex: 본문이 이 정규식에 맞을 때만 내일배움카드 과정으로 표시 (메뉴에 늘 '내일배움카드' 가 있는 사이트용)
- always    : 마감일이 없고 본문이 이 정규식에 맞으면 '상시 모집' 으로 표시
- extra     : {표시 이름: 정규식} 본문에서 추가로 뽑을 정보
- full_text : True 면 상세페이지의 본문 칸이 아니라 화면 전체 글자를 읽음
- refresh   : True 면 같은 과정이 계속 다시 열리는 곳. 마감일이 지나면 새 회차 일정으로 갱신
- work24    : 고용24 훈련 검색어 리스트 (고용24 전용)
- deadline_regex: 모집 마감일을 자동으로 못 찾는 사이트용. 첫 번째 괄호 그룹이 마감 날짜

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
    r"수료증|선발\s*결과|합격자|결과\s*(안내|발표|공지)|입찰|채용(?!\s*연계)|기숙사|서약서|설문|"
    r"고장|수리|정상화|shut\s*down|정전|공사|출입\s*금지|사용\s*불가|뉴스레터|보도자료|"
    r"수요\s*(및|조사)|활용도\s*조사|약관|개인정보|faq|q&a|로그인|회원가입|"
    r"현금영수증|강사|기고|칼럼|인터뷰|보류|입주|참가기업|기업\s*모집|과제|경진대회|공모전|"
    r"진행중인 교육이 없습니다|게시물이 없습니다|"
    r"선발\s*(학생|결과|자|팀)|합격자|최종\s*결과|결과\s*(안내|발표)|수상|"
    r"마케팅|콘텐츠\s*제작|무역|물류|회계|세무|영상\s*편집|쇼핑몰|뷰티|요리|부동산|"
    r"데이터\s*센터|건축|용접|금형|CNC|^(?!.*반도체).*(CATIA|카티아)|"
    r"마감(?!\s*임박)|모집\s*완료|접수\s*완료|종료"
)

# 제목 앞뒤에 붙었다 떨어졌다 하는 상태표시. 같은 글인지 비교할 때는 지우고 비교한다
# (예: '[마감]2026년 12월 장비교육' 과 '2026년 12월 장비교육' 은 같은 글)
STATUS_MARKS = (
    r"[\[\(【<]\s*(마감|모집\s*완료|모집\s*마감|접수\s*마감|모집중|접수중|진행중|종료|new|hot|공지|수정|마감\s*임박|추천|광고|hot|best)\s*[\]\)】>]|^\s*(new|hot)\b|[■□●◆★☆📣🔥]"
)

# 교육 전문 기관은 거의 모든 글이 관련 있으므로 조건을 넓게
TRAINING_RELEVANT = r".{6,}"

CATEGORIES = ["공정실습", "부트캠프", "AI교육", "온라인", "공모전"]

# ---- 공모전: 과학·AI·데이터·반도체 관련만 ----
# 어느 사이트든 제목에 이 말이 있으면 공모전으로 분류
CONTEST_WORDS = r"공모전|경진\s*대회|경연\s*대회|해커톤|hackathon|챌린지|challenge|콘테스트|설계\s*대전|아이디어\s*공모"
CONTEST_TOPIC = (
    r"반도체|NPU|SoC|팹리스|나노|소재|회로|전자|임베디드|로봇|로보틱스|robot|디스플레이|배터리|이차\s*전지|"
    r"(?<![A-Za-z])AI(?![a-z])|인공지능|머신\s*러닝|딥\s*러닝|LLM|에이전트|알고리즘|데이터|(?<![A-Za-z])SW(?![A-Za-z])|소프트웨어|ICT|IoT|양자|"
    r"과학|공학|기술|R&D|이공계|발명|특허|에너지|스마트\s*(그리드|팩토리|제조)|제조|모빌리티|자율\s*주행|우주|항공|바이오|해커톤|hackathon"
)
CONTEST_EXCLUDE = (
    r"영상|숏폼|쇼츠|UCC|포스터|웹툰|만화|캐릭터|디자인|이미지|필름|영화|사진|그림|미술|음악|음원|노래|작곡|콩쿠르|"
    r"수기|글짓기|글쓰기|독후감|문학|스토리|에세이|슬로건|네이밍|명칭|문구|표어|게임|e-?스포츠|댄스|맛|요리|레시피|패션|뷰티|"
    r"마케팅|광고|홍보|콘텐츠|어워[즈드]|관광|부동산|보험|모의\s*재판|"
    r"건축|인문|초등|중학|고등학|중[·・]고|청소년|어린이|올림피아드|"
    r"결과|발표|수상|시상|선정|심사|성료|개최\s*소식|과제|지원\s*사업|참여\s*기업|이용\s*신청|평가\s*위원|입찰|용역|"
    r"교육생|훈련생|(제작|양성)\s*과정|기초\s*교육|캠퍼스|부트캠프|영재|박람회|페스티벌|music|video|동아리|서포터즈|마감(?!\s*임박)|종료"
)

# AI 교육은 반도체 직무에 도움되는 것만: 제목에 AI 관련 말이 있으면 SEMI_JOB 말도 있어야 통과
# (DBA·창업·보안·마케팅용 AI 같은 일반 AI 강의는 걸러짐). 사이트에 "ai_ok": True 를 주면 예외
AI_TERMS = r"(?<![A-Za-z])A[Ii](?![a-z])|인공지능|머신\s*러닝|딥\s*러닝|LLM|생성형|에이전트|데이터\s*(분석|사이언스|엔지니어)|파이썬|Python"
SEMI_JOB = (
    r"반도체|공정|소자|회로|설계|SoC|칩|팹|FAB|웨이퍼|장비|설비|패키징|수율|품질|불량|제조|"
    r"스마트\s*팩토리|임베디드|온디바이스|피지컬|NPU|FPGA|Verilog|하드웨어|로봇|머신\s*비전|비전\s*검사|"
    r"MES|PLC|전자|디스플레이|이차\s*전지|배터리"
)

# 국민내일배움카드로 듣는 과정이라는 표시
CARD_WORDS = r"내일\s*배움\s*카드|내배카|K-?\s*디지털\s*(트레이닝|기초)|K-?Digital|(?<![A-Za-z])KDT(?![A-Za-z])|(?<![A-Za-z])KDC(?![A-Za-z])|국비"

# 세부 분야. 제목에 맞는 것이 모두 붙는다
FIELD_RULES = [
    ("전공정", r"전\s*공정|포토|photo|노광|리소|litho|식각|에칭|etch|증착|박막|depo|(?<![A-Za-z])(CVD|PVD|ALD|CMP)(?![A-Za-z])|확산|산화|이온\s*주입|세정|에피|웨이퍼|구조\s*형성|단위\s*공정|MOSCAP"),
    ("후공정", r"후\s*공정|패키지|패키징|packag|pacakage|(?<![A-Za-z])PKG|assembly|어셈블리|본딩|bonding|(?<![A-Za-z])(TSV|HBM|EDS)(?![A-Za-z])|몰딩|반도체\s*테스트|테스트\s*(기술|엔지니어)|메모리\s*테스트"),
    ("공정 전반", r"8대\s*공정|공정\s*(실습|기술|교육|엔지니어|실무|장비|체험|개론|이론|품질|기초|/)|제조\s*공정|핵심\s*공정|공정기술|클린룸|오픈팹|(?<![A-Za-z])FAB"),
    ("설계", r"회로|설계|RTL|Verilog|(?<![A-Za-z])(SoC|FPGA|ASIC|IC|ADC|CDR|CMOS|RFIC|GPU|NPU|RISC|EDA|UVM|VLSI|SerDes)(?![A-Za-z])|Cadence|Synopsys|layout|팹리스|집적회로|아날로그|가속기|신호|transceiver"),
    ("소자·재료", r"소자|전력\s*반도체|파워\s*반도체|GaN|SiC(?![A-Za-z])|HEMT|MOSFET|(?<![A-Za-z])(MOS|BJT|PN|DRAM|NAND)(?![A-Za-z])|메모리|나노|소재|재료|양자"),
    ("장비·설비", r"장비|설비|(?<![A-Za-z])(PLC|HMI)(?![A-Za-z])|공장\s*자동화|유지\s*보수|진공|플라즈마|CATIA|카티아|기구\s*설계"),
    ("계측·품질", r"계측|검사|측정|품질|수율|불량|신뢰성|결함|분석\s*장비|(?<![A-Za-z])MI(?![A-Za-z])"),
    ("AI·데이터", r"(?<![A-Za-z])AI(?![a-z])|인공지능|데이터|(?<![A-Za-z])data(?![A-Za-z])|머신\s*러닝|딥\s*러닝|spotfire|파이썬|python|LLM|알고리즘"),
    ("임베디드·로봇", r"임베디드|embedded|온디바이스|펌웨어|피지컬|로봇|드론|자율\s*주행|Cortex|RTOS|메이커"),
]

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
        "ai_ok": True,   # 반도체 전문 기관: AI 강의도 반도체 관련
        "category": "공정실습",
        "url": "https://www.ksia.or.kr/bbs/board.php?bo_table=notice",
        "item": "a[href*='wr_id']",
        "relevant": r"교육|실습|아카데미|과정|부트캠프|양성",
    },
    {
        "name": "KSIA 반도체아카데미 공지",
        "ai_ok": True,   # 반도체 전문 기관: AI 강의도 반도체 관련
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
    # ---------------- 공정실습 (추가 조사) ----------------
    {
        "name": "KSIA 반도체아카데미 오프라인 강의",
        "ai_ok": True,   # 반도체 전문 기관: AI 강의도 반도체 관련
        "category": "공정실습",
        "url": "https://academy.ksia.or.kr/lecture/offline",
        "item": "ul.lecture-list > li",
        "title": "h4",
        "row_detail": True,
        "wait_for": "ul.lecture-list > li h4",
        "relevant": '공정|실습|장비|클린룸|팹|fab|후공정|패키징|소자|8대',
        "deadline_regex": '신청기간\\s*:\\s*[\\d.]+\\s*~\\s*(\\d{4}\\.\\d{1,2}\\.\\d{1,2})',
    },
    {
        "name": "POSTECH 환동해 글로컬 연합 아카데미(나노융합기술원 실습) 교육신청",
        "category": "공정실습",
        "url": "https://popens.postech.ac.kr/contents/03_apply/sub01.html",
        "item": ".training-app-list .item",
        "title": "h2",
        "row_detail": True,
        "relevant": '반도체',
    },
    {
        "name": "차세대융합기술연구원(융기원) 공지사항",
        "category": "공정실습",
        "url": "https://aict.snu.ac.kr/bbs/BBSMSTR_000000000001/list.do",
        "item": "button.board__link",
        "title": ".board__subject-text",
        "relevant": '반도체.*(교육|실습|과정|양성|교육생)|G-?SPEC|공정|클린룸|팹',
    },
    {
        "name": "용인시산업진흥원 사업공지",
        "category": "공정실습",
        "url": "https://ypa.or.kr/information/businessnotice/",
        "item": "a[href*='mod=document']",
        "relevant": '반도체.*(교육|실습|과정|양성|교육생)|공정.*실습|클린룸',
    },
    {
        "name": "평택산업진흥원 공지사항(미래기술학교)",
        "category": "공정실습",
        "url": "https://www.pipabiz.or.kr/web/contents/notice.do",
        "item": "li.tr",
        "title": ".board_tit",
        "row_detail": True,
        "static": True,
        "relevant": '반도체.*(교육|실습|과정|양성|교육생)|미래기술학교|클린룸',
    },
    {
        "name": "충북테크노파크 사업공고",
        "category": "공정실습",
        "url": "https://www.cbtp.or.kr/bbs/list.do?key=2608180019",
        "item": "a[href*='bbs/view.do']",
        "relevant": '반도체.*(교육|실습|양성|과정|교육생)|후공정|패키징|클린룸|(공정|장비).*교육|실무교육',
    },
    {
        "name": "한경국립대 산학협력단 공지",
        "category": "공정실습",
        "url": "https://www.hknu.ac.kr/bbs/sanhak/350/artclList.do",
        "item": "a[href*='artclView']",
        "relevant": '반도체.*(교육|실습|모집|과정)|미래기술학교|클린룸',
    },
    {
        "name": "한경국립대 취업·외부프로그램 공지",
        "category": "공정실습",
        "url": "https://www.hknu.ac.kr/bbs/kor/597/artclList.do",
        "item": "a[href*='artclView']",
        "relevant": '반도체.*(공정|장비|실습|클린룸)|클린룸|미래기술학교',
    },
    {
        "name": "링커리어 검색(반도체 공정)",
        "category": "auto",
        "url": "https://linkareer.com/search?q=%EB%B0%98%EB%8F%84%EC%B2%B4%20%EA%B3%B5%EC%A0%95&tab=activity",
        "item": "a[href^='/activity/']",
        "relevant": '(반도체|공정).*(실습|양성\\s*과정|교육생|아카데미|교육\\s*과정|부트캠프)|클린룸',
    },
    # ---------------- 부트캠프 · AI교육 (aggregator 는 category=auto: 제목으로 자동 분류) ----------------
    {
        "name": "IDEC 반도체설계교육센터 공지",
        "ai_ok": True,   # 반도체 전문 기관: AI 강의도 반도체 관련
        "category": "부트캠프",
        "url": "https://www.idec.or.kr/edu/notice/list",
        "item": "td.left a[href*='notice/view']",
        "relevant": '교육생|수강생|훈련생|양성|부트캠프|아카데미|강좌|교육\\s*(과정|신청|모집|안내|일정)|과정.*모집|모집.*과정',
    },
    {
        "name": "대한상의 서울기술교육센터 취업연계과정(팹리스·반도체)",
        "category": "부트캠프",
        "url": "https://www.kccistc.net/education/professionalSkillEduList.do?rootMenuId=3916&menuId=3922&mojip_cd=111001",
        "item": "tr:has(td.title)",
        "title": "td.title",
        "row_detail": True,
        "relevant": '.{6,}',
    },
    {
        "name": "대한상의 경기인력개발원 취업연계과정",
        "category": "부트캠프",
        "url": "https://kg.korchamhrd.net/education/professionalSkillEduList.do?rootMenuId=3416&menuId=3422&mojip_cd=111001",
        "item": "tr:has(td.title)",
        "title": "td.title",
        "row_detail": True,
        "relevant": '반도체|팹리스|AI|인공지능|SW|소프트웨어|임베디드|데이터|설계',
    },
    {
        "name": "한경국립대 반도체 부트캠프 공지",
        "category": "부트캠프",
        "url": "https://www.hknu.ac.kr/bbs/bootcamp/721/artclList.do",
        "item": "td.td-subject a",
        "relevant": '부트캠프|교육생|참여\\s*학생|교육\\s*(과정|신청|모집)|과정.*모집|실습',
    },
    {
        "name": "SSAFY 삼성청년SW·AI아카데미 공지",
        "category": "부트캠프",
        "url": "https://www.ssafy.com/ksp/servlet/swp.main.controller.SwpIntroServlet",
        "item": "a[href*='fnGoNotice']",
        "relevant": '모집|선발|교육생|기수|설명회|지원',
    },
    {
        "name": "KT 에이블스쿨 공지",
        "category": "부트캠프",
        "url": "https://aivle.kt.co.kr/home/brd/bbs/listAtclMain?mcd=HM00803000&bbsCd=NOTICE",
        "item": "div.td.subject a",
        "relevant": '모집|선발|교육생|설명회|지원',
    },
    {
        "name": "LG Aimers 공지",
        "category": "AI교육",
        "url": "https://lgaimers.ai/",
        "item": "li.swiper-slide:not(.swiper-slide-duplicate) a.notice_detail_btn",
        "row_detail": True,
        "relevant": '모집|선발|기\\s|교육|수강|Learning|일정',
    },
    {
        # 인하대·명지대·공주대 차세대반도체 컨소시엄 (인하대 주관, 공정교육 담당). 세 대학 재학생 대상
        "name": "차세대반도체 컨소시엄(인하대 주관) 공지",
        "category": "공정실습",
        "url": "https://ngscc.kr/sub/sub04_01.php?category=%EC%B0%A8%EC%84%B8%EB%8C%80%EB%B0%98%EB%8F%84%EC%B2%B4%20%EC%BB%A8%EC%86%8C%EC%8B%9C%EC%97%84(%EA%B3%B5%ED%86%B5)",
        "item": "a[href*='mode=view']",
        "static": True,
        "relevant": "모집|신청|참가|참여|교육|실습|캠프",
    },
    {
        # 명지대 공학교육혁신센터: 컨소시엄 패키징교육 담당. 반도체 융합캠프 등 컨소시엄 모집이 여기 올라옴
        "name": "명지대 공학교육혁신센터 공지(반도체 컨소시엄)",
        "category": "공정실습",
        "url": "https://www.mju.ac.kr/bbs/eng/1736/artclList.do",
        "item": "td._artclTdTitle a[href*=artclView]",
        "relevant": "반도체|컨소시엄|공정|패키징|실습",
    },
    {
        # 공주대: 컨소시엄 설계교육 담당. 컨소시엄 사이트의 공주대 게시판
        "name": "공주대 공학교육혁신센터 공지(반도체 컨소시엄)",
        "category": "공정실습",
        "url": "https://ngscc.kr/sub/sub04_01.php?category=%EA%B3%B5%EC%A3%BC%EB%8C%80%20%EA%B3%B5%ED%95%99%EA%B5%90%EC%9C%A1%ED%98%81%EC%8B%A0%EC%84%BC%ED%84%B0",
        "item": "a[href*='mode=view']",
        "static": True,
        "relevant": "반도체|설계|모집|신청|참가|참여|교육|실습|캠프",
    },
    {
        # 성균관대 반도체특성화대학지원사업단 (차세대반도체공학연계전공). 대부분 성균관대 반도체 트랙 재학생 대상
        "name": "성균관대 반도체특성화대학 공지",
        "category": "공정실습",
        "url": "https://ase.skku.edu/ase/notice.do",
        "item": 'dt.board-list-content-title a[href*="mode=view"]',
        "relevant": "모집|교육|실습|캠프|인턴십|프로그램|과정",
        "exclude": "장학|논문|학술대회|복수전공|수요\\s*조사|중단|이수요건|설명회",
    },
    {
        "name": "링커리어 교육(AI·반도체)",
        "category": "auto",
        "url": "https://linkareer.com/list/education",
        "item": "a.education-link",
        "title": ".education-name",
        "wait_for": "a.education-link",
        "relevant": '(반도체|팹리스|RTL|SoC|FPGA|AI|인공지능|머신러닝|딥러닝|LLM|데이터|SW|소프트웨어).*(교육|부트캠프|아카데미|캠프|캠퍼스|과정|교육생|양성|스쿨|트랙)|(부트캠프|아카데미|캠퍼스).*(반도체|AI|인공지능|SW)',
    },
    {
        "name": "캠퍼스픽 교육(AI·반도체)",
        "category": "auto",
        "url": "https://www.campuspick.com/education",
        "item": "a.top[href*='/education/view']",
        "title": "h2",
        "wait_for": "a.top[href*='/education/view']",
        "relevant": '(반도체|팹리스|RTL|SoC|FPGA|AI|인공지능|머신러닝|딥러닝|LLM|데이터|SW|소프트웨어).*(교육|부트캠프|아카데미|캠프|캠퍼스|과정|교육생|양성|스쿨|트랙)|(부트캠프|아카데미|캠퍼스).*(반도체|AI|인공지능|SW)',
    },
    {
        "name": "씽유 대외활동(AI·반도체 교육)",
        "category": "auto",
        "url": "https://thinkyou.co.kr/extAct/",
        "item": "div.title a[href*='/extAct/']",
        "title": "h3",
        "relevant": '(반도체|팹리스|RTL|SoC|FPGA|AI|인공지능|머신러닝|딥러닝|LLM|데이터|SW|소프트웨어).*(교육|부트캠프|아카데미|캠프|캠퍼스|과정|교육생|양성|스쿨|트랙)|(부트캠프|아카데미|캠퍼스).*(반도체|AI|인공지능|SW)',
    },
    {
        "name": "올콘 교육(AI·반도체)",
        "category": "auto",
        "url": "https://www.all-con.co.kr/list/contest/6",
        "item": "tr:has(td.title)",
        "title": "td.title a",
        "row_detail": True,
        "relevant": '(반도체|팹리스|RTL|SoC|FPGA|AI|인공지능|머신러닝|딥러닝|LLM|데이터|SW|소프트웨어).*(교육|부트캠프|아카데미|캠프|캠퍼스|과정|교육생|양성|스쿨|트랙)|(부트캠프|아카데미|캠퍼스).*(반도체|AI|인공지능|SW)',
    },
    # ---------------- 온라인 교육 ----------------
    {
        "name": "KSIA 반도체아카데미 온라인 강의",
        "ai_ok": True,   # 반도체 전문 기관: AI 강의도 반도체 관련
        "category": "온라인",
        "url": "https://academy.ksia.or.kr/lecture/online",
        "item": "ul.lecture-list > li",
        "title": "h4",
        "row_detail": True,
        "wait_for": "ul.lecture-list > li h4",
        "relevant": '.{4,}',
        "deadline_regex": '신청기간\\s*:\\s*[\\d.]+\\s*~\\s*(\\d{4}\\.\\d{1,2}\\.\\d{1,2})',
    },
    {
        "name": "IDEC 반도체설계 강좌 수강신청(석박사우선·온라인/대면)",
        "ai_ok": True,   # 반도체 전문 기관: AI 강의도 반도체 관련
        "category": "온라인",
        "url": "https://www.idec.or.kr/edu/apply/list/?&type=list",
        "item": "table.tbl2 tbody tr.hand",
        "title": "td.left b",
        "row_detail": True,
        "relevant": '.{4,}',
        "deadline_regex": '신청기간\\s*:\\s*\\S+\\s*~\\s*\\S+\\s+\\S+\\s*~\\s*(\\d{4}-\\d{2}-\\d{2})',
    },
    {
        "name": "IDEC 반도체설계 강좌 수강신청(재직자우선·온라인/대면)",
        "ai_ok": True,   # 반도체 전문 기관: AI 강의도 반도체 관련
        "category": "온라인",
        "url": "https://www.idec.or.kr/edu/apply/lst2/?&type=lst2",
        "item": "table.tbl2 tbody tr.hand",
        "title": "td.left b",
        "row_detail": True,
        "relevant": '.{4,}',
        "deadline_regex": '신청기간\\s*:\\s*\\S+\\s*~\\s*\\S+\\s+\\S+\\s*~\\s*(\\d{4}-\\d{2}-\\d{2})',
    },
    {
        "name": "IDEC 동영상강좌(VOD)",
        "ai_ok": True,   # 반도체 전문 기관: AI 강의도 반도체 관련
        "category": "온라인",
        "url": "https://www.idec.or.kr/vod/apply/list/",
        "item": "table.tbl2 tbody tr.hand",
        "title": "td.left b",
        "row_detail": True,
        "relevant": '.{4,}',
    },
    {
        "name": "K-MOOC 신규강좌(반도체·AI)",
        "category": "온라인",
        "url": "https://www.kmooc.kr/view/course",
        "item": "ul.card_list[data-role=program] > li.card_item",
        "title": "strong.title",
        "row_detail": True,
        "wait_for": "ul.card_list[data-role=program] > li.card_item strong.title",
        "exclude": "사회로",
        "relevant": '반도체|소자|회로|집적|웨이퍼|공정기술|전자공학|임베디드|AI|인공지능|머신\\s*러닝|딥\\s*러닝|파이썬|Python',
    },
    {
        "name": "K-MOOC 반도체 강좌 검색",
        "category": "온라인",
        "url": "https://www.kmooc.kr/view/search/%EB%B0%98%EB%8F%84%EC%B2%B4",
        "item": "ul.list_wrap.card_list > li.card_item:has(a[href*='/view/course/detail/'])",
        "title": "strong.title",
        "row_detail": True,
        "wait_for": "li.card_item strong.title",
        "relevant": '반도체|소자|회로|웨이퍼|공정|패키징|칩',
    },
    {
        "name": "부스트코스 무료강의(AI·데이터)",
        "category": "온라인",
        "url": "https://www.boostcourse.org/opencourse",
        "item": "li > a:has(div.info_wrap div.title)",
        "title": "div.title strong",
        "relevant": '^(?!.*(기획서|제안서|마케팅|영상|엑셀|글쓰기|보고서|디자인)).*(AI|인공지능|머신\\s*러닝|딥\\s*러닝|데이터|파이썬|Python|PyTorch|자연어|컴퓨터\\s*비전|CNN|LLM)',
    },
    {
        "name": "KSIA 반도체인프라 예비취업자 교육",
        "ai_ok": True,   # 반도체 전문 기관: AI 강의도 반도체 관련
        "category": "공정실습",
        "url": "https://infra.ksia.or.kr/user/Wo/WoUser0101.do?SCH_PRM_GB=002&TAB_ID=1&CURRENT_MENU_CODE=MENU0040&TOP_MENU_CODE=MENU0040",
        "static": True,
        "item": "ul.programList > li",
        "title": ".program-info .title > a",
        "row_detail": True,   # 카드에 모집기간·교육기간이 바로 있음
        "relevant": ".{6,}",
    },
    {
        "name": "코멘토 국비지원 강의(반도체·AI)",
        "category": "온라인",
        "url": "https://comento.kr/kdigital",
        "item": "a[href*='/kdigital/']",
        "title": "[data-sentry-element='EduCardTitle']",
        "relevant": "반도체|공정|소자|회로|설계|SoC|웨이퍼|패키징|수율|불량|Spotfire|스팟파이어",
        "cohort": True,   # 같은 강의가 기수마다 같은 제목으로 다시 열림 → 모집마감이 바뀌면 새 글로 알림
    },
    # ---------------- 공모전 (과학·AI·데이터·반도체) ----------------
    # 같은 공모전이 여러 곳에 올라오면 먼저 나온 것만 알림 → 주최/정부 쪽을 앞에 둔다
    {
        "name": "소통24 공모전(정부부처 통합)",
        "category": "공모전",
        "url": "https://sotong.go.kr/front/epilogue/epilogueNewListPage.do?pagetype=bbs&menu_id=527",
        "item": "li.thm_card",
        "title": ".ac_title",
        "snapshot": True,
        "row_detail": True,
        "deadline_regex": r"(20\d\d-\d\d-\d\d\s*~\s*20\d\d-\d\d-\d\d)",
    },
    {
        "name": "과학기술정보통신부 사업공고",
        "category": "공모전",
        "contest_only": True,
        "url": "https://www.msit.go.kr/bbs/list.do?sCode=user&mPid=121&mId=311",
        "item": "a[href*='view.do'][onclick*='fn_detail']",
        "title": "p.title",
    },
    {
        "name": "산업통상부 공지",
        "category": "공모전",
        "contest_only": True,
        "url": "https://www.motir.go.kr/kor/article/ATCL6e90bb9de",
        "item": ".board-link a",
    },
    {
        "name": "공공데이터포털 공지(행정안전부)",
        "category": "공모전",
        "contest_only": True,
        "url": "https://www.data.go.kr/bbs/ntc/selectNoticeListView.do",
        "item": "td a.title",
    },
    {
        "name": "NIA 한국지능정보사회진흥원 공지",
        "category": "공모전",
        "contest_only": True,
        "url": "https://www.nia.or.kr/site/nia_kor/ex/bbs/List.do?cbIdx=99835",
        "item": "a[onclick*='doBbsFView']",
        "title": ".subject",
    },
    {
        "name": "링커리어 공모전",
        "category": "공모전",
        "url": "https://linkareer.com/list/contest",
        "pages": [f"https://linkareer.com/list/contest?page={n}" for n in range(2, 9)],
        "static": True,
        "item": "div.card-content",
        "title": ".activity-title",
    },
    {
        "name": "링커리어 검색(반도체 공모전)",
        "category": "공모전",
        "contest_only": True,
        "url": "https://linkareer.com/search?q=%EB%B0%98%EB%8F%84%EC%B2%B4%20%EA%B3%B5%EB%AA%A8%EC%A0%84&tab=activity",
        "item": "a[href^='/activity/']",
    },
    {
        "name": "위비티 공모전(과학·공학)",
        "category": "공모전",
        "url": "https://www.wevity.com/?c=find&s=1&gub=1&cidx=22",
        "item": "ul.list > li:has(.tit a)",
        "title": ".tit a",
    },
    {
        "name": "위비티 공모전(SW·IT)",
        "category": "공모전",
        "url": "https://www.wevity.com/?c=find&s=1&gub=1&cidx=21",
        "pages": ["https://www.wevity.com/?c=find&s=1&gub=1&cidx=20"],
        "item": "ul.list > li:has(.tit a)",
        "title": ".tit a",
    },
    {
        "name": "콘테스트코리아(학문·과학·IT)",
        "category": "공모전",
        "url": "https://www.contestkorea.com/sub/list.php?int_gbn=1&Txt_bcode=030310001",
        "pages": ["https://www.contestkorea.com/sub/list.php?int_gbn=1&Txt_bcode=030310001&page=2"],
        "item": "div.list_style_2 li:has(> .title)",
        "title": ".title .txt",
        "row_detail": True,
        "deadline_regex": r"접수\s*(\d+\.\d+\s*~\s*\d+\.\d+)",
    },
    {
        "name": "캠퍼스픽 공모전",
        "category": "공모전",
        "url": "https://www.campuspick.com/contest",
        "item": "a[href*='/contest/view']:has(> h3)",
        "title": "h3",
        "deadline_regex": r"접수\s*기간\s*(?:D[-+]?\w*\s*)?(\d+월[^\n]*)",
    },
    {
        "name": "씽유 공모전",
        "category": "공모전",
        "url": "https://thinkyou.co.kr/contest/?page=1&pagesize=45",
        "pages": ["https://thinkyou.co.kr/contest/?page=2&pagesize=45", "https://thinkyou.co.kr/contest/?page=3&pagesize=45"],
        "item": "div.title:has(a[href*='/contest/'])",
        "title": "h3",
    },
    {
        "name": "올콘 공모전",
        "category": "공모전",
        "url": "https://www.all-con.co.kr/list/contest/1",
        "pages": [f"https://www.all-con.co.kr/list/contest/1?page={n}&sortname=cl_order&sortorder=asc" for n in range(2, 6)],
        "item": "tr:has(td.title)",
        "title": "td.title a",
        "row_detail": True,
        "deadline_regex": r"(\d\d\.\d\d\.\d\d\s*~\s*\d\d\.\d\d\.\d\d)",
    },
    {
        "name": "인공지능팩토리 경진대회",
        "category": "공모전",
        "url": "https://aifactory.space/competition",
        "item": "li > a[href*='/competitions/']:has(span.text-gray-500)",
        "title": "p.text-lg",
        # 목록의 날짜는 접수마감이 아니라 대회 기간이라 쓰지 않고, 상세페이지의 신청/접수 기간만 본다
        "deadline_regex": r"(?:접수|신청|참가)\s*기간[^0-9\n]{0,10}(20\d\d[^\n]{5,60})",
        "wait_for": "li > a[href*='/competitions/']",
    },
    {
        "name": "데이콘 경진대회",
        "category": "공모전",
        "url": "https://dacon.io/competitions",
        "item": "a.clearfix[href*='/competition']",
        "title": "p.name",
        "wait_for": "a.clearfix p.name",
    },
    # ---------------- 국민내일배움카드 과정 / 교육 모음 플랫폼 ----------------
    {
        "name": "고용24 국민내일배움카드 훈련과정",
        "category": "auto",
        "card": True,
        "ai_ok": True,
        "url": "https://www.work24.go.kr/hr/a/a/1100/trnnCrsInf.do",
        "work24": ["반도체", "패키징", "회로설계", "반도체 공정", "반도체 장비", "반도체 소자"],
        "relevant": "반도체|8대\\s*공정|웨이퍼|패키지|패키징|회로\\s*설계|팹리스|Verilog|NPU|SoC|DRAM|PN\\s*junction|BJT|MOS|식각|증착|온디바이스",
        "exclude": "용접|기능사|산업기사|기사\\s*(필기|실기|과정)|일반고|무선설비",
    },
    {
        "name": "부트텐트 반도체·디스플레이",
        "category": "auto",
        "url": "https://boottent.com/camps/category/003/300",
        "item": "a[href^='/camps/'][aria-label$='상세 보기']",
        "title_attr": "aria-label",
        "title_strip": "\\s*상세 보기$",
        "relevant": ".{6,}",
        "refresh": True,
        "deadline_regex": "모집마감\\s*(20\\d\\d\\.\\d\\d\\.\\d\\d)",
        "deadline_label": "마감",
    },
    {
        "name": "부트텐트 로봇·스마트팩토리",
        "category": "auto",
        "url": "https://boottent.com/camps/category/003/310",
        "item": "a[href^='/camps/'][aria-label$='상세 보기']",
        "title_attr": "aria-label",
        "title_strip": "\\s*상세 보기$",
        "relevant": "반도체|설비|공정|PLC|수율|디스플레이|임베디드",
        "refresh": True,
        "deadline_regex": "모집마감\\s*(20\\d\\d\\.\\d\\d\\.\\d\\d)",
        "deadline_label": "마감",
    },
    {
        "name": "윈스펙 반도체·디스플레이(내일배움카드)",
        "category": "온라인",
        "card_regex": "신청유형 상세보기.{0,30}내일배움카드|내일배움카드 보유 시",
        "exclude": "2차\\s*전지",
        "full_text": True,
        "always": "누구나 수강 가능",
        "extra": {
            "📅 분량": "강좌 구성\\s*(\\d+시간\\s*\\(\\d+강\\))",
            "👥 신청": "신청유형 상세보기\\s*(.{2,40}?)\\s*강의금액",
            "💰 비용": "강의금액\\s*([\\d,]+원)",
        },
        "pages": [
            "https://winspec.co.kr/lectures/category/digital/semiconductor-display?page=2",
            "https://winspec.co.kr/lectures/category/learn-card/semiconductor-engineering",
            "https://winspec.co.kr/lectures/category/learn-card/semiconductor-engineering?page=2",
        ],
        "ai_ok": True,
        "url": "https://winspec.co.kr/lectures/category/digital/semiconductor-display",
        "item": "a.card-link[href^='/lectures/']",
        "title_attr": "aria-label",
        "title_strip": "\\s*상세 보기$",
        "relevant": ".{6,}",
        "refresh": True,
        "deadline_regex": "모집기간\\s*([\\d/]+[^~]{0,6}~\\s*\\d{1,2}/\\d{1,2})",
    },
    {
        "name": "온오프믹스(반도체)",
        "category": "auto",
        "url": "https://onoffmix.com/event/main/?s=%EB%B0%98%EB%8F%84%EC%B2%B4",
        "item": "article.event_area:not(.adv_list)",
        "title": "h5.title",
        "title_attr": "title",
        "row_detail": True,
        "relevant": "반도체|회로|패키지|패키징",
        "exclude": "아두이노|수요\\s*기업|산업\\s*전망",
        "deadline_regex": "(\\d{1,2}\\.\\d{1,2})\\s*\\([월화수목금토일]\\)",
        "deadline_label": "시작일",
    },
    {
        "name": "요즘것들 교육",
        "category": "auto",
        "url": "https://www.allforyoung.com/posts/education",
        "item": "a[href^='/posts/']:has(h3)",
        "title": "h3",
        "relevant": "반도체|회로|패키징|공정|온디바이스|임베디드",
    },
    # ---------------- 공모전 플랫폼 추가 ----------------
    {
        "name": "요즘것들 공모전",
        "category": "공모전",
        "url": "https://www.allforyoung.com/posts/contest",
        "item": "a[href^='/posts/']:has(h3)",
        "title": "h3",
    },
    {
        "name": "데브이벤트 해커톤·공모전",
        "category": "공모전",
        "url": "https://devevent.app/topics/hackathon",
        "item": "a[href*='/event/detail/']",
    },
    {
        "name": "온오프믹스 공모전",
        "category": "공모전",
        "contest_only": True,
        "url": "https://onoffmix.com/event/main/?c=105",
        "item": "article.event_area:not(.adv_list)",
        "title": "h5.title",
        "title_attr": "title",
    },
]
