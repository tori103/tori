#!/usr/bin/env python3
"""배포 확인 — tori30.com 겨울 연출 v2 (산타 PNG 일러스트·완만한 대각선) + 날짜 선택 미니 달력.

데스크톱 1280×800 / 모바일 390×844 로 실제 사이트에 붙어
  · 새 PNG 가 실제로 로드되는지(naturalWidth) · 표시 크기
  · 궤적 각도(≈10~12도) · 눈꽃 360도 회전 · 콘솔 에러 0
  · 잠금 해제 후 .date-pick 에 오늘 날짜(10) · 📅 이모지 없음
를 확인하고 스크린샷을 work/shots 에 남긴다.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import sync_playwright, unlock  # noqa: E402

SHOTS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'shots'))
os.makedirs(SHOTS, exist_ok=True)
URL = 'https://tori30.com/?v=1210v2'

PROBE = """() => {
  const sled = document.querySelector('#wf-sled');
  const img = sled ? sled.querySelector('img') : null;
  const flakes = Array.from(document.querySelectorAll('#wf-snow .wf-flake'));
  const f = flakes[0] || null;
  const cs = sled ? getComputedStyle(sled) : null;
  return {
    locked: document.documentElement.hasAttribute('data-locked'),
    winterAttr: document.documentElement.getAttribute('data-winter-fx'),
    layerDisplay: getComputedStyle(document.querySelector('#winter-fx')).display,
    imgSrc: img ? img.getAttribute('src') : null,
    imgNatural: img ? [img.naturalWidth, img.naturalHeight] : null,
    imgComplete: img ? img.complete : null,
    imgBlend: img ? getComputedStyle(img).mixBlendMode : null,
    sledBox: (() => { const r = sled.getBoundingClientRect();
      return [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)]; })(),
    sledOpacity: cs ? cs.opacity : null,
    animName: cs ? cs.animationName + ' ' + cs.animationDuration : null,
    flakes: flakes.length,
    spinAnim: f ? getComputedStyle(f.querySelector('.wf-spin')).animationName + ' ' +
      getComputedStyle(f.querySelector('.wf-spin')).animationDuration : null,
    spinNow: f ? getComputedStyle(f.querySelector('.wf-spin')).transform : null,
    card: (() => { const c = document.querySelector('.lock-card').getBoundingClientRect();
      return [Math.round(c.x), Math.round(c.y), Math.round(c.width), Math.round(c.height)]; })(),
  };
}"""

ANGLE = """(p) => {
  const sled = document.querySelector('#wf-sled');
  const a = sled.getAnimations().find(x => /wfSledRise/.test(x.animationName));
  if (!a) return null;
  a.pause();
  a.currentTime = 20000 * (p >= 1 ? 0.999 : p);
  const m = new DOMMatrix(getComputedStyle(sled).transform);
  return { x: Math.round(m.e * 10) / 10, y: Math.round(m.f * 10) / 10,
           rot: Math.round(Math.atan2(m.b, m.a) * 1800 / Math.PI) / 10 };
}"""

DATEPICK = """() => {
  const lab = document.querySelector('.date-pick');
  const inp = lab.querySelector('input');
  const r = lab.getBoundingClientRect();
  return {
    mon: lab.getAttribute('data-mon'), day: lab.getAttribute('data-day'),
    after: getComputedStyle(lab, '::after').content,
    size: [Math.round(r.width), Math.round(r.height)],
    input: [inp.type, inp.value, Math.round(inp.getBoundingClientRect().width)],
    dateDay: document.querySelector('#date-day').textContent,
    today: TT.todayKst(),
  };
}"""


def run(b, label, width, height, mobile, shot_name):
    ctx = b.new_context(viewport={'width': width, 'height': height},
                        device_scale_factor=2, is_mobile=mobile, has_touch=mobile)
    errs = []
    pg = ctx.new_page()
    pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.goto(URL, wait_until='load')
    pg.wait_for_timeout(1500)
    a = pg.evaluate(PROBE)
    pg.wait_for_timeout(1200)
    b2 = pg.evaluate(PROBE)

    pts = {p: pg.evaluate(ANGLE, p) for p in (0.0, 0.2, 0.5, 0.75, 1.0)}
    ang = round(math.degrees(math.atan2(-(pts[1.0]['y'] - pts[0.0]['y']), pts[1.0]['x'] - pts[0.0]['x'])), 1)

    print('[' + label + '] %dx%d' % (width, height))
    for k in a:
        print('   %-13s %s' % (k, a[k]))
    print('   spin moved : %s -> %s' % (a['spinNow'], b2['spinNow']))
    print('   path       : %s' % [pts[p] for p in (0.0, 0.5, 0.75, 1.0)])
    print('   angle      : %s°  (dx %s / dy %s)' % (ang, pts[1.0]['x'] - pts[0.0]['x'], pts[1.0]['y'] - pts[0.0]['y']))

    # 전달용 스크린샷 — 궤적 중간(잘 보이는 지점)에서
    for frac, tag in ((0.34, ''), (0.58, '-b')):
        pg.evaluate(ANGLE, frac)
        pg.wait_for_timeout(120)
        path = os.path.join(SHOTS, shot_name + tag + '.png')
        pg.screenshot(path=path)
        print('   →', path)

    # 잠금 해제 후 — 겨울 연출 사라짐 + 날짜 배지
    pg.evaluate("""() => { document.querySelector('#wf-sled').getAnimations().forEach(a => a.cancel()); }""")
    unlock(pg, '1119')
    pg.wait_for_timeout(1500)
    after = pg.evaluate("""() => ({
      layer: getComputedStyle(document.querySelector('#winter-fx')).display,
      sled: Math.round(document.querySelector('#wf-sled').getBoundingClientRect().width),
      lock: getComputedStyle(document.querySelector('#lock-screen')).display })""")
    dp = pg.evaluate(DATEPICK)
    print('   unlocked   :', after)
    print('   date-pick  :', dp)
    pg.locator('.datebar').screenshot(path=os.path.join(SHOTS, '1210-datepick-%s.png' % label))
    print('   →', os.path.join(SHOTS, '1210-datepick-%s.png' % label))
    print('   console errors:', errs if errs else 'none')
    print()
    ctx.close()
    return {'probe': a, 'angle': ang, 'datepick': dp, 'errors': errs, 'unlocked': after}


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        run(b, 'desktop', 1280, 800, False, '1210-winter-desktop-v2')
        run(b, 'mobile', 390, 844, True, '1210-winter-mobile-v2')
        b.close()
