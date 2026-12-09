#!/usr/bin/env python3
"""겨울 임시 연출(산타 눈썰매 + 회전 눈꽃) 확인 — 잠금 화면 전용.

데스크톱 1280×800 / 모바일 390×844 에서
  · 잠금 화면에만 보이고 잠금 해제하면 사라지는지
  · 눈꽃 개수·회전·낙하 애니메이션이 실제로 도는지
  · 클릭을 가로채지 않는지(pointer-events)
  · 콘솔 에러가 없는지
를 확인하고 스크린샷을 남긴다.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import sync_playwright, serve, OUT  # noqa: E402

OUTDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'winter')
os.makedirs(OUTDIR, exist_ok=True)

METRICS = """() => {
  const sled = document.querySelector('#wf-sled');
  const layer = document.querySelector('#winter-fx');
  const flakes = Array.from(document.querySelectorAll('#wf-snow .wf-flake'));
  const sb = sled ? sled.getBoundingClientRect() : null;
  const cs = sled ? getComputedStyle(sled) : null;
  const first = flakes[0] || null;
  return {
    enabled: window.TT && TT.winterFx ? TT.winterFx.enabled() : null,
    winterAttr: document.documentElement.getAttribute('data-winter-fx'),
    locked: document.documentElement.hasAttribute('data-locked'),
    layerDisplay: layer ? getComputedStyle(layer).display : null,
    layerPE: layer ? getComputedStyle(layer).pointerEvents : null,
    layerZ: layer ? getComputedStyle(layer).zIndex : null,
    santaVisible: !!(sled && sb.width > 0 && cs.display !== 'none'),
    santaBox: sb ? [Math.round(sb.x), Math.round(sb.y), Math.round(sb.width), Math.round(sb.height)] : null,
    santaAnim: cs ? cs.animationName + ' / ' + cs.animationDuration + ' / ' + cs.opacity : null,
    santaPath: sled && sled.querySelector('svg') ? (() => {
      const d = sled.querySelector('#wf-deer path');
      return d ? Math.round(d.getBoundingClientRect().width) : 0;
    })() : 0,
    flakeCount: flakes.length,
    flakeSize: first ? [getComputedStyle(first).width, getComputedStyle(first).height] : null,
    flakeOpacity: first ? getComputedStyle(first).opacity : null,
    flakeFall: first ? getComputedStyle(first).animationName + ' ' + getComputedStyle(first).animationDuration : null,
    flakeSpin: first ? getComputedStyle(first.querySelector('.wf-spin')).animationName + ' ' +
      getComputedStyle(first.querySelector('.wf-spin')).animationDuration +
      ' ' + getComputedStyle(first.querySelector('.wf-spin')).animationDirection : null,
    flakeSway: first ? getComputedStyle(first.querySelector('.wf-sway')).animationName : null,
    spinTransform: first ? getComputedStyle(first.querySelector('.wf-spin')).transform : null,
    fallTransform: first ? getComputedStyle(first).transform : null,
    cardTop: (() => { const c = document.querySelector('.lock-card').getBoundingClientRect();
                      return [Math.round(c.x), Math.round(c.y), Math.round(c.width), Math.round(c.height)]; })(),
    hitTest: (() => {
      const el = document.elementFromPoint(Math.round(window.innerWidth * 0.5), Math.round(window.innerHeight * 0.5));
      return el ? (el.id || el.className || el.tagName) : null;
    })(),
    inputHit: (() => {
      const i = document.querySelector('#lock-input').getBoundingClientRect();
      const el = document.elementFromPoint(Math.round(i.x + i.width / 2), Math.round(i.y + i.height / 2));
      return el ? (el.id || el.tagName) : null;
    })(),
  };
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
    print('[%s] %dx%d' % (label, width, height))
    for k in sorted(a):
        print('   %-14s %s' % (k, a[k]))
    print('   moved: santa %s -> %s' % (a['santaBox'], b['santaBox']))
    print('   spin  %s -> %s' % (a['spinTransform'], b['spinTransform']))
    print('   fall  %s -> %s' % (a['fallTransform'], b['fallTransform']))
    shot = os.path.join(OUTDIR, 'local-winter-%s.png' % label)
    pg.screenshot(path=shot)
    print('   →', shot)

    # 확대 확인용(내부 검토용): 산타를 크게·불투명하게 고정
    pg.evaluate("""() => {
      const s = document.querySelector('#wf-sled');
      s.style.animation = 'none'; s.style.opacity = '1';
      s.style.transform = 'none'; s.style.width = '360px'; s.style.left = '20px'; s.style.top = '20px';
      document.querySelector('#wf-sled .wf-sled-inner').style.animation = 'none';
      document.querySelector('#wf-sled .wf-sled-inner').style.transform = 'none';
    }""")
    pg.wait_for_timeout(300)
    pg.locator('#wf-sled').screenshot(path=os.path.join(OUTDIR, 'local-santa-big-%s.png' % label))
    print('   →', os.path.join(OUTDIR, 'local-santa-big-%s.png' % label))

    # 실제 크기 확인(레티나 2배) — 사용자가 보는 크기 그대로
    for w in (118, 82):
        pg.evaluate("(w) => { const s = document.querySelector('#wf-sled'); s.style.width = w + 'px'; }", w)
        pg.wait_for_timeout(150)
        out = os.path.join(OUTDIR, 'local-santa-%dpx-%s.png' % (w, label))
        pg.locator('#wf-sled').screenshot(path=out)
        print('   →', out)

    # 잠금 해제 후 사라지는지
    pg.reload(wait_until='load')
    pg.wait_for_timeout(600)
    pg.fill('#lock-input', '1119')
    pg.click('#lock-submit')
    pg.wait_for_function("() => !document.documentElement.hasAttribute('data-locked')", timeout=8000)
    pg.wait_for_timeout(400)
    after = pg.evaluate("""() => {
      const layer = document.querySelector('#winter-fx');
      const sled = document.querySelector('#wf-sled');
      return { layerDisplay: getComputedStyle(layer).display,
               santaBox: sled.getBoundingClientRect().width,
               lockDisplay: getComputedStyle(document.querySelector('#lock-screen')).display,
               flakes: document.querySelectorAll('#wf-snow .wf-flake').length };
    }""")
    print('   unlocked →', after)
    print   # noqa
    print('   console errors:', errors if errors else 'none')
    shot2 = os.path.join(OUTDIR, 'local-winter-%s-unlocked.png' % label)
    pg.screenshot(path=shot2)
    ctx.close()
    browser.close()


def run_reduced(pw):
    """prefers-reduced-motion: reduce — 겨울 연출은 숨는다."""
    browser = pw.chromium.launch()
    ctx = browser.new_context(viewport={'width': 1280, 'height': 800}, reduced_motion='reduce')
    pg = ctx.new_page()
    pg.goto('http://127.0.0.1:%d/index.html' % PORT, wait_until='load')
    pg.wait_for_timeout(900)
    print('[reduced-motion]', pg.evaluate("""() => {
      const l = document.querySelector('#winter-fx');
      return { display: getComputedStyle(l).display,
               santa: document.querySelector('#wf-sled').getBoundingClientRect().width,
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
