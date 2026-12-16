"""새 사이트 설정을 sites.py 에 넣기 전에 시험해 보는 도구. (state.json 은 건드리지 않음)

사용법
  python check_site.py configs.json          # JSON 파일 안의 설정(dict 또는 dict 리스트)을 시험
  python check_site.py '{"name":"x","url":"https://...","item":"a[href*=view]"}'

출력: 찾은 글 수, 글 제목 목록(관련=★), 관련 글 최대 2개의 상세정보 추출 결과.
"""
import asyncio
import json
import sys
from pathlib import Path

from playwright.async_api import async_playwright

import monitor

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


async def check(configs: list[dict], detail_n: int = 2) -> None:
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        ctx = await browser.new_context(user_agent=monitor.UA, locale="ko-KR", ignore_https_errors=True)
        page = await ctx.new_page()
        for site in configs:
            print("=" * 70)
            print(f"[{site.get('category', '?')}] {site['name']}  {site['url']}")
            try:
                items = await monitor.open_list(page, site)
            except Exception as e:
                print("  ✗ 목록 읽기 실패:", str(e).splitlines()[0][:200])
                continue
            rel = [it for it in items if monitor.is_relevant(site, it["title"])]
            print(f"  글 {len(items)}개 / 관련 {len(rel)}개  (페이지 제목: {(await page.title())[:50]})")
            for it in items[:40]:
                mark = "★" if it in rel else " "
                print(f"   {mark} {it['title'][:80]}  {('-> ' + it['link'][:70]) if it['link'] else '(링크없음: 클릭방식)'}")
            for it in rel[:detail_n]:
                try:
                    text, link = await monitor.get_detail(ctx, page, site, it)
                    info = monitor.extract_info(text)
                except Exception as e:
                    info, link = [f"(상세 읽기 실패: {str(e).splitlines()[0][:100]})"], it["link"]
                print(f"  ▶ 상세: {it['title'][:60]}\n     {link}")
                for l in info or ["(일정 못 찾음)"]:
                    print("      ", l)
        await browser.close()


def main() -> None:
    arg = sys.argv[1]
    raw = Path(arg).read_text(encoding="utf-8") if Path(arg).exists() else arg
    cfg = json.loads(raw)
    asyncio.run(check(cfg if isinstance(cfg, list) else [cfg]))


if __name__ == "__main__":
    main()
