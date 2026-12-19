#!/usr/bin/env python3
"""📈 추천주결과 탭 — 로컬 서버 · 게스트(2027)/관리자(1119) · 모바일 390x844 · 데스크톱.
실행: python3 tests/results_tab.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from harness import sync_playwright, unlock, new_context, collect_errors, serve, OUT

RESULTS = []


def check(name, ok, detail=''):
    RESULTS.append((name, bool(ok), detail))
    print(('  OK   ' if ok else '  FAIL ') + name + (' — ' + str(detail) if detail else ''))


PROBE_TABS = """() => {
  const tabs = [...document.querySelectorAll('.tabs .tab')];
  const bar = document.querySelector('.tabs').getBoundingClientRect();
  return {
    count: tabs.length,
    bar: [Math.round(bar.x), Math.round(bar.width), Math.round(bar.height)],
    tabs: tabs.map(t => {
      const r = t.getBoundingClientRect();
      const spans = [...t.querySelectorAll('span')].filter(s => s.offsetParent !== null);
      const kids = spans.map(s => { const k = s.getBoundingClientRect(); return [Math.round(k.left), Math.round(k.right), Math.round(k.top), Math.round(k.bottom), s.scrollWidth, s.clientWidth]; });
      return {
        id: t.id, text: t.innerText.replace(/\\s+/g, ' ').trim(), active: t.classList.contains('is-active'),
        rect: [Math.round(r.left), Math.round(r.right), Math.round(r.top), Math.round(r.bottom)],
        scrollW: t.scrollWidth, clientW: t.clientWidth, kids,
        oneLine: kids.length ? (Math.max(...kids.map(k => k[3])) - Math.min(...kids.map(k => k[2])) < 22) : true,
        overflow: t.scrollWidth > t.clientWidth + 1,
      };
    }),
  };
}"""

PROBE_PANEL = """() => {
  const q = (s) => document.querySelector(s);
  const kpis = [...document.querySelectorAll('.pf-kpi')].map(k => ({
    lbl: k.querySelector('.pf-kpi-lbl').innerText.trim(),
    val: k.querySelector('.pf-kpi-val').innerText.trim(),
    sub: k.querySelector('.pf-kpi-sub').innerText.trim(),
  }));
  const chips = [...document.querySelectorAll('.pf-chips .rp-chip')].map(c => ({ t: c.innerText.replace(/\\s+/g, ' ').trim(), on: c.classList.contains('is-on') }));
  const rows = [...document.querySelectorAll('.pf-row')].map(r => ({
    cls: r.className,
    date: r.querySelector('.pf-date b').innerText.trim(),
    name: r.querySelector('.pf-nm').innerText.trim(),
    grp: r.querySelector('.pf-grp').innerText.trim(),
    rec: r.querySelector('.pf-rec').innerText.replace(/\\s+/g, ' ').trim(),
    next: r.querySelector('.pf-next').innerText.replace(/\\s+/g, ' ').trim(),
    high: r.querySelector('.pf-hi').innerText.trim(),
    highColor: getComputedStyle(r.querySelector('.pf-hi')).color,
    pctColor: getComputedStyle(r.querySelector('.pf-pct')).color,
    boxes: [...r.querySelectorAll('.pf-c')].map(c => { const b = c.getBoundingClientRect(); return [c.className.replace('pf-c ', ''), Math.round(b.left), Math.round(b.right), Math.round(b.top), Math.round(b.bottom)]; }),
    overflowX: r.scrollWidth > r.clientWidth + 1,
  }));
  const wrap = q('.pf-wrap');
  const panel = q('#panel');
  return {
    kpis, chips, rows,
    thead: q('.pf-thead') ? { display: getComputedStyle(q('.pf-thead')).display, text: q('.pf-thead').innerText.replace(/\\s+/g, ' ').trim() } : null,
    cntResults: q('#cnt-results') ? q('#cnt-results').innerText.trim() : null,
    activeTab: q('.tabs').getAttribute('data-active'),
    panelOverflowX: panel ? panel.scrollWidth > panel.clientWidth + 1 : null,
    docOverflowX: document.documentElement.scrollWidth > window.innerWidth + 1,
    wrapW: wrap ? Math.round(wrap.getBoundingClientRect().width) : null,
  };
}"""


def run(browser, mode, mobile, tag):
    ctx = new_context(browser, mobile=mobile)
    errs = []
    pg = ctx.new_page()
    collect_errors(pg, errs)
    pg.goto(harness.ORIGIN + '/index.html?test=results', wait_until='load')
    unlock(pg, '2027' if mode == 'guest' else '1119')
    pg.wait_for_timeout(900)
    # 시간대 기본 탭과 무관하게 결과 탭을 연다
    pg.click('#tab-results')
    pg.wait_for_selector('.pf-row', timeout=8000)
    pg.wait_for_timeout(500)
    print('\n== %s / %s' % (mode, tag))
    tabs = pg.evaluate(PROBE_TABS)
    panel = pg.evaluate(PROBE_PANEL)
    print('  tabs:', json.dumps(tabs, ensure_ascii=False))
    print('  kpis:', json.dumps(panel['kpis'], ensure_ascii=False))
    print('  chips:', json.dumps(panel['chips'], ensure_ascii=False))
    print('  thead:', panel['thead'], 'cnt:', panel['cntResults'], 'active:', panel['activeTab'])
    print('  rows:', len(panel['rows']), json.dumps(panel['rows'][0], ensure_ascii=False))
    check('%s %s: 탭 4개·결과 탭 활성' % (mode, tag), tabs['count'] == 4 and panel['activeTab'] == 'results' and tabs['tabs'][3]['active'])
    check('%s %s: 탭 한 줄·넘침 없음' % (mode, tag),
          all(t['oneLine'] and not t['overflow'] for t in tabs['tabs']) and all(t['rect'][0] >= tabs['bar'][0] - 1 and t['rect'][1] <= tabs['bar'][0] + tabs['bar'][1] + 1 for t in tabs['tabs']),
          [(t['id'], t['rect'], t['scrollW'], t['clientW'], t['oneLine']) for t in tabs['tabs']])
    check('%s %s: KPI 4개 값' % (mode, tag),
          len(panel['kpis']) == 4 and panel['kpis'][0]['val'] == '8건' and panel['kpis'][1]['val'] == '87.5%' and '+4.86%' in panel['kpis'][2]['val'] and '+7.75%' in panel['kpis'][3]['val'],
          panel['kpis'])
    check('%s %s: 그룹 필터 4개' % (mode, tag), [c['t'] for c in panel['chips']] == ['전체 8', '리포트 TOP 5 5', '토비 PICK 3 0', '개별 분석 3'] and panel['chips'][0]['on'], panel['chips'])
    check('%s %s: 8건·카운트 배지 8' % (mode, tag), len(panel['rows']) == 8 and panel['cntResults'] == '8', (len(panel['rows']), panel['cntResults']))
    r0 = panel['rows'][0]
    check('%s %s: 1행 값' % (mode, tag), r0['name'] == '프로티나' and r0['grp'] == '리포트 TOP 5' and '78,100원' in r0['rec'] and '82,900원' in r0['next'] and '+6.15%' in r0['next'] and r0['high'] == '▲ +7.43%', r0)
    check('%s %s: 상승 빨강/하락 파랑' % (mode, tag),
          r0['pctColor'] == 'rgb(255, 77, 79)' and r0['highColor'] == 'rgb(255, 77, 79)' and panel['rows'][4]['name'] == '원익IPS' and panel['rows'][4]['pctColor'] == 'rgb(59, 156, 255)',
          (r0['pctColor'], r0['highColor'], panel['rows'][4]['pctColor']))
    check('%s %s: 가로 넘침 없음' % (mode, tag), not panel['docOverflowX'] and not panel['panelOverflowX'] and not any(r['overflowX'] for r in panel['rows']),
          (panel['docOverflowX'], panel['panelOverflowX'], [r['name'] for r in panel['rows'] if r['overflowX']]))
    if mobile:
        # 모바일 카드 배치: 종목명·날짜가 윗줄, 추천·다음날·장중고가가 아랫줄 (서로 겹치지 않음)
        for r in panel['rows']:
            b = dict((x[0], x[1:]) for x in r['boxes'])
            top = max(b['pf-name'][3], b['pf-date'][3])
            if not all(b[k][2] >= top - 1 for k in ('pf-rec', 'pf-next', 'pf-high')):
                check('%s %s: 카드 배치 %s' % (mode, tag, r['name']), False, b)
                break
        else:
            check('%s %s: 카드 배치(윗줄 이름·날짜 / 아랫줄 추천·다음날·고가)' % (mode, tag), True)
        # 3열 겹침 확인
        ov = []
        for r in panel['rows']:
            b = dict((x[0], x[1:]) for x in r['boxes'])
            for a, c in (('pf-rec', 'pf-next'), ('pf-next', 'pf-high')):
                if b[a][1] > b[c][0] + 1:
                    ov.append((r['name'], a, c, b[a], b[c]))
        check('%s %s: 아랫줄 3열 겹침 없음' % (mode, tag), not ov, ov[:2])
    else:
        check('%s %s: 데스크톱 헤더 5열' % (mode, tag), panel['thead'] and panel['thead']['display'] != 'none' and panel['thead']['text'] == '날짜 종목명 추천일자 (추천가) 다음날 (종가 · %) 장중고가 (%)', panel['thead'])

    name = 'results-%s-%s.png' % (mode, tag)
    pg.screenshot(path=os.path.join(OUT, name), full_page=False)
    pg.evaluate("() => window.scrollTo(0, document.querySelector('#panel').getBoundingClientRect().top + window.scrollY - 8)")
    pg.wait_for_timeout(250)
    pg.screenshot(path=os.path.join(OUT, name.replace('.png', '-panel.png')), full_page=False)

    # 필터: 리포트 TOP 5 / 개별 분석 / 토비 PICK 3
    pg.click('.pf-chips .rp-chip[data-group="리포트 TOP 5"]')
    pg.wait_for_timeout(200)
    n1 = pg.evaluate("() => document.querySelectorAll('.pf-row').length")
    check('%s %s: 필터 리포트 TOP 5 → 5건' % (mode, tag), n1 == 5, n1)
    pg.click('.pf-chips .rp-chip[data-group="개별 분석"]')
    pg.wait_for_timeout(200)
    n2 = pg.evaluate("() => document.querySelectorAll('.pf-row').length")
    check('%s %s: 필터 개별 분석 → 3건' % (mode, tag), n2 == 3, n2)
    pg.click('.pf-chips .rp-chip[data-group="토비 PICK 3"]')
    pg.wait_for_timeout(200)
    empty = pg.evaluate("() => { const e = document.querySelector('.pf-empty'); return e ? e.innerText.trim() : ''; }")
    check('%s %s: 토비 PICK 3 빈 상태 안내' % (mode, tag), '토비 PICK 3' in empty and '없습니다' in empty, empty)
    pg.screenshot(path=os.path.join(OUT, name.replace('.png', '-empty.png')), full_page=False)
    pg.click('.pf-chips .rp-chip[data-group="전체"]')
    pg.wait_for_timeout(200)

    # 게스트 모드 읽기 전용 상태에서도 동일 동작 + 다른 탭 전환
    for t in ('monthly', 'scenario', 'reports', 'results'):
        pg.click('#tab-' + t)
        pg.wait_for_timeout(150)
    check('%s %s: 4개 탭 왕복 후 결과 탭 정상' % (mode, tag), pg.evaluate("() => document.querySelectorAll('.pf-row').length") == 8)
    check('%s %s: 콘솔 오류 없음' % (mode, tag), not errs, errs[:3])
    ctx.close()


if __name__ == '__main__':
    serve()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        run(b, 'guest', True, 'mobile')
        run(b, 'guest', False, 'desktop')
        run(b, 'admin', True, 'mobile')
        run(b, 'admin', False, 'desktop')
        b.close()
    fails = [r for r in RESULTS if not r[1]]
    print('\n%d checks, %d failed' % (len(RESULTS), len(fails)))
    sys.exit(1 if fails else 0)
