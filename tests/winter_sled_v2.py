#!/usr/bin/env python3
"""겨울 연출 v2 확인 — 산타 PNG 일러스트 + 완만한 대각선 궤적.

데스크톱 1280×800 / 모바일 390×844 / 라이트 / reduced-motion 에서
  · 잠금 화면에만 보이고 잠금 해제하면 사라지는지
  · PNG 가 실제로 로드되는지(naturalWidth) · 표시 크기
  · 궤적이 수평에 가까운 완만한 대각선인지(샘플 두 점으로 각도 계산)
  · 눈꽃 360도 회전·낙하가 도는지 · 클릭 가로채기 없는지 · 콘솔 에러 0
를 확인하고 스크린샷을 남긴다.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import sync_playwright, serve  # noqa: E402

OUTDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'winter')
os.makedirs(OUTDIR, exist_ok=True)
PORT = None

METRICS = """() => {
  const sled = document.querySelector('#wf-sled');
  const img = sled ? sled.querySelector('img') : null;
  const layer = document.querySelector('#winter-fx');
  const flakes = Array.from(document.querySelectorAll('#wf-snow .wf-flake'));
  const first = flakes[0] || null;
  const sb = sled ? sled.getBoundingClientRect() : null;
  const cs = sled ? getComputedStyle(sled) : null;
  const ics = img ? getComputedStyle(img) : null;
  return {
    enabled: window.TT && TT.winterFx ? TT.winterFx.enabled() : null,
    winterAttr: document.documentElement.getAttribute('data-winter-fx'),
    locked: document.documentElement.hasAttribute('data-locked'),
    layerDisplay: layer ? getComputedStyle(layer).display : null,
    layerPE: layer ? getComputedStyle(layer).pointerEvents : null,
    layerZ: layer ? getComputedStyle(layer).zIndex : null,
    imgSrc: img ? img.getAttribute('src') : null,
    imgNatural: img ? [img.naturalWidth, img.naturalHeight] : null,
    imgComplete: img ? img.complete : null,
    imgBlend: ics ? ics.mixBlendMode : null,
    sledBox: sb ? [Math.round(sb.x), Math.round(sb.y), Math.round(sb.width), Math.round(sb.height)] : null,
    sledAnim: cs ? cs.animationName + ' / ' + cs.animationDuration + ' / ' + cs.opacity : null,
    sledTransform: cs ? cs.transform : null,
    flakeCount: flakes.length,
    flakeSize: first ? [getComputedStyle(first).width, getComputedStyle(first).height] : null,
    flakeOpacity: first ? getComputedStyle(first).opacity : null,
    flakeSpin: first ? getComputedStyle(first.querySelector('.wf-spin')).animationName + ' ' +
      getComputedStyle(first.querySelector('.wf-spin')).animationDuration +
      ' ' + getComputedStyle(first.querySelector('.wf-spin')).animationDirection : null,
    spinTransform: first ? getComputedStyle(first.querySelector('.wf-spin')).transform : null,
    fallTransform: first ? getComputedStyle(first).transform : null,
    cardTop: (() => { const c = document.querySelector('.lock-card').getBoundingClientRect();
                      return [Math.round(c.x), Math.round(c.y), Math.round(c.width), Math.round(c.height)]; })(),
    inputHit: (() => {
      const i = document.querySelector('#lock-input').getBoundingClientRect();
      const el = document.elementFromPoint(Math.round(i.x + i.width / 2), Math.round(i.y + i.height / 2));
      return el ? (el.id || el.tagName) : null;
    })(),
  };
}"""

# 궤적 각도 측정: 애니메이션을 멈추고 특정 진행률로 고정한 뒤 translate 값 비교
ANGLE = """(p) => {
  const sled = document.querySelector('#wf-sled');
  const a = sled.getAnimations().find(x => x.animationName === 'wfSledRise' || x.animationName === 'wfSledRiseSm');
  if (!a) return null;
  a.pause();
  a.currentTime = 20000 * p;
  if (p >= 1) a.currentTime = 19999;
  const m = new DOMMatrix(getComputedStyle(sled).transform);
  const r = Math.atan2(-m.f, m.e);          // 위로 갈수록 +, 수평 기준 각도
  const deg = Math.atan2(-(new DOMMatrix(getComputedStyle(sled).transform)).f, 0) * 0 + r;
  return { p: p, x: Math.round(m.e * 10) / 10, y: Math.round(m.f * 10) / 10,
           rot: Math.round(Math.atan2(m.b, m.a) * 180 / Math.PI * 10) / 10 };
}"""


def run(pw, label, width, height, mobile, theme='dark'):
    browser = pw.chromium.launch()
    ctx = browser.new_context(viewport={'width': width, 'height': height},
                              device_scale_factor=2, is_mobile=mobile, has_touch=mobile)
    if theme == 'light':
        ctx.add_init_script("try{localStorage.setItem('tori.stockjournal.theme','light');}catch(e){}")
    errors = []
    pg = ctx.new_page()
    pg.on('console', lambda m: errors.append((m.type, m.text)) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errors.append(('pageerror', str(e))))
    pg.goto('http://127.0.0.1:%d/index.html' % PORT, wait_until='load')
    pg.wait_for_timeout(1500)
    a = pg.evaluate(METRICS)
    pg.wait_for_timeout(1200)
    b = pg.evaluate(METRICS)

    pts = [pg.evaluate(ANGLE, p) for p in (0.0, 0.2, 0.5, 0.75, 1.0)]
    ang = None
    if pts[0] and pts[-1]:
        dx = pts[-1]['x'] - pts[0]['x']
        dy = pts[-1]['y'] - pts[0]['y']
        ang = round(math.degrees(math.atan2(-dy, dx)), 1)

    print('[%s] %dx%d  theme=%s' % (label, width, height, theme))
    for k in sorted(a):
        print('   %-14s %s' % (k, a[k]))
    print('   moved      %s -> %s' % (a['sledBox'], b['sledBox']))
    print('   spin       %s -> %s' % (a['spinTransform'], b['spinTransform']))
    print('   fall       %s -> %s' % (a['fallTransform'], b['fallTransform']))
    print('   path       %s' % pts)
    print('   angle      %s°  (dx=%s dy=%s)' % (ang, (pts[-1]['x'] - pts[0]['x']) if pts[0] else '?',
                                                (pts[-1]['y'] - pts[0]['y']) if pts[0] else '?'))

    for frac, tag in ((0.32, ''), (0.62, '-b')):
        pg.evaluate(ANGLE, frac)
        pg.wait_for_timeout(120)
        shot = os.path.join(OUTDIR, 'local-winter-v2-%s%s.png' % (label, tag))
        pg.screenshot(path=shot)
        print('   →', shot)

    # 확대 확인용
    pg.evaluate("""() => {
      const s = document.querySelector('#wf-sled');
      const all = s.getAnimations(); all.forEach(a => a.cancel());
      s.style.animation = 'none'; s.style.opacity = '1';
      s.style.transform = 'none'; s.style.width = '420px'; s.style.left = '20px'; s.style.top = '180px';
      const i = s.querySelector('img'); if (i) i.style.animation = 'none';
    }""")
    pg.wait_for_timeout(300)
    pg.locator('#wf-sled').screenshot(path=os.path.join(OUTDIR, 'local-santa-big-v2-%s.png' % label))

    # 잠금 해제 후 사라지는지
    pg.reload(wait_until='load')
    pg.wait_for_timeout(600)
    pg.fill('#lock-input', '1119')
    pg.click('#lock-submit')
    pg.wait_for_function("() => !document.documentElement.hasAttribute('data-locked')", timeout=8000)
    pg.wait_for_timeout(400)
    after = pg.evaluate("""() => ({
      layerDisplay: getComputedStyle(document.querySelector('#winter-fx')).display,
      sledBox: (() => { const r = document.querySelector('#wf-sled').getBoundingClientRect(); return Math.round(r.width); })(),
      lockDisplay: getComputedStyle(document.querySelector('#lock-screen')).display,
      flakes: document.querySelectorAll('#wf-snow .wf-flake').length
    })""")
    print('   unlocked →', after)
    print('   console errors:', errors if errors else 'none')
    print()
    ctx.close()
    browser.close()


def run_reduced(pw):
    browser = pw.chromium.launch()
    ctx = browser.new_context(viewport={'width': 1280, 'height': 800}, reduced_motion='reduce')
    pg = ctx.new_page()
    pg.goto('http://127.0.0.1:%d/index.html' % PORT, wait_until='load')
    pg.wait_for_timeout(900)
    print('[reduced-motion]', pg.evaluate("""() => {
      const l = document.querySelector('#winter-fx');
      return { display: getComputedStyle(l).display,
               sled: document.querySelector('#wf-sled').getBoundingClientRect().width,
               flakes: document.querySelectorAll('#wf-snow .wf-flake').length };
    }"""))
    ctx.close()
    browser.close()


if __name__ == '__main__':
    httpd = serve()
    globals()['PORT'] = int(httpd.server_address[1])
    try:
        with sync_playwright() as pw:
            run(pw, 'desktop', 1280, 800, False)
            run(pw, 'mobile', 390, 844, True)
            run(pw, 'light', 1280, 800, False, theme='light')
            run_reduced(pw)
    finally:
        httpd.shutdown()
