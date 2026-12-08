#!/usr/bin/env python3
"""잠금 화면 인사 4문구 확인 — 390px(모바일)·1440px에서 각 문구를 한 장씩 남기고,
말풍선이 카드/화면 밖으로 넘치거나 글자가 잘리지 않는지 잰다.

사용:
    python3 tests/lock_4shot.py                 # 로컬 index.html
    python3 tests/lock_4shot.py https://tori30.com/
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness  # noqa: E402
from harness import sync_playwright  # noqa: E402

ROOT = harness.ROOT
URL = sys.argv[1] if len(sys.argv) > 1 else None
OUTDIR = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'tests', 'out')

INFO = """() => {
    const el = document.querySelector('.tori-bubble.is-lock');
    const txt = el.querySelector('.tb-txt') || el;
    const card = document.querySelector('.lock-card');
    const eb = el.getBoundingClientRect(), cb = card.getBoundingClientRect(), tb = txt.getBoundingClientRect();
    const cs = getComputedStyle(el), ts = getComputedStyle(txt);
    const scene = document.querySelector('#lock-screen') || card;
    const sb = scene.getBoundingClientRect();
    return {
      text: txt.textContent.trim(),
      oneLine: el.classList.contains('is-oneline'),
      font: ts.fontSize,
      lines: Math.round(tb.height / parseFloat(ts.lineHeight)),
      bubble: [Math.round(eb.left), Math.round(eb.top), Math.round(eb.right), Math.round(eb.bottom)],
      card: [Math.round(cb.left), Math.round(cb.top), Math.round(cb.right), Math.round(cb.bottom)],
      txt: [Math.round(tb.left), Math.round(tb.top), Math.round(tb.right), Math.round(tb.bottom)],
      scene: [Math.round(sb.left), Math.round(sb.top), Math.round(sb.right), Math.round(sb.bottom)],
      opacity: cs.opacity,
      ms: (window.TT && TT.lockGreetings && TT.lockGreetings.ms) || null,
      list: (window.TT && TT.lockGreetings && TT.lockGreetings.list) || null,
      overRight: Math.round(eb.right - cb.right),
      overBottom: Math.round(eb.bottom - cb.bottom),
      overTop: Math.round(cb.top - eb.top),
      txtClipped: Math.round(tb.right - eb.right) > 0 || Math.round(tb.bottom - eb.bottom) > 0,
    };
}"""


def run(width):
    os.makedirs(OUTDIR, exist_ok=True)
    httpd = harness.serve()
    url = URL or (harness.ORIGIN + '/index.html')
    out = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        ctx = b.new_context(viewport={'width': width, 'height': 844 if width < 500 else 900},
                            device_scale_factor=2 if width < 500 else 1)
        pg = ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(url, wait_until='load')
        pg.wait_for_timeout(500)
        n = pg.evaluate("() => (window.TT && TT.lockGreetings && TT.lockGreetings.list || []).length")
        print('url:', url, '| 문구 수:', n)
        # 1번 문구로 맞추고, 화면을 한 번 비운 뒤 문구별로 잰다(애니메이션이 다 펼쳐진 시점)
        pg.evaluate("""() => {
            const list = TT.lockGreetings.list;
            for (let i = 0; i < list.length * 2; i++) {
              if (TT.lockGreetings.current() === list[0]) break;
              TT.lockGreetings.next();
            }
        }""")
        for i in range(n):
            # 표시 시간의 55% 지점(말풍선이 다 펼쳐진 순간)까지 기다린다
            pg.wait_for_timeout(1300)
            info = pg.evaluate(INFO)
            path = os.path.join(OUTDIR, 'lock4-%d-%dpx.png' % (i + 1, width))
            pg.locator('#lock-screen').screenshot(path=path)
            info['shot'] = path
            out.append(info)
            print(json.dumps(info, ensure_ascii=False))
            pg.evaluate("() => TT.lockGreetings.next()")
        print('errors:', errs[:4])
        b.close()
    httpd.shutdown()
    return out


if __name__ == '__main__':
    bad = []
    widths = [int(a) for a in sys.argv[3:]] or [390, 1440]
    for w in widths:
        for info in run(w):
            if info['overRight'] > 0 or info['overBottom'] > 0 or info['overTop'] > 0 or info['txtClipped']:
                bad.append((w, info['text'], info['overRight'], info['overBottom'], info['txtClipped']))
    print('RESULT:', 'OK — 4문구 모두 카드 안에 들어온다' if not bad else 'FAIL %s' % (bad,))
    sys.exit(0 if not bad else 1)
