#!/usr/bin/env python3
"""확대 뷰어 좌우 스와이프 — 닫지 않고 이전/다음 차트로.

게스트(2027) · 390×844 · 2026-12-08 에서 라이트박스 → 차트 탭 → 전체화면 확대 뷰어 →
1배에서 좌우 스와이프 / ←→ 키로 차트를 넘기고, 확대 상태에서는 드래그가 패닝으로만
동작하는지, 닫으면 라이트박스가 방금 본 종목으로 맞는지 확인한다.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from harness import serve, new_context, collect_errors, unlock, OUT
from playwright.sync_api import sync_playwright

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
  const steps = 10;
  fire('touchstart', mk(x0, y0));
  for (let i = 1; i <= steps; i++) {
    fire('touchmove', mk(x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps));
  }
  fire('touchend', mk(x1, y1));
}
"""

STATE = """
() => ({
  open: !document.querySelector('#zoomview').hidden,
  badge: document.querySelector('#zoom-badge').textContent.trim(),
  zoomSrc: (document.querySelector('#zoom-img').getAttribute('src') || '').slice(-40),
  viewerSrc: (document.querySelector('#viewer-img').getAttribute('src') || '').slice(-40),
  title: document.querySelector('#viewer-title').textContent.replace(/\\s+/g, ' ').trim(),
  review: document.querySelector('#viewer-review').hidden ? '' :
          document.querySelector('#viewer-review').innerText.replace(/\\s+/g, ' ').trim().slice(0, 40),
  s: TT.zoom.state().s,
  zsw: document.querySelector('#zoom-img').style.getPropertyValue('--zsw'),
  slide: document.querySelector('#zoom-img').classList.contains('zslide'),
})
"""


