#!/usr/bin/env python3
"""스테일 탭 보호 검증 — 옛 화면이 발행해도 최신 평가(review)를 덮지 않는가.

1) 저장소에는 평가가 있는 최신 기록이 있다.
2) 내 화면(관리자)은 평가가 빠진 옛 상태를 들고 있다 (updatedAt도 더 옛날).
3) 게스트 발행을 누르면 → 발행 전에 최신 기록을 받아와 평가가 살아 있는 채로 나간다.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from harness import serve, new_context, unlock, FakeGitHub
from playwright.sync_api import sync_playwright

REPO = 'tori103/stock-journal--data'
RESULTS = []


def check(name, ok, detail=''):
    RESULTS.append((name, bool(ok), detail))
    print(('  OK   ' if ok else '  FAIL ') + name + (' — ' + str(detail) if detail else ''))


def data_bytes(name):
    return open(os.path.join(harness.ROOT, '..', 'data-pub', name), 'rb').read()


def run():
    serve()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        gh = FakeGitHub()
        gh.store(REPO, 'journal/v3/index.json', data_bytes('journal/v3/index.json'))
        gh.store(REPO, 'journal/v3/2026-12.json', data_bytes('journal/v3/2026-12.json'))
        ctx = new_context(browser, gh=gh)
        gh.route(ctx)
        pg = ctx.new_page()
        pg.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(pg)
        pg.wait_for_timeout(2500)

        loaded = pg.evaluate("""() => { const e = TT.state.entries['2026-12-07'];
            return {good: (e.journal.good||[]).length,
                    rev: (e.journal.good||[]).filter(x=>x.review).length,
                    up: e.updatedAt}; }""")
        check('관리자 화면이 평가 포함 최신 기록을 받았다', loaded['good'] == 9 and loaded['rev'] == 9, loaded)

        # 옛 탭 흉내 — 평가를 지우고 updatedAt을 과거로 되돌린다
        pg.evaluate("""() => { const e = TT.state.entries['2026-12-07'];
            (e.journal.good||[]).forEach(x => { delete x.review; });
            (e.journal.bad||[]).forEach(x => { delete x.review; });
            e.updatedAt = Date.now() - 3600*1000;
            TT.renderAll(); }""")
        stale = pg.evaluate("""() => { const b = TT.buildGuestPayload();
            const g = b.doc.entries['2026-12-07'].journal.good;
            return g.filter(x=>x.review).length; }""")
        check('옛 상태에서는 발행 데이터에 평가가 없다(재현)', stale == 0, stale)

        # 발행 → 발행 전 최신 기록 확인(pullBeforePublish)이 평가를 되살리는가
        pg.evaluate("() => TT.publishGuest({quiet:true})")
        pg.wait_for_timeout(6000)
        after = pg.evaluate("""() => { const b = TT.buildGuestPayload();
            const e = TT.state.entries['2026-12-07'];
            const good = b.doc.entries['2026-12-07'].journal.good;
            const bad = b.doc.entries['2026-12-07'].journal.bad;
            const gal = b.doc.gallery['2026-12'] || {best:[],worst:[],limitUp:[]};
            return {stateGood: (e.journal.good||[]).length,
                    stateRev: (e.journal.good||[]).filter(x=>x.review).length,
                    payloadGood: good.length, payloadRev: good.filter(x=>x.review).length,
                    payloadBadRev: bad.filter(x=>x.review).length,
                    galRev: [].concat(gal.best||[], gal.worst||[], gal.limitUp||[]).filter(x=>x.review).length}; }""")
        check('발행 전에 최신 기록을 받아 9장으로 복구', after['stateGood'] == 9 and after['stateRev'] == 9, after)
        check('게스트 발행 데이터에 Good 9장·평가 9개', after['payloadGood'] == 9 and after['payloadRev'] == 9, after)
        check('Bad 5장 평가 유지 · 상한가 갤러리 평가 유지', after['payloadBadRev'] == 5 and after['galRev'] >= 1, after)

        ctx.close()
        browser.close()

    bad = [r for r in RESULTS if not r[1]]
    print('\n결과: %d/%d 통과' % (len(RESULTS) - len(bad), len(RESULTS)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(run())
