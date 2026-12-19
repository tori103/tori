#!/usr/bin/env python3
"""📅 매매일지 월별 요약 카드(Good-T · Bad-T · 🔥 상한가) 클릭 필터 — 로컬 검증.
실행: python3 tests/monthly_filter.py
"""
import copy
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


PROBE = """() => {
  const q = s => document.querySelector(s);
  const cards = [...document.querySelectorAll('.mly-summary .mly-kpi')].map(c => ({
    tag: c.tagName, cls: c.className, txt: c.innerText.replace(/\\s+/g, ' ').trim(),
    act: c.dataset.act || '', filter: c.dataset.filter || '', pressed: c.getAttribute('aria-pressed'),
    cursor: getComputedStyle(c).cursor, border: getComputedStyle(c).borderColor,
  }));
  return {
    cards,
    filtered: !!q('#mly-filter-block'), all: !!q('#mly-all-block'),
    bar: q('.mly-fbar') ? q('.mly-fbar').innerText.replace(/\\s+/g, ' ').trim() : null,
    barCls: q('.mly-fbar') ? q('.mly-fbar').className : null,
    clearTxt: q('.mly-fclear') ? q('.mly-fclear').innerText.trim() : null,
    fdays: [...document.querySelectorAll('.mly-fday')].map(d => ({
      date: d.dataset.date,
      head: d.querySelector('.mly-fday-head').innerText.replace(/\\s+/g, ' ').trim(),
      thumbs: d.querySelectorAll('.ml-thumb').length,
      thumbActs: [...d.querySelectorAll('.ml-thumb')].map(t => t.dataset.act + ':' + (t.dataset.kind || '')),
      go: d.querySelector('[data-act="mly-go"]') ? d.querySelector('[data-act="mly-go"]').innerText.trim() : null,
    })),
    allDays: document.querySelectorAll('#mly-all-block .mly-day').length,
    docOverflowX: document.documentElement.scrollWidth > window.innerWidth + 1,
  };
}"""


def admin_seed_script():
    """관리자(1119) 화면용: 게스트 데이터를 localStorage에 심고 이미지 src를 로컬 경로로 물린다."""
    with open(os.path.join(harness.ROOT, 'guest', 'data.json'), encoding='utf-8') as f:
        g = json.load(f)
    ents = copy.deepcopy(g['entries'])
    gal = copy.deepcopy(g['gallery'])
    for ds, e in ents.items():
        j = e.get('journal', {})
        for k in ('good', 'bad', 'legacy'):
            for im in (j.get(k) or []):
                if im.get('remote'):
                    im['src'] = './guest/' + im['remote']
    for m, gg in gal.items():
        for k in ('best', 'worst', 'limitUp'):
            for it in (gg.get(k) or []):
                if it.get('remote'):
                    it['src'] = './guest/' + it['remote']
    doc = {'app': 'tori-trade-setup-log', 'schema': 3, 'entries': ents, 'gallery': gal}
    return "try{localStorage.setItem('ttsl.v3.data', %s);}catch(e){}" % json.dumps(json.dumps(doc, ensure_ascii=False))


