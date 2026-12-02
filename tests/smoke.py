#!/usr/bin/env python3
"""빠른 확인 — 페이지 로드 + 관리자/게스트 화면 캡처."""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from harness import serve, new_context, collect_errors, unlock, OUT
from playwright.sync_api import sync_playwright

httpd = serve()
errs = []
with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = new_context(b)
    pg = ctx.new_page()
    collect_errors(pg, errs)
    pg.goto(harness.ORIGIN + '/index.html', wait_until='load')
    pg.wait_for_timeout(600)
    print('lock visible:', pg.is_visible('#lock-form'))
    unlock(pg)
    pg.wait_for_timeout(900)
    print('tab active:', pg.eval_on_selector('.tab.is-active', 'e=>e.textContent.trim()'))
    print('panel head:', pg.eval_on_selector('#panel h2', 'e=>e.textContent.trim()') if pg.query_selector('#panel h2') else 'NONE')
    pg.set_viewport_size({'width': 1280, 'height': 1400})
    pg.screenshot(path=os.path.join(OUT, 'smoke-desktop.png'), full_page=True)
    pg.click('#tab-journal')
    pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(OUT, 'smoke-journal.png'), full_page=True)
    ctx.close()

    ctx2 = new_context(b, mobile=True)
    pg2 = ctx2.new_page()
    collect_errors(pg2, errs)
    pg2.goto(harness.ORIGIN + '/index.html', wait_until='load')
    unlock(pg2)
    pg2.wait_for_timeout(900)
    pg2.screenshot(path=os.path.join(OUT, 'smoke-mobile.png'), full_page=True)
    ctx2.close()
    b.close()
httpd.shutdown()
print('errors:', errs[:12])
