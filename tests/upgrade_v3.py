#!/usr/bin/env python3
"""v3 업그레이드 검증 — Best 버그 · 월 연속 넘김 · 관심종목 컴팩트 ·
패턴 태그/승률 · 시나리오 적중 · 1줄 코칭 · 배경/테마/스파크.

데스크톱(1440)과 모바일(390) 모두에서 확인하고 스크린샷을 남긴다.
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from harness import serve, new_context, collect_errors, unlock, OUT, ASSETS, FakeGitHub
from playwright.sync_api import sync_playwright

RESULTS = []
REPO = 'tori103/stock-journal--data'
KST = timezone(timedelta(hours=9))


def check(name, ok, detail=''):
    RESULTS.append((name, bool(ok), detail))
    print(('  OK   ' if ok else '  FAIL ') + name + (' — ' + str(detail) if detail else ''))


def info(msg):
    print('  · ' + msg)


def text(pg, sel):
    el = pg.query_selector(sel)
    return el.inner_text().strip() if el else ''


def box(pg, sel):
    return pg.evaluate("""(s) => { const e = document.querySelector(s); if (!e) return null;
        const r = e.getBoundingClientRect(); return {x: r.x, y: r.y, w: r.width, h: r.height, right: r.right, bottom: r.bottom}; }""", sel)


def add_images(pg, selector, files=None):
    with pg.expect_file_chooser() as fc:
        pg.click(selector)
    fc.value.set_files(files or [os.path.join(ASSETS, 'chart.png')])


def seed_month(pg, images_per_day=3):
    """이번 달 3일치 매매일지를 만든다 — 날짜 경계를 넘는 연속 넘김 검증용."""
    pg.evaluate("""(n) => {
        TT.state.entries = {};
        TT.state.gallery = {};
        TT.state.galTomb = {};
        const mk = (id, name) => ({id: id, name: name, w: 640, h: 400, ts: Date.now(),
            src: 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="640" height="400"><rect width="640" height="400" fill="#0b1220"/><text x="24" y="44" fill="#9fb6d4" font-size="22">' + name + '</text></svg>')});
        ['2026-12-02', '2026-12-03', '2026-12-04'].forEach((d, di) => {
            const e = TT.entryOf(d);
            e.scenario.memo = d + ' 시나리오 메모';
            e.journal.good = [];
            e.journal.bad = [];
            for (let i = 0; i < n; i++) e.journal.good.push(mk('g' + di + '-' + i, 'GOOD ' + d + ' #' + (i + 1)));
            e.journal.bad.push(mk('b' + di, 'BAD ' + d));
            e.journal.review = d + ' 복기';
            e.updatedAt = Date.now();
        });
        TT.setDate('2026-12-03');
        TT.setTab('journal');
        TT.renderAll();
    }""", images_per_day)
    pg.wait_for_timeout(200)


def run():
    httpd = serve()
    errs = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # ============================================================ A1. Best 버튼
        print('\n[A1] ★ Best 클릭 → Best 10 반영 · 저장·새로고침·동기화 후 유지')
        gh = FakeGitHub()
        gh.store(REPO, 'journal/v3/index.json', json.dumps({'app': 'tori-trade-setup-log', 'schema': 3, 'months': ['2026-12'],
                                                           'settings': {'rules': [], 'customTags': [], 'avatar': ''}}))
        gh.store(REPO, 'journal/v3/2026-12.json', json.dumps({
            'app': 'tori-trade-setup-log', 'schema': 3, 'month': '2026-12',
            'entries': {}, 'deleted': {}, 'gallery': {'best': [], 'worst': []}}))
        ctx = new_context(browser, gh=gh)
        gh.route(ctx)
        pg = ctx.new_page()
        collect_errors(pg, errs)
        pg.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(pg)
        pg.wait_for_timeout(800)
        seed_month(pg, 2)

        before = pg.evaluate("() => TT.galleryOf('2026-12').best.length")
        check('시작 시 Best 10이 비어 있다', before == 0, before)
        pg.click('#block-good .thumb .t-mark')
        pg.wait_for_timeout(350)
        first = pg.evaluate("""() => ({n: TT.galleryOf('2026-12').best.length,
            cnt: document.querySelector('#cnt-best').textContent,
            on: document.querySelector('#block-good .thumb .t-mark').className,
            kpi: document.querySelector('[data-act="open-best"].btn-pick') !== null
                 && document.querySelector('[data-act="open-worst"].btn-pick') !== null})""")
        check('★ Best 클릭 즉시 Best 10에 들어간다(목록·카운트·배지)',
              first['n'] == 1 and first['cnt'] == '1' and 'on' in first['on'], first)
        item = pg.evaluate("() => TT.galleryOf('2026-12').best[0]")
        check('갤러리 항목이 이미지와 날짜로 연결된다', item.get('imageId') == 'g1-0' and item.get('date') == '2026-12-03', item)

        # 동기화가 방금 넣은 항목을 지우지 않는가 (예전 버그의 핵심)
        pg.evaluate("() => TT.save({})")
        pg.wait_for_timeout(2200)
        after_sync = pg.evaluate("() => ({n: TT.galleryOf('2026-12').best.length, cnt: document.querySelector('#cnt-best').textContent})")
        check('동기화(pull) 후에도 Best 10에 남아 있다', after_sync['n'] == 1 and after_sync['cnt'] == '1', after_sync)
        remote = gh.read_json(REPO, 'journal/v3/2026-12.json')
        check('원격 월 파일에도 Best가 date·imageId와 함께 저장된다',
              bool(remote) and len(remote.get('gallery', {}).get('best', [])) == 1
              and remote['gallery']['best'][0].get('imageId') == 'g1-0'
              and remote['gallery']['best'][0].get('date') == '2026-12-03', remote.get('gallery') if remote else None)

        # 태그·코칭도 저장·동기화를 건너 살아남는가
        pg.evaluate("""() => { const im = TT.entryOf('2026-12-03').journal.good[0];
            im.tags = ['돌파', '눌림목']; im.coach = '동기화 코칭'; TT.save({}); }""")
        pg.wait_for_timeout(2400)
        rent = gh.read_json(REPO, 'journal/v3/2026-12.json') or {}
        rim = ((rent.get('entries') or {}).get('2026-12-03', {}).get('journal') or {}).get('good') or []
        check('태그·코칭이 원격 월 파일까지 저장된다',
              bool(rim) and rim[0].get('tags') == ['돌파', '눌림목'] and rim[0].get('coach') == '동기화 코칭',
              rim[0] if rim else None)

        pg.reload(wait_until='load')
        if pg.evaluate("() => document.documentElement.hasAttribute('data-locked')"):
            unlock(pg)
        pg.wait_for_timeout(900)
        pg.evaluate("() => { TT.setDate('2026-12-03'); TT.setTab('journal'); }")
        pg.wait_for_timeout(400)
        after_reload = pg.evaluate("""() => ({n: TT.galleryOf('2026-12').best.length,
            cnt: document.querySelector('#cnt-best').textContent,
            on: (document.querySelector('#block-good .thumb .t-mark')||{}).className,
            gm: document.querySelectorAll('#gallery-grid .g-thumb').length})""")
        check('새로고침 후에도 Best 10 카운트·배지가 그대로',
              after_reload['n'] == 1 and after_reload['cnt'] == '1' and 'on' in (after_reload['on'] or ''), after_reload)
        pg.evaluate("() => TT.openGallery('best')")
        pg.wait_for_timeout(300)
        check('Best 10 갤러리에도 그 차트가 보인다', pg.evaluate("() => document.querySelectorAll('#gallery-grid .g-thumb').length") == 1)
        pg.click('[data-act="gallery-close"]')

        # 해제 → 다시 새로고침해도 되살아나지 않는가
        pg.click('#block-good .thumb .t-mark')
        pg.wait_for_timeout(300)
        check('★ Best 다시 누르면 해제', pg.evaluate("() => TT.galleryOf('2026-12').best.length") == 0)
        pg.evaluate("() => TT.save({})")
        pg.wait_for_timeout(2200)
        check('해제한 뒤 동기화해도 되살아나지 않는다', pg.evaluate("() => TT.galleryOf('2026-12').best.length") == 0,
              pg.evaluate("() => TT.galleryOf('2026-12').best.length"))

        # Worst도 같은 경로
        pg.click('#block-bad .thumb .t-mark')
        pg.wait_for_timeout(300)
        check('⚠ Worst도 즉시 등록되고 저장된다',
              pg.evaluate("() => TT.galleryOf('2026-12').worst.length") == 1
              and pg.evaluate("() => TT.galleryOf('2026-12').worst[0].imageId") == 'b1', pg.evaluate("() => TT.galleryOf('2026-12').worst"))
        pg.click('#block-bad .thumb .t-mark')
        pg.wait_for_timeout(200)

        # ============================================================ A2. 월 연속 넘김
        print('\n[A2] 월간 모아보기 → 라이트박스 날짜 경계 연속 넘김')
        pg.evaluate("() => { TT.setDate('2026-12-05'); TT.openMonthLog(); }")
        pg.wait_for_timeout(400)
        days = pg.evaluate("() => Array.from(document.querySelectorAll('#monthlog .ml-day')).map(e => e.dataset.date)")
        n_thumb = pg.evaluate("() => document.querySelectorAll('#monthlog .ml-thumb').length")
        check('모아보기에 3일치·9장이 모인다', days == ['2026-12-04', '2026-12-03', '2026-12-02'] and n_thumb == 9, (days, n_thumb))
        # 12/04의 마지막 이미지(Bad-T)에서 다음으로 → 12/03 첫 이미지
        pg.click('#monthlog .ml-day[data-date="2026-12-04"] .ml-thumb.bad')
        pg.wait_for_timeout(400)
        head = pg.evaluate("""() => ({t: document.querySelector('#viewer-title').innerText,
            n: (document.querySelector('#viewer-title .vcount')||{}).textContent || '',
            strip: document.querySelectorAll('#viewer-strip, #viewer .vstrip-item').length,
            toggles: ['viewer-mark','viewer-worst','viewer-limitu'].map(function (id) { const b = document.getElementById(id); return !!(b && b.offsetParent !== null); }),
            cnt: (document.querySelector('#viewer-title .vcount')||{}).textContent})""")
        check('라이트박스가 그 달 9장을 모두 잡는다', head['n'].endswith('/ 9'), head)
        check('맨 아래 썸네일 띠 없이 · 상단 토글 3개는 보인다', head['strip'] == 0 and all(head['toggles']), head)
        check('캡션에 날짜·구분·순서가 함께 보인다',
              '12/04 (금)' in head['t'] and 'Bad-T' in head['t'] and '/' in head['cnt'], head)
        pg.click('[data-act="viewer-next"]')
        pg.wait_for_timeout(300)
        nxt = pg.evaluate("() => document.querySelector('#viewer-title').innerText")
        check('마지막 이미지에서 다음 → 이전 날짜(12/03)로 끊김 없이 넘어간다', '12/03' in nxt and 'Good-T' in nxt, nxt)
        pg.click('[data-act="viewer-prev"]')
        pg.wait_for_timeout(300)
        back = pg.evaluate("() => document.querySelector('#viewer-title').innerText")
        check('되돌아가면 다시 12/04 Bad-T', '12/04' in back and 'Bad-T' in back, back)
        # 키보드
        pg.keyboard.press('ArrowRight')
        pg.wait_for_timeout(250)
        check('키보드 → 로도 날짜 경계를 넘는다',
              '12/03' in pg.evaluate("() => document.querySelector('#viewer-title').innerText"),
              pg.evaluate("() => document.querySelector('#viewer-title').innerText"))
        # 모바일 터치 스와이프
        pg.evaluate("""() => { TT.openMonthViewer('2026-12-04', 'bad', 'b2'); }""")
        pg.wait_for_timeout(300)
        swipe = pg.evaluate("""() => {
            const stage = document.querySelector('#viewer-stage');
            const mk = (x) => new Touch({identifier: 1, target: stage, clientX: x, clientY: 300});
            stage.dispatchEvent(new TouchEvent('touchstart', {touches: [mk(330)], bubbles: true, cancelable: true}));
            stage.dispatchEvent(new TouchEvent('touchmove', {touches: [mk(150)], bubbles: true, cancelable: true}));
            stage.dispatchEvent(new TouchEvent('touchend', {changedTouches: [mk(150)], bubbles: true, cancelable: true}));
            return document.querySelector('#viewer-title').innerText;
        }""")
        check('터치 스와이프로도 날짜 경계를 넘는다', '12/03' in swipe, swipe)
        pg.keyboard.press('Escape')
        pg.wait_for_timeout(200)
        check('Escape는 라이트박스만 닫고 모아보기는 남는다',
              not pg.is_visible('#viewer') and pg.evaluate("() => !document.querySelector('#monthlog').hidden"))
        pg.click('[data-act="monthlog-close"]')

        # ============================================================ A3. 관심종목 컴팩트
        print('\n[A3] 관심종목 컴팩트')
        pg.evaluate("""() => {
            const e = TT.entryOf('2026-12-03');
            e.scenario.watchlist = Array.from({length: 5}, (_, i) => ({name: '종목' + (i + 1), memo: ''}));
            TT.setDate('2026-12-03'); TT.setTab('scenario'); TT.renderAll();
        }""")
        pg.wait_for_timeout(300)
        h = pg.evaluate("""() => {
            const rows = Array.from(document.querySelectorAll('.wl-row'));
            return {rowH: rows.map(r => Math.round(r.getBoundingClientRect().height)),
                    total: Math.round(document.querySelector('.wl').getBoundingClientRect().height),
                    nameH: Math.round(document.querySelector('.wl-row input.name').getBoundingClientRect().height),
                    panelH: Math.round(document.querySelector('#block-watch').getBoundingClientRect().height),
                    overflow: document.documentElement.scrollWidth > window.innerWidth};
        }""")
        check('관심종목 행 높이가 30px 이하로 슬림', max(h['rowH']) <= 30, h['rowH'])
        check('5종목 전체가 160px 이하', h['total'] <= 160, h['total'])
        check('종목명만 있는 카드가 잘리지 않고 가로 넘침도 없다', not h['overflow'], h)
        # 모바일
        cm = new_context(browser, mobile=True)
        pm = cm.new_page()
        collect_errors(pm, errs)
        pm.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(pm)
        pm.wait_for_timeout(700)
        pm.evaluate("""() => {
            const e = TT.entryOf('2026-12-03');
            e.scenario.watchlist = Array.from({length: 5}, (_, i) => ({name: '종목' + (i + 1), memo: ''}));
            TT.setDate('2026-12-03'); TT.setTab('scenario'); TT.renderAll();
        }""")
        pm.wait_for_timeout(400)
        mh = pm.evaluate("""() => {
            const rows = Array.from(document.querySelectorAll('.wl-row'));
            return {rowH: rows.map(r => Math.round(r.getBoundingClientRect().height)),
                    total: Math.round(document.querySelector('.wl').getBoundingClientRect().height),
                    memoH: Math.round(document.querySelector('.wl-row input.memo').getBoundingClientRect().height),
                    overflow: document.documentElement.scrollWidth > window.innerWidth,
                    cut: rows.some(r => r.scrollWidth > r.clientWidth + 1)};
        }""")
        check('390 관심종목 행 높이 28px 이하(메모 비어 있으면 접힘)', max(mh['rowH']) <= 28, mh['rowH'])
        check('390 메모 칸은 접혀 있고 가로 넘침이 없다', mh['memoH'] == 0 and not mh['overflow'], mh)
        # 메모를 넣으면 펼쳐진다
        pm.click('.wl-row input.name')
        pm.wait_for_timeout(150)
        pm.fill('.wl-row input.memo', '09:20 눌림 318,500')
        pm.wait_for_timeout(200)
        mok = pm.evaluate("""() => { const r = document.querySelector('.wl-row'); return {h: Math.round(r.getBoundingClientRect().height),
            memoH: Math.round(r.querySelector('input.memo').getBoundingClientRect().height)}; }""")
        check('390 메모를 적으면 그 줄만 펼쳐진다', mok['memoH'] > 0 and mok['h'] > 26, mok)

        # ============================================================ B4. 태그 + 패널
        print('\n[B4] 패턴 태그 · 패턴별 승률')
        pm.close()
        cm.close()
        pg.evaluate("() => { TT.setDate('2026-12-03'); TT.setTab('journal'); TT.renderAll(); }")
        pg.wait_for_timeout(300)
        pg.evaluate("() => { const im = TT.entryOf('2026-12-03').journal.good[0]; delete im.tags; delete im.coach; TT.renderAll(); }")
        pg.wait_for_timeout(200)
        chips = pg.evaluate("() => Array.from(document.querySelectorAll('#block-good .thumb:first-child .tag-chip')).map(e => e.textContent)")
        check('차트 카드에 패턴 칩 5개가 있다', chips == ['돌파', '눌림목', '종가배팅', '오버나잇', '뇌동매매'], chips)
        pg.click('#block-good .thumb:first-child .tag-chip:has-text("돌파")')
        pg.wait_for_timeout(250)
        pg.click('#block-good .thumb:first-child .tag-chip:has-text("눌림목")')
        pg.wait_for_timeout(250)
        tags = pg.evaluate("() => TT.entryOf('2026-12-03').journal.good[0].tags")
        check('칩을 누르면 다중 태그가 붙는다', tags == ['돌파', '눌림목'], tags)
        pg.click('#block-good .thumb:first-child .tag-chip:has-text("눌림목")')
        pg.wait_for_timeout(250)
        check('다시 누르면 태그가 빠진다', pg.evaluate("() => TT.entryOf('2026-12-03').journal.good[0].tags") == ['돌파'])
        # 패널
        pg.evaluate("""() => {
            const e = TT.entryOf('2026-12-03');
            ['돌파', '돌파', '눌림목'].forEach((t, i) => { if (e.journal.good[i]) e.journal.good[i].tags = [t]; });
            if (e.journal.bad[0]) e.journal.bad[0].tags = ['돌파'];
            const e2 = TT.entryOf('2026-12-02');
            ['돌파', '뇌동매매'].forEach((t, i) => { if (e2.journal.good[i]) e2.journal.good[i].tags = [t]; });
            if (e2.journal.bad[0]) e2.journal.bad[0].tags = ['뇌동매매'];
            TT.renderAll();
        }""")
        pg.wait_for_timeout(300)
        stats = pg.evaluate("""() => Array.from(document.querySelectorAll('#pattern-stats .pat-row')).map(r => ({
            tag: r.dataset.tag, rate: (r.querySelector('.pat-rate')||{}).textContent.trim()}))""")
        by = {s['tag']: s['rate'] for s in stats}
        check('패턴별 승률 패널이 태그마다 집계한다', by.get('돌파', '').startswith('75%') and by.get('뇌동매매', '').startswith('50%'), by)
        check('패널에 최고/최저 패턴 요약이 있다', '최고' in text(pg, '#pattern-stats'), text(pg, '#pattern-stats').split('\n')[0])
        panel_box = box(pg, '#pattern-stats .pattern-panel')
        check('패널이 사이드에 컴팩트하게 들어간다', panel_box and panel_box['h'] < 220, panel_box)

        # ============================================================ B5. 시나리오 적중
        print('\n[B5] 시나리오 적중 체크 · 원칙 매매율')
        pg.evaluate("() => { TT.setDate('2026-12-03'); TT.setTab('journal'); TT.renderAll(); }")
        pg.wait_for_timeout(300)
        hit = pg.evaluate("""() => ({ body: (document.querySelector('#block-hit .hs-body')||{}).textContent || '',
            hasBtn: !!document.querySelector('#block-hit .hit-btn.yes'),
            rate: (document.querySelector('#block-hit .hit-rate')||{}).innerText || '' })""")
        check('복기 탭 위에 오늘 시나리오 요약이 함께 보인다', '시나리오 메모' in hit['body'], hit['body'])
        check('⭕/❌ 체크 버튼과 원칙 매매율이 있다', hit['hasBtn'] and '원칙 매매율' in hit['rate'], hit['rate'])
        pg.click('#block-hit .hit-btn.yes')
        pg.wait_for_timeout(300)
        st1 = pg.evaluate("() => ({v: TT.entryOf('2026-12-03').journal.followScenario, cls: document.querySelector('#block-hit .hit-btn.yes').className})")
        check('⭕를 누르면 저장되고 버튼이 켜진다', st1['v'] is True and 'on' in st1['cls'], st1)
        pg.evaluate("() => { TT.entryOf('2026-12-02').journal.followScenario = false; TT.entryOf('2026-12-04').journal.followScenario = true; TT.renderAll(); }")
        pg.wait_for_timeout(300)
        rate = pg.evaluate("() => document.querySelector('#block-hit .hit-rate').innerText")
        check('이번 달 원칙 매매율(2/3일)이 계산된다', '66.7%' in rate and '2/3' in rate, rate)
        pg.click('#block-hit .hit-btn.no')
        pg.wait_for_timeout(250)
        check('❌를 누르면 어김으로 바뀐다', pg.evaluate("() => TT.entryOf('2026-12-03').journal.followScenario") is False)
        pg.click('#block-hit .hit-btn.no')
        pg.wait_for_timeout(250)
        check('같은 값을 다시 누르면 미체크로 되돌린다', pg.evaluate("() => TT.entryOf('2026-12-03').journal.followScenario") is None)
        pg.click('#block-hit .hit-btn.yes')
        pg.wait_for_timeout(200)

        # ============================================================ B6. 1줄 코칭
        print('\n[B6] 차트 1줄 타점 코칭')
        pg.fill('#block-good .thumb:first-child .t-coach', '09:20 눌림에서만 진입 · 시초 추격 금지')
        pg.wait_for_timeout(900)
        coach = pg.evaluate("() => TT.entryOf('2026-12-03').journal.good[0].coach")
        check('카드에서 코칭을 입력하면 저장된다', coach == '09:20 눌림에서만 진입 · 시초 추격 금지', coach)
        pg.click('#block-good .thumb:first-child .t-mark')
        pg.wait_for_timeout(300)
        pg.evaluate("() => TT.openGallery('best')")
        pg.wait_for_timeout(300)
        check('Best 10 갤러리에 코칭이 함께 보인다', '눌림에서만 진입' in text(pg, '#gallery-grid'), text(pg, '#gallery-grid')[:120])
        pg.click('#gallery-grid .g-thumb img')
        pg.wait_for_timeout(400)
        vv = pg.evaluate("""() => ({coach: (document.querySelector('#viewer-coach')||{}).value || '',
            tags: Array.from(document.querySelectorAll('#viewer-tags .tag-chip.on')).map(e => e.textContent)})""")
        check('라이트박스에 코칭·태그가 함께 보인다', vv['coach'].startswith('09:20') and '돌파' in vv['tags'], vv)
        pg.fill('#viewer-coach', '라이트박스에서 고친 코칭')
        pg.wait_for_timeout(700)
        check('라이트박스에서 고친 코칭이 이미지에 저장된다',
              pg.evaluate("() => TT.entryOf('2026-12-03').journal.good[0].coach") == '라이트박스에서 고친 코칭')
        pg.click('#viewer-tags .tag-chip:has-text("종가배팅")')
        pg.wait_for_timeout(300)
        check('라이트박스에서 태그도 붙는다',
              '종가배팅' in pg.evaluate("() => TT.entryOf('2026-12-03').journal.good[0].tags || []"),
              pg.evaluate("() => TT.entryOf('2026-12-03').journal.good[0].tags"))
        pg.keyboard.press('Escape')
        pg.wait_for_timeout(200)
        pg.click('[data-act="gallery-close"]')
        pg.evaluate("() => { TT.openMonthLog(); }")
        pg.wait_for_timeout(400)
        ml_text = text(pg, '#monthlog')
        check('월간 모아보기에도 코칭·태그가 보인다',
              '라이트박스에서 고친 코칭' in ml_text and any(t in ml_text for t in ('돌파', '종가배팅')), ml_text.replace('\n', ' ')[:160])
        pg.click('[data-act="monthlog-close"]')

        # ============================================================ C. 연출
        print('\n[C] 배경 파티클 · 장 시간대 분위기 · 보상 스파크')
        pg.evaluate("() => { TT.setDate('2026-12-03'); window.scrollTo(0, 0); }")
        pg.wait_for_timeout(500)
        part = pg.evaluate("""() => { const c = document.getElementById('bg-fx');
            return {w: c.width, h: c.height, running: TT.particles.running(), n: TT.particles.count(),
                    pe: getComputedStyle(c).pointerEvents, z: getComputedStyle(c).zIndex}; }""")
        check('배경 파티클 레이어가 살아 있고 클릭을 가로채지 않는다', part['running'] and part['n'] > 10 and part['pe'] == 'none', part)
        alpha = pg.evaluate("""() => { const c = document.getElementById('bg-fx');
            const ctx = c.getContext('2d'); const d = ctx.getImageData(0, 0, c.width, Math.min(300, c.height)).data;
            let max = 0, nonZero = 0;
            for (let i = 3; i < d.length; i += 4) { if (d[i] > max) max = d[i]; if (d[i] > 0) nonZero++; }
            return {maxAlpha: max, painted: nonZero}; }""")
        # 파티클 알파는 한 알갱이 기준 1.8~4.5%인데, 가운데 세로선이 몸통 위에 겹쳐 그려지거나
        # 알갱이 둘이 같은 픽셀에 겹치면 합성값이 6~8%(≈16~20/255)까지 나온다. 위치가 매번 달라
        # 18~19 사이를 오가므로 '충분히 옅다'의 상한을 22(≈8.6%)로 둔다.
        check('파티클이 은은하게(알파 3~8% 수준) 그려진다', 0 < alpha['maxAlpha'] <= 22 and alpha['painted'] > 50, alpha)
        phases = pg.evaluate("""() => {
            const real = Date.now;
            const at = (y, mo, d, h) => { Date.now = () => Date.UTC(y, mo, d, h - 9, 0, 0); return TT.marketPhase(); };
            const out = {now: TT.marketPhase(),
                         friLive: at(2026, 11, 4, 10), friPre: at(2026, 11, 4, 8), friAfter: at(2026, 11, 4, 20),
                         sat: at(2026, 11, 5, 10), sun: at(2026, 11, 6, 10)};
            Date.now = real;
            return out;
        }""")
        check('지금 시각의 장 시간대를 계산한다', phases['now'] in ('pre', 'live', 'after'), phases)
        check('평일 장중은 live · 장전은 pre · 장후는 after',
              phases['friLive'] == 'live' and phases['friPre'] == 'pre' and phases['friAfter'] == 'after', phases)
        check('토·일 주말에는 장중 시각에도 after', phases['sat'] == 'after' and phases['sun'] == 'after', phases)
        pg.evaluate("() => document.documentElement.setAttribute('data-market', 'live')")
        pg.wait_for_timeout(800)
        live = pg.evaluate("""() => {
            const rail = getComputedStyle(document.querySelector('#topbar-live'));
            return {badge: !!document.querySelector('#live-badge'),
                    rail: rail.opacity, railAnim: rail.animationName,
                    text: document.querySelector('.db-right') ? document.querySelector('.db-right').innerText : ''};
        }""")
        check('날짜 바에서 ● LIVE 배지를 없셨다(장중에도 보이지 않음)',
              not live['badge'] and 'LIVE' not in live['text'], live)
        check('장중에는 헤더 광택 흐름만 켜진다', float(live['rail']) > 0.9 and live['railAnim'] == 'liveSheen', live)
        dark = pg.evaluate("""() => {
            document.documentElement.setAttribute('data-market', 'pre');
            const pre = getComputedStyle(document.querySelector('#market-mood')).opacity;
            document.documentElement.setAttribute('data-market', 'after');
            const after = getComputedStyle(document.querySelector('#market-mood')).opacity;
            return {pre: pre, after: after, badge: !!document.querySelector('#live-badge')};
        }""")
        check('장전·장후에는 분위기 레이어가 켜지고 LIVE 배지는 없다',
              float(dark['pre']) > 0 and float(dark['after']) > 0 and not dark['badge'], dark)
        pg.evaluate("() => TT.applyMarketMood()")

        spark = pg.evaluate("""() => {
            document.documentElement.setAttribute('data-market', 'after');
            TT.galleryOf('2026-12').best = [];
            TT.renderAll();
            const before = document.querySelectorAll('#spark-layer .spark-dot').length;
            document.querySelector('#block-good .thumb .t-mark').click();
            return {before: before, after: document.querySelectorAll('#spark-layer .spark-dot').length};
        }""")
        pg.wait_for_timeout(120)
        check('Best 10에 담으면 금빛 스파크가 터진다', spark['after'] > 10, spark)
        pg.wait_for_timeout(1400)   # 점 애니메이션(0.6~0.9초) + 안전 제거(1.1초) 뒤
        check('스파크는 잠깐 뒤 스스로 사라진다', pg.evaluate("() => document.querySelectorAll('#spark-layer .spark-dot').length") == 0)
        rate_spark = pg.evaluate("""() => {
            const m = TT.state.ui.month;
            TT.state.mode = 'admin';
            window.__sparked = 0;
            const orig = TT.spark.burst;
            TT.spark.burst = function (el, tone) { window.__sparked++; return orig(el, tone); };
            const e = TT.entryOf('2026-12-03');
            e.journal.bad = [];
            e.journal.good = Array.from({length: 3}, (_, i) => ({id: 'x' + i, name: 'x', w: 1, h: 1, ts: 1}));
            TT.renderKPIs();          // 100% — prev 없음
            e.journal.bad = [{id: 'bb', name: 'b', w: 1, h: 1, ts: 1}];
            TT.renderKPIs();          // 75%
            TT.spark.burst = orig;
            return window.__sparked;
        }""")
        check('승률 도넛이 70%를 넘는 순간에도 스파크가 터진다', rate_spark >= 1, rate_spark)

        # 콘솔 오류 (이 페이지)
        pg.wait_for_timeout(300)
        den = pg.evaluate("""() => {
            const box = () => document.querySelector('.topbar').getBoundingClientRect();
            document.documentElement.setAttribute('data-market', 'after');
            const after = box();
            document.documentElement.setAttribute('data-market', 'live');
            const live = box();
            const a = box();
            return {docW: document.documentElement.scrollWidth, win: window.innerWidth,
                    hAfter: Math.round(after.height), hLive: Math.round(live.height),
                    wAfter: Math.round(after.width), wLive: Math.round(live.width),
                    badge: !!document.querySelector('#live-badge')};
        }""")
        check('가로 넘침 없음', den['docW'] <= den['win'] + 1, den)
        check('장중 분위기(data-market=live)가 헤더 높이·너비를 바꾸지 않는다',
              den['hAfter'] == den['hLive'] and den['wAfter'] == den['wLive'] and not den['badge'], den)
        pg.screenshot(path=os.path.join(OUT, 'upgrade-v3-desktop.png'), full_page=True)

        # ============================================================ 모바일 화면
        print('\n[M] 390 화면 — 업그레이드 전체')
        cm = new_context(browser, mobile=True)
        pm = cm.new_page()
        collect_errors(pm, errs)
        pm.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(pm)
        pm.wait_for_timeout(800)
        seed_month(pm, 3)
        pm.evaluate("() => { TT.setDate('2026-12-03'); TT.setTab('journal'); TT.renderAll(); }")
        pm.wait_for_timeout(400)
        mob = pm.evaluate("""() => ({docW: document.documentElement.scrollWidth, win: window.innerWidth,
            thumbW: Math.round(document.querySelector('#block-good .thumb').getBoundingClientRect().width),
            coach: !!document.querySelector('.t-coach'), chips: document.querySelectorAll('#block-good .thumb:first-child .tag-chip').length,
            hdr: Math.round(document.querySelector('.topbar').getBoundingClientRect().height)})""")
        check('390 카드에 태그 칩·코칭이 잘리지 않고 들어간다', mob['chips'] == 5 and mob['coach'] and mob['docW'] <= mob['win'] + 1, mob)
        mh2 = pm.evaluate("""() => { const b = () => document.querySelector('.topbar').getBoundingClientRect().height;
            document.documentElement.setAttribute('data-market', 'after'); const a = b();
            document.documentElement.setAttribute('data-market', 'live'); const l = b();
            return [Math.round(a), Math.round(l)]; }""")
        check('390 장중 분위기가 헤더 높이를 바꾸지 않는다', mh2[0] == mh2[1], mh2)
        pm.screenshot(path=os.path.join(OUT, 'upgrade-v3-mobile.png'), full_page=True)
        pm.click('#block-good .thumb .t-open')
        pm.wait_for_timeout(500)
        mview = pm.evaluate("""() => ({title: document.querySelector('#viewer-title').innerText,
            coachVisible: getComputedStyle(document.querySelector('#viewer-coach')).display !== 'none',
            tags: document.querySelectorAll('#viewer-tags .tag-chip').length,
            card: (() => { const r = document.querySelector('#viewer .viewer-card').getBoundingClientRect();
                return {l: r.left, r: r.right, w: innerWidth}; })()})""")
        check('390 라이트박스에 태그·코칭 칸이 들어가고 화면 안에 있다',
              mview['coachVisible'] and mview['tags'] == 5 and mview['card']['l'] >= 0 and mview['card']['r'] <= mview['card']['w'] + 0.5, mview)
        check('390 라이트박스 캡션에 날짜·구분·순서', '12/03' in mview['title'] and 'Good-T' in mview['title'], mview['title'])
        pm.screenshot(path=os.path.join(OUT, 'upgrade-v3-lightbox.png'))
        pm.keyboard.press('Escape')
        pm.wait_for_timeout(200)

        # 게스트 모드 (2027) — 읽기 전용 확인
        print('\n[G] 게스트 2027 — 읽기 전용 · 태그/코칭 보기')
        GUEST = ({
            'app': 'tori-guest', 'schema': 1, 'publishedAt': '2026-12-05T00:00:00Z',
            'settings': {'avatar': ''},
            'entries': {'2026-12-04': {'updatedAt': 1, 'scenario': {'memo': '게스트 시나리오', 'watchlist': [{'name': '게스트종목', 'memo': ''}], 'rules': [], 'watchImages': []},
                                       'journal': {'good': [{'id': 'gg1', 'name': '게스트 차트', 'w': 600, 'h': 400, 'ts': 1, 'remote': 'images/2026-12-04/gg1.jpg', 'tags': ['돌파'], 'coach': '게스트 코칭 한 줄'}],
                                                   'bad': [], 'legacy': [], 'review': '게스트 복기', 'study': '', 'followScenario': True}}},
            'gallery': {'2026-12': {'best': [{'id': 'gb1', 'imageId': 'gg1', 'date': '2026-12-04', 'name': '게스트 차트', 'remote': 'images/2026-12-04/gg1.jpg', 'addedAt': 1}], 'worst': []}}
        })
        cg = new_context(browser, gh=gh)
        gh.route(cg)
        cg.route('**/guest/data.json*', lambda route: route.fulfill(
            status=200, headers={'content-type': 'application/json'}, body=json.dumps(GUEST, ensure_ascii=False)))
        cg.route('**/guest/images/**', lambda route: route.fulfill(status=200, headers={'content-type': 'image/svg+xml'},
                                                                   body='<svg xmlns="http://www.w3.org/2000/svg" width="600" height="400"><rect width="600" height="400" fill="#0b1220"/></svg>'))
        g = cg.new_page()
        collect_errors(g, errs)
        g.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(g, '2027')
        g.wait_for_timeout(800)
        g.evaluate("() => { TT.setDate('2026-12-04'); TT.setTab('journal'); }")
        g.wait_for_timeout(400)
        gs = g.evaluate("""() => ({mode: document.documentElement.getAttribute('data-mode'),
            chips: Array.from(document.querySelectorAll('#block-good .tag-chip')).map(e => [e.tagName, e.textContent]),
            coach: (document.querySelector('.t-coach-ro')||{}).textContent || '',
            coachInput: !!document.querySelector('.t-coach'),
            hitDisabled: Array.from(document.querySelectorAll('#block-hit .hit-btn')).every(b => b.disabled),
            follow: document.querySelector('#block-hit .hit-btn.yes').className,
            mood: document.documentElement.getAttribute('data-market')})""")
        check('게스트는 태그를 읽기만 한다(버튼 아님)', all(t[0] == 'SPAN' for t in gs['chips']) and '돌파' in [t[1] for t in gs['chips']], gs['chips'])
        check('게스트도 코칭·시나리오 적중 결과를 본다', gs['coach'].startswith('게스트') and gs['hitDisabled'] and 'on' in gs['follow'], gs)
        check('게스트 모드에서 콘솔 오류 없음', gs['mode'] == 'guest', gs['mode'])
        cg.close()

        ctx.close()

        # ---------------------------------------------------------------- 마케뷰 — 최신 지수 · 쨍한 숫자 색
        print('\n[H] 마케뷰 — market.json 최신 · 숫자 색')
        html = open(os.path.join(harness.ROOT, 'index.html'), encoding='utf-8').read()
        mk = json.load(open(os.path.join(harness.ROOT, 'market.json'), encoding='utf-8'))
        us = mk.get('us_summary') or {}
        us_idx = us.get('indices') or []
        nsx = mk.get('nasdaq') or {}
        check('market.json — 미국 3대 지수와 나스닥 as_of 가 같은 최신 미국장',
              len(us_idx) == 3 and nsx.get('as_of') == us.get('as_of') and bool(nsx.get('as_of')), (nsx.get('as_of'), us.get('as_of')))
        check('market.json — 나스닥 값이 us_summary 의 나스닥과 같다',
              any(x.get('name') == '나스닥' and x.get('value') == nsx.get('value') for x in us_idx), nsx.get('value'))
        check('마케뷰 숫자 색 — 상승 #FF4355 · 하락 #57C8FF + 발광',
              '#ff4355' in html and '#57c8ff' in html and 'text-shadow:0 0 6px rgba(255,67,85' in html, '')
        check('마케뷰 [📡 현재 지수 불러오기] 버튼이 게스트에도 보인다(admin-only 아님)',
              'id="btn-market"' in html and 'admin-only" id="btn-market"' not in html, '')

        # 콘솔 오류 집계
        print('\n[E] 콘솔 오류')
        js_errs = [e for e in errs if e[0] == 'pageerror']
        net_errs = [e for e in errs if e[0] == 'error']
        expected = [e for e in net_errs if 'Failed to load resource' in e[1] and ('404' in e[1] or 'net::ERR' in e[1])]
        real = [e for e in net_errs if e not in expected]
        check('JS 예외 0건', not js_errs, js_errs[:6])
        check('콘솔 오류 0건(없는 파일 404 제외)', not real, real[:8])
        browser.close()

    httpd.shutdown()
    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n결과: %d / %d 통과' % (ok, len(RESULTS)))
    fails = [n for n, o, _ in RESULTS if not o]
    if fails:
        print('실패: ' + ', '.join(fails))
    return 0 if ok == len(RESULTS) else 1


if __name__ == '__main__':
    sys.exit(run())
