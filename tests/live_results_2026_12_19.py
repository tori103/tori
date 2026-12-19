#!/usr/bin/env python3
"""라이브 검증 — https://tori30.com 모바일 390x844 · 게스트(2027)/관리자(1119)
1) 📈 추천주결과 탭 (4탭 바·KPI·그룹 필터·5컬럼 표·라이트/다크)
2) 📅 매매일지 월별 요약 카드(Good-T·Bad-T·🔥 상한가) 클릭 필터
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import sync_playwright, unlock, collect_errors  # noqa: E402

DL = '/workspace/downloads'
URL = 'https://tori30.com/?v=1219results'


def shot_at(pg, sel, path, offset=8):
    pg.evaluate("(a) => { const el = document.querySelector(a.sel); const hdr = document.querySelector('.topbar') || document.querySelector('header'); const hh = hdr ? Math.max(0, Math.min(hdr.getBoundingClientRect().height, 260)) : 0; if (el) window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - hh - a.offset); }", {'sel': sel, 'offset': offset})
    pg.wait_for_timeout(350)
    pg.screenshot(path=path, full_page=False)


def run(b, pw, mode, password, mobile=True, tag='guest'):
    ctx = b.new_context(viewport={'width': 390, 'height': 844} if mobile else {'width': 1280, 'height': 950},
                        device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile,
                        user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1' if mobile else None)
    errs, resp = [], []
    pg = ctx.new_page()
    collect_errors(pg, errs)
    pg.on('response', lambda r: resp.append((r.status, r.url.split('/')[-1].split('?')[0])) if ('performance.json' in r.url or 'index.json' in r.url or r.url.rstrip('/').endswith('tori30.com')) else None)
    pg.goto(URL, wait_until='load')
    pg.wait_for_timeout(1500)
    unlock(pg, password)
    pg.wait_for_timeout(1500)
    print('\n== LIVE %s %s' % (mode, tag))
    print('   responses:', resp[-5:])

    # ---- 📈 추천주결과 ----
    pg.click('#tab-results')
    pg.wait_for_selector('.pf-row', timeout=10000)
    pg.wait_for_timeout(600)
    a = pg.evaluate("""() => ({
      tabs: [...document.querySelectorAll('.tabs .tab')].map(t => ({ id: t.id, txt: t.innerText.replace(/\\s+/g,' ').trim(), act: t.classList.contains('is-active'), y: Math.round(t.getBoundingClientRect().top), sw: t.scrollWidth, cw: t.clientWidth })),
      active: document.querySelector('.tabs').getAttribute('data-active'),
      cnt: document.querySelector('#cnt-results') ? document.querySelector('#cnt-results').innerText.trim() : null,
      kpis: [...document.querySelectorAll('.pf-kpi')].map(k => k.innerText.replace(/\\s+/g,' ').trim()),
      chips: [...document.querySelectorAll('.pf-chips .rp-chip')].map(c => c.innerText.replace(/\\s+/g,' ').trim()),
      rows: [...document.querySelectorAll('.pf-row')].map(r => r.innerText.replace(/\\s+/g,' ').trim()),
      thead: document.querySelector('.pf-thead') ? getComputedStyle(document.querySelector('.pf-thead')).display : null,
      docW: document.documentElement.scrollWidth, winW: window.innerWidth,
      theme: document.documentElement.getAttribute('data-theme'),
    })""")
    print('   tabs:', a['tabs'])
    print('   kpis:', a['kpis'])
    print('   chips:', a['chips'], 'rows:', len(a['rows']), 'cnt:', a['cnt'])
    print('   row1:', a['rows'][0] if a['rows'] else None)
    assert len(a['tabs']) == 4 and a['active'] == 'results' and a['tabs'][3]['act']
    assert all(t['sw'] <= t['cw'] + 1 for t in a['tabs']) and max(t['y'] for t in a['tabs']) - min(t['y'] for t in a['tabs']) <= 2
    assert '8건' in a['kpis'][0] and '87.5%' in a['kpis'][1] and '+4.86%' in a['kpis'][2] and '+7.75%' in a['kpis'][3], a['kpis']
    assert len(a['rows']) == 8 and a['cnt'] == '8'
    assert a['docW'] <= a['winW'] + 1

    if mode == 'guest' and mobile:
        shot_at(pg, '.tabs', os.path.join(DL, 'results-tab-check-2026-12-19.png'))
        # 전체 화면(세로로 긴) 보조 캡처
        pg.set_viewport_size({'width': 390, 'height': 1900})
        pg.wait_for_timeout(400)
        shot_at(pg, '.tabs', os.path.join(DL, 'results-tab-check-2026-12-19-full.png'))
        pg.set_viewport_size({'width': 390, 'height': 844})
        pg.wait_for_timeout(300)
        # 필터
        pg.click('.pf-chips .rp-chip[data-group="리포트 TOP 5"]'); pg.wait_for_timeout(300)
        n1 = pg.evaluate("() => document.querySelectorAll('.pf-row').length")
        pg.click('.pf-chips .rp-chip[data-group="개별 분석"]'); pg.wait_for_timeout(300)
        n2 = pg.evaluate("() => document.querySelectorAll('.pf-row').length")
        pg.click('.pf-chips .rp-chip[data-group="토비 PICK 3"]'); pg.wait_for_timeout(300)
        emp = pg.evaluate("() => (document.querySelector('.pf-empty')||{}).innerText || ''")
        pg.click('.pf-chips .rp-chip[data-group="전체"]'); pg.wait_for_timeout(300)
        print('   filter rows:', n1, n2, 'empty:', emp.replace('\n', ' ')[:50])
        assert n1 == 5 and n2 == 3 and '토비 PICK 3' in emp

        # ---- 📅 매매일지 KPI 필터 ----
        pg.click('#tab-monthly')
        pg.wait_for_selector('#mly-all-block .mly-day', timeout=10000)
        pg.wait_for_timeout(500)
        m0 = pg.evaluate("""() => ({
          cards: [...document.querySelectorAll('.mly-summary .mly-kpi')].map(c => ({ tag: c.tagName, txt: c.innerText.replace(/\\s+/g,' ').trim(), f: c.dataset.filter || '', cur: getComputedStyle(c).cursor })),
          days: document.querySelectorAll('#mly-all-block .mly-day').length })""")
        print('   monthly cards:', m0['cards'])
        assert [c['f'] for c in m0['cards'] if c['tag'] == 'BUTTON'] == ['good', 'bad', 'limitUp']
        assert all(c['cur'] == 'pointer' for c in m0['cards'] if c['tag'] == 'BUTTON')

        pg.evaluate("() => window.scrollTo(0, document.querySelector('.mly-summary').getBoundingClientRect().top + window.scrollY - 150)")
        pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(DL, 'monthly-kpi-before-2026-12-19.png'))

        pg.click('.mly-summary .kpi-tap[data-filter="good"]')
        pg.wait_for_selector('#mly-filter-block', timeout=6000)
        pg.wait_for_timeout(700)
        g = pg.evaluate("""() => ({ bar: (document.querySelector('.mly-fbar')||{}).innerText.replace(/\\s+/g,' ').trim(), thumbs: document.querySelectorAll('#mly-filter-block .ml-thumb').length, days: document.querySelectorAll('#mly-filter-block .mly-fday').length, on: document.querySelector('.kpi-tap.is-on') ? document.querySelector('.kpi-tap.is-on').dataset.filter : '', broken: [...document.querySelectorAll('#mly-filter-block .ml-thumb img')].filter(i => i.complete && i.naturalWidth === 0).length })""")
        print('   good filter:', g)
        assert g['thumbs'] == 111 and g['on'] == 'good' and g['broken'] == 0 and '111장' in g['bar']
        shot_at(pg, '.mly-summary', os.path.join(DL, 'monthly-kpi-filter-check-2026-12-19.png'), offset=-150)

        # 차트 클릭 → 라이트박스
        pg.click('#mly-filter-block .ml-thumb'); pg.wait_for_timeout(700)
        v = pg.evaluate("() => ({ open: !document.querySelector('#viewer').hidden, title: document.querySelector('#viewer-title').innerText.replace(/\\s+/g,' ').trim() })")
        print('   viewer:', v)
        assert v['open'] and '/ 111' in v['title']
        pg.click('[data-act="viewer-close"]'); pg.wait_for_timeout(300)

        # 같은 카드 다시 → 전체 복귀 / Bad-T / 상한가
        pg.click('.mly-summary .kpi-tap[data-filter="good"]'); pg.wait_for_timeout(400)
        back = pg.evaluate("() => document.querySelectorAll('#mly-all-block .mly-day').length")
        pg.click('.mly-summary .kpi-tap[data-filter="bad"]'); pg.wait_for_timeout(500)
        bad = pg.evaluate("() => ({ n: document.querySelectorAll('#mly-filter-block .ml-thumb').length, bar: document.querySelector('.mly-fbar').innerText.replace(/\\s+/g,' ').trim() })")
        pg.click('.mly-fclear'); pg.wait_for_timeout(400)
        back2 = pg.evaluate("() => document.querySelectorAll('#mly-all-block .mly-day').length")
        pg.click('.mly-summary .kpi-tap[data-filter="limitUp"]'); pg.wait_for_timeout(700)
        lu = pg.evaluate("() => ({ n: document.querySelectorAll('#mly-filter-block .ml-thumb').length, bar: document.querySelector('.mly-fbar').innerText.replace(/\\s+/g,' ').trim(), broken: [...document.querySelectorAll('#mly-filter-block .ml-thumb img')].filter(i => i.complete && i.naturalWidth === 0).length })")
        print('   toggle back days:', back, 'bad:', bad, 'clear back:', back2, 'lu:', lu)
        assert back == 16 and bad['n'] == 35 and back2 == 16 and lu['n'] == 16 and lu['broken'] == 0
        shot_at(pg, '.mly-summary', os.path.join(DL, 'monthly-kpi-limitup-2026-12-19.png'), offset=-150)
        pg.click('#mly-filter-block .ml-thumb'); pg.wait_for_timeout(700)
        v2 = pg.evaluate("() => ({ open: !document.querySelector('#viewer').hidden, title: document.querySelector('#viewer-title').innerText.replace(/\\s+/g,' ').trim() })")
        print('   lu viewer:', v2)
        assert v2['open'] and '/ 16' in v2['title'] and '상한가' in v2['title']
        pg.click('[data-act="viewer-close"]'); pg.wait_for_timeout(200)

    print('   console errors:', errs if errs else 'none')
    assert not errs, errs[:3]
    ctx.close()


if __name__ == '__main__':
    os.makedirs(DL, exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        run(b, pw, 'guest', '2027', True, 'mobile')
        run(b, pw, 'guest', '2027', False, 'desktop')
        run(b, pw, 'admin', '1119', True, 'mobile')
        b.close()
    print('\nLIVE VERIFY OK')
