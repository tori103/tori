#!/usr/bin/env python3
"""라이브(tori30.com) 확인 — 확대 뷰어 좌우 스와이프 · 종목 알약 · ←→ 키.

게스트(2027) · 390×844 · 2026-12-08 에서 실제 배포본으로 확인한다.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from harness import new_context, collect_errors
from playwright.sync_api import sync_playwright

LIVE = 'https://tori30.com/'
RESULTS = []


def check(name, ok, detail=''):
    RESULTS.append((name, bool(ok), detail))
    print(('  OK   ' if ok else '  FAIL ') + name + (' — ' + str(detail) if detail != '' else ''))


SWIPE = """
([x0, y0, x1, y1]) => {
  const el = document.querySelector('#zoomview');
  const mk = (x, y) => new Touch({ identifier: 1, target: el, clientX: x, clientY: y,
                                   pageX: x, pageY: y, radiusX: 2, radiusY: 2, force: 1 });
  const fire = (type, t) => el.dispatchEvent(new TouchEvent(type, {
      bubbles: true, cancelable: true,
      touches: type === 'touchend' ? [] : [t],
      targetTouches: type === 'touchend' ? [] : [t],
      changedTouches: [t] }));
  fire('touchstart', mk(x0, y0));
  for (let i = 1; i <= 10; i++) fire('touchmove', mk(x0 + (x1 - x0) * i / 10, y0 + (y1 - y0) * i / 10));
  fire('touchend', mk(x1, y1));
}
"""

STATE = """
() => ({
  open: !document.querySelector('#zoomview').hidden,
  badge: document.querySelector('#zoom-badge').textContent.trim(),
  zoomSrc: (document.querySelector('#zoom-img').getAttribute('src') || '').slice(-28),
  viewerSrc: (document.querySelector('#viewer-img').getAttribute('src') || '').slice(-28),
  title: document.querySelector('#viewer-title').textContent.replace(/\\s+/g, ' ').trim(),
  s: TT.zoom.state().s,
})
"""


def run():
    errs = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = new_context(browser, mobile=True)
        pg = ctx.new_page()
        collect_errors(pg, errs)
        pg.goto(LIVE, wait_until='load')
        pg.wait_for_selector('#lock-input', state='visible')
        pg.fill('#lock-input', '2027')
        pg.click('#lock-submit')
        pg.wait_for_function("() => !document.documentElement.hasAttribute('data-locked')", timeout=15000)
        pg.wait_for_timeout(1500)
        pg.evaluate("() => { TT.setDate('2026-12-08'); TT.setTab('journal'); TT.renderAll(); }")
        pg.wait_for_timeout(900)

        pg.click('#block-good .thumb .t-open')
        pg.wait_for_timeout(700)
        pg.click('#viewer-img')
        pg.wait_for_timeout(700)
        a = pg.evaluate(STATE)
        check('라이브: 차트를 탭하면 확대 뷰어 · 알약', a['open'] and '1 / 7' in a['badge'], a['badge'])

        pg.keyboard.press('ArrowRight')
        pg.wait_for_timeout(700)
        b = pg.evaluate(STATE)
        check('라이브: → 키로 뷰어를 닫지 않고 다음 차트', b['open'] and '2 / 7' in b['badge'] and b['zoomSrc'] == b['viewerSrc'],
              [b['badge'], b['zoomSrc'], b['viewerSrc']])

        pg.evaluate(SWIPE, [300, 420, 165, 424])
        pg.wait_for_timeout(700)
        c = pg.evaluate(STATE)
        check('라이브: 1배 좌우 스와이프로 다음 차트', c['open'] and '3 / 7' in c['badge'], c['badge'])

        pg.evaluate(SWIPE, [150, 420, 300, 420])
        pg.wait_for_timeout(700)
        d = pg.evaluate(STATE)
        check('라이브: 반대로 밀면 이전 차트', '2 / 7' in d['badge'], d['badge'])

        pg.wait_for_timeout(800)
        pg.mouse.dblclick(195, 420)
        pg.wait_for_timeout(500)
        e = pg.evaluate(STATE)
        check('라이브: 두 번 탭으로 2.2배 확대', e['s'] > 2.0, e['s'])
        before = pg.evaluate("() => TT.zoom.state().tx")
        pg.evaluate(SWIPE, [300, 420, 150, 420])
        pg.wait_for_timeout(500)
        f = pg.evaluate(STATE)
        after = pg.evaluate("() => TT.zoom.state().tx")
        check('라이브: 확대 중 드래그는 패닝(넘기지 않음)', '2 / 7' in f['badge'] and abs(after - before) > 20, [f['badge'], before, after])

        pg.keyboard.press('Escape')
        pg.wait_for_timeout(500)
        g = pg.evaluate(STATE)
        check('라이브: 닫으면 라이트박스가 그 종목(2 / 7)', (not g['open']) and '2 / 7' in g['title'], g['title'])

        shot = os.path.join(harness.ROOT, '..', 'shots', '1209-zoom-swipe-live.png')
        pg.click('#viewer-img')
        pg.wait_for_timeout(600)
        pg.screenshot(path=shot)
        print('  저장:', shot)

        errs_txt = [x for x in errs if 'favicon' not in (x[2] or '')]
        check('라이브: 콘솔 에러 0건', len(errs_txt) == 0, errs_txt[:3])
        ctx.close()
        browser.close()

    ok = sum(1 for r in RESULTS if r[1])
    print('\n%d/%d 통과' % (ok, len(RESULTS)))
    return 0 if ok == len(RESULTS) else 1


if __name__ == '__main__':
    sys.exit(run())
