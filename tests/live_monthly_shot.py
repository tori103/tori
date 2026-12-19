import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import sync_playwright, unlock
DL='/workspace/downloads'
with sync_playwright() as pw:
    b=pw.chromium.launch()
    ctx=b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True,
        user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
    pg=ctx.new_page(); pg.goto('https://tori30.com/?v=1219shot', wait_until='load'); pg.wait_for_timeout(1500)
    unlock(pg,'2027'); pg.wait_for_timeout(1400)
    pg.click('#tab-monthly'); pg.wait_for_selector('#mly-all-block .mly-day'); pg.wait_for_timeout(500)
    pg.set_viewport_size({'width':390,'height':1250}); pg.wait_for_timeout(300)
    pg.click('.mly-summary .kpi-tap[data-filter="good"]'); pg.wait_for_selector('#mly-filter-block'); pg.wait_for_timeout(700)
    pg.evaluate("() => { const el=document.querySelector('.mly-summary'); const h=document.querySelector('.topbar'); const hh=h?Math.min(h.getBoundingClientRect().height,260):0; window.scrollTo(0, el.getBoundingClientRect().top+window.scrollY-hh-8); }")
    pg.wait_for_timeout(400); pg.screenshot(path=os.path.join(DL,'monthly-kpi-filter-check-2026-12-19.png'))
    print('ok')
    b.close()
