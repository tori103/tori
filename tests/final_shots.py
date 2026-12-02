#!/usr/bin/env python3
"""최종 미리보기 스크린샷 — 데스크톱·모바일·라이트·게스트."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from harness import serve, new_context, unlock, OUT, ASSETS
from playwright.sync_api import sync_playwright

GUEST = {
    'app': 'tori-guest', 'schema': 1, 'publishedAt': '2026-12-02T12:00:00+09:00',
    'settings': {'avatar': ''},
    'entries': {'2026-12-02': {
        'updatedAt': 1,
        'scenario': {'kospi': {'value': '5,348.86', 'pct': 1.22, 'asOf': '12/02 장 마감', 'status': 'CLOSE'},
                     'kosdaq': {'value': '732.20', 'pct': 0.07, 'asOf': '12/02 장 마감', 'status': 'CLOSE'},
                     'futures': {'value': '830.80', 'pct': 1.26, 'asOf': '12/02 장 마감', 'status': 'CLOSE'},
                     'stamp': '12/02 15:42',
                     'us': {'note': 'AI 투자심리 회복, 반도체 주도로 나스닥 +1.3%', 'issues': ['엔비디아 강세 지속', '12월 금리 인하 기대 유지'],
                            'up': ['반도체·기술 +2.3%'], 'down': ['헬스케어 -1.4%'], 'indices': [{'name': '나스닥', 'value': '24,800.05', 'pct': 1.31}],
                            'edited': True, 'asOf': '12/01 마감'},
                     'memo': '갭업 시초 추격 금지. 09:20 눌림에서만 진입.', 'watchlist': [{'name': '삼성전자', 'memo': '관찰'}],
                     'watchImages': [], 'rules': [{'text': '침착하게!! 눌림 한번 더 기달리기!!', 'done': True}]},
        'journal': {'good': [{'id': 'g1', 'name': '알테오젠 5분봉 익절', 'remote': 'images/2026-12-02/g1.jpg', 'w': 640, 'h': 400, 'ts': 1}],
                    'bad': [{'id': 'b1', 'name': 'HLB 손절', 'remote': 'images/2026-12-02/b1.jpg', 'w': 640, 'h': 400, 'ts': 2}],
                    'legacy': [], 'review': '계획대로 진입, 목표에서 절반 익절.', 'study': '기준봉 뒤 첫 눌림만 진입'}}},
    'gallery': {'2026-12': {'best': [{'id': 'gb', 'date': '2026-12-02', 'imageId': 'g1', 'name': '알테오젠 5분봉 익절',
                                     'remote': 'images/2026-12-02/g1.jpg', 'w': 640, 'h': 400, 'ts': 1}], 'worst': []}}
}


def seed(pg):
    pg.evaluate("""() => {
        TT.state.entries = {}; TT.state.gallery = {}; TT.setDate('2026-12-02'); TT.renderAll();
        const e = TT.entryOf('2026-12-02');
        e.scenario.memo = '갭업 시초 추격 금지. 09:20 눌림에서만 진입하고, 10시 넘으면 관망.';
        e.scenario.watchlist = [{name: '삼성전자', memo: '09:20 눌림 318,500'}, {name: '알테오젠', memo: '5일선 지지 확인'}, {name: 'SK하이닉스', memo: '갭업 추격 금지'}];
        e.scenario.rules = e.scenario.rules.map((r, i) => ({text: r.text, done: i < 3}));
        e.journal.review = '알테오젠은 10:05 기준봉 돌파 후 진입, 목표 구간에서 절반 익절. 계획대로.\\nHLB는 관심종목 밖 종목을 뉴스 보고 추격한 게 유일한 원칙 위반.';
        e.journal.study = '기준봉 조건 — 5분봉 시가 대비 거래량 2배, 윗꼬리 짧은 양봉. 돌파 후 첫 눌림(3~5분)에서만 진입.';
        TT.renderAll();
    }""")


def add(pg, sel):
    with pg.expect_file_chooser() as fc:
        pg.click(sel)
    fc.value.set_files(os.path.join(ASSETS, 'chart.png'))


httpd = serve()
with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = new_context(b)
    pg = ctx.new_page()
    pg.goto(harness.ORIGIN + '/index.html', wait_until='load')
    unlock(pg)
    pg.wait_for_timeout(800)
    seed(pg)
    pg.evaluate("() => { TT.setTab('scenario'); TT.renderAll(); }")
    pg.wait_for_timeout(250)
    pg.screenshot(path=os.path.join(OUT, 'final-desktop-scenario.png'), full_page=True)
    pg.click('#tab-journal')
    pg.wait_for_timeout(200)
    for _ in range(2):
        add(pg, '#block-good [data-act="pick"]')
        pg.wait_for_timeout(600)
    add(pg, '#block-bad [data-act="pick"]')
    pg.wait_for_timeout(700)
    pg.evaluate("() => { document.querySelector('#block-good .t-mark').click(); }")
    pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(OUT, 'final-desktop-journal.png'), full_page=True)
    pg.click('[data-act="open-best"]')
    pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(OUT, 'final-gallery.png'))
    pg.click('[data-act="gallery-close"]')
    pg.click('#block-good .t-open')
    pg.wait_for_timeout(500)
    pg.screenshot(path=os.path.join(OUT, 'final-viewer.png'))
    pg.keyboard.press('Escape')
    pg.click('#btn-settings')
    pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(OUT, 'final-settings.png'))
    pg.click('.sheet-head .s-close')
    pg.evaluate("() => document.documentElement.setAttribute('data-theme','light')")
    pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(OUT, 'final-light-journal.png'), full_page=True)
    pg.evaluate("() => document.documentElement.setAttribute('data-theme','dark')")
    ctx.close()

    ctx2 = new_context(b, mobile=True)
    p2 = ctx2.new_page()
    p2.goto(harness.ORIGIN + '/index.html', wait_until='load')
    unlock(p2)
    p2.wait_for_timeout(800)
    seed(p2)
    p2.click('#tab-journal')
    p2.wait_for_timeout(200)
    add(p2, '#block-good [data-act="pick"]')
    p2.wait_for_timeout(600)
    add(p2, '#block-bad [data-act="pick"]')
    p2.wait_for_timeout(700)
    p2.screenshot(path=os.path.join(OUT, 'final-mobile-journal.png'), full_page=True)
    p2.evaluate("() => { TT.setTab('scenario'); TT.renderAll(); }")
    p2.wait_for_timeout(300)
    p2.screenshot(path=os.path.join(OUT, 'final-mobile-scenario.png'), full_page=True)
    ctx2.close()

    cg = new_context(b, mobile=True)
    cg.route('**/guest/data.json*', lambda r: r.fulfill(status=200, headers={'content-type': 'application/json'},
                                                       body=json.dumps(GUEST, ensure_ascii=False)))
    cg.route('**/guest/images/**', lambda r: r.fulfill(status=200, headers={'content-type': 'image/png'},
                                                       body=open(os.path.join(ASSETS, 'chart.png'), 'rb').read()))
    gp = cg.new_page()
    gp.goto(harness.ORIGIN + '/index.html', wait_until='load')
    unlock(gp, '2027')
    gp.wait_for_timeout(1200)
    gp.click('#tab-journal')
    gp.wait_for_timeout(300)
    gp.screenshot(path=os.path.join(OUT, 'final-guest-mobile.png'), full_page=True)
    cg.close()
    b.close()
httpd.shutdown()
print('done')
