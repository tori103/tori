#!/usr/bin/env python3
"""날짜 선택 버튼(.date-pick) 미니 달력 배지 확인 — 📅 이모지(JUL 17) 제거 + 오늘 날짜 표시."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import sync_playwright, serve  # noqa: E402

OUTDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'datepick')
os.makedirs(OUTDIR, exist_ok=True)
PORT = None

PROBE = """() => {
  const lab = document.querySelector('.date-pick');
  if (!lab) return null;
  const cs = getComputedStyle(lab);
  const before = getComputedStyle(lab, '::before');
  const after = getComputedStyle(lab, '::after');
  const r = lab.getBoundingClientRect();
  const inp = lab.querySelector('input');
  const ir = inp.getBoundingClientRect();
  return {
    dataMon: lab.getAttribute('data-mon'),
    dataDay: lab.getAttribute('data-day'),
    afterContent: after.content,
    beforeContent: before.content,
    afterFont: after.fontSize + ' / ' + after.fontWeight + ' / ' + after.color,
    size: [Math.round(r.width), Math.round(r.height)],
    inputSize: [Math.round(ir.width), Math.round(ir.height)],
    inputType: inp.type,
    inputValue: inp.value,
    inputOpacity: getComputedStyle(inp).opacity,
    emojiLeft: !!document.body.innerHTML.match(/content:\\s*["']\\ud83d\\udcc5/),
    todayKst: new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10),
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
    pg.wait_for_timeout(700)
    pg.fill('#lock-input', '1119')
    pg.click('#lock-submit')
    pg.wait_for_function("() => !document.documentElement.hasAttribute('data-locked')", timeout=8000)
    pg.wait_for_timeout(800)
    info = pg.evaluate(PROBE)
    print('[%s] %dx%d theme=%s' % (label, width, height, theme))
    for k in info:
        print('   %-13s %s' % (k, info[k]))
    bar = pg.locator('.datebar')
    bar.screenshot(path=os.path.join(OUTDIR, 'datebar-%s.png' % label))
    pg.locator('.date-pick').screenshot(path=os.path.join(OUTDIR, 'datepick-%s.png' % label))
    print('   →', os.path.join(OUTDIR, 'datebar-%s.png' % label))
    print('   console errors:', errors if errors else 'none')
    print()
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
    finally:
        httpd.shutdown()
