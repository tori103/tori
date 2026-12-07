#!/usr/bin/env python3
"""라이브(tori30.com) 검증 — 게스트 2027 · 12/07 · 라이트박스 종목 평 / 종목별 복기.

PC 1440×900 과 모바일 390×844 에서 실제 사이트를 열어 확인하고 스크린샷을 저장한다.
저장 위치: work/shots/1207-review-lb-pc.png, 1207-review-lb-mobile.png, 1207-review-accordion-mobile.png
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness  # LD_LIBRARY_PATH 세팅 재사용
from playwright.sync_api import sync_playwright

URL = 'https://tori30.com/'
SHOTS = os.path.join(harness.ROOT, 'shots')
RESULTS = []


def check(name, ok, detail=''):
    RESULTS.append((name, bool(ok), detail))
    print(('  OK   ' if ok else '  FAIL ') + name + (' — ' + str(detail) if detail else ''))


def enter(pg):
    pg.goto(URL, wait_until='load')
    pg.wait_for_selector('#lock-input', state='visible', timeout=20000)
    pg.fill('#lock-input', '2027')
    pg.click('#lock-submit')
    pg.wait_for_function("() => !document.documentElement.hasAttribute('data-locked')", timeout=15000)
    pg.wait_for_timeout(1500)
    pg.click('button[data-act="pick-date"][data-date="2026-12-07"]')
    pg.wait_for_timeout(900)


def geo(pg):
    return pg.evaluate("""() => {
        const g = s => { const e = document.querySelector(s); if (!e) return null;
            const r = e.getBoundingClientRect();
            return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height),
                    bottom: Math.round(r.bottom)}; };
        return {card: g('#viewer-review .vrev-card'), img: g('#viewer-img'), viewer: g('#viewer .viewer-card'),
                stage: g('#viewer-stage')};
    }""")


def run():
    os.makedirs(SHOTS, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # ---------------------------------------------- PC 1440
        print('\n[PC 1440×900]')
        ctx = browser.new_context(viewport={'width': 1440, 'height': 900})
        pg = ctx.new_page()
        enter(pg)
        state = pg.evaluate("""() => ({total: document.querySelector('#block-good .jt-count').textContent,
            bad: document.querySelector('#block-bad .jt-count').textContent,
            good9: document.querySelectorAll('#block-good .thumb').length,
            acc: document.querySelector('#block-tobereview .ra-count') && document.querySelector('#block-tobereview .ra-count').textContent,
            accOpen: document.querySelector('#block-tobereview .ra-body') && !document.querySelector('#block-tobereview .ra-body').hasAttribute('hidden')})""")
        check('12/07 Good-T 9장 · Bad-T 5장', state['good9'] == 9 and state['bad'] == '5장', state)
        check('종목별 복기 접힘 · 14종목', state['acc'] == '14종목 분석 완료' and state['accOpen'] is False, state)
        pg.get_by_role('button', name='아톤 크게 보기').first.click()
        pg.wait_for_timeout(1200)
        g = geo(pg)
        check('아톤 라이트박스에 평가 카드', pg.locator('#viewer-review .vrev-card').count() == 1, '')
        check('카드가 차트 바로 아래(간격 8~14px)', 8 <= g['card']['y'] - g['img']['bottom'] <= 14,
              {'gap': g['card']['y'] - g['img']['bottom']})
        check('카드 폭이 차트와 비슷(±20px)', abs(g['card']['w'] - g['img']['w']) <= 20,
              {'card': g['card']['w'], 'img': g['img']['w']})
        check('차트+카드가 한 화면', g['card']['bottom'] <= g['viewer']['bottom'],
              {'cardBottom': g['card']['bottom'], 'viewerBottom': g['viewer']['bottom']})
        pg.screenshot(path=os.path.join(SHOTS, '1207-review-lb-pc.png'))
        ctx.close()

        # ---------------------------------------------- 모바일 390
        print('\n[모바일 390×844]')
        ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True,
                                  has_touch=True,
                                  user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
        pg = ctx.new_page()
        enter(pg)
        pg.get_by_role('button', name='아톤 크게 보기').first.click()
        pg.wait_for_timeout(1200)
        g = geo(pg)
        check('모바일: 카드가 차트 바로 아래(간격 6~14px)', 6 <= g['card']['y'] - g['img']['bottom'] <= 14,
              {'gap': g['card']['y'] - g['img']['bottom']})
        check('모바일: 카드가 화면 폭 사용', g['card']['w'] >= 340, g['card']['w'])
        vis = pg.evaluate("""() => { const c = document.querySelector('#viewer-review .vrev-card').getBoundingClientRect();
            return {inView: c.top >= 0 && c.bottom <= innerHeight + 1}; }""")
        check('모바일: 차트+카드가 한 화면', vis['inView'], vis)
        pg.screenshot(path=os.path.join(SHOTS, '1207-review-lb-mobile.png'))

        # 종목별 복기 펼친 화면
        pg.click('#viewer .viewer-close')
        pg.wait_for_timeout(600)
        pg.click('#block-tobereview .ra-head')
        pg.wait_for_timeout(500)
        rows = pg.evaluate("""() => Array.from(document.querySelectorAll('#block-tobereview .ra-row')).map(b =>
            b.querySelector('.ra-name').textContent.trim())""")
        check('모바일: 복기 14줄 펼침', len(rows) == 14, len(rows))
        pg.evaluate("() => { const h = document.querySelector('#block-tobereview'); window.scrollTo(0, h.getBoundingClientRect().top + window.scrollY - 250); }")
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(SHOTS, '1207-review-accordion-mobile.png'))

        # 줄 → 라이트박스 이동 확인
        pg.click('#block-tobereview .ra-row:nth-of-type(10)')
        pg.wait_for_timeout(900)
        t = pg.evaluate("() => document.querySelector('#viewer-title').textContent")
        check('복기 줄을 누르면 그 차트가 열린다(10번째 = Bad 신성델타테크)', '신성델타테크' in t, t)
        ctx.close()
        browser.close()

    bad = [r for r in RESULTS if not r[1]]
    print('\n결과: %d/%d 통과' % (len(RESULTS) - len(bad), len(RESULTS)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(run())
