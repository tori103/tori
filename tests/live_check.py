#!/usr/bin/env python3
"""라이브(tori30.com) 확인 — 실제 배포본에서 잠금 해제·새 기능·콘솔 오류·스크린샷."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from harness import sync_playwright, unlock, OUT

SHOTS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'shots'))
URL = 'https://tori30.com/'

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 1440, 'height': 1000})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    pg.goto(URL, wait_until='load')
    pg.wait_for_timeout(1200)
    print('title:', pg.title())
    print('has lock:', pg.evaluate("() => !!document.querySelector('#lock-form')"))
    unlock(pg)
    pg.wait_for_timeout(1500)
    info = pg.evaluate("""() => ({
        mode: document.documentElement.getAttribute('data-mode'),
        market: document.documentElement.getAttribute('data-market'),
        pattern: !!document.querySelector('#pattern-stats .pattern-panel'),
        particles: TT.particles.running(),
        tags: TT.tags.list,
        viewerZ: getComputedStyle(document.querySelector('#viewer')).zIndex,
        liveBadge: !!document.querySelector('#live-badge'),
        hdrBubbleDur: getComputedStyle(document.querySelector('.tori-bubble.is-header')).animationDuration,
        hdrBubble: document.querySelector('.tori-bubble.is-header').textContent.trim(),
        date: TT.state.ui.date,
        entries: Object.keys(TT.state.entries).length,
        hdr: Math.round(document.querySelector('.topbar').getBoundingClientRect().height),
        docW: document.documentElement.scrollWidth, win: window.innerWidth
    })""")
    print('info:', info)
    pg.screenshot(path=os.path.join(SHOTS, 'upgrade-v3-live-site.png'))
    pg.set_viewport_size({'width': 390, 'height': 844})
    pg.wait_for_timeout(600)
    pg.screenshot(path=os.path.join(SHOTS, 'upgrade-v3-live-site-mobile.png'))
    print('errors:', errs[:6])
    b.close()
