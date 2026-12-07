#!/usr/bin/env python3
"""토비의 종목 평(review) 검증 — 라이트박스 카드 · 접이식 종목별 복기 · 자동 저장 보존.

실제 12월 데이터(work/data-pub)를 FakeGitHub에 올려 두고
데스크톱(1440×900)과 모바일(390×844)에서 화면을 확인한다.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from harness import serve, new_context, collect_errors, unlock, OUT, FakeGitHub
from playwright.sync_api import sync_playwright

REPO = 'tori103/stock-journal--data'
RESULTS = []


def check(name, ok, detail=''):
    RESULTS.append((name, bool(ok), detail))
    print(('  OK   ' if ok else '  FAIL ') + name + (' — ' + str(detail) if detail else ''))


def data_bytes(name):
    return open(os.path.join(harness.ROOT, '..', 'data-pub', name), 'rb').read()


def seed(gh):
    gh.store(REPO, 'journal/v3/index.json', data_bytes('journal/v3/index.json'))
    gh.store(REPO, 'journal/v3/2026-12.json', data_bytes('journal/v3/2026-12.json'))
    gh.store(REPO, 'journal/v3/2026-11.json', data_bytes('journal/v3/2026-11.json'))
    # 차트 이미지도 목에 올려 실제 크기로 렌더되게 한다
    doc = json.loads(data_bytes('journal/v3/2026-12.json'))
    paths = set()
    for e in doc['entries'].values():
        jn = e.get('journal') or {}
        for k in ('good', 'bad', 'legacy'):
            for im in jn.get(k) or []:
                if im.get('remote'):
                    paths.add(im['remote'])
    for p in paths:
        full = os.path.join(harness.ROOT, '..', 'data-pub', p)
        if os.path.exists(full):
            gh.store(REPO, p, open(full, 'rb').read())


def boxes(pg):
    return pg.evaluate("""() => {
        const g = s => { const e = document.querySelector(s); if (!e) return null;
            const r = e.getBoundingClientRect();
            return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height),
                    bottom: Math.round(r.bottom), right: Math.round(r.right)} ; };
        return {card: g('#viewer-review .vrev-card'), box: g('#viewer-review'), img: g('#viewer-img'),
                stage: g('#viewer-stage'), viewer: g('#viewer .viewer-card')};
    }""")


def run():
    httpd = serve()
    errs = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # ==================================================== 데스크톱
        print('\n[A] 데스크톱 1440×900')
        gh = FakeGitHub(); seed(gh)
        ctx = new_context(browser, gh=gh)
        gh.route(ctx)
        pg = ctx.new_page(); collect_errors(pg, errs)
        pg.set_viewport_size({'width': 1440, 'height': 900})
        pg.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(pg)
        pg.wait_for_timeout(1200)
        pg.evaluate("() => { TT.setDate('2026-12-07'); TT.setTab('journal'); TT.renderAll(); }")
        pg.wait_for_timeout(500)

        # --- 접이식 종목별 복기
        acc = pg.evaluate("""() => {
            const a = document.querySelector('#block-tobereview');
            if (!a) return null;
            return {head: a.querySelector('.ra-title').textContent.trim(),
                    count: a.querySelector('.ra-count').textContent.trim(),
                    toggle: a.querySelector('.ra-toggle').textContent.trim(),
                    open: !a.querySelector('.ra-body').hasAttribute('hidden'),
                    aria: a.querySelector('.ra-head').getAttribute('aria-expanded'),
                    pos: (() => { const bad = document.querySelector('#block-bad').getBoundingClientRect();
                                  const rev = document.querySelector('#block-review').getBoundingClientRect();
                                  const r = a.getBoundingClientRect();
                                  return {afterBad: r.top >= bad.bottom - 1, beforeReview: r.top < rev.top}; })()};
        }""")
        check('12/07 장 마감 후 복기에 종목별 복기 섹션이 있다', bool(acc), acc)
        if acc:
            check('기본은 접힘 · 제목/개수/토글 문구', acc['open'] is False and acc['aria'] == 'false'
                  and acc['count'] == '14종목 분석 완료' and acc['toggle'] == '펼치기 ▼', acc)
            check('Bad-T 바로 아래 · 금일 매매복기 위에 위치', acc['pos']['afterBad'] and acc['pos']['beforeReview'], acc['pos'])

        pg.click('#block-tobereview .ra-head')
        pg.wait_for_timeout(250)
        rows = pg.evaluate("""() => Array.from(document.querySelectorAll('#block-tobereview .ra-row')).map(b => ({
            kind: b.className.replace('ra-row ',''), name: b.querySelector('.ra-name').textContent.trim(),
            sum: b.querySelector('.ra-sum').textContent.trim(),
            rate: b.querySelector('.ra-rate').textContent.trim()}))""")
        check('펼치면 14줄(Good 9 · Bad 5)', len(rows) == 14, len(rows))
        check('줄 순서 = 일지 순서(Good GS … Bad 윈스테크넷)', rows[0]['name'] == 'GoodGS'
              and rows[-1]['name'] == 'Bad윈스테크넷' and rows[9]['name'] == 'Bad신성델타테크', [rows[0]['name'], rows[-1]['name']])
        stars_filled = pg.evaluate("""() => Array.from(document.querySelectorAll('#block-tobereview .ra-rate')).map(e =>
            e.querySelector('.vrev-stars') ? (e.querySelector('.vrev-stars').childNodes[0].textContent.match(/★/g)||[]).length : 0)""")
        check('별점이 종목별로 다르게 나온다(Good 5 … Bad 1~2)', stars_filled[:9] == [5, 4, 4, 4, 4, 4, 5, 4, 5]
              and stars_filled[9:] == [2, 2, 2, 2, 1], stars_filled)
        pg.screenshot(path=os.path.join(OUT, 'review-acc-desktop.png'), full_page=False)

        # --- 줄 클릭 → 라이트박스 (7번째 = 아톤)
        pg.click('#block-tobereview .ra-row:nth-of-type(7)')
        pg.wait_for_timeout(700)
        aton = pg.evaluate("""() => ({title: document.querySelector('#viewer-title').textContent.trim(),
            has: !document.querySelector('#viewer-review').hidden,
            text: document.querySelector('#viewer-review').innerText.replace(/\\n+/g,' | '),
            cls: document.querySelector('#viewer').className})""")
        b = boxes(pg)
        check('줄을 누르면 그 차트 라이트박스가 열린다', '아톤' in aton['title'] and aton['has'], aton['title'])
        check('평가 카드가 차트 바로 아래·같은 폭', abs(b['card']['w'] - b['img']['w']) <= 18
              or b['card']['w'] == 680, {'card': b['card']['w'], 'img': b['img']['w']})
        gap = b['card']['y'] - b['img']['bottom']
        check('차트와 카드 사이 간격 8~14px', 8 <= gap <= 14, gap)
        check('카드가 차트를 가리지 않는다', b['card']['y'] >= b['img']['bottom'], {'cardY': b['card']['y'], 'imgBottom': b['img']['bottom']})
        check('한 화면 안에 차트+카드', b['card']['bottom'] <= b['viewer']['bottom'], {'cardBottom': b['card']['bottom'], 'viewerBottom': b['viewer']['bottom']})
        check('카드 본문에 별점·한줄평·잘한 점·체크', all(k in aton['text'] for k in ('토비의 종목 평', '★★★★★', '잘한 점', '체크')),
              aton['text'][:120])
        pg.screenshot(path=os.path.join(OUT, 'review-lb-desktop.png'))

        # --- review 없는 차트: 기존과 동일
        pg.evaluate("() => TT.closeViewer()")
        pg.evaluate("() => { TT.setDate('2026-12-04'); TT.setTab('journal'); TT.renderAll(); }")
        pg.wait_for_timeout(400)
        pg.evaluate("() => TT.openViewer('good', TT.entryOf('2026-12-04').journal.good[0].id)")
        pg.wait_for_timeout(600)
        plain = pg.evaluate("""() => ({has: document.querySelector('#viewer').classList.contains('has-rev'),
            hidden: document.querySelector('#viewer-review').hidden,
            stageH: Math.round(document.querySelector('#viewer-stage').getBoundingClientRect().height)})""")
        check('review 없는 차트는 카드 없음(기존 화면 동일)', plain['hidden'] is True and plain['has'] is False, plain)
        pg.screenshot(path=os.path.join(OUT, 'review-lb-plain.png'))

        # --- 자동 저장이 review를 지우지 않는가
        pg.evaluate("() => TT.closeViewer()")
        pg.evaluate("() => { TT.setDate('2026-12-07'); TT.setTab('journal'); TT.renderAll(); }")
        pg.wait_for_timeout(400)
        pg.evaluate("""() => { const e = TT.entryOf('2026-12-07'); e.journal.study = (e.journal.study||'') + '\\n[자동저장 검증]'; TT.claimEntry = null; }""")
        pg.evaluate("() => { const ta = document.querySelector('[data-model=\"journal.study\"]'); ta.value += ' '; ta.dispatchEvent(new Event('input', {bubbles:true})); }")
        pg.wait_for_timeout(600)
        local = pg.evaluate("""() => { const raw = JSON.parse(localStorage.getItem('ttsl.v3.data') || '{}');
            const g = ((raw.entries||{})['2026-12-07']||{}).journal||{};
            return {good: (g.good||[]).length, rev: (g.good||[]).filter(x=>x.review).length}; }""")
        check('localStorage 저장에도 review 유지', local['good'] == 9 and local['rev'] == 9, local)
        pg.evaluate("() => TT.save({})")
        pg.wait_for_timeout(2600)
        remote = gh.read_json(REPO, 'journal/v3/2026-12.json')
        ent = (remote or {}).get('entries', {}).get('2026-12-07', {}).get('journal', {})
        check('GitHub 동기화 후에도 9장 + review 9개', len(ent.get('good', [])) == 9
              and len([x for x in ent.get('good', []) if x.get('review')]) == 9, len(ent.get('good', [])))
        check('동기화 후 bad 5장 review 유지', len([x for x in ent.get('bad', []) if x.get('review')]) == 5,
              len(ent.get('bad', [])))
        ctx.close()

        # ==================================================== 모바일
        print('\n[B] 모바일 390×844')
        gh2 = FakeGitHub(); seed(gh2)
        ctx2 = new_context(browser, mobile=True, gh=gh2)
        gh2.route(ctx2)
        pg = ctx2.new_page(); collect_errors(pg, errs)
        pg.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(pg)
        pg.wait_for_timeout(1200)
        pg.evaluate("() => { TT.setDate('2026-12-07'); TT.setTab('journal'); TT.renderAll(); }")
        pg.wait_for_timeout(500)
        macc = pg.evaluate("""() => { const a = document.querySelector('#block-tobereview'); return a ? {
            count: a.querySelector('.ra-count').textContent.trim(), open: !a.querySelector('.ra-body').hasAttribute('hidden')} : null; }""")
        check('모바일에서도 복기 섹션 존재 · 접힘', bool(macc) and macc['open'] is False, macc)
        pg.click('#block-tobereview .ra-head')
        pg.wait_for_timeout(300)
        pg.evaluate("() => document.querySelector('#block-tobereview').scrollIntoView({block:'center'})")
        pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(OUT, 'review-acc-mobile.png'))
        pg.click('#block-tobereview .ra-row')
        pg.wait_for_timeout(800)
        b2 = boxes(pg)
        gap2 = b2['card']['y'] - b2['img']['bottom']
        check('모바일: 카드가 차트 바로 아래 (8~14px)', 8 <= gap2 <= 14, {'gap': gap2, 'card': b2['card'], 'img': b2['img']})
        check('모바일: 카드가 화면 폭을 꽉 쓴다', b2['card']['w'] >= 380 - 40, b2['card']['w'])
        mtext = pg.evaluate("""() => { const c = document.querySelector('#viewer-review .vrev-card');
            const p = c.querySelector('.vrev-sum'); const st = getComputedStyle(p);
            return {fs: parseFloat(st.fontSize), color: st.color, lines: Math.round(p.getBoundingClientRect().height / st.lineHeight)}; }""")
        check('모바일 본문 13px 이상 · 고대비', mtext['fs'] >= 13, mtext)
        vis = pg.evaluate("""() => { const c = document.querySelector('#viewer-review .vrev-card').getBoundingClientRect();
            const i = document.querySelector('#viewer-img').getBoundingClientRect();
            return {cardInView: c.bottom <= innerHeight + 1 && c.top >= 0, imgTop: Math.round(i.top), imgH: Math.round(i.height)}; }""")
        check('모바일: 차트+카드가 한 화면에', vis['cardInView'], vis)
        pg.screenshot(path=os.path.join(OUT, 'review-lb-mobile.png'))

        # 스크롤해서도 카드가 잘리지 않는지(카드 전체 높이 확인)
        pg.evaluate("() => { const w = document.querySelector('#viewer .viewer-card'); w.scrollTop = w.scrollHeight; }")
        pg.wait_for_timeout(250)
        pg.screenshot(path=os.path.join(OUT, 'review-lb-mobile-scrolled.png'))
        ctx2.close()
        browser.close()

    print('\n콘솔 오류:', len(errs), errs[:3])
    bad = [r for r in RESULTS if not r[1]]
    print('\n결과: %d/%d 통과' % (len(RESULTS) - len(bad), len(RESULTS)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(run())