def run(browser, mode, mobile, tag):
    ctx = new_context(browser, mobile=mobile, init_script=(admin_seed_script() if mode == 'admin' else None))
    errs = []
    pg = ctx.new_page()
    collect_errors(pg, errs)
    pg.goto(harness.ORIGIN + '/index.html?test=mfilter', wait_until='load')
    unlock(pg, '2027' if mode == 'guest' else '1119')
    pg.wait_for_timeout(900)
    pg.click('#tab-monthly')
    pg.wait_for_selector('#mly-all-block .mly-day', timeout=8000)
    pg.wait_for_timeout(300)
    print('\n== %s / %s' % (mode, tag))
    a = pg.evaluate(PROBE)
    print('  cards:', json.dumps(a['cards'], ensure_ascii=False))
    tap = [c for c in a['cards'] if c['tag'] == 'BUTTON']
    check('%s %s: Good-T/Bad-T/상한가 카드가 버튼(pointer)' % (mode, tag),
          len(tap) == 3 and [c['filter'] for c in tap] == ['good', 'bad', 'limitUp'] and all(c['cursor'] == 'pointer' for c in tap), tap)
    check('%s %s: 처음엔 일자별 전체 보기' % (mode, tag), a['all'] and not a['filtered'] and a['allDays'] == 16, (a['all'], a['filtered'], a['allDays']))

    # --- Good-T ---
    pg.click('.mly-summary .kpi-tap[data-filter="good"]')
    pg.wait_for_selector('#mly-filter-block', timeout=5000)
    pg.wait_for_timeout(250)
    g = pg.evaluate(PROBE)
    print('  good bar:', g['bar'])
    print('  good days:', len(g['fdays']), g['fdays'][0]['head'], 'thumbs', sum(d['thumbs'] for d in g['fdays']))
    check('%s %s: Good-T 카드 선택 강조·aria-pressed' % (mode, tag),
          'is-on' in [c for c in g['cards'] if c['filter'] == 'good'][0]['cls'] and [c for c in g['cards'] if c['filter'] == 'good'][0]['pressed'] == 'true')
    check('%s %s: Good-T 필터 111장·전체 보기 버튼' % (mode, tag),
          sum(d['thumbs'] for d in g['fdays']) == 111 and g['bar'] and '111장' in g['bar'] and g['clearTxt'] and '전체 보기' in g['clearTxt'], g['bar'])
    check('%s %s: Good-T 썸네일 전부 ml-open' % (mode, tag),
          all(set(d['thumbActs']) == {'ml-open:good'} for d in g['fdays']) and all(d['go'] for d in g['fdays']) and not g['docOverflowX'],
          [set(d['thumbActs']) for d in g['fdays']][:3])
    pg.screenshot(path=os.path.join(OUT, 'mfilter-%s-%s-good.png' % (mode, tag)))

    # 차트 클릭 → 라이트박스, Good-T 111장만 넘김
    pg.click('#mly-filter-block .ml-thumb')
    pg.wait_for_timeout(500)
    v = pg.evaluate("() => ({ open: !document.querySelector('#viewer').hidden, title: document.querySelector('#viewer-title').innerText.replace(/\\s+/g, ' ').trim(), img: document.querySelector('#viewer-img').getAttribute('src') })")
    print('  viewer:', v)
    check('%s %s: 차트 클릭 → 라이트박스 열림·111장 기준' % (mode, tag), v['open'] and '/ 111' in v['title'], v)
    pg.click('[data-act="viewer-next"]')
    pg.wait_for_timeout(300)
    v2 = pg.evaluate("() => document.querySelector('#viewer-title').innerText.replace(/\\s+/g, ' ').trim()")
    check('%s %s: 라이트박스 다음 → 2 / 111' % (mode, tag), '2 / 111' in v2, v2)
    pg.click('[data-act="viewer-close"]')
    pg.wait_for_timeout(200)

    # 같은 카드 다시 클릭 → 전체 보기 복귀
    pg.click('.mly-summary .kpi-tap[data-filter="good"]')
    pg.wait_for_timeout(300)
    back = pg.evaluate(PROBE)
    check('%s %s: 같은 카드 다시 클릭 → 전체 보기 복귀' % (mode, tag), back['all'] and not back['filtered'] and back['allDays'] == 16, (back['all'], back['filtered']))

    # --- Bad-T ---
    pg.click('.mly-summary .kpi-tap[data-filter="bad"]')
    pg.wait_for_selector('#mly-filter-block', timeout=5000)
    pg.wait_for_timeout(250)
    b = pg.evaluate(PROBE)
    check('%s %s: Bad-T 필터 35장' % (mode, tag), sum(d['thumbs'] for d in b['fdays']) == 35 and '35장' in (b['bar'] or '') and 'is-bad' in (b['barCls'] or ''), b['bar'])
    pg.screenshot(path=os.path.join(OUT, 'mfilter-%s-%s-bad.png' % (mode, tag)))

    # 전체 보기 버튼으로 복귀
    pg.click('.mly-fclear')
    pg.wait_for_timeout(300)
    c = pg.evaluate(PROBE)
    check('%s %s: 전체 보기 버튼 → 전체 보기 복귀' % (mode, tag), c['all'] and not c['filtered'], (c['all'], c['filtered']))

    # --- 🔥 상한가 ---
    pg.click('.mly-summary .kpi-tap[data-filter="limitUp"]')
    pg.wait_for_selector('#mly-filter-block', timeout=5000)
    pg.wait_for_timeout(400)
    l = pg.evaluate(PROBE)
    print('  lu bar:', l['bar'], 'days', len(l['fdays']), 'thumbs', sum(d['thumbs'] for d in l['fdays']))
    check('%s %s: 상한가 필터 16건·lf-open' % (mode, tag),
          sum(d['thumbs'] for d in l['fdays']) == 16 and '16건' in (l['bar'] or '') and 'is-lu' in (l['barCls'] or '') and all(set(d['thumbActs']) == {'lf-open:'} for d in l['fdays']),
          l['bar'])
    pg.screenshot(path=os.path.join(OUT, 'mfilter-%s-%s-lu.png' % (mode, tag)))
    pg.click('#mly-filter-block .ml-thumb')
    pg.wait_for_timeout(500)
    v3 = pg.evaluate("() => ({ open: !document.querySelector('#viewer').hidden, title: document.querySelector('#viewer-title').innerText.replace(/\\s+/g, ' ').trim(), img: document.querySelector('#viewer-img').getAttribute('src') })")
    print('  lu viewer:', v3)
    check('%s %s: 상한가 차트 클릭 → 라이트박스(16건)' % (mode, tag), v3['open'] and '/ 16' in v3['title'] and '상한가' in v3['title'], v3)
    pg.click('[data-act="viewer-close"]')
    pg.wait_for_timeout(200)

    # 일지 보기 › 이동
    first_date = l['fdays'][0]['date']
    pg.click('#mly-filter-block .mly-fday [data-act="mly-go"]')
    pg.wait_for_timeout(500)
    go = pg.evaluate("() => ({ tab: document.querySelector('.tabs').getAttribute('data-active'), date: (document.querySelector('#date-input') || {}).value || document.body.innerText.match(/2026-12-\\d\\d/)?.[0] || '' , panel: document.querySelector('#panel').innerText.slice(0, 60) })")
    print('  go:', first_date, go)
    check('%s %s: 일지 보기 › 이동' % (mode, tag), '2026-12-18' in json.dumps(go, ensure_ascii=False) or first_date in json.dumps(go, ensure_ascii=False), go)

    # 월 변경하면 필터 해제
    pg.click('#tab-monthly')
    pg.wait_for_timeout(300)
    pg.click('.mly-summary .kpi-tap[data-filter="good"]')
    pg.wait_for_timeout(200)
    if pg.evaluate("() => document.querySelectorAll('.mly-month:not(.is-on)').length") > 0:
        pg.click('.mly-month:not(.is-on)')
        pg.wait_for_timeout(300)
        w = pg.evaluate(PROBE)
        check('%s %s: 다른 달로 바꾸면 필터 해제' % (mode, tag), w['all'] and not w['filtered'], (w['all'], w['filtered']))
    else:
        check('%s %s: 다른 달로 바꾸면 필터 해제 (이 데이터엔 다른 달이 없어 생략)' % (mode, tag), True)
    check('%s %s: 콘솔 오류 없음' % (mode, tag), not errs, errs[:3])
    ctx.close()


if __name__ == '__main__':
    serve()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        run(b, 'guest', True, 'mobile')
        run(b, 'guest', False, 'desktop')
        run(b, 'admin', True, 'mobile')
        b.close()
    fails = [r for r in RESULTS if not r[1]]
    print('\n%d checks, %d failed' % (len(RESULTS), len(fails)))
    sys.exit(1 if fails else 0)
