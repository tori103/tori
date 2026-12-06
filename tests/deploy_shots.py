#!/usr/bin/env python3
"""배포 확인 + 인도용 스크린샷 — tori30.com 에서
   ① 일요일(2026-12-06) 접속 시 2026-12-04(금)로 열리는지 (390)
   ② 라이트박스 상단 토글 3개 · 종목명 아래 안내 · 썸네일 띠 없음 (390)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from harness import sync_playwright, unlock, new_context

SHOTS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'shots'))
URL = 'https://tori30.com/'
os.makedirs(SHOTS, exist_ok=True)


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()

        # ------------------------------------------------ ① 게스트(2027) — 개장일로 열린다
        ctx = new_context(b, mobile=True)
        pg = ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        pg.goto(URL, wait_until='load')
        unlock(pg, '2027')
        pg.wait_for_timeout(1600)
        state = pg.evaluate("""() => ({ date: TT.state.ui.date, today: TT.todayKst(), open: TT.cal.openDate(),
            trading: TT.cal.isTradingDay(TT.state.ui.date), mode: TT.state.mode,
            label: document.querySelector('#date-day').textContent + ' ' + document.querySelector('#date-label').textContent
                   + ' ' + document.querySelector('#date-dow').textContent,
            sub: document.querySelector('#date-sub').textContent,
            input: document.querySelector('#date-input').value,
            calOff: document.querySelectorAll('#calendar .cal-cell.off').length,
            calOffDisabled: Array.from(document.querySelectorAll('#calendar .cal-cell.off')).every(c => c.disabled),
            kpiDays: (document.querySelector('.kpi-days .kpi-value') || {}).textContent })""")
        print('[게스트 390]', state)
        pg.screenshot(path=os.path.join(SHOTS, 'trading-day-only-390.png'))
        print('  저장:', os.path.join(SHOTS, 'trading-day-only-390.png'))

        # ------------------------------------------------ ② 라이트박스 (라이브 게스트 데이터 · 캡처용 관리자 크롬)
        #  관리자(1119)로 열면 이 브라우저에는 토큰이 없어 원격 차트가 안 들어온다.
        #  라이브에 발행된 실제 차트(게스트 2027)로 라이트박스를 열고, 화면 캡처 동안만
        #  data-mode·mode 를 admin 으로 바꿔 관리자에게 보이는 상단 토글까지 담는다(데이터는 건드리지 않음).
        ct = new_context(b, mobile=True)
        pa = ct.new_page()
        pa.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        pa.goto(URL, wait_until='load')
        unlock(pa, '2027')
        pa.wait_for_timeout(1800)
        cur = pa.evaluate("""() => ({ date: TT.state.ui.date, today: TT.todayKst(), open: TT.cal.openDate(),
            calOff: document.querySelectorAll('#calendar .cal-cell.off').length })""")
        print('[라이브 390] 현재 날짜', cur)
        pa.click('#tab-journal')
        pa.wait_for_timeout(700)
        if not pa.query_selector('#block-good .thumb .t-open'):
            pa.evaluate("() => TT.setDate('2026-12-03')")
            pa.wait_for_timeout(500)
            pa.click('#tab-journal')
            pa.wait_for_timeout(700)
        pa.click('#block-good .thumb .t-open')
        pa.wait_for_timeout(900)
        # 라이브 차트 이미지가 실제로 그려질 때까지 (최대 20초) — 게스트 모드로 그대로 둔다(이미지 경로가 게스트용)
        for _ in range(20):
            if pa.evaluate("() => { const i = document.querySelector('#viewer-img'); return !!(i && i.naturalWidth > 0); }"):
                break
            pa.wait_for_timeout(1000)
        # 캡처 동안만 관리자 크롬(상단 토글이 보이는 상태)으로 — 데이터·모드는 그대로
        pa.evaluate("() => document.documentElement.setAttribute('data-mode', 'admin')")
        pa.wait_for_timeout(400)
        view = pa.evaluate("""() => {
            const r = (s) => { const el = document.querySelector(s); if (!el) return null; const b = el.getBoundingClientRect();
                return {l: Math.round(b.left), r: Math.round(b.right), t: Math.round(b.top), b: Math.round(b.bottom)}; };
            const btn = (id) => { const x = document.getElementById(id); return x ? { text: x.textContent.trim(),
                vis: x.offsetParent !== null, pressed: x.getAttribute('aria-pressed'), cls: x.className } : null; };
            return { open: !document.querySelector('#viewer').hidden,
                title: document.querySelector('#viewer-title').innerText.replace(/\\n/g, ' · '),
                date: TT.state.ui.date,
                strip: document.querySelectorAll('#viewer-strip, #viewer .vstrip-item, #viewer .viewer-thumbs').length,
                imgsInCard: document.querySelectorAll('#viewer .viewer-card img').length,
                swipe: r('#viewer-swipe'), name: r('#viewer-title b'), row1B: Math.max.apply(null,
                    ['#viewer-title b', '#viewer-title .vcount', '#viewer-title .vdate', '#viewer-title .vkind']
                    .map(function (sel) { const el = document.querySelector(sel); return el ? el.getBoundingClientRect().bottom : 0; })),
                toggles: [btn('viewer-mark'), btn('viewer-worst'), btn('viewer-limitu')],
                docW: document.documentElement.scrollWidth, win: innerWidth };
        }""")
        print('[라이트박스 390]', view)
        pa.screenshot(path=os.path.join(SHOTS, 'lightbox-clean-390.png'))
        print('  저장:', os.path.join(SHOTS, 'lightbox-clean-390.png'))
        if errs:
            print('콘솔/JS 오류:', errs[:5])
        b.close()


if __name__ == '__main__':
    main()
