"""중복 합치기·세부 분야 규칙 시험:  python tests/test_merge.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import monitor as m


def P(title, site="링커리어 교육", dl=None, cat="부트캠프"):
    return {"title": title, "site": site, "category": cat, "deadline": dl, "info": [], "found": "2026-12-29 10:00", "link": "x"}


CASES = [  # (글1, 글2, 같은 모집인가)
    (P("반도체패키지(전공정)", "고용24"), P("반도체패키지(후공정)", "고용24"), False),
    (P("2027년 1월 교육신청 안내", "SPTA"), P("2027년 2월 교육신청 안내", "SPTA"), False),
    (P("SEMI 반도체공정기술교육 2026 (상반기)", "SEMI 트레이닝"), P("SEMI 반도체공정기술교육 2026 (하반기)", "SEMI 트레이닝"), False),
    (P("온디바이스 AI SW개발 2기 모집"), P("[펌웨어] 온디바이스 AI SW개발(3기) 취업률 96%", "대한상의 서울"), False),
    (P("[포토] 공정 집중 과정", "윈스펙"), P("[식각] 공정 집중 과정", "윈스펙"), False),
    (P("[반도체 8대공정 집중 과정] - 포토 공정", "부트텐트"), P("[반도체 8대공정 집중 과정] - 식각 공정", "부트텐트"), False),
    (P("시스템 반도체 설계(하드웨어 시스템즈)", "K-MOOC 반도체 강좌"), P("AI 시스템반도체 설계 (3기) 전액국비"), False),
    (P("[팹리스산업협회] AI 시스템반도체 설계(3기) (판교)", "대한상의 서울"), P("[RTL 설계] AI 시스템반도체 설계 (3기) (전액국비)"), True),
    (P("[2027 반도체 취업 신규과정] S-PASS 1기 교육생 모집", "캠퍼스픽"), P("AI-Driven 첨단 반도체 아카데미 S-PASS 1기 교육생 모집", "씽유"), True),
    (P("윈스펙 제대로 배우는 반도체 후공정 입문: 패키지부터 불량 분석까지", "부트텐트"), P("제대로 배우는 반도체 후공정 입문: 패키지부터 불량 분석까지", "고용24"), True),
    (P("반도체 장비 및 공정 실무 엔지니어 양성과정 8기"), P("반도체 장비 및 공정 실무 엔지니어 양성과정", "고용24"), True),
    (P("반도체 제조공정 실무 엔지니어 양성과정"), P("반도체 장비 및 공정 실무 엔지니어 양성과정", "고용24"), False),
    (P("성균관대학교 AI 부트캠프, 반도체·로봇 AI 취업교육", dl="2026-12-30"), P("성균관대 국비지원 온디바이스 AI 개발자 부트캠프", dl="2027-01-04"), True),
    (P("Verilog 회로설계 기초", "IDEC"), P("Verilog 회로설계 심화", "IDEC"), False),
]
FIELD_CASES = [("반도체패키지(후공정)", "후공정"), ("12월 포토공정실습", "전공정"), ("RTL 설계 UVM 검증", "설계"),
               ("전력반도체 소자", "소자·재료"), ("반도체 장비 입문", "장비·설비"), ("8대 공정 무료 가상실습", "공정 전반"),
               ("수율·불량 원인 분석", "계측·품질"), ("Spotfire 데이터 분석", "AI·데이터"), ("온디바이스 임베디드", "임베디드·로봇")]
PAST = [("[교육] 2025년 6월 교육 일정 안내", True), ("2026년 7월 및 8월 교육과정", True), ("8월 교육 일정", True),
        ("2027년 1월 교육신청", False), ("[추가모집] 12월 포토공정실습", False), ("1월 개강 과정", False)]

bad = [f"합치기: {a['title']} / {b['title']} → 기대 {w}" for a, b, w in CASES if m.same_post(a, b) != w or m.same_post(b, a) != w]
bad += [f"분야: {t} → {m.fields_of(t, '온라인')}" for t, f in FIELD_CASES if f not in m.fields_of(t, "온라인")]
bad += [f"지난 글: {t}" for t, w in PAST if m.title_is_past(t, "2026-12-29") != w]
print("\n".join(bad) or f"모두 통과 ({len(CASES) + len(FIELD_CASES) + len(PAST)}개)")
sys.exit(bool(bad))