def run():
    httpd = serve()
    errs = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = new_context(browser, mobile=True)
        pg = ctx.new_page()
        collect_errors(pg, errs)
        pg.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(pg, '2027')
        pg.wait_for_timeout(900)
        pg.evaluate("() => { TT.setDate('2026-12-08'); TT.setTab('journal'); TT.renderAll(); }")
        pg.wait_for_timeout(600)

        # --- 라이트박스 열기
        pg.click('#block-good .thumb .t-open')
        pg.wait_for_timeout(600)
        v0 = pg.evaluate(STATE)
        check('라이트박스가 열린다(게스트 12/08 Good-T)', 'Good-T' in v0['title'], v0['title'])

        # --- 차트 탭 → 확대 뷰어
        pg.click('#viewer-img')
        pg.wait_for_timeout(500)
        z0 = pg.evaluate(STATE)
        check('차트를 탭하면 확대 뷰어가 열린다', z0['open'], z0['open'])
        check('상단 알약에 종목명 · 순서(1 / 7)', '1 / 7' in z0['badge'] and len(z0['badge'].split(' · ')[0]) > 0, z0['badge'])
        check('확대 뷰어 이미지 = 라이트박스 이미지', z0['zoomSrc'] == z0['viewerSrc'], [z0['zoomSrc'], z0['viewerSrc']])

        # --- ArrowRight 로 다음 차트
        pg.keyboard.press('ArrowRight')
        pg.wait_for_timeout(500)
        z1 = pg.evaluate(STATE)
        check('→ 키: 뷰어를 닫지 않고 다음 차트로', z1['open'] and '2 / 7' in z1['badge'], z1['badge'])
        check('→ 키: 확대 이미지가 다음 종목 차트로 교체', z1['zoomSrc'] != z0['zoomSrc'] and z1['zoomSrc'] == z1['viewerSrc'],
              [z0['zoomSrc'], z1['zoomSrc'], z1['viewerSrc']])
        check('→ 키: 배율 1x 로 리셋', abs(z1['s'] - 1) < 0.001, z1['s'])
        check('→ 키: 라이트박스 제목도 같은 종목', ('2 / 7' in z1['title']) and z1['badge'].split(' · ')[0] in z1['title'], z1['title'])
        check('→ 키: 전환 애니메이션 클래스가 붙는다', z1['slide'], z1['slide'])
        check('→ 키: 아래 ‘토비의 종목 평’도 그 종목으로 바뀐다',
              'NXT 시초' in z0['review'] and '야간 분할' in z1['review'], [z0['review'], z1['review']])

        # --- ArrowLeft 로 이전
        pg.keyboard.press('ArrowLeft')
        pg.wait_for_timeout(400)
        z2 = pg.evaluate(STATE)
        check('← 키: 다시 1 / 7 로 돌아온다', '1 / 7' in z2['badge'] and z2['zoomSrc'] == z0['zoomSrc'], [z2['badge'], z2['zoomSrc']])

        # --- 1배 좌우 스와이프 (왼쪽으로 밀면 다음)
        pg.evaluate(SWIPE, [300, 420, 170, 428])
        pg.wait_for_timeout(500)
        z3 = pg.evaluate(STATE)
        check('1배 왼쪽 스와이프: 다음 차트로', z3['open'] and '2 / 7' in z3['badge'], z3['badge'])
        check('1배 스와이프: 남은 밀림값(--zsw)이 0 으로 돌아온다', z3['zsw'] in ('0px', '', '0'), z3['zsw'])

        pg.evaluate(SWIPE, [120, 420, 300, 420])
        pg.wait_for_timeout(450)
        z4 = pg.evaluate(STATE)
        check('1배 오른쪽 스와이프: 이전 차트로', '1 / 7' in z4['badge'], z4['badge'])

        # --- 세로로 밀면 넘기지 않는다
        pg.evaluate(SWIPE, [200, 300, 208, 470])
        pg.wait_for_timeout(400)
        z5 = pg.evaluate(STATE)
        check('세로 드래그는 차트를 넘기지 않는다', '1 / 7' in z5['badge'] and z5['open'], z5['badge'])

        # --- 조금만 밀면(탭 지터) 넘기지도 닫지도 않는다 (탭 닫기는 320ms 뒤)
        pg.evaluate(SWIPE, [200, 420, 204, 421])
        pg.wait_for_timeout(150)
        z6 = pg.evaluate(STATE)
        check('작은 움직임은 스와이프로 보지 않는다(즉시 닫히지 않음)', z6['open'] and '1 / 7' in z6['badge'], [z6['open'], z6['badge']])
        pg.wait_for_timeout(450)
        z6b = pg.evaluate(STATE)
        check('한 번 탭은 그대로 닫기(기존 동작 유지)', not z6b['open'], z6b['open'])

        # --- 다시 열어 확대 상태에서 드래그 = 패닝
        pg.click('#viewer-img')
        pg.wait_for_timeout(450)
        pg.evaluate("() => TT.zoom.state()")   # noop
        pg.mouse.dblclick(195, 420)
        pg.wait_for_timeout(450)
        z7 = pg.evaluate(STATE)
        check('두 번 탭하면 2.2배로 확대', z7['s'] > 2.0, z7['s'])

        before = pg.evaluate("() => TT.zoom.state()")
        pg.evaluate(SWIPE, [300, 420, 150, 420])
        pg.wait_for_timeout(450)
        after = pg.evaluate("() => TT.zoom.state()")
        z8 = pg.evaluate(STATE)
        check('확대 상태 드래그는 차트 넘기기가 아니라 이동(패닝)',
              '1 / 7' in z8['badge'] and z8['open'] and abs(after['tx'] - before['tx']) > 20,
              [z8['badge'], before['tx'], after['tx']])
        check('확대 상태에서는 배율이 유지된다', after['s'] > 2.0, after['s'])

        # --- 확대 해제 후 스와이프 → 넘어가고 배율 1x
        pg.wait_for_timeout(800)          # 터치 제스처 직후의 마우스 더블클릭 무시 시간(700ms) 지나기
        pg.mouse.dblclick(195, 420)
        pg.wait_for_timeout(400)
        check('두 번 탭으로 배율 1x로 돌아온다', abs(pg.evaluate(STATE)['s'] - 1) < 0.001, pg.evaluate(STATE)['s'])
        pg.evaluate(SWIPE, [300, 420, 140, 418])
        pg.wait_for_timeout(500)
        z9 = pg.evaluate(STATE)
        check('확대를 풀고(1x) 넘기면 다음 차트 · 배율 리셋', '2 / 7' in z9['badge'] and abs(z9['s'] - 1) < 0.001, [z9['badge'], z9['s']])

        # --- 마지막: 한 칸 더 넘긴 뒤 닫으면 라이트박스도 그 종목
        pg.keyboard.press('ArrowRight')
        pg.wait_for_timeout(500)
        zA = pg.evaluate(STATE)
        pg.keyboard.press('Escape')
        pg.wait_for_timeout(400)
        zB = pg.evaluate(STATE)
        check('닫으면 라이트박스가 방금 본 종목으로 맞춰져 있다',
              (not zB['open']) and ('3 / 7' in zB['title']) and zA['badge'].split(' · ')[0] in zB['title'],
              [zA['badge'], zB['title']])
        check('닫은 뒤에도 확대 이미지는 그대로(다음 열 때 재사용)', zB['zoomSrc'] == zA['zoomSrc'], zB['zoomSrc'])
        sync_shot = os.path.join(harness.ROOT, '..', 'shots', '1209-zoom-lightbox-sync.png')
        pg.screenshot(path=sync_shot)
        print('  저장:', sync_shot)

        # --- 스크린샷: 확대 뷰어 · 1x · 두 번째 차트
        pg.click('#viewer-img')
        pg.wait_for_timeout(500)
        pg.keyboard.press('ArrowLeft')
        pg.wait_for_timeout(500)
        shot = os.path.join(harness.ROOT, '..', 'shots', '1209-zoom-swipe.png')
        pg.screenshot(path=shot)
        check('스크린샷 저장', os.path.exists(shot), shot)
        print('\n  저장:', shot)

        errs_txt = [e for e in errs if 'favicon' not in (e[2] or '')]
        check('콘솔 에러 0건', len(errs_txt) == 0, errs_txt[:3])

        ctx.close()

        # ==================================================== 데스크톱
        print('\n[B] 데스크톱 1280×950')
        ctx2 = new_context(browser)
        pg2 = ctx2.new_page()
        collect_errors(pg2, errs)
        pg2.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(pg2, '2027')
        pg2.wait_for_timeout(800)
        pg2.evaluate("() => { TT.setDate('2026-12-08'); TT.setTab('journal'); TT.renderAll(); }")
        pg2.wait_for_timeout(500)
        pg2.click('#block-good .thumb .t-open')
        pg2.wait_for_timeout(500)
        pg2.click('#viewer-img')
        pg2.wait_for_timeout(500)
        d0 = pg2.evaluate(STATE)
        dpos = pg2.evaluate("""() => {
            const b = document.querySelector('#zoom-badge').getBoundingClientRect();
            const c = document.querySelector('.zoom-close').getBoundingClientRect();
            return {badge: [Math.round(b.x), Math.round(b.y), Math.round(b.width)],
                    close: [Math.round(c.x), Math.round(c.y)], overlap: !(b.right < c.left || c.right < b.left || b.bottom < c.top || c.bottom < b.top)};
        }""")
        check('데스크톱: 확대 뷰어 · 알약이 닫기 버튼과 겹치지 않는다', d0['open'] and dpos['overlap'] is False, dpos)
        pg2.mouse.move(700, 500)
        pg2.mouse.down()
        pg2.mouse.move(560, 505, steps=8)
        pg2.mouse.up()
        pg2.wait_for_timeout(450)
        d1 = pg2.evaluate(STATE)
        check('데스크톱: 마우스로 끌어도 다음 차트로 넘어간다', '2 / 7' in d1['badge'], d1['badge'])
        dshot = os.path.join(harness.ROOT, '..', 'shots', '1209-zoom-swipe-pc.png')
        pg2.screenshot(path=dshot)
        print('  저장:', dshot)
        ctx2.close()

        errs_txt = [e for e in errs if 'favicon' not in (e[2] or '')]
        check('데스크톱까지 콘솔 에러 0건', len(errs_txt) == 0, errs_txt[:3])
        browser.close()

    ok = sum(1 for r in RESULTS if r[1])
    print('\n%d/%d 통과' % (ok, len(RESULTS)))
    return 0 if ok == len(RESULTS) else 1


if __name__ == '__main__':
    sys.exit(run())
