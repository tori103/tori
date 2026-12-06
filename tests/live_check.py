#!/usr/bin/env python3
"""라이브(tori30.com) 확인 — 실제 배포본에서 첫 터치 입력·인사 시간·마켓뷰 색/라벨·콘솔 오류·스크린샷."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from harness import sync_playwright, unlock, new_context

SHOTS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'shots'))
URL = 'https://tori30.com/'

with sync_playwright() as pw:
    b = pw.chromium.launch()

    # ---------------------------------------------------------------- 390 모바일 — 첫 터치·인사 시간
    print('\n[390 모바일] 첫 터치로 비밀번호 입력 · 인사 2.8/3.8/2.8초')
    ctx = new_context(b, mobile=True)
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    pg.goto(URL, wait_until='load')
    pg.wait_for_selector('#lock-input', state='visible')
    pg.wait_for_timeout(800)
    ACTIVE = "() => document.activeElement ? (document.activeElement.id || document.activeElement.tagName) : null"
    print('  첫 화면 activeElement:', pg.evaluate(ACTIVE))
    box = pg.query_selector('#lock-input').bounding_box()
    cx, cy = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
    pg.touchscreen.tap(cx, cy)
    pg.wait_for_timeout(250)
    print('  입력칸 탭 뒤 activeElement:', pg.evaluate(ACTIVE))
    pg.keyboard.type('1119')
    print('  입력된 값:', repr(pg.evaluate("() => document.querySelector('#lock-input').value")))
    # 인사 표시 시간(관측은 새로 연 화면에서)
    g = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                      user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1').new_page()
    g.goto(URL, wait_until='load')
    g.wait_for_selector('#lock-input', state='visible')
    GREET = """(sec) => new Promise((resolve) => {
        const el = document.querySelector('.tori-bubble.is-lock');
        const txt = el && (el.querySelector('.tb-txt') || el);
        if (!txt) return resolve(null);
        const t0 = performance.now();
        const out = [{ ms: 0, t: txt.textContent.trim(), dur: getComputedStyle(el).animationDuration }];
        const mo = new MutationObserver(() => out.push({ ms: Math.round(performance.now() - t0),
            t: txt.textContent.trim(), dur: getComputedStyle(el).animationDuration }));
        mo.observe(txt, { childList: true, characterData: true, subtree: true });
        setTimeout(() => { mo.disconnect(); resolve({ changes: out,
            ms: (TT && TT.lockGreetings) ? TT.lockGreetings.ms : null }); }, sec * 1000);
    })"""
    gr = g.evaluate(GREET, 9.9)
    ch = gr['changes']
    print('  문구별 표시 시간:', gr['ms'])
    for c in ch:
        print('   %6.2fs %-5s %s' % (c['ms'] / 1000.0, c['dur'], c['t']))
    print('  간격(초):', [round((ch[i + 1]['ms'] - ch[i]['ms']) / 1000.0, 2) for i in range(len(ch) - 1)])

    # ---------------------------------------------------------------- 마켓뷰 색·라벨 (390)
    unlock(pg)
    pg.wait_for_timeout(1400)
    mk = pg.evaluate("""() => { const c = (k) => document.querySelector('.mcard[data-key="' + k + '"]');
        const name = (k) => (c(k).querySelector('.mc-name') || {}).textContent;
        const inp = (k) => getComputedStyle(c(k).querySelector('.mc-input')).color;
        const pct = (k) => getComputedStyle(c(k).querySelector('.mc-pct')).color;
        return { title: (document.querySelector('.mf-head h3') || {}).textContent,
                 names: ['kospi', 'kosdaq', 'futures'].map(name),
                 nameSize: getComputedStyle(c('kospi').querySelector('.mc-name')).fontSize,
                 colors: ['kospi', 'kosdaq', 'futures'].map(inp),
                 pctColors: ['kospi', 'kosdaq', 'futures'].map(pct) }; }""")
    print('  마켓뷰:', mk)
    pg.evaluate("""() => { document.querySelector('#market-fixed').scrollIntoView(); window.scrollBy(0, -132); }""")
    pg.wait_for_timeout(400)
    clip = pg.evaluate("""() => { const h = document.querySelector('.mf-head').getBoundingClientRect();
        const g = document.querySelector('.mf-grid').getBoundingClientRect();
        const y = Math.max(0, h.top - 2);
        return { x: 0, y: y, width: innerWidth, height: (g.bottom + 12) - y }; }""")
    pg.screenshot(path=os.path.join(SHOTS, 'market-vivid-390-real.png'), clip=clip)
    # 상승 빨강·하락 파랑을 함께 보여 주는 확인용(표시만 바꾼다 — 저장·발행 없음)
    pg.evaluate("""() => { const e = TT.entryOf(TT.state.ui.date);
        e.scenario.kospi = { value: '5,241.55', pct: 1.22, trend: 'up', asOf: '12/04 장 마감', status: 'CLOSE' };
        e.scenario.kosdaq = { value: '711.39', pct: -3.87, trend: 'down', asOf: '12/04 장 마감', status: 'CLOSE' };
        e.scenario.futures = { value: '815.90', pct: 0.64, trend: 'up', asOf: '12/04 장 마감', status: 'CLOSE' };
        TT.renderAll(); document.querySelector('#market-fixed').scrollIntoView(); window.scrollBy(0, -132); }""")
    pg.wait_for_timeout(500)
    clip = pg.evaluate("""() => { const h = document.querySelector('.mf-head').getBoundingClientRect();
        const g = document.querySelector('.mf-grid').getBoundingClientRect();
        const y = Math.max(0, h.top - 2);
        return { x: 0, y: y, width: innerWidth, height: (g.bottom + 12) - y }; }""")
    pg.screenshot(path=os.path.join(SHOTS, 'market-vivid-390.png'), clip=clip)
    print('  저장:', os.path.join(SHOTS, 'market-vivid-390.png'), '+ market-vivid-390-real.png')
    print('  errors:', errs[:5])

    # ---------------------------------------------------------------- 1440 데스크톱 — 잠금 해제 후 기본 점검
    print('\n[1440 데스크톱]')
    ctx2 = new_context(b)
    pg2 = ctx2.new_page()
    errs2 = []
    pg2.on('pageerror', lambda e: errs2.append(str(e)))
    pg2.on('console', lambda m: errs2.append('console: ' + m.text) if m.type == 'error' else None)
    pg2.goto(URL, wait_until='load')
    pg2.wait_for_timeout(1200)
    print('  title:', pg2.title())
    unlock(pg2)
    pg2.wait_for_timeout(1500)
    info = pg2.evaluate("""() => ({
        mode: document.documentElement.getAttribute('data-mode'),
        market: document.documentElement.getAttribute('data-market'),
        pattern: !!document.querySelector('#pattern-stats .pattern-panel'),
        particles: (window.TT && TT.particles) ? TT.particles.running() : null,
        tags: (window.TT && TT.tags) ? TT.tags.list : null,
        hdrBubbleDur: getComputedStyle(document.querySelector('.tori-bubble.is-header')).animationDuration,
        date: (window.TT) ? TT.state.ui.date : null,
        docW: document.documentElement.scrollWidth, win: window.innerWidth
    })""")
    print('  info:', info)
    pg2.screenshot(path=os.path.join(SHOTS, 'live-tori30-desktop.png'))
    print('  errors:', errs2[:5])
    b.close()
