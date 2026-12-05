#!/usr/bin/env python3
"""v3 업그레이드 스크린샷 — 실제 차트 이미지로 데스크톱·모바일·라이트박스·LIVE 모습을 남긴다."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from harness import sync_playwright, serve, new_context, unlock

SHOTS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'shots'))
SRC = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data-pub', 'images'))
os.makedirs(SHOTS, exist_ok=True)


def charts(day, n):
    folder = os.path.join(SRC, day)
    files = sorted(f for f in os.listdir(folder) if f.lower().endswith(('.jpg', '.png')))[:n]
    return [os.path.join(folder, f) for f in files]


def setup(pg, mobile=False):
    """관심종목·태그·코칭·시나리오 적중·Best/Worst를 실제 차트로 채운다."""
    pg.evaluate("""() => {
        TT.state.entries = {}; TT.state.gallery = {}; TT.state.galTomb = {};
        const e3 = TT.entryOf('2026-12-03');
        e3.scenario.memo = '간밤 나스닥 +0.9% · 시초 갭업 구간은 관망\\n09:20 눌림 확인 후 반도체 단타만, 11시 이후 신규 진입 금지';
        e3.scenario.watchlist = [
            {name: 'SK하이닉스', memo: '09:20 눌림 318,500'},
            {name: '한미반도체', memo: '기준봉 돌파'},
            {name: '알테오젠', memo: ''},
            {name: '에코프로비엠', memo: '오전만'},
            {name: 'HLB', memo: ''}];
        e3.scenario.rules.forEach((r, i) => { r.done = i < 3; });
        e3.journal.review = '계획대로 09:20 눌림에서만 진입, 2% 익절. 오후 추격 매매 한 번이 유일한 원칙 위반.';
        e3.journal.study = '기준봉 조건 — 5분봉 시가 대비 거래량 2배, 윗꼬리 짧은 양봉. 돌파 후 첫 눌림만 진입.';
        e3.journal.followScenario = true;
        const e4 = TT.entryOf('2026-12-04');
        e4.scenario.memo = '지수 -0.4% 출발 · 관심종목 눌림 자리만 보기';
        e4.journal.review = '파수AI는 진입 자리를 기다리다 놓쳤고, 노랑풍선은 계획보다 0.6% 위에서 들어갔다.';
        e4.journal.followScenario = false;
        const e2 = TT.entryOf('2026-12-02');
        e2.scenario.memo = '전일 고점 부근 매물 소화 · 반도체 단타만';
        e2.journal.review = '에코프로비엠 눌림 진입 성공, 금양은 재료 소멸로 손절.';
        e2.journal.followScenario = true;
        TT.setDate('2026-12-03'); TT.setTab('journal'); TT.renderAll();
    }""")
    pg.wait_for_timeout(300)
    plan = [('2026-12-03', 'good', 4), ('2026-12-03', 'bad', 1),
            ('2026-12-04', 'good', 3), ('2026-12-04', 'bad', 1),
            ('2026-12-02', 'good', 3)]
    for day, kind, n in plan:
        pg.evaluate("(d) => { TT.setDate(d); TT.renderAll(); }", day)
        pg.wait_for_timeout(150)
        files = charts(day, n)
        if not files:
            continue
        with pg.expect_file_chooser() as fc:
            pg.click('#block-%s [data-act="pick"]' % kind)
        fc.value.set_files(files)
        pg.wait_for_timeout(1600)
    # 태그·코칭
    pg.evaluate("""() => {
        const tag = (d, k, i, tags, coach) => { const im = TT.entryOf(d).journal[k][i];
            if (!im) return; im.tags = tags; im.coach = coach; };
        tag('2026-12-03', 'good', 0, ['돌파'], '기준봉 돌파 직후 진입 · 2%에서 절반 익절');
        tag('2026-12-03', 'good', 1, ['눌림목'], '5분봉 눌림 두 번째 캔들에서만');
        tag('2026-12-03', 'good', 2, ['돌파', '오버나잇'], '종가까지 들고 갈 자리였음');
        tag('2026-12-03', 'good', 3, ['뇌동매매'], '급등 뉴스 보고 추격 — 하지 말 것');
        tag('2026-12-03', 'bad', 0, ['뇌동매매'], '시초 추격 후 손절 · 계획에 없던 종목');
        tag('2026-12-04', 'good', 0, ['눌림목'], '눌림 318,500 지지 확인 후 진입');
        tag('2026-12-04', 'good', 1, ['돌파'], '');
        tag('2026-12-04', 'good', 2, ['종가배팅'], '종가 배팅 자리 · 다음날 갭 확인');
        tag('2026-12-04', 'bad', 0, ['뇌동매매'], '오전에 이미 끝난 종목 재진입');
        tag('2026-12-02', 'good', 0, ['돌파'], '기준봉 돌파 · 목표 도달');
        tag('2026-12-02', 'good', 1, ['눌림목'], '');
        tag('2026-12-02', 'good', 2, ['오버나잇'], '');
        TT.renderAll();
    }""")
    pg.wait_for_timeout(250)
    # Best 10 / Worst 5
    pg.evaluate("""() => {
        const add = (mark, d, k, i) => {
            const im = TT.entryOf(d).journal[k][i]; if (!im) return;
            const g = TT.galleryOf('2026-12');
            g[mark].push({id: 'gal' + mark + d + k + i, date: d, imageId: im.id, name: im.name, w: im.w, h: im.h,
                          ts: im.ts, remote: im.remote || '', addedAt: Date.now(), tags: (im.tags || []).slice(), coach: im.coach || ''});
        };
        add('best', '2026-12-03', 'good', 0);
        add('best', '2026-12-03', 'good', 2);
        add('best', '2026-12-04', 'good', 0);
        add('worst', '2026-12-03', 'bad', 0);
        add('worst', '2026-12-04', 'bad', 0);
        TT.setDate('2026-12-04'); TT.setTab('journal'); TT.renderAll();
    }""")
    pg.wait_for_timeout(500)


def run():
    httpd = serve()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # 데스크톱 1440
        ctx = new_context(browser)
        pg = ctx.new_page()
        pg.set_viewport_size({'width': 1440, 'height': 1000})
        pg.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(pg)
        pg.wait_for_timeout(900)
        setup(pg)
        pg.evaluate("() => { TT.setDate('2026-12-03'); window.scrollTo(0, 0); const t = document.querySelector('#toast'); t.classList.remove('show'); t.style.display = 'none'; }")
        pg.wait_for_timeout(3200)   # 토스트가 사라진 뒤
        pg.screenshot(path=os.path.join(SHOTS, 'upgrade-v3-desktop.png'), full_page=True)
        pg.evaluate("() => { document.documentElement.setAttribute('data-market', 'live'); }")
        pg.wait_for_timeout(900)
        pg.screenshot(path=os.path.join(SHOTS, 'upgrade-v3-live.png'))
        pg.evaluate("() => TT.applyMarketMood()")

        # 라이트박스(월 연속 넘김)
        pg.evaluate("() => { TT.openMonthLog(); }")
        pg.wait_for_timeout(500)
        pg.click('#monthlog .ml-day[data-date="2026-12-04"] .ml-thumb.bad')
        pg.wait_for_timeout(700)
        pg.screenshot(path=os.path.join(SHOTS, 'upgrade-v3-lightbox.png'))
        pg.keyboard.press('Escape')
        pg.wait_for_timeout(300)
        pg.click('[data-act="monthlog-close"]')

        # 모바일 390
        cm = new_context(browser, mobile=True)
        pm = cm.new_page()
        pm.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(pm)
        pm.wait_for_timeout(900)
        setup(pm, mobile=True)
        pm.evaluate("() => { TT.setDate('2026-12-03'); window.scrollTo(0, 0); const t = document.querySelector('#toast'); t.classList.remove('show'); t.style.display = 'none'; }")
        pm.wait_for_timeout(3200)
        pm.screenshot(path=os.path.join(SHOTS, 'upgrade-v3-mobile.png'), full_page=True)
        pm.evaluate("() => { TT.state.ui.date = '2026-12-03'; TT.setTab('scenario'); TT.renderAll(); window.scrollTo(0, 0); const t = document.querySelector('#toast'); t.classList.remove('show'); t.style.display = 'none'; }")
        pm.wait_for_timeout(600)
        pm.screenshot(path=os.path.join(SHOTS, 'upgrade-v3-mobile-scenario.png'), full_page=True)
        browser.close()
    httpd.shutdown()
    print('saved', sorted(f for f in os.listdir(SHOTS) if f.startswith('upgrade-v3')))


if __name__ == '__main__':
    run()
