#!/usr/bin/env python3
"""Tori Trade Setup & Log — 기능 테스트.

잠금(관리자 1119 / 게스트 2027) · 게스트 읽기 전용 · Good-T/Bad-T 이미지와 승률 ·
Best 10 / Worst 5 · 라이트박스 스와이프 · 공부방 검색 · 시간대별 기본 탭 ·
게스트 발행 · v2 기록 이전 · 콘솔 오류 0건을 확인하고 스크린샷을 남긴다.
"""
import base64
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from harness import (serve, new_context, collect_errors, unlock, OUT, ASSETS, FakeGitHub)
from playwright.sync_api import sync_playwright

RESULTS = []
SHOTS_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'shots'))
os.makedirs(SHOTS_DIR, exist_ok=True)
REPO = 'tori103/stock-journal--data'
KST = timezone(timedelta(hours=9))
TODAY = datetime.now(KST).strftime('%Y-%m-%d')


def check(name, ok, detail=''):
    RESULTS.append((name, bool(ok), detail))
    print(('  OK   ' if ok else '  FAIL ') + name + (' — ' + str(detail) if detail else ''))


def info(msg):
    print('  · ' + msg)


def text(pg, sel):
    el = pg.query_selector(sel)
    return el.inner_text().strip() if el else ''


def wait_sync_idle(pg, timeout=15000):
    try:
        pg.wait_for_function("() => window.TT && TT.state.ready", timeout=timeout)
    except Exception:
        pass


GUEST_PAYLOAD = {
    'app': 'tori-guest', 'schema': 1, 'publishedAt': '2026-12-02T12:00:00+09:00',
    'settings': {'avatar': ''},
    'entries': {
        '2026-12-01': {
            'demo': False, 'updatedAt': 1764560000000,
            'scenario': {
                'kospi': {'value': '5,348.86', 'pct': 1.22, 'trend': 'up', 'asOf': '12/02 장 마감', 'status': 'CLOSE'},
                'kosdaq': {'value': '732.20', 'pct': 0.07, 'trend': 'up', 'asOf': '12/02 장 마감', 'status': 'CLOSE'},
                'futures': {'value': '830.80', 'pct': 1.26, 'trend': 'up', 'asOf': '12/02 장 마감', 'status': 'CLOSE'},
                'stamp': '12/02 15:42', 'at': '', 'source': 'naver',
                'us': {'note': '게스트용 나스닥 요약', 'issues': ['엔비디아 강세'], 'up': ['반도체'], 'down': ['에너지'],
                       'indices': [{'name': '나스닥', 'value': '24,800.05', 'pct': 1.31}], 'edited': True, 'asOf': '12/01 마감'},
                'memo': '게스트 시나리오 메모입니다',
                'watchlist': [{'name': '삼성전자', 'memo': '관찰'}],
                'watchImages': [],
                'rules': [{'text': '침착하게!! 눌림 한번 더 기달리기!!', 'done': True}]
            },
            'journal': {
                'good': [{'id': 'g1', 'name': '게스트 익절 차트', 'remote': 'images/2026-12-01/g1.jpg', 'w': 640, 'h': 400, 'ts': 1}],
                'bad': [{'id': 'b1', 'name': '게스트 손절 차트', 'remote': 'images/2026-12-01/b1.jpg', 'w': 640, 'h': 400, 'ts': 2}],
                'legacy': [], 'review': '게스트 복기 내용', 'study': '게스트 공부방 기준봉 메모'
            }
        }
    },
    'gallery': {'2026-12': {'best': [{'id': 'gb', 'date': '2026-12-01', 'imageId': 'g1', 'name': '게스트 익절 차트',
                                     'remote': 'images/2026-12-01/g1.jpg', 'w': 640, 'h': 400, 'ts': 1}], 'worst': []}}
}

V2_INDEX = {
    'app': 'stock-journal', 'schema': 2, 'updatedAt': '2026-12-02T09:44:53.737Z',
    'settingsUpdatedAt': '2026-11-30T17:32:59.923Z',
    'settings': {'capital': 50000000, 'rules': [
        '시초가 5분봉 마감 확인 후 진입한다', '손절가 이탈 시 즉시 청산 · 물타기 금지',
        '1회 손실은 계좌의 1% 이내로 제한', '계획에 없는 종목은 진입하지 않는다', '장 마감 전 미체결 주문을 정리한다'],
        'customTags': [], 'avatar': ''},
    'months': ['2026-12']
}
V2_MONTH = {
    'app': 'stock-journal', 'schema': 2, 'month': '2026-12', 'updatedAt': '2026-12-02T09:44:53.737Z',
    'entries': {
        '2026-12-01': {
            'demo': False, 'updatedAt': 1796127842937,
            'scenario': {
                'kospi': {'value': '5,285', 'trend': 'up', 'pct': 1.21, 'asOf': '12/01 장 마감', 'status': 'CLOSE'},
                'kosdaq': {'value': '732', 'trend': 'down', 'pct': -0.66, 'asOf': '12/01 장 마감', 'status': 'CLOSE'},
                'nextrade': '', 'market': None,
                'memo': '예전 시장뷰 메모',
                'watchlist': [{'name': '알테오젠', 'entry': '318,500', 'target': '332,000', 'stop': '309,000'}],
                'rules': [{'text': '시초가 5분봉 마감 확인 후 진입한다', 'done': True}],
                'images': [{'id': 's1', 'name': '시장뷰 캡처', 'w': 720, 'h': 400, 'ts': 1, 'remote': 'images/2026-12-01/s1.jpg'}]
            },
            'journal': {
                'trades': [{'id': 't1', 'name': '알테오젠', 'type': '단타', 'pnl': 380000, 'pct': 3.1, 'tags': []}],
                'compliance': '준수', 'marketView': '마감 시장뷰 텍스트',
                'images': [{'id': 'j1', 'name': 'B/S 차트', 'w': 720, 'h': 400, 'ts': 2, 'remote': 'images/2026-12-01/j1.jpg'},
                           {'id': 'j2', 'name': 'B/S 차트2', 'w': 720, 'h': 400, 'ts': 3, 'remote': 'images/2026-12-01/j2.jpg'}],
                'review': '예전 복기 텍스트', 'study': '예전 공부방 기준봉 메모',
                'closeBet': {'name': '', 'entry': '', 'weight': '', 'memo': '', 'images': []}
            }
        }
    },
    'deleted': {}
}

FAKE_CLOCK = """
(() => {
  const R = Date;
  const F = new R('%s').getTime();
  class FDate extends R {
    constructor(...a) { if (!a.length) super(F); else super(...a); }
    static now() { return F; }
  }
  window.Date = FDate;
})();
"""

# 12d — KPI 3열 · 기록 일수 리더가 볼 수 있도록 12월에 시나리오·일지를 여러 날 심는다
READER_SEED = """
() => {
  TT.state.entries = {};
  const E = TT.state.entries;
  const blank = () => ({demo: false, updatedAt: Date.now(),
    scenario: {kospi:{value:'',pct:null,trend:'',asOf:'',status:''}, kosdaq:{value:'',pct:null,trend:'',asOf:'',status:''},
               futures:{value:'',pct:null,trend:'',asOf:'',status:''}, stamp:'', at:'', source:'',
               us:{note:'',issues:[],indices:[],up:[],down:[]}, memo:'', watchlist:[], watchImages:[], rules:[]},
    journal: {good:[],bad:[],legacy:[],review:'',study:'',followScenario:null}});
  E['2026-12-01'] = blank();
  E['2026-12-01'].scenario.memo = '12/01 시나리오 메모\\n두 번째 줄';
  E['2026-12-01'].scenario.kospi = {value:'5,300.12', pct:0.8, trend:'up', asOf:'12/01 장 마감', status:'CLOSE'};
  E['2026-12-01'].scenario.kosdaq = {value:'712.44', pct:-0.42, trend:'down', asOf:'12/01 장 마감', status:'CLOSE'};
  E['2026-12-01'].scenario.stamp = '12/01 08:12';
  E['2026-12-01'].scenario.watchlist = [{name:'삼성전자', memo:'눌림 대기'}, {name:'알테오젠', memo:''}];
  E['2026-12-01'].scenario.rules = [{text:'침착하게!! 눌림 한번 더 기달리기!!', done:true},
                                    {text:'급하면 계좌 박살난다', done:false}];
  E['2026-12-01'].journal.review = '12/01 복기 내용';
  E['2026-12-01'].journal.study = '12/01 공부방';
  E['2026-12-01'].journal.followScenario = true;
  E['2026-12-02'] = blank();
  E['2026-12-02'].scenario.memo = '12/02 시나리오 메모';
  E['2026-12-02'].journal.review = '12/02 매매복기 본문';
  E['2026-12-02'].journal.study = '12/02 공부방 기준봉';
  E['2026-12-02'].journal.good = [{id:'g1', name:'익절', w:640, h:400, ts:1}];
  E['2026-12-02'].journal.bad = [{id:'b1', name:'손절', w:640, h:400, ts:2}];
  E['2026-12-02'].journal.followScenario = false;
  E['2026-12-03'] = blank();
  E['2026-12-03'].scenario.memo = '12/03 시나리오 메모';
  E['2026-12-03'].journal.review = '12/03 복기';
  E['2026-12-03'].journal.good = [{id:'g2', name:'익절2', w:640, h:400, ts:3}];
  TT.state.ui.month = '2026-12';
  TT.setDate('2026-12-02');
  TT.renderAll();
}
"""

def fresh(pg, date='2026-12-02'):
    """예시 데이터를 비우고 테스트용 날짜로 이동."""
    pg.evaluate("(d) => { TT.state.entries = {}; TT.state.gallery = {}; TT.state.deleted = {}; TT.setDate(d); TT.renderAll(); }", date)
    pg.wait_for_timeout(120)


def add_image(pg, block_selector, asset='chart.png'):
    with pg.expect_file_chooser() as fc:
        pg.click(block_selector)
    fc.value.set_files(os.path.join(ASSETS, asset))


def make_big_charts(n, out_dir, w=1100, h=680, seed=3):
    """차트 스크린샷만큼 무거운 PNG(노이즈 + 캔들) n장을 만든다."""
    os.makedirs(out_dir, exist_ok=True)
    paths = []
    try:
        import numpy as np
        from PIL import Image, ImageDraw
    except Exception:
        return _make_big_charts_stdlib(n, out_dir, w, h)
    rng = np.random.default_rng(seed)
    for i in range(n):
        base = np.zeros((h, w, 3), dtype=np.int16)
        base[:, :, 0] = 10
        base[:, :, 1] = 14
        base[:, :, 2] = 22
        noise = rng.integers(-9, 13, size=(h // 4, w // 4, 3), dtype=np.int16)
        base = np.clip(base + np.repeat(np.repeat(noise, 4, axis=0), 4, axis=1)[:h, :w], 0, 255).astype(np.uint8)
        im = Image.fromarray(base)
        d = ImageDraw.Draw(im)
        price = 450.0
        for x in range(30, w - 30, 22):
            o = price
            c = o + float(rng.integers(-16, 16))
            hi, lo = max(o, c) + 8, min(o, c) - 8
            col = (232, 74, 104) if c >= o else (66, 132, 226)
            d.line([(x, h - 40 - hi), (x, h - 40 - lo)], fill=col, width=6)
            d.rectangle([x - 9, h - 40 - max(o, c), x + 9, h - 40 - min(o, c)], fill=col)
            price = c
        d.text((24, 16), 'CHART %02d' % (i + 1), fill=(220, 230, 245))
        p = os.path.join(out_dir, 'big-%02d.png' % i)
        im.save(p, 'PNG')
        paths.append(p)
    return paths


def _make_big_charts_stdlib(n, out_dir, w=900, h=560):
    """PIL이 없을 때: 표준 라이브러리로 노이즈 PNG를 만들어 n장으로 복제한다."""
    import random
    import struct
    import zlib
    rnd = random.Random(11)
    rows = []
    for _y in range(h):
        row = bytearray([0])
        for _x in range(w):
            row += bytes(((rnd.randrange(60) + 20) & 0xFF, (rnd.randrange(60) + 30) & 0xFF, (rnd.randrange(40) + 40) & 0xFF))
        rows.append(bytes(row))

    def chunk(t, data):
        body = struct.pack('>I', len(data)) + t + data
        return body + struct.pack('>I', zlib.crc32(t + data) & 0xffffffff)

    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(b''.join(rows), 6))
           + chunk(b'IEND', b''))
    paths = []
    for i in range(n):
        p = os.path.join(out_dir, 'big-%02d.png' % i)
        with open(p, 'wb') as fh:
            fh.write(png)
        paths.append(p)
    return paths


def spy_toast(pg):
    """토스트 문구를 모두 기록한다(‘저장 공간이 부족해요’가 떴는지 확인)."""
    pg.evaluate("""() => {
        const el = document.querySelector('#toast');
        window.__toasts = [];
        if (!el || el.__spied) return;
        let v = el.textContent;
        Object.defineProperty(el, 'textContent', {
            configurable: true, get() { return v; },
            set(x) { v = String(x); window.__toasts.push(v); }
        });
        el.__spied = true;
    }""")


def run():
    httpd = serve()
    errs = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # ---------------------------------------------------------------- 1. 잠금 · 관리자
        print('\n[1] 잠금 화면 · 관리자 모드')
        ctx = new_context(browser)
        pg = ctx.new_page()
        collect_errors(pg, errs)
        pg.goto(harness.ORIGIN + '/index.html', wait_until='load')
        pg.wait_for_timeout(400)
        check('잠금 화면이 먼저 보인다', pg.is_visible('#lock-form') and not pg.is_visible('#app'))
        lock_ui = pg.evaluate("""() => ({
            logo: document.querySelector('.lock-logo').offsetWidth,
            sub: !!document.querySelector('.lock-sub'), note: !!document.querySelector('.lock-note'),
            label: document.querySelector('.lock-keep span').textContent,
            btn: document.querySelector('#lock-submit').innerText.trim(),
            aria: document.querySelector('#lock-submit').getAttribute('aria-label') })""")
        check('잠금 화면 로고는 콤팩트하게 84px', round(lock_ui['logo']) == 84, lock_ui['logo'])
        check('잠금 화면 부제 “장전 시나리오 & 매매일지” 삭제', not lock_ui['sub'])
        check('잠금 화면 하단 안내 문구 삭제', not lock_ui['note'])
        check('“이 브라우저에서 24시간 유지” 라벨', '24시간' in lock_ui['label'], lock_ui['label'])
        check('버튼에는 자물쇠만 · aria-label 유지', lock_ui['btn'] == '🔓' and lock_ui['aria'] == '잠금 해제', (lock_ui['btn'], lock_ui['aria']))
        pg.fill('#lock-input', '9999')
        pg.click('#lock-submit')
        pg.wait_for_timeout(400)
        check('틀린 비밀번호는 거부된다', '올바르지 않습니다' in text(pg, '#lock-msg'), text(pg, '#lock-msg'))
        pg.check('#lock-keep')
        pg.fill('#lock-input', '1119')
        pg.click('#lock-submit')
        pg.wait_for_function("() => !document.documentElement.hasAttribute('data-locked')", timeout=8000)
        keep_h = pg.evaluate("() => Math.round((parseInt(localStorage.getItem('tori.stockjournal.lockuntil')||'0',10) - Date.now()) / 3600000)")
        check('24시간 유지 — 만료 시각이 24시간 뒤', keep_h == 24, keep_h)
        pg.wait_for_timeout(900)
        check('1119 → 관리자 모드로 열린다', pg.evaluate("() => document.documentElement.getAttribute('data-mode')") == 'admin')
        check('관리자 화면에 게스트 배지가 없다', pg.evaluate("() => document.querySelector('#mode-badge').hidden"))
        check('설정·게스트 발행 버튼이 보인다', pg.is_visible('#btn-settings') and pg.is_visible('#btn-publish'))
        check('부제가 “장전 시나리오 & 매매일지”', '장전 시나리오 & 매매일지' in pg.inner_text('.brand-text'))
        anim = pg.evaluate("() => { const s = getComputedStyle(document.querySelector('.topbar'), '::before'); return [s.animationName, s.animationDuration, s.backgroundImage.slice(0, 60)]; }")
        check('상단 그라데이션 애니메이션 적용', 'aurora' in anim[0].lower() and anim[1] != '0s' and 'gradient' in anim[2], anim)

        # ---------------------------------------------------------------- 2. 구조(요구사항 삭제/추가)
        print('\n[2] 화면 구조')
        fresh(pg)
        pg.click('#tab-scenario')
        pg.wait_for_timeout(200)
        panel = pg.inner_text('#panel')
        check('시나리오 탭에 관심종목·시나리오 설정·매매원칙', all(k in panel for k in ['오늘의 관심종목', '오늘 시나리오 설정', '매매원칙 체크']))
        check('“시장뷰 차트 · 지수 캡처” 박스 삭제됨', '시장뷰 차트' not in panel and '지수 캡처' not in panel)
        check('넥스트레이드 칸이 없다', '넥스트레이드' not in pg.inner_text('#market-fixed'), pg.inner_text('#market-fixed')[:80])
        mkt = pg.inner_text('#market-fixed')
        check('마켓뷰 제목은 “📡 마켓뷰”', '📡 마켓뷰' in mkt, mkt.split('\n')[0])
        check('마켓뷰가 KOSPI·KOSDAQ·K200 F', all(k in mkt for k in ['KOSPI', 'KOSDAQ', 'K200 F']))
        check('지수 입력칸의 aria-label 은 한국어(코스피/코스닥/선물지수)',
              pg.evaluate("""() => ['kospi','kosdaq','futures'].map(k => {
                  const i = document.querySelector('.mcard[data-key="' + k + '"] .mc-input');
                  return i ? i.getAttribute('aria-label') : ''; })""") == ['코스피 지수', '코스닥 지수', '선물 지수'],
              pg.evaluate("() => Array.from(document.querySelectorAll('.mc-input')).map(i => i.getAttribute('aria-label'))"))
        check('나스닥 아침 소식 박스가 있다', '나스닥 아침 소식' in mkt)
        rules = pg.inner_text('#block-rules')
        check('기본 매매원칙 5개 문구', all(t in rules for t in [
            '침착하게!! 눌림 한번 더 기달리기!!', '급하면 계좌 박살난다', '손절가는 2% 이내 짧게한다',
            '시가초 오전 매매 집중!! 장중매매는 소극적으로!!', '캔들 하나 더보고 기울기 MACD 한번 더 보고 진입한다']))

        pg.click('#tab-journal')
        pg.wait_for_timeout(200)
        jnl = pg.inner_text('#panel')
        check('매매거래내역 단락 삭제됨', '매매거래내역' not in jnl and '매매 추가' not in jnl)
        check('종가배팅 섹션 삭제됨', '종가배팅' not in jnl)
        check('“실현손익 합계” 대신 “매매일지”', '매매일지' in jnl and '실현손익' not in jnl)
        check('Good-T / Bad-T 두 단', 'Good-T' in jnl and 'Bad-T' in jnl)
        # 미분류 이미지 옮기기
        pg.evaluate("""() => { const e = TT.entryOf(TT.state.ui.date);
            e.journal.legacy.push({id: 'lg1', name: '이전 차트', src: 'data:image/png;base64,iVBORw0KGgo='});
            e.updatedAt = Date.now(); TT.renderAll(); }""")
        pg.wait_for_timeout(250)
        if pg.query_selector('#panel .t-move .lg-btn.good'):
            pg.evaluate("() => document.querySelector('#panel .t-move .lg-btn.good').click()")
            pg.wait_for_timeout(300)
        moved = pg.evaluate("() => [TT.entryOf(TT.state.ui.date).journal.legacy.length, TT.entryOf(TT.state.ui.date).journal.good.length]")
        check('미분류 이미지를 Good-T로 옮긴다', moved[0] == 0 and moved[1] == 1, moved)
        check('금일 매매복기 단일 칸', '금일 매매복기' in jnl and '마감 시장뷰' not in jnl and '일부 이탈' not in jnl)
        check('공부방 메모 유지', '공부방 메모' in jnl)
        right = pg.inner_text('.col-side')
        check('패턴별 성적 삭제 → 공부방 검색 배치', '패턴별 성적' not in right and '공부방 검색' in right)
        check('Best 10 / Worst 5 버튼이 날짜 바 오른쪽', pg.is_visible('[data-act="open-best"]') and pg.is_visible('[data-act="open-worst"]'))

        # ---------------------------------------------------------------- 3. 이미지 · 승률
        print('\n[3] Good-T / Bad-T 이미지와 승률')
        fresh(pg)
        pg.click('#tab-journal')
        pg.wait_for_timeout(200)
        add_image(pg, '#block-good [data-act="pick"]')
        pg.wait_for_timeout(700)
        add_image(pg, '#block-good [data-act="pick"]')
        pg.wait_for_timeout(700)
        add_image(pg, '#block-bad [data-act="pick"]')
        pg.wait_for_timeout(700)
        counts = pg.evaluate("() => [TT.entryOf(TT.state.ui.date).journal.good.length, TT.entryOf(TT.state.ui.date).journal.bad.length]")
        check('Good-T 2장 · Bad-T 1장 저장', counts == [2, 1], counts)
        kpi = pg.inner_text('#kpis')
        check('승률 카드가 이미지 기준 66.7%', '66.7' in kpi, kpi.replace('\n', ' ')[:120])
        check('총 3매매 · 익절 2 · 손절 1', '총 3매매' in kpi.replace('\n', ' ') and '익절 2' in kpi.replace('\n', ' '))
        check('일지 헤더에 총 장수·승률', '총 3장' in pg.inner_text('.entry-head'))

        ct = pg.evaluate("() => [document.querySelectorAll('#block-good .thumb').length, document.querySelectorAll('#block-bad .thumb').length]")
        check('썸네일 그리드 렌더', ct == [2, 1], ct)

        # ---------------------------------------------------------------- 4. Best 10 / Worst 5
        print('\n[4] Best 10 / Worst 5')
        pg.click('#block-good .t-mark')
        pg.wait_for_timeout(400)
        st = pg.evaluate("() => TT.galleryOf(TT.state.ui.month).best.length")
        check('Good-T 썸네일 ★ Best 등록', st == 1, st)
        check('날짜 바 Best 카운터 1', text(pg, '#cnt-best') == '1', text(pg, '#cnt-best'))
        pg.click('#block-bad .t-mark')
        pg.wait_for_timeout(300)
        check('Bad-T 썸네일 ⚠ Worst 등록', pg.evaluate("() => TT.galleryOf(TT.state.ui.month).worst.length") == 1)
        pg.click('[data-act="open-best"]')
        pg.wait_for_timeout(300)
        check('Best 10 모달이 열린다', pg.is_visible('#gallery') and 'Best 10' in text(pg, '#gallery-title'))
        check('모달에 등록한 이미지가 보인다', pg.evaluate("() => document.querySelectorAll('#gallery-grid .g-thumb').length") == 1)
        with pg.expect_file_chooser() as fc:
            pg.click('[data-act="gallery-add"]')
        fc.value.set_files(os.path.join(ASSETS, 'chart.png'))
        pg.wait_for_timeout(700)
        check('모달에서 + 이미지 첨부로 바로 등록', pg.evaluate("() => TT.galleryOf(TT.state.ui.month).best.length") == 2)
        pg.click('[data-act="gallery-close"]')
        pg.wait_for_timeout(200)

        # 한도
        pg.evaluate("""() => { const g = TT.galleryOf(TT.state.ui.month);
            g.best = Array.from({length: 10}, (_, i) => ({id: 'lim' + i, name: 'n', remote: 'x/' + i}));
            TT.renderAll(); }""")
        pg.wait_for_timeout(200)
        pg.click('#block-good .t-mark')
        pg.wait_for_timeout(250)
        check('Best 10 초과 시 안내', '최대 10장' in text(pg, '#toast'), text(pg, '#toast'))
        pg.evaluate("() => { TT.galleryOf(TT.state.ui.month).best = []; TT.renderAll(); }")
        pg.wait_for_timeout(150)

        # ---------------------------------------------------------------- 5. 라이트박스
        print('\n[5] 라이트박스 · 스와이프')
        pg.click('#block-good .t-open')
        pg.wait_for_timeout(300)
        check('이미지 클릭 시 크게 보기', pg.is_visible('#viewer'))
        t1 = text(pg, '#viewer-title')
        pg.click('[data-act="viewer-next"]')
        pg.wait_for_timeout(250)
        t2 = text(pg, '#viewer-title')
        check('화살표로 다음 이미지', '2 / 2' in t2 or t1 != t2, t2)
        pg.evaluate("""() => {
            const stage = document.querySelector('#viewer-stage');
            const mk = (x) => new Touch({identifier: 1, target: stage, clientX: x, clientY: 300});
            stage.dispatchEvent(new TouchEvent('touchstart', {touches: [mk(320)], bubbles: true, cancelable: true}));
            stage.dispatchEvent(new TouchEvent('touchmove', {touches: [mk(140)], bubbles: true, cancelable: true}));
            stage.dispatchEvent(new TouchEvent('touchend', {changedTouches: [mk(140)], bubbles: true, cancelable: true}));
        }""")
        pg.wait_for_timeout(300)
        t3 = text(pg, '#viewer-title')
        check('모바일 터치 스와이프로 넘어간다', '1 / 2' in t3 or t3 != t2, t3)
        pg.keyboard.press('Escape')
        pg.wait_for_timeout(200)
        check('ESC로 닫힘', not pg.is_visible('#viewer'))

        # ---------------------------------------------------------------- 5b. 모바일 라이트박스 정렬
        print('\n[5b] 모바일 라이트박스 — 세로형 차트 8장이 정중앙에 다 보인다')
        cm = new_context(browser, mobile=True)
        pm = cm.new_page()
        collect_errors(pm, errs)
        pm.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(pm)
        pm.wait_for_timeout(600)
        fresh(pm, '2026-12-02')
        pm.click('#tab-journal')
        pm.wait_for_timeout(300)
        with pm.expect_file_chooser() as fc:
            pm.click('#block-good [data-act="pick"]')
        fc.value.set_files([os.path.join(ASSETS, 'chart-portrait.png')] * 8)
        try:
            pm.wait_for_function("() => document.querySelectorAll('#block-good .thumb').length === 8", timeout=15000)
        except Exception:
            pass
        check('세로형 차트 8장이 Good-T에 올라간다',
              pm.evaluate("() => document.querySelectorAll('#block-good .thumb').length") == 8)
        pm.click('#block-good .thumb .t-open')
        pm.wait_for_timeout(700)
        geo = pm.evaluate("""() => {
            const box = (s) => { const r = document.querySelector(s).getBoundingClientRect();
                return {x: r.x, y: r.y, w: r.width, h: r.height}; };
            const st = box('#viewer-stage'), im = box('#viewer-img');
            return {stage: st, img: im,
                gapL: im.x - st.x, gapR: (st.x + st.w) - (im.x + im.w),
                gapT: im.y - st.y, gapB: (st.y + st.h) - (im.y + im.h),
                count: (document.querySelector('#viewer-title .vcount') || {}).textContent || '',
                thumbs: document.querySelectorAll('#viewer-strip, #viewer .vstrip-item, #viewer .viewer-thumbs').length,
                docW: document.documentElement.scrollWidth, win: window.innerWidth};
        }""")
        check('라이트박스가 8장을 1 / 8로 잡는다', geo['count'].replace(' ', '') == '1/8', geo['count'])
        check('맨 아래 썸네일 줄은 없다(자리도 안 차지한다)', geo['thumbs'] == 0, geo['thumbs'])
        inside = (geo['img']['w'] <= geo['stage']['w'] + 0.5 and geo['img']['h'] <= geo['stage']['h'] + 0.5
                  and geo['gapL'] >= -0.5 and geo['gapR'] >= -0.5 and geo['gapT'] >= -0.5 and geo['gapB'] >= -0.5)
        check('이미지가 무대 밖으로 잘리지 않는다', inside,
              'stage %s / img %s' % (geo['stage'], geo['img']))
        check('이미지가 좌우 정중앙', abs(geo['gapL'] - geo['gapR']) <= 1.5,
              'L %.1f / R %.1f' % (geo['gapL'], geo['gapR']))
        check('이미지가 상하 정중앙', abs(geo['gapT'] - geo['gapB']) <= 1.5,
              'T %.1f / B %.1f' % (geo['gapT'], geo['gapB']))
        check('모바일에서 가로 스크롤이 생기지 않는다', geo['docW'] <= geo['win'] + 1, [geo['docW'], geo['win']])
        pm.screenshot(path=os.path.join(OUT, 'mobile-viewer-8.png'))
        pm.click('[data-act="viewer-next"]')
        pm.wait_for_timeout(350)
        check('모바일 라이트박스 화살표로 다음 이미지(2 / 8)',
              pm.evaluate("() => (document.querySelector('#viewer-title .vcount') || {}).textContent.replace(/\\s+/g, '')") == '2/8',
              pm.evaluate("() => (document.querySelector('#viewer-title .vcount') || {}).textContent"))
        pm.keyboard.press('Escape')
        cm.close()

        # ---------------------------------------------------------------- 6. 관심종목 · 시세
        print('\n[6] 관심종목 최대 10 · 시세')
        pg.click('#tab-scenario')
        pg.wait_for_timeout(200)
        for i in range(13):
            pg.evaluate("() => { const b = document.querySelector('#block-watch [data-act=\"add-watch\"]'); if (b && !b.disabled) b.click(); }")
            pg.wait_for_timeout(50)
        n = pg.evaluate("() => TT.entryOf(TT.state.ui.date).scenario.watchlist.length")
        check('관심종목은 최대 10개까지만 추가', n == 10, n)
        check('10개에서 추가 버튼 비활성', pg.evaluate("() => document.querySelector('[data-act=\\'add-watch\\']').disabled"))
        pg.evaluate("""() => { const e = TT.entryOf(TT.state.ui.date);
            e.scenario.watchlist = [{name: '삼성전자', memo: '시세 확인'}, {name: '없는종목', memo: '시세 없음 확인'}];
            TT.renderAll(); }""")
        pg.wait_for_timeout(300)
        q = pg.evaluate("() => Array.from(document.querySelectorAll('#block-watch .wl-quote')).map(e => e.innerText.replace(/\\n/g, ' '))")
        info('시세 표시: ' + str(q))
        # 기대값은 market.json 파일에서 읽는다(장중·장마감에 따라 파일 값이 바뀌므로 숫자를 고정하지 않는다)
        try:
            _mkt = json.load(open(os.path.join(harness.ROOT, 'market.json'), encoding='utf-8'))
        except Exception:
            _mkt = {}
        _samsung = ((_mkt.get('watchlist_quotes') or {}).get('삼성전자') or {}).get('value')
        check('market.json 시세를 이름으로 찾아 표시', len(q) == 2 and bool(_samsung) and _samsung in q[0], (q, _samsung))
        check('시세 파일에 없으면 수치를 만들지 않는다', len(q) == 2 and ('—' in q[1] or '시세 없음' in q[1]), q)

        # 시장뷰 · 나스닥 소식 자동 표시
        pg.evaluate("() => { TT.state.ui.date = '2026-12-02'; TT.renderAll(); document.querySelector('[data-act=\"load-market\"]').click(); }")
        pg.wait_for_timeout(1200)
        mkt2 = pg.inner_text('#market-fixed')
        vals = pg.evaluate("() => ['kospi','kosdaq','futures'].map(k => (document.querySelector('.mcard[data-key=\"' + k + '\"] input') || {}).value)")
        check('불러오기로 코스피·코스닥·선포지수 채움',
              all(_mkt.get(k) and _mkt.get(k, {}).get('value') for k in ('kospi', 'kosdaq', 'futures'))
              and vals == [(_mkt.get(k) or {}).get('value') for k in ('kospi', 'kosdaq', 'futures')],
              (vals, [_mkt.get(k, {}).get('value') for k in ('kospi', 'kosdaq', 'futures')]))
        _fp = (_mkt.get('futures') or {}).get('change_pct')
        _exp = None if _fp is None else (('+' if float(_fp) > 0 else '') + ('%.2f' % float(_fp)) + '%')
        check('선물지수 카드에 등락률 표시', bool(_exp) and _exp in mkt2, (mkt2.replace('\n', ' ')[:150], _exp))
        check('나스닥 소식 요약 자동 표시', '나스닥 아침 소식' in mkt2 and ('반도체' in mkt2 or '지수' in mkt2), mkt2.replace('\n', ' ')[-160:])
        pg.evaluate("() => { const e = TT.entryOf('2026-12-02'); e.scenario.watchlist = []; TT.renderAll(); }")
        pg.wait_for_timeout(150)

        # ---------------------------------------------------------------- 7. 공부방 검색
        print('\n[7] 공부방 검색')
        pg.evaluate("""() => { const d1 = '2026-12-01', d2 = '2026-11-28';
            [d1, d2].forEach((d) => { const e = TT.entryOf(d); e.journal.study = d === d1 ? '기준봉 돌파 후 첫 눌림에서만 진입' : '고가놀이는 시초 10분만'; e.updatedAt = Date.now(); });
            TT.setDate('2026-12-02'); TT.renderAll(); }""")
        pg.wait_for_timeout(200)
        pg.fill('#study-search-input', '기준봉')
        pg.wait_for_timeout(300)
        items = pg.evaluate("() => Array.from(document.querySelectorAll('#study-list .ss-item')).map(e => e.dataset.date)")
        check('모든 날짜에서 단어 검색', items == ['2026-12-01'], items)
        check('검색어 하이라이트', pg.evaluate("() => !!document.querySelector('#study-list mark')"))
        pg.click('#study-list .ss-item')
        pg.wait_for_timeout(400)
        check('결과 클릭 → 해당 날짜로 이동', pg.evaluate("() => TT.state.ui.date") == '2026-12-01')
        check('이동 시 장 마감 후 복기 탭', pg.evaluate("() => TT.state.ui.tab") == 'journal')

        # ---------------------------------------------------------------- 8. 시간대별 기본 탭
        print('\n[8] 시간대별 기본 탭')
        check('07~12시 → 시나리오', pg.evaluate("() => TT.defaultTab(7) + TT.defaultTab(11)") == 'scenarioscenario')
        check('12시 이후 → 복기', pg.evaluate("() => TT.defaultTab(12) + TT.defaultTab(23) + TT.defaultTab(6)") == 'journaljournaljournal')
        ctx.close()

        for hour, expect, label in [('2026-12-02T09:30:00+09:00', 'scenario', '오전 9시30분'),
                                    ('2026-12-02T20:30:00+09:00', 'journal', '저녁 8시30분')]:
            c = new_context(browser, init_script=FAKE_CLOCK % hour)
            p2 = c.new_page()
            collect_errors(p2, errs)
            p2.goto(harness.ORIGIN + '/index.html', wait_until='load')
            unlock(p2)
            p2.wait_for_timeout(700)
            tab = p2.evaluate("() => TT.state.ui.tab")
            check(label + '에 열면 ' + expect + ' 탭이 먼저', tab == expect, tab)
            c.close()

        # ---------------------------------------------------------------- 9. 게스트 모드
        print('\n[9] 게스트 모드 (읽기 전용)')
        cg = new_context(browser, mobile=True)
        cg.route('**/guest/data.json*', lambda route: route.fulfill(
            status=200, headers={'content-type': 'application/json'}, body=json.dumps(GUEST_PAYLOAD, ensure_ascii=False)))
        cg.route('**/guest/images/**', lambda route: route.fulfill(
            status=200, headers={'content-type': 'image/png'}, body=open(os.path.join(ASSETS, 'chart.png'), 'rb').read()))
        gp = cg.new_page()
        collect_errors(gp, errs)
        gp.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(gp, '2027')
        gp.wait_for_timeout(1000)
        check('2027 → 게스트 모드', gp.evaluate("() => document.documentElement.getAttribute('data-mode')") == 'guest')
        gt = gp.evaluate("""() => ({date: TT.state.ui.date, month: TT.state.ui.month,
            input: document.querySelector('#date-input').value, today: TT.todayKst(),
            open: TT.cal.openDate(), trading: TT.cal.isTradingDay(TT.state.ui.date),
            cal: (document.querySelector('#calendar .cal-title') || {}).textContent || ''})""")
        check('게스트(2027) 로그인도 오늘 기준 가장 최근 개장일로 연다', gt['date'] == gt['open'] and gt['trading'], gt)
        check('게스트 달력·날짜칸도 그 개장일', gt['month'] == gt['open'][:7] and gt['input'] == gt['open']
              and (gt['open'][:4] + '년 ' + str(int(gt['open'][5:7])) + '월') in gt['cal'], gt)
        check('게스트 빈 화면 안내는 기록이 있을 때는 뜨지 않는다',
              gp.evaluate("() => !TT.state.guestEmpty") is True)
        gp.evaluate("() => TT.setDate('2026-12-01')")   # 게시된 기록이 있는 날로 이동해 내용 확인
        gp.wait_for_timeout(400)
        check('상단 게스트 배지', gp.is_visible('#mode-badge') and '게스트 보기 모드' in text(gp, '#mode-badge'))
        gbub = gp.evaluate("""() => { const out = []; for (let i = 0; i < 24; i++) out.push(TT.bubble.next());
            return { out: out, guest: TT.bubble.guest, pool: TT.bubble.pool(),
                     vis: getComputedStyle(document.querySelector('.tori-bubble.is-header')).opacity,
                     txt: document.querySelector('.tori-bubble.is-header').textContent }; }""")
        check('게스트(2027) 화면에서도 토리 말풍선이 대사를 돌린다',
              gbub['vis'] == '1' and gbub['txt'] and gbub['txt'] in gbub['pool'], (gbub['vis'], gbub['txt']))
        check('게스트 화면 대사에 형 친구 맞이 멘트가 섞여 나온다',
              bool(set(gbub['out']) & set(gbub['guest'])), [t for t in gbub['out'] if t in gbub['guest']][:2])
        gp.click('#tab-journal')
        gp.wait_for_timeout(300)
        body = gp.inner_text('#app')
        vals = gp.evaluate("() => Array.from(document.querySelectorAll('#panel textarea')).map(t => t.value).join(' | ')")
        check('토큰 없이 게시된 매매일지 표시', '게스트 복기 내용' in vals and '게스트 공부방 기준봉 메모' in vals, vals[:80])
        check('게시된 이미지 표시', gp.evaluate("() => { const im = document.querySelector('#block-good img'); return im && im.src.indexOf('/guest/images/') > 0; }"))
        check('모든 입력칸이 비활성', gp.evaluate("() => Array.from(document.querySelectorAll('#app textarea, #app input')).every(e => e.disabled || e.type === 'date')"))
        check('“+ 이미지 추가”·삭제·설정 버튼 숨김', gp.evaluate("() => { const sel = ['#block-good .jt-tools .btn', '#btn-settings', '#btn-publish', '.t-del']; return sel.every(s => { const e = document.querySelector(s); return !e || e.offsetParent === null; }); }"))
        gp.screenshot(path=os.path.join(OUT, 'guest-mobile.png'), full_page=True)
        cg.close()

        # ---------------------------------------------------------------- 9b. 24시간 유지 재접속
        print('\n[9b] 24시간 유지 — 잠금 없이 다시 열어도 오늘(KST)')
        YDAY = (datetime.now(KST) - timedelta(days=1)).strftime('%Y-%m-%d')
        c7 = new_context(browser)
        p7 = c7.new_page()
        collect_errors(p7, errs)
        p7.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(p7)
        p7.wait_for_timeout(900)
        p7.evaluate("""(d) => {
            const e = TT.entryOf(d);
            e.scenario.memo = '어제 마지막으로 남긴 메모';
            TT.state.ui.date = d; TT.state.ui.month = d.slice(0, 7); TT.renderAll();
            TT.save({ skipCloud: true });
            localStorage.setItem('tori.stockjournal.lockuntil', String(Date.now() + 86400000));
        }""", YDAY)
        p7.wait_for_timeout(400)
        saved = p7.evaluate("() => { const r = JSON.parse(localStorage.getItem('ttsl.v3.data') || '{}'); return Object.keys(r.entries || {}); }")
        check('시험 준비 — 어제 기록만 남아 있다', YDAY in (saved or []), (YDAY, saved))
        p7.close()
        p8b = c7.new_page()          # 새 탭 = 새 세션(24시간 유지로 다시 접속한 상황)
        collect_errors(p8b, errs)
        p8b.goto(harness.ORIGIN + '/index.html', wait_until='load')
        p8b.wait_for_timeout(1400)
        back = p8b.evaluate("""(d) => ({locked: document.documentElement.hasAttribute('data-locked'),
            lockForm: !!document.querySelector('#lock-form') && document.querySelector('#lock-form').offsetParent !== null,
            mode: document.documentElement.getAttribute('data-mode'),
            date: TT.state.ui.date, month: TT.state.ui.month, today: TT.todayKst(),
            open: TT.cal.openDate(),
            input: document.querySelector('#date-input').value,
            ydayHas: !!(TT.state.entries[d] && TT.state.entries[d].scenario && TT.state.entries[d].scenario.memo)})""", YDAY)
        check('24시간 유지 — 비밀번호 창 없이 바로 열린다', back['locked'] is False and back['lockForm'] is False, back)
        check('24시간 유지 재접속 — 오늘 기록이 없어도 오늘 기준 최근 개장일로 연다',
              back['date'] == back['open'] and back['today'] == TODAY, back)
        check('24시간 유지 재접속 — 달력·날짜칸도 그 개장일', back['month'] == back['open'][:7] and back['input'] == back['open'], back)
        check('24시간 유지 재접속 — 어제 기록은 그대로 남아 있다(지워지지 않음)', back['ydayHas'] is True, back['ydayHas'])
        c7.close()

        # ---------------------------------------------------------------- 10. v2 기록 이전
        print('\n[10] 예전(schema 2) 기록 이전')
        fake = FakeGitHub()
        fake.store('tori103/stock-journal--data', 'journal/index.json', json.dumps(V2_INDEX))
        fake.store('tori103/stock-journal--data', 'journal/2026-12.json', json.dumps(V2_MONTH))
        cm = new_context(browser, gh=True)
        fake.route(cm)
        mp = cm.new_page()
        collect_errors(mp, errs)
        mp.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(mp)
        mp.wait_for_timeout(2500)
        ent = mp.evaluate("() => { const e = TT.state.entries['2026-12-01']; return e ? {legacy: e.journal.legacy.length, study: e.journal.study, review: e.journal.review, memo: e.scenario.memo, rules: e.scenario.rules.map(r => r.text), watch: e.scenario.watchlist[0]} : null; }")
        check('예전 날짜 기록을 옮겨온다', bool(ent), ent)
        if ent:
            check('예전 차트 3장은 미분류로 보존', ent['legacy'] == 3, ent['legacy'])
            check('복기·공부방·시나리오 메모 보존', ent['study'].startswith('예전') and ent['review'].startswith('예전') and ent['memo'].startswith('예전'))
            check('예전 기본 원칙 → 새 5개로 교체', ent['rules'][0].startswith('침착하게'), ent['rules'][:1])
            check('관심종목 타점이 메모로 보존', '타점 318,500' in (ent['watch'] or {}).get('memo', ''), ent['watch'])
        pushed = fake.read_json('tori103/stock-journal--data', 'journal/v3/2026-12.json')
        check('v3 파일로 다시 올린다', bool(pushed) and '2026-12-01' in pushed.get('entries', {}))
        cm.close()

        # ---------------------------------------------------------------- 10b. 빈 칸이 원격 기록을 덮지 않는다
        print('\n[10b] 동기화 중 빈 칸 보호')
        f3 = FakeGitHub()
        f3.store('tori103/stock-journal--data', 'journal/v3/index.json', json.dumps({'app': 'tori-trade-setup-log', 'schema': 3,
                 'months': ['2026-12'], 'settingsUpdatedAt': None, 'settings': {}}))
        f3.store('tori103/stock-journal--data', 'journal/v3/2026-12.json', json.dumps({'app': 'tori-trade-setup-log', 'schema': 3, 'month': '2026-12',
                 'entries': {'2026-12-02': {'updatedAt': 1000, 'scenario': {'memo': '원격 시나리오', 'rules': []},
                                            'journal': {'good': [{'id': 'g9', 'name': '원격 차트', 'remote': 'images/2026-12-02/g9.jpg'}],
                                                        'bad': [], 'legacy': [], 'review': '원격 복기', 'study': ''}}},
                 'deleted': {}, 'gallery': {'best': [], 'worst': []}}))
        c3 = new_context(browser, gh=True)
        f3.route(c3)
        p5 = c3.new_page()
        collect_errors(p5, errs)
        p5.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(p5)
        p5.wait_for_timeout(2500)
        base = p5.evaluate("() => (TT.state.entries['2026-12-02'] || {}).journal ? TT.state.entries['2026-12-02'].journal.good.length : -1")
        check('원격 기록을 먼저 받아온다', base == 1, base)
        # 동기화 전에 지수만 채워진 빈 칸을 만들어 저장(경합 상황 재현)
        p5.evaluate("""() => { const e = TT.entryOf('2026-12-02'); e.journal = {good: [], bad: [], legacy: [], review: '', study: ''};
            e.scenario.memo = ''; e.scenario.watchlist = []; e.scenario.rules = []; e.scenario.us = {note:'', issues:[], up:[], down:[], indices:[], edited:false, asOf:''};
            e.scenario.kospi = {value: '5,348.86', pct: 1.22, trend: 'up', asOf: '12/02', status: 'CLOSE'};
            e.updatedAt = Date.now(); TT.save(); }""")
        p5.click('#sync-badge')
        p5.wait_for_timeout(3000)
        after = p5.evaluate("() => TT.state.entries['2026-12-02'].journal.good.length")
        check('빈 칸이 원격 차트를 지우지 않는다', after == 1, after)
        remote = f3.read_json('tori103/stock-journal--data', 'journal/v3/2026-12.json')
        keep = len(((remote or {}).get('entries', {}).get('2026-12-02', {}).get('journal', {}) or {}).get('good', []))
        check('원격 파일에도 차트가 남아 있다', keep == 1, keep)
        c3.close()

        # ---------------------------------------------------------------- 10c. 새 브라우저 최초 연결
        print('\n[10c] 새 브라우저 최초 연결 — 예시 없이 빈 상태로 열리고, 연결하면 원격 기록만 보인다')
        real_1201 = {
            'updatedAt': 1796127842937,
            'scenario': {'kospi': {'value': '5,348.86', 'pct': 1.22, 'trend': 'up', 'asOf': '12/02', 'status': 'CLOSE'},
                         'memo': '내 실제 시나리오 12-01', 'watchlist': [{'name': '한미반도체', 'memo': 'TTT 3번째 지지'}],
                         'rules': [{'text': '침착하게!! 눌림 한번 더 기달리기!!', 'done': True}]},
            'journal': {'good': [{'id': 'a1', 'name': '실제 익절 차트', 'remote': 'images/2026-12-01/a1.jpg', 'w': 800, 'h': 500, 'ts': 1}],
                        'bad': [], 'legacy': [], 'review': '내 실제 복기 12-01', 'study': '내 공부방 12-01'}
        }
        real_1202 = {
            'updatedAt': 1796210000000,
            'scenario': {'memo': '내 실제 시나리오 12-02', 'watchlist': [{'name': 'HLB', 'memo': '관찰'}], 'rules': []},
            'journal': {'good': [{'id': 'b1', 'name': '실제 차트 B1', 'remote': 'images/2026-12-02/b1.jpg', 'w': 800, 'h': 500, 'ts': 1},
                                 {'id': 'b2', 'name': '실제 차트 B2', 'remote': 'images/2026-12-02/b2.jpg', 'w': 800, 'h': 500, 'ts': 2}],
                        'bad': [], 'legacy': [], 'review': '잦은 매매 많이 한날', 'study': ''}
        }
        real_1130 = {
            'updatedAt': 1796000000000,
            'scenario': {'memo': '내 실제 시나리오 11-30', 'watchlist': [], 'rules': []},
            'journal': {'good': [], 'bad': [], 'legacy': [{'id': 'c1', 'name': '실제 차트 C1', 'remote': 'images/2026-11-30/c1.jpg', 'w': 800, 'h': 500, 'ts': 1}],
                        'review': '내 실제 복기 11-30', 'study': ''}
        }

        def seed_remote(fake_repo):
            fake_repo.store(REPO, 'journal/v3/index.json', json.dumps({
                'app': 'tori-trade-setup-log', 'schema': 3, 'months': ['2026-11', '2026-12'],
                'settings': {'rules': ['내 원칙 하나'], 'customTags': [], 'avatar': ''},
                'settingsUpdatedAt': '2026-12-01T00:00:00.000Z'}))
            fake_repo.store(REPO, 'journal/v3/2026-12.json', json.dumps({
                'app': 'tori-trade-setup-log', 'schema': 3, 'month': '2026-12',
                'entries': {'2026-12-01': real_1201, '2026-12-02': real_1202},
                'deleted': {}, 'gallery': {'best': [], 'worst': []}}))
            fake_repo.store(REPO, 'journal/v3/2026-11.json', json.dumps({
                'app': 'tori-trade-setup-log', 'schema': 3, 'month': '2026-11',
                'entries': {'2026-11-30': real_1130},
                'deleted': {}, 'gallery': {'best': [], 'worst': []}}))

        def connect_via_settings(pg):
            pg.click('#btn-settings')
            pg.wait_for_timeout(200)
            pg.fill('#set-gh-token', 'github_pat_testtoken')
            pg.click('#btn-gh-test')
            pg.wait_for_function("() => document.querySelector('#sync-badge').classList.contains('is-ok')", timeout=25000)
            pg.wait_for_timeout(1200)

        f4 = FakeGitHub()
        seed_remote(f4)
        c4 = new_context(browser)        # 토큰 없는 새 브라우저 = 빈 상태
        f4.route(c4)
        p6 = c4.new_page()
        collect_errors(p6, errs)
        p6.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(p6)
        p6.wait_for_timeout(700)
        if p6.evaluate("() => TT.state.ui.tab") != 'journal':
            p6.click('#tab-journal')     # 시간대(07~12시) 기본 탭이 시나리오일 때도 빈 복기 화면을 본다
            p6.wait_for_timeout(300)
        authored = p6.evaluate("""() => Object.keys(TT.state.entries).filter(d => { const e = TT.state.entries[d];
            return !!(e.journal.good.length || e.journal.bad.length || e.journal.legacy.length ||
                      (e.journal.review||'').trim() || (e.journal.study||'').trim() || (e.scenario.memo||'').trim()); }).length""")
        check('새 브라우저는 내 기록 없이 빈 상태로 열린다', authored == 0, authored)
        blank_text = p6.inner_text('#app')
        check('빈 화면에 예시 문구가 없다', '한미반도체' not in blank_text and '알테오젠' not in blank_text and '예시 데이터' not in blank_text)
        check('빈 화면은 빈 칸 안내만 보여 준다',
              '익절 매매 차트를 올려 주세요' in p6.inner_text('#panel') and '예시' not in p6.inner_text('#date-sub'),
              p6.inner_text('#date-sub'))
        check('예시 데이터 비우기 버튼이 사라졌다',
              not p6.evaluate("() => !!document.querySelector('#btn-clear-demo')"))
        connect_via_settings(p6)
        local = p6.evaluate("""() => ['2026-12-01','2026-12-02','2026-11-30'].map(d => {
            const e = TT.state.entries[d];
            return e ? {review: e.journal.review, good: e.journal.good.length, memo: e.scenario.memo} : null; })""")
        check('원격 12-01 기록을 받아온다', local[0] and local[0]['review'] == '내 실제 복기 12-01' and local[0]['good'] == 1, local[0])
        check('원격 12-02 기록을 받아온다', local[1] and local[1]['review'] == '잦은 매매 많이 한날' and local[1]['good'] == 2, local[1])
        check('원격 11-30 기록을 받아온다', local[2] and local[2]['review'] == '내 실제 복기 11-30', local[2])
        check('예시 데이터가 새로 생기지 않는다',
              p6.evaluate("() => Object.keys(TT.state.entries).filter(d => TT.state.entries[d].demo).length") == 0)
        check('화면 기록에 예시 문구가 없다',
              p6.evaluate("() => JSON.stringify(TT.state.entries).indexOf('한미반도체 TTT 진입') < 0"))
        check('캐시에 예시 표식(demo·seed)을 쓰지 않는다',
              p6.evaluate("""() => { const d = JSON.parse(localStorage.getItem('ttsl.v3.data') || '{}');
                  const e = (d.entries || {})['2026-12-01'] || {};
                  return e.demo === undefined && e.seed === undefined; }"""))
        r12 = f4.read_json(REPO, 'journal/v3/2026-12.json')
        r11 = f4.read_json(REPO, 'journal/v3/2026-11.json')
        e12 = (r12 or {}).get('entries', {})
        check('원격 2026-12 파일에 12-01·12-02 가 그대로',
              set(['2026-12-01', '2026-12-02']).issubset(set(e12.keys())), sorted(e12.keys()))
        check('원격 12-01 복기·차트 보존',
              (e12.get('2026-12-01', {}).get('journal') or {}).get('review') == '내 실제 복기 12-01'
              and len((e12.get('2026-12-01', {}).get('journal') or {}).get('good') or []) == 1)
        check('원격 12-02 차트 2장 보존',
              len((e12.get('2026-12-02', {}).get('journal') or {}).get('good') or []) == 2)
        check('원격 2026-11 파일에 11-30 보존',
              '2026-11-30' in ((r11 or {}).get('entries') or {}))
        check('원격 파일에 예시 문구가 올라가지 않았다',
              '한미반도체는 TTT 3번째 지지에서 기준봉 돌파로 진입' not in json.dumps(r12, ensure_ascii=False)
              and '한미반도체는 TTT 3번째 지지에서 기준봉 돌파로 진입' not in json.dumps(r11, ensure_ascii=False))
        check('원격 설정(원칙)도 덮어쓰지 않는다',
              (f4.read_json(REPO, 'journal/v3/index.json') or {}).get('settings', {}).get('rules') == ['내 원칙 하나'],
              (f4.read_json(REPO, 'journal/v3/index.json') or {}).get('settings'))
        c4.close()

        # ---------------------------------------------------------------- 10d. 예전 예시 기록 청소
        print('\n[10d] 예전 예시 기록(demo 표시)이 남아 있어도 첫 화면에 뜨지 않고 원격 기록을 덮지 않는다')
        f5 = FakeGitHub()
        seed_remote(f5)
        legacy_doc = {'app': 'tori-trade-setup-log', 'schema': 3, 'settings': {'rules': ['예전 원칙']},
                      'entries': {
                          '2026-12-01': {'demo': True, 'seed': 'demo-v1', 'updatedAt': 0,
                                         'scenario': {'memo': '간밤 미국 증시 강보합. 갭업 출발 예상.',
                                                      'watchlist': [{'name': '한미반도체', 'memo': 'TTT 3번째 지지 확인'}], 'rules': []},
                                         'journal': {'good': [{'id': 'd1', 'name': '한미반도체 TTT 진입',
                                                               'src': 'data:image/svg+xml;charset=utf-8,%3Csvg%3E%3C/svg%3E', 'w': 640, 'h': 400, 'ts': 1}],
                                                     'bad': [], 'legacy': [],
                                                     'review': '한미반도체는 TTT 3번째 지지에서 기준봉 돌파로 진입', 'study': ''}}}}
        c5 = new_context(browser)
        c5.add_init_script("try{localStorage.setItem('ttsl.v3.data', " +
                           json.dumps(json.dumps(legacy_doc, ensure_ascii=False)) + ");}catch(e){}")
        f5.route(c5)
        p7 = c5.new_page()
        collect_errors(p7, errs)
        p7.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(p7)
        p7.wait_for_timeout(700)
        check('첫 화면에 예전 예시 기록이 없다',
              '한미반도체' not in p7.inner_text('#app') and '알테오젠' not in p7.inner_text('#app'),
              p7.inner_text('#date-sub'))
        check('예전 예시 기록을 캐시에서도 지운다',
              p7.evaluate("""() => { const d = JSON.parse(localStorage.getItem('ttsl.v3.data') || '{}');
                  const ents = d.entries || {};
                  return !ents['2026-12-01'] && !Object.keys(ents).some(k => ents[k].demo || ents[k].seed); }"""))
        connect_via_settings(p7)
        r12b = (f5.read_json(REPO, 'journal/v3/2026-12.json') or {}).get('entries', {})
        check('원격 12-01 복기가 예시로 바뀌지 않았다',
              (r12b.get('2026-12-01', {}).get('journal') or {}).get('review') == '내 실제 복기 12-01',
              (r12b.get('2026-12-01', {}).get('journal') or {}).get('review'))
        check('원격 12-01 실제 차트 1장 유지',
              len((r12b.get('2026-12-01', {}).get('journal') or {}).get('good') or []) == 1)
        check('원격 12-02 기록도 그대로',
              (r12b.get('2026-12-02', {}).get('journal') or {}).get('review') == '잦은 매매 많이 한날')
        check('화면에는 원격 실제 기록이 보인다',
              p7.evaluate("() => (TT.state.entries['2026-12-01'] || {}).journal ? TT.state.entries['2026-12-01'].journal.review : ''") == '내 실제 복기 12-01')
        c5.close()

        # ---------------------------------------------------------------- 10e. 한 날짜만 올려도 다른 날짜가 남는다
        print('\n[10e] 월 파일 부분 업로드 — 다른 날짜 보존')
        f6 = FakeGitHub()
        seed_remote(f6)
        c6 = new_context(browser, gh=True)     # 토큰이 있는 빈 브라우저
        f6.route(c6)
        p8 = c6.new_page()
        collect_errors(p8, errs)
        p8.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(p8)
        p8.wait_for_timeout(2500)
        check('먼저 원격 12-01·12-02 를 받아온다',
              p8.evaluate("() => ['2026-12-01','2026-12-02'].every(d => TT.state.entries[d] && TT.state.entries[d].journal.review)"))
        p8.evaluate("""() => { const e = TT.entryOf('2026-12-03');
            e.scenario.memo = '오늘 새로 쓴 시나리오'; e.journal.review = '오늘 새로 쓴 복기';
            e.updatedAt = Date.now(); TT.save(); }""")
        p8.click('#sync-badge')
        p8.wait_for_timeout(3000)
        after = sorted(((f6.read_json(REPO, 'journal/v3/2026-12.json') or {}).get('entries') or {}).keys())
        check('새 날짜를 올리면서 12-01·12-02 를 지우지 않는다',
              {'2026-12-01', '2026-12-02', '2026-12-03'} <= set(after)
              and all(d >= '2026-12-01' for d in after), after)
        c6.close()

        # ---------------------------------------------------------------- 10f. 새로고침 — 즉시 렌더 · 무깜빡임
        print('\n[10f] 새로고침 — 캐시된 내 기록이 첫 화면에 바로, 차이가 없으면 다시 그리지 않는다')
        f7 = FakeGitHub()
        seed_remote(f7)
        f7.delay = 0.2                     # 동기화를 늦춰 '동기화 전 첫 화면'을 본다
        c7 = new_context(browser, gh=True)
        f7.route(c7)
        p9 = c7.new_page()
        collect_errors(p9, errs)
        p9.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(p9)
        p9.wait_for_function("""() => TT.state.entries['2026-12-01'] &&
            TT.state.entries['2026-12-01'].journal.review === '내 실제 복기 12-01'""", timeout=30000)
        try:
            p9.wait_for_function("""() => { const d = JSON.parse(localStorage.getItem('ttsl.v3.data') || '{}');
                return (((((d.entries || {})['2026-12-01'] || {}).journal) || {}).review) === '내 실제 복기 12-01'; }""", timeout=20000)
        except Exception:
            pass
        p9.wait_for_timeout(300)
        check('(전제) 원격 기록이 이 기기에 캐시된다',
              p9.evaluate("""() => { const d = JSON.parse(localStorage.getItem('ttsl.v3.data') || '{}');
                  return ((d.entries || {})['2026-12-01'] || {}).journal ? (d.entries['2026-12-01'].journal.review) : ''; }""") == '내 실제 복기 12-01')
        # 새로고침 — 동기화가 끝나기 전 첫 화면
        p9.reload(wait_until='load')
        first = p9.evaluate("""() => ({
            review: (TT.state.entries['2026-12-01'] || {}).journal ? TT.state.entries['2026-12-01'].journal.review : '',
            text: document.querySelector('#panel').textContent + ' ' + document.querySelector('#date-sub').textContent,
            renders: TT.state.renders,
            busy: (document.querySelector('#sync-badge') || {}).className || '' })""")
        check('새로고침 첫 프레임에 캐시된 내 기록이 보인다', first['review'] == '내 실제 복기 12-01', first['review'])
        check('첫 화면에 예시 문구·배지가 없다',
              '한미반도체 TTT 진입' not in first['text'] and '예시 데이터' not in first['text'])
        check('첫 프레임은 한 번만 그린다', first['renders'] == 1, first['renders'])
        p9.evaluate("() => { window.__renders = TT.state.renders; }")
        p9.wait_for_function("() => document.querySelector('#sync-badge .sy-txt').textContent.trim() === '동기화됨'", timeout=30000)
        p9.wait_for_timeout(800)
        again = p9.evaluate("""() => ({ renders: TT.state.renders, before: window.__renders,
            review: ((TT.state.entries['2026-12-01'] || {}).journal || {}).review })""")
        check('원격과 차이가 없으면 다시 그리지 않는다', again['renders'] == again['before'], again)
        check('동기화 뒤에도 내 기록이 그대로', again['review'] == '내 실제 복기 12-01', again['review'])
        # 원격이 실제로 달라지면 그때는 다시 그린다
        f7.store(REPO, 'journal/v3/2026-12.json', json.dumps({
            'app': 'tori-trade-setup-log', 'schema': 3, 'month': '2026-12',
            'entries': {'2026-12-01': dict(real_1201, updatedAt=1796400000000), '2026-12-02': real_1202},
            'deleted': {}, 'gallery': {'best': [], 'worst': []}}))
        p9.evaluate("() => { window.__renders = TT.state.renders; }")
        p9.click('#sync-badge')
        p9.wait_for_timeout(2500)
        changed_view = p9.evaluate("""() => ({ renders: TT.state.renders, before: window.__renders,
            changed: ((TT.state.entries['2026-12-01'] || {}).updatedAt || 0) === 1796400000000 })""")
        check('원격 기록이 실제로 바뀌면 다시 그린다',
              changed_view['changed'] and changed_view['renders'] > changed_view['before'], changed_view)
        c7.close()

        # ---------------------------------------------------------------- 10g. 코드에 예시 데이터 없음
        print('\n[10g] 코드에 예시(데모) 데이터가 없다')
        src = open(os.path.join(harness.ROOT, 'index.html'), encoding='utf-8').read()
        gone = ['DEMO_SEEDS', 'seedDemo', 'demoSvg', 'btn-clear-demo', '간밤 미국 증시 강보합',
                '한미반도체 TTT 진입', 'isSeedTainted', 'isPureSeed']
        left = [k for k in gone if k in src]
        check('데모 시드·생성·판별·비우기 코드가 모두 제거됐다', not left, left)
        check('예전 예시 잔여 청소만 남아 있다', "isLegacyDemo" in src and "demo-v1" in src)

        # ---------------------------------------------------------------- 10h. 저장 공간 — IndexedDB 이미지 분리
        print('\n[10h] 저장 공간 — 차트 50장을 올려도 localStorage(5MB)가 넘지 않고, 새로고침 뒤에도 그대로 보인다')
        big_dir = os.path.join(OUT, 'big')
        big_paths = make_big_charts(50, big_dir)
        info('무거운 차트 50장 준비 — 1장 %dKB' % round(os.path.getsize(big_paths[0]) / 1024))
        c8 = new_context(browser)
        p10 = c8.new_page()
        collect_errors(p10, errs)
        p10.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(p10)
        p10.wait_for_timeout(500)
        spy_toast(p10)
        p10.evaluate("""() => { TT.state.entries = {}; TT.state.gallery = {}; TT.state.deleted = {};
            TT.setDate('2026-12-02'); TT.setTab('journal'); TT.state.ui.pendingKind = 'good'; TT.renderAll(); }""")
        p10.wait_for_timeout(200)
        p10.set_input_files('#file-input', big_paths)
        try:
            p10.wait_for_function("() => ((TT.state.entries['2026-12-02'] || {}).journal || {}).good && TT.state.entries['2026-12-02'].journal.good.length >= 50", timeout=240000)
        except Exception as exc:
            info('50장 추가 대기 실패 — ' + str(exc)[:120])
        p10.wait_for_timeout(1200)
        store = p10.evaluate("""() => {
            const raw = localStorage.getItem('ttsl.v3.data') || '';
            let d = {}; try { d = JSON.parse(raw); } catch (e) {}
            const good = ((((d.entries || {})['2026-12-02'] || {}).journal) || {}).good || [];
            return { chars: raw.length, imgs: good.length, withSrc: good.filter(x => x.src).length,
                     state: (document.querySelector('#save-state') || {}).textContent || '',
                     toasts: window.__toasts || [] };
        }""")
        check('차트 50장이 매매일지에 들어간다', store['imgs'] == 50, store['imgs'])
        check('localStorage에 이미지 base64(src)를 저장하지 않는다', store['withSrc'] == 0, store['withSrc'])
        check('localStorage 크기가 가볍다(200KB 미만)', store['chars'] < 200 * 1024, store['chars'])
        check('저장 실패로 표시되지 않는다', store['state'] == '자동 저장', store['state'])
        check('“저장 공간이 부족해요” 토스트가 없다', not any('저장 공간' in t for t in store['toasts']), store['toasts'][-3:])
        idb = p10.evaluate("""async () => {
            const db = await new Promise((res, rej) => { const q = indexedDB.open('tori_img_cache'); q.onsuccess = () => res(q.result); q.onerror = () => rej(q.error); });
            const n = await new Promise((res) => { const q = db.transaction('images', 'readonly').objectStore('images').count(); q.onsuccess = () => res(q.result); });
            return n; }""")
        check('이미지 원본은 IndexedDB(tori_img_cache/images)에 50장', idb == 50, idb)
        p10.screenshot(path=os.path.join(OUT, 'storage-50-before-reload.png'))
        # 새로고침 — GitHub에 다시 묻지 않고 IndexedDB에서 즉시 복원
        p10.reload(wait_until='load')
        p10.wait_for_timeout(300)
        if p10.is_visible('#lock-form'):
            unlock(p10)
        p10.wait_for_timeout(300)
        p10.evaluate("() => { TT.setDate('2026-12-02'); TT.setTab('journal'); TT.renderAll(); }")
        p10.wait_for_timeout(200)
        try:
            p10.wait_for_function("""() => { const imgs = Array.from(document.querySelectorAll('#block-good .thumb img'));
                return imgs.length === 50 && imgs.every(i => (i.getAttribute('src') || '').indexOf('data:image/') === 0); }""", timeout=30000)
            restored = True
        except Exception:
            restored = False
        after = p10.evaluate("""() => { const imgs = Array.from(document.querySelectorAll('#block-good .thumb img'));
            return { thumbs: imgs.length,
                     data: imgs.filter(i => (i.getAttribute('src') || '').indexOf('data:image/') === 0).length,
                     placeholder: imgs.filter(i => (i.getAttribute('src') || '').indexOf('svg+xml') >= 0).length,
                     chars: (localStorage.getItem('ttsl.v3.data') || '').length }; }""")
        check('새로고침 뒤 50장이 모두 IndexedDB에서 복원된다', restored and after['thumbs'] == 50 and after['data'] == 50 and after['placeholder'] == 0, after)
        check('새로고침 뒤에도 localStorage는 가볍다', after['chars'] < 200 * 1024, after['chars'])
        p10.screenshot(path=os.path.join(OUT, 'storage-50-after-reload.png'))
        c8.close()

        # 예전 버전이 localStorage에 쌓아 둔 base64를 이번 코드로 열자마자 옮기는지
        mig_srcs = []
        for i in range(8):
            with open(big_paths[i], 'rb') as fh:
                mig_srcs.append('data:image/png;base64,' + base64.b64encode(fh.read()).decode())
        mig_doc = {'app': 'tori-trade-setup-log', 'schema': 3, 'settings': {'rules': ['예전 원칙']},
                   'entries': {'2026-12-01': {'updatedAt': 1, 'scenario': {'memo': '이전 버전에 쌓인 기록'},
                                              'journal': {'good': [{'id': 'mig%d' % i, 'name': '옛 차트 %d' % i,
                                                                    'src': mig_srcs[i], 'w': 1100, 'h': 680, 'ts': i}
                                                                   for i in range(8)],
                                                          'bad': [], 'legacy': [], 'review': '', 'study': ''}}},
                   'deleted': {}}
        c9 = new_context(browser)
        c9.add_init_script("try{localStorage.setItem('ttsl.v3.data', " + json.dumps(json.dumps(mig_doc, ensure_ascii=False)) + ");window.__lsBefore=(localStorage.getItem('ttsl.v3.data')||'').length;}catch(e){}")
        p11 = c9.new_page()
        collect_errors(p11, errs)
        p11.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(p11)
        before_len = p11.evaluate("() => window.__lsBefore || 0")
        try:
            p11.wait_for_function("() => (localStorage.getItem('ttsl.v3.data') || '').length < 200000", timeout=20000)
        except Exception:
            pass
        p11.wait_for_timeout(500)
        mig = p11.evaluate("""async () => {
            const raw = localStorage.getItem('ttsl.v3.data') || '';
            let d = {}; try { d = JSON.parse(raw); } catch (e) {}
            const good = ((((d.entries || {})['2026-12-01'] || {}).journal) || {}).good || [];
            const db = await new Promise((res) => { const q = indexedDB.open('tori_img_cache'); q.onsuccess = () => res(q.result); });
            const n = await new Promise((res) => { const q = db.transaction('images', 'readonly').objectStore('images').count(); q.onsuccess = () => res(q.result); });
            return { chars: raw.length, saved: good.length, withSrc: good.filter(x => x.src).length, idb: n };
        }""")
        check('(전제) 예전 캐시는 base64 8장으로 200KB를 넘는다', before_len > 200 * 1024, before_len)
        check('열자마자 base64를 IndexedDB로 옮긴다', mig['idb'] == 8, mig['idb'])
        check('localStorage에서 base64를 걷어 낸다', mig['withSrc'] == 0 and mig['chars'] < 100 * 1024, mig)
        check('옮긴 뒤에도 이미지 8장이 그대로 있다', mig['saved'] == 8, mig['saved'])
        p11.evaluate("() => { TT.setDate('2026-12-01'); TT.setTab('journal'); TT.renderAll(); }")
        try:
            p11.wait_for_function("""() => { const imgs = Array.from(document.querySelectorAll('#block-good .thumb img'));
                return imgs.length === 8 && imgs.every(i => (i.getAttribute('src') || '').indexOf('data:image/') === 0); }""", timeout=15000)
            mig_shown = True
        except Exception:
            mig_shown = False
        check('이전 버전 이미지도 화면에 그대로 보인다', mig_shown)

        # JSON 백업을 불러올 때도 base64는 캐시가 아니라 IndexedDB로 간다
        imp = json.loads(json.dumps(mig_doc))
        imp['entries'] = {'2026-11-28': {'updatedAt': 2, 'scenario': {},
                                        'journal': {'good': [{'id': 'imp%d' % i, 'name': '가져온 차트 %d' % i,
                                                              'src': mig_srcs[i], 'w': 1100, 'h': 680, 'ts': i}
                                                             for i in range(8)],
                                                    'bad': [], 'legacy': [], 'review': '가져온 복기', 'study': ''}}}
        imp_path = os.path.join(OUT, 'storage_import.json')
        with open(imp_path, 'w', encoding='utf-8') as fh:
            json.dump(imp, fh, ensure_ascii=False)
        p11.on('dialog', lambda d: d.accept())
        with p11.expect_file_chooser() as fc:
            p11.click('#btn-import')
        fc.value.set_files(imp_path)
        p11.wait_for_timeout(3000)
        got_imp = p11.evaluate("""async () => {
            const raw = localStorage.getItem('ttsl.v3.data') || '';
            let d = {}; try { d = JSON.parse(raw); } catch (e) {}
            const good = ((((d.entries || {})['2026-11-28'] || {}).journal) || {}).good || [];
            const db = await new Promise((res) => { const q = indexedDB.open('tori_img_cache'); q.onsuccess = () => res(q.result); });
            const n = await new Promise((res) => { const q = db.transaction('images', 'readonly').objectStore('images').count(); q.onsuccess = () => res(q.result); });
            return { chars: raw.length, saved: good.length, withSrc: good.filter(x => x.src).length, idb: n };
        }""")
        check('백업 불러오기의 base64도 IndexedDB로 옮긴다', got_imp['saved'] == 8 and got_imp['withSrc'] == 0 and got_imp['idb'] >= 16 and got_imp['chars'] < 200 * 1024, got_imp)
        c9.close()

        # 동기화 파일(비공개 저장소 월 기록)에도 base64를 싣지 않는다 — 원본은 images/ 로만
        print('\n[10i] 동기화 파일에는 이미지 원본(base64)을 넣지 않는다')
        f8 = FakeGitHub()
        c10 = new_context(browser, gh=True)
        f8.route(c10)
        p12 = c10.new_page()
        collect_errors(p12, errs)
        p12.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(p12)
        p12.wait_for_timeout(1500)
        p12.evaluate("""() => { TT.state.entries = {}; TT.state.gallery = {}; TT.state.deleted = {};
            TT.setDate('2026-12-02'); TT.setTab('journal'); TT.state.ui.pendingKind = 'good'; TT.renderAll(); }""")
        p12.wait_for_timeout(200)
        p12.set_input_files('#file-input', big_paths[:2])
        try:
            p12.wait_for_function("() => (TT.entryOf('2026-12-02').journal.good || []).length >= 2", timeout=30000)
        except Exception:
            pass
        deadline = time.time() + 25
        pushed = None
        while time.time() < deadline:
            pushed = f8.read_json(REPO, 'journal/v3/2026-12.json')
            if pushed and ((pushed.get('entries') or {}).get('2026-12-02') or {}).get('journal'):
                good = pushed['entries']['2026-12-02']['journal'].get('good') or []
                if good and all(g.get('remote') for g in good):
                    break
            p12.wait_for_timeout(500)
        raw_json = json.dumps(pushed or {}, ensure_ascii=False)
        check('동기화한 월 기록에 원격 경로(remote)만 있고 base64(src)는 없다', '"src"' not in raw_json, raw_json.count('"src"'))
        blobs = [k for k in f8.files(REPO) if k.startswith('images/')]
        check('이미지 원본은 images/ 파일로 올라간다', len(blobs) >= 2, blobs[:3])
        c10.close()

        # ---------------------------------------------------------------- 11. 게스트 발행
        print('\n[11] 게스트 발행')
        fake2 = FakeGitHub()
        fake2.store('tori103/tori', 'index.html', b'<html></html>', 'gh-pages')
        cp = new_context(browser, gh=True)
        fake2.route(cp)
        pp = cp.new_page()
        collect_errors(pp, errs)
        pp.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(pp)
        pp.wait_for_timeout(1500)
        pp.evaluate("() => { TT.state.entries = {}; TT.state.gallery = {}; TT.setDate('2026-12-02'); TT.renderAll(); }")
        pp.wait_for_timeout(200)
        pp.click('#tab-journal')
        pp.wait_for_timeout(200)
        add_image(pp, '#block-good [data-act="pick"]')
        pp.wait_for_timeout(1200)
        pp.click('#block-good .t-mark')
        pp.wait_for_timeout(300)
        pp.click('#btn-publish')
        pp.wait_for_timeout(300)
        check('발행 창이 열리고 요약을 보여준다', pp.is_visible('#publish') and '이미지 1장' in pp.inner_text('#pub-summary'), pp.inner_text('#pub-summary').replace('\n', ' '))
        pp.click('#btn-publish-go')
        pp.wait_for_function("() => { const el = document.querySelector('#pub-log'); return el && el.innerText.indexOf('게스트(2027)') >= 0; }", timeout=45000)
        log = pp.inner_text('#pub-log')
        info(log.replace('\n', ' | ')[:200])
        gf = fake2.files('tori103/tori', 'gh-pages')
        check('공개 저장소 guest/data.json 생성', 'guest/data.json' in gf, [k for k in gf][:4])
        check('차트 이미지도 guest/images/로 복사', any(k.startswith('guest/images/') for k in gf), [k for k in gf if k.startswith('guest/images/')][:3])
        gdoc = fake2.read_json('tori103/tori', 'guest/data.json', 'gh-pages')
        check('게스트 데이터에 기록·Best 포함', bool(gdoc) and '2026-12-02' in (gdoc or {}).get('entries', {}) and len((gdoc or {}).get('gallery', {}).get('2026-12', {}).get('best', [])) == 1,
              list((gdoc or {}).get('entries', {}).keys()))
        check('main 브랜치에도 같은 커밋', 'guest/data.json' in fake2.files('tori103/tori', 'main'))

        # 발행 결과를 게스트로 열어 보기
        cg2 = new_context(browser, mobile=True)
        cg2.route('**/guest/data.json*', lambda route: route.fulfill(status=200, headers={'content-type': 'application/json'},
                                                                     body=json.dumps(gdoc, ensure_ascii=False)))
        for pth in [k for k in gf if k.startswith('guest/images/')]:
            cg2.route('**/' + pth, lambda route: route.fulfill(status=200, headers={'content-type': 'image/jpeg'},
                                                               body=fake2.files('tori103/tori', 'gh-pages')[pth]))
        gp2 = cg2.new_page()
        collect_errors(gp2, errs)
        gp2.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(gp2, '2027')
        gp2.wait_for_timeout(900)
        gp2.click('#tab-journal')
        gp2.wait_for_timeout(300)
        check('발행한 내용이 게스트 화면에 보인다', gp2.evaluate("() => TT.entryOf('2026-12-02').journal.good.length") == 1)
        gp2.screenshot(path=os.path.join(OUT, 'guest-published-mobile.png'), full_page=True)
        cg2.close()

        # ---------------------------------------------------------------- 11b. 모바일 라이트박스
        print('\n[11b] 모바일 라이트박스 — 폭 넘침·터치 스와이프')
        cl = new_context(browser, mobile=True)
        lp = cl.new_page()
        collect_errors(lp, errs)
        lp.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(lp)
        lp.wait_for_timeout(700)
        lp.evaluate("() => { TT.state.entries = {}; TT.state.gallery = {}; TT.state.deleted = {}; TT.setDate('2026-12-02'); TT.setTab('journal'); TT.renderAll(); }")
        lp.wait_for_timeout(300)
        for _i in range(10):
            add_image(lp, '#block-good [data-act="pick"]')
            lp.wait_for_timeout(450)
        shots = lp.evaluate("() => TT.entryOf('2026-12-02').journal.good.length")
        check('썸네일 확인용 차트 10장', shots == 10, shots)
        lp.click('#block-good .t-open')
        lp.wait_for_timeout(500)
        m = lp.evaluate("""() => {
            const card = document.querySelector('#viewer .viewer-card');
            const stage = document.querySelector('#viewer-stage');
            const img = document.querySelector('#viewer-img');
            const r = el => { const b = el.getBoundingClientRect(); return {l:b.left, r:b.right, w:b.width, t:b.top, b:b.bottom, h:b.height}; };
            const swipe = document.querySelector('#viewer-swipe');
            const name = document.querySelector('#viewer-title b');
            const vr = (el) => el ? r(el) : null;
            return { vw: innerWidth, vh: innerHeight,
                     docW: document.documentElement.scrollWidth, bodyW: document.body.scrollWidth,
                     docH: document.documentElement.scrollHeight,
                     card: r(card), stage: r(stage), img: r(img),
                     name: vr(name), swipe: vr(swipe),
                     row1B: Math.max.apply(null, ['#viewer-title b', '#viewer-title .vcount', '#viewer-title .vdate', '#viewer-title .vkind']
                        .map(function (sel) { const el = document.querySelector(sel); return el ? el.getBoundingClientRect().bottom : 0; })),
                     swipeFs: swipe ? getComputedStyle(swipe).fontSize : '',
                     strip: document.querySelectorAll('#viewer-strip, #viewer .vstrip-item, #viewer .viewer-thumbs').length,
                     toggles: ['viewer-mark','viewer-worst','viewer-limitu'].map(function (id) {
                         const b = document.getElementById(id);
                         return b ? { id: id, vis: b.offsetParent !== null, cls: b.className, pressed: b.getAttribute('aria-pressed'),
                                      r: r(b) } : { id: id, missing: true };
                     }),
                     stageTA: getComputedStyle(stage).touchAction, imgTA: getComputedStyle(img).touchAction,
                     count: (document.querySelector('#viewer-title .vcount') || {}).textContent };
        }""")
        vw = m['vw']
        check('문서 가로 스크롤 없음', m['docW'] <= vw and m['bodyW'] <= vw, (m['docW'], m['bodyW'], vw))
        check('라이트박스 카드가 화면 안', m['card']['l'] >= 0 and m['card']['r'] <= vw + 0.5, m['card'])
        check('무대 오른쪽이 화면 안', m['stage']['r'] <= vw + 0.5, m['stage'])
        check('차트 이미지가 화면 안에 온전히',
              m['img']['l'] >= 0 and m['img']['r'] <= vw + 0.5 and m['img']['t'] >= 0 and m['img']['b'] <= m['vh'] + 0.5,
              m['img'])
        check('오른쪽 화살표(›)가 화면 안',
              lp.evaluate("() => { const b = document.querySelector('#viewer .stage-nav.next').getBoundingClientRect(); return b.left >= 0 && b.right <= innerWidth; }"))
        check('맨 아래 썸네일 줄은 아예 없다(공간도 안 차지한다)', m['strip'] == 0, m['strip'])
        check('“← 좌우로 밀어 넘기기 →”가 종목명 바로 아래 · 카드 안 · 10px',
              m['swipe'] and m['name'] and m['swipe']['t'] >= m['row1B'] - 0.5
              and m['swipe']['t'] - m['row1B'] <= 12
              and m['swipe']['l'] >= m['card']['l'] - 0.5 and m['swipe']['r'] <= m['card']['r'] + 0.5
              and m['swipe']['b'] <= m['stage']['t'] + 0.5 and m['swipeFs'] == '10px',
              (m['row1B'], m['swipe'], m['stage'], m['swipeFs']))
        check('390 상단에 ★ Best · ⚠ Worst · 🔥 상한가 토글 3개가 보인다(관리자)',
              all(t.get('vis') for t in m['toggles']) and all('vk-btn' in (t.get('cls') or '') for t in m['toggles']),
              m['toggles'])
        check('390 토글 3개가 카드 안에서 한 줄에 들어간다',
              all(t['r']['l'] >= m['card']['l'] - 0.5 and t['r']['r'] <= m['card']['r'] + 0.5 for t in m['toggles'])
              and max(t['r']['t'] for t in m['toggles']) - min(t['r']['t'] for t in m['toggles']) <= 2
              and max(t['r']['b'] for t in m['toggles']) <= m['stage']['t'] + 0.5,
              [t['r'] for t in m['toggles']])
        check('무대·이미지에 touch-action:pan-y',
              m['stageTA'] == 'pan-y' and m['imgTA'] == 'pan-y', (m['stageTA'], m['imgTA']))
        lp.screenshot(path=os.path.join(OUT, 'viewer-mobile-10.png'))

        def touch_swipe(pg, direction, dx=120, dy=0):
            return pg.evaluate("""(a) => {
                const stage = document.querySelector('#viewer-stage');
                const b = stage.getBoundingClientRect();
                const y0 = b.top + b.height / 2;
                const x0 = a.dir === 'left' ? b.right - 30 : b.left + 30;
                const mk = (x, y) => new Touch({ identifier: 7, target: stage, clientX: x, clientY: y, pageX: x, pageY: y,
                                                 screenX: x, screenY: y, radiusX: 2, radiusY: 2, force: 1 });
                const send = (type, touches, changed) => stage.dispatchEvent(new TouchEvent(type, {
                    touches: touches, targetTouches: touches, changedTouches: changed, bubbles: true, cancelable: true }));
                const x1 = a.dir === 'left' ? x0 - a.dx : x0 + a.dx;
                const y1 = y0 + a.dy;
                send('touchstart', [mk(x0, y0)], [mk(x0, y0)]);
                [0.3, 0.6, 0.85, 1].forEach(t => send('touchmove', [mk(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)], [mk(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)]));
                send('touchend', [], [mk(x1, y1)]);
                return true;
            }""", {'dir': direction, 'dx': dx, 'dy': dy})

        first = lp.evaluate("() => ({ id: TT.state.ui.viewer.id, count: (document.querySelector('#viewer-title .vcount')||{}).textContent, src: document.querySelector('#viewer-img').getAttribute('src') })")
        touch_swipe(lp, 'left')
        lp.wait_for_timeout(350)
        second = lp.evaluate("() => ({ id: TT.state.ui.viewer.id, count: (document.querySelector('#viewer-title .vcount')||{}).textContent })")
        check('터치로 왼쪽 스와이프 → 다음 이미지',
              second['id'] != first['id'] and (second['count'] or '').startswith('2 / 10'), (first, second))
        touch_swipe(lp, 'right')
        lp.wait_for_timeout(350)
        third = lp.evaluate("() => ({ id: TT.state.ui.viewer.id, count: (document.querySelector('#viewer-title .vcount')||{}).textContent })")
        check('터치로 오른쪽 스와이프 → 이전 이미지',
              third['id'] == first['id'] and (third['count'] or '').startswith('1 / 10'), third)
        touch_swipe(lp, 'left', dx=20, dy=140)
        lp.wait_for_timeout(300)
        fourth = lp.evaluate("() => (document.querySelector('#viewer-title .vcount')||{}).textContent")
        check('세로로 밀면 넘어가지 않는다', (fourth or '').startswith('1 / 10'), fourth)
        lp.screenshot(path=os.path.join(OUT, 'viewer-mobile-swipe.png'))
        cl.close()

        # ---------------------------------------------------------------- 12. 설정 · 백업 · 비밀번호
        print('\n[12] 설정 · 백업 · 비밀번호')
        cs = new_context(browser)
        sp = cs.new_page()
        collect_errors(sp, errs)
        sp.on('dialog', lambda d: d.accept())
        sp.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(sp)
        sp.wait_for_timeout(700)
        with sp.expect_download() as dl:
            sp.click('#btn-export')
        d = dl.value
        check('JSON 내보내기 파일명', d.suggested_filename.startswith('매매일지_백업_'), d.suggested_filename)

        backup = {'app': 'tori-trade-setup-log', 'version': 3, 'settings': {'rules': ['내 원칙 하나']}, 'entries': {
            '2026-12-05': {'updatedAt': 1, 'scenario': {'memo': '가져온 시나리오', 'watchlist': [{'name': '삼성전자', 'memo': '가져옴'}], 'rules': [{'text': '가져온 원칙', 'done': True}]},
                            'journal': {'good': [{'id': 'i1', 'name': '가져온 차트', 'src': 'data:image/png;base64,iVBORw0KGgo='}], 'bad': [], 'review': '가져온 복기', 'study': '가져온 공부'}}}}
        bp = os.path.join(OUT, 'backup_test.json')
        with open(bp, 'w', encoding='utf-8') as fh:
            json.dump(backup, fh, ensure_ascii=False)
        with sp.expect_file_chooser() as fc:
            sp.click('#btn-import')
        fc.value.set_files(bp)
        sp.wait_for_timeout(900)
        got = sp.evaluate("() => { const e = TT.state.entries['2026-12-05']; return e ? [e.scenario.memo, e.journal.study, e.journal.good.length] : null; }")
        check('JSON 불러오기(관리자)', got == ['가져온 시나리오', '가져온 공부', 1], got)

        sp.click('#btn-settings')
        sp.fill('#set-lock-cur', '1119')
        sp.fill('#set-lock-new', '1234')
        sp.fill('#set-lock-new2', '1234')
        sp.click('#btn-lock-change')
        sp.wait_for_timeout(500)
        check('관리자 비밀번호 변경', '바꿨어요' in text(sp, '#lock-status'), text(sp, '#lock-status'))
        sp.click('.sheet-head .s-close')
        sp.click('#btn-lock')
        sp.wait_for_timeout(300)
        sp.fill('#lock-input', '1119')
        sp.click('#lock-submit')
        sp.wait_for_timeout(500)
        check('바꾼 뒤 예전 비밀번호는 막힌다', sp.evaluate("() => document.documentElement.hasAttribute('data-locked')"))
        sp.fill('#lock-input', '1234')
        sp.click('#lock-submit')
        sp.wait_for_timeout(600)
        check('바꾼 새 비밀번호로 열린다', sp.evaluate("() => !document.documentElement.hasAttribute('data-locked')"))
        cs.close()

        # ---------------------------------------------------------------- 12b. 토리 모션·말풍선 · 로그인=오늘 · 월간 모아보기
        print('\n[12b] 토리 모션·말풍선 · 로그인은 오늘(KST) · 월간 매매일지 모아보기')

        BUBBLE = """() => {
            const box = (s) => { const e = document.querySelector(s); if (!e) return null;
                const r = e.getBoundingClientRect();
                return {x: r.x, y: r.y, w: r.width, h: r.height, right: r.right, bottom: r.bottom}; };
            const first = document.querySelector('.tori-bubble');
            const cs = first ? getComputedStyle(first) : null;
            const hb = document.querySelector('.tori-bubble.is-header');
            const tail = hb ? getComputedStyle(hb, '::after') : null;
            return {
                lock: box('.tori-bubble.is-lock'), header: box('.tori-bubble.is-header'),
                card: box('.lock-card'), field: box('.lock-field'), h1: box('.lock-card h1'),
                topbar: box('.topbar'), inner: box('.topbar-inner'), actions: box('.top-actions'),
                brand: box('.brand'), avatar: box('.brand-left'), title: box('.brand-text'),
                titleAlign: document.querySelector('.brand-text') ? getComputedStyle(document.querySelector('.brand-text')).textAlign : '',
                tail: tail ? {br: tail.borderRightColor, bt: tail.borderTopColor} : null,
                win: [innerWidth, innerHeight], scrollW: document.documentElement.scrollWidth,
                textLock: (document.querySelector('.tori-bubble.is-lock') || {}).textContent,
                textHeader: (document.querySelector('.tori-bubble.is-header') || {}).textContent,
                anim: cs ? [cs.animationName, cs.animationDuration, cs.animationIterationCount] : null,
                ringAnim: document.querySelector('.brand-ring') ? getComputedStyle(document.querySelector('.brand-ring')).animationName : '',
                lockTalk: (function () { const t = document.querySelector('.lock-logo .tori-talk');
                    if (!t) return null; const cs2 = getComputedStyle(t);
                    return {src: t.getAttribute('src'), op: cs2.opacity, anim: cs2.animationName, nat: t.naturalWidth}; })(),
                headTalk: (function () { const t = document.querySelector('.brand-ring .tori-talk');
                    if (!t) return null; const cs2 = getComputedStyle(t);
                    return {src: t.getAttribute('src'), op: cs2.opacity, anim: cs2.animationName, nat: t.naturalWidth}; })()
            };
        }"""

        LOCK_TEXT = 'Hi~ 어서와 난 토리야~❤️'
        LOCK_GREET_LINES = (LOCK_TEXT, '나는 고구마를 좋아해 🍠',
                            '여기는 우리 형의 기록이 쌓이는 공간이야 ✍🏻',
                            '들어오면… 비밀 하나 알려줄까? 🤫')

        def inside(box, outer):
            return bool(box and outer and box['x'] >= outer['x'] - 0.5 and box['right'] <= outer['right'] + 0.5
                        and box['y'] >= outer['y'] - 0.5 and box['bottom'] <= outer['bottom'] + 0.5)

        # market.json — 오늘 weather 가 실제로 채워져 있는지(파일) + 날씨가 이번 로테이션에 들어오는지(브라우저)
        MARKET_FILE = os.path.join(harness.ROOT, 'market.json')
        try:
            market_file = json.load(open(MARKET_FILE, encoding='utf-8'))
        except Exception:
            market_file = {}
        check('market.json 에 오늘 날씨 한 줄(weather)이 있다',
              bool(market_file.get('weather')) and len(str(market_file.get('weather'))) <= 20
              and market_file.get('weather_place') == '광교', market_file.get('weather'))
        check('market.json 의 weather_date 는 YYYY-MM-DD 날짜',
              len(str(market_file.get('weather_date') or '')) == 10
              and str(market_file.get('weather_date'))[4] == '-', market_file.get('weather_date'))

        # fetch_market.py 가 만드는 날씨 문구는 어떤 날씨든 18자 이내(390px 한 줄)
        import importlib.util
        _spec = importlib.util.spec_from_file_location(
            'fetch_market', os.path.join(harness.ROOT, 'scripts', 'fetch_market.py'))
        _fm = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_fm)
        _cases = [(0, 21.4, 0), (1, 15, 10), (2, 9, 20), (3, 9, 30), (45, 5, 10),
                  (53, 8, 100), (61, 12, 80), (71, -2, 70), (95, 25, 90), (None, None, 70)]
        _phr = [_fm.weather_phrase(*c) for c in _cases]
        check('fetch_market.py 날씨 문구는 어떤 날씨든 18자 이내', all(len(x) <= 18 for x in _phr),
              max(_phr, key=len))
        check('fetch_market.py 날씨 조회는 5초 타임아웃으로 짧게 끊긴다', _fm.WEATHER_TIMEOUT == 5, _fm.WEATHER_TIMEOUT)

        # us_summary — 한국어 이슈·섹터는 10분 자동 갱신이 덮어쓰지 않는다(같은 미국장 안에서는 보존)
        _orig_quote, _orig_news, _orig_sec = _fm.yahoo_quote, _fm.us_news, _fm.us_sector_moves
        _fm.yahoo_quote = lambda sym: (100.0, 1.23, '2026-12-04T16:00:00-05:00', '12/04 마감(미국)')
        _fm.us_news = lambda n: ['새로 읽은 헤드라인']
        _fm.us_sector_moves = lambda: (['반도체 +1.0%'], ['에너지 -1.0%'])
        _old_us = {'as_of': '12/04 마감(미국)', 'issues': ['사람이 적은 이슈'], 'sectors_up': ['사람 상승'],
                   'sectors_down': ['사람 하락'], 'note': '사람 메모'}
        _same = _fm.us_summary(_old_us)
        check('fetch_market.py — 같은 미국장(as_of)이면 사람이 적은 이슈·섹터·메모를 보존',
              _same['issues'] == ['사람이 적은 이슈'] and _same['sectors_up'] == ['사람 상승']
              and _same['sectors_down'] == ['사람 하락'] and _same['note'] == '사람 메모', _same)
        _new = _fm.us_summary(dict(_old_us, as_of='12/03 마감(미국)'))
        check('fetch_market.py — 새 미국장이 시작되면 새로 읽은 이슈·섹터로 갱신',
              _new['issues'] == ['새로 읽은 헤드라인'] and _new['sectors_up'] == ['반도체 +1.0%']
              and _new['sectors_down'] == ['에너지 -1.0%'] and _new['as_of'] == '12/04 마감(미국)', _new)
        _fmt = _fm.us_summary({'as_of': '', 'issues': [], 'sectors_up': [], 'sectors_down': []})
        check('fetch_market.py — 기존 값이 비어 있으면 새로 읽은 값으로 채운다',
              _fmt['issues'] == ['새로 읽은 헤드라인'] and _fmt['sectors_up'] == ['반도체 +1.0%'], _fmt)
        _fm.yahoo_quote, _fm.us_news, _fm.us_sector_moves = _orig_quote, _orig_news, _orig_sec

        # 평일 장중 10분 자동 갱신 워크플로 — 스케줄·수동 실행·main/gh-pages 반영
        _wf = os.path.join(harness.ROOT, '.github', 'workflows', 'market-update.yml')
        _wf_txt = open(_wf, encoding='utf-8').read() if os.path.exists(_wf) else ''
        check('GitHub Actions — 평일 장중 10분(*/10 0-6 * * 1-5) 지수 갱신 워크플로',
              "*/10 0-6 * * 1-5" in _wf_txt and 'fetch_market.py' in _wf_txt, _wf)
        check('워크플로 — 수동 실행(workflow_dispatch)과 main·gh-pages 양쪽 반영',
              'workflow_dispatch' in _wf_txt and 'HEAD:main' in _wf_txt and 'HEAD:gh-pages' in _wf_txt, _wf_txt[:80])

        def market_body(weather_date=None, weather=None):
            import copy
            d = copy.deepcopy(market_file)
            if weather is not None:
                d['weather'] = weather
            if weather_date is not None:
                d['weather_date'] = weather_date
            return json.dumps(d, ensure_ascii=False)

        c6 = browser.new_context(viewport={'width': 1440, 'height': 900})
        c6.route('**/market.json*', lambda route: route.fulfill(
            status=200, headers={'content-type': 'application/json'}, body=market_body(TODAY)))
        p8 = c6.new_page()
        collect_errors(p8, errs)
        p8.goto(harness.ORIGIN + '/index.html', wait_until='load')
        p8.wait_for_timeout(1200)
        st = p8.evaluate(BUBBLE)
        check('잠금 화면 말풍선 문구 “Hi~ 어서와 난 토리야~❤️”(쉼표 없음)', (st['textLock'] or '').strip() == LOCK_TEXT, st['textLock'])
        check('잠금 말풍선은 2.8초 주기 반복 애니메이션', st['anim'] == ['toriBubble', '2.8s', 'infinite'], st['anim'])
        check('잠금 화면 토리도 말하는 프레임(tori-avatar-talk.jpg)을 겹칠 수 있다',
              bool(st['lockTalk']) and st['lockTalk']['src'].endswith('tori-avatar-talk.jpg')
              and st['lockTalk']['anim'] == 'toriTalk' and st['lockTalk']['nat'] > 0, st['lockTalk'])
        bub_anim = p8.evaluate("""() => {
            const el = document.querySelector('.tori-bubble.is-lock');
            const an = el.getAnimations().filter((a) => a.animationName === 'toriBubble')[0];
            if (!an) return null;
            an.pause();
            const at = (t) => { an.currentTime = t; const cs = getComputedStyle(el);
                return { op: Math.round(parseFloat(cs.opacity) * 100) / 100, clip: cs.clipPath }; };
            /* 2.8초 한 주기를 8초 기준 비율(0.35배)로 줄여 잰다 */
            const out = { dur: an.effect.getTiming().duration,
                          a: at(40), b: at(210), c: at(1050), d: at(1750), e: at(1900), f: at(2590) };
            an.play();
            return out;
        }""")
        check('잠금 말풍선은 2.8초 한 주기 — 0.2초에 다 펼쳐져 약 1.7초 보이고 0.7초쯤 쉰다',
              bub_anim and bub_anim['dur'] == 2800 and bub_anim['b']['op'] == 1 and bub_anim['c']['op'] == 1
              and bub_anim['d']['op'] == 1 and bub_anim['f']['op'] == 0, bub_anim)
        check('말풍선이 왼쪽에서 오른쪽으로 펼쳐진다(clip-path inset)',
              bub_anim and 'inset' in (bub_anim['a']['clip'] or '') and bub_anim['a']['op'] < 1
              and bub_anim['c']['clip'] == 'inset(-28px)', bub_anim and (bub_anim['a'], bub_anim['c']))
        check('사라질 때는 부드럽게 페이드아웃(중간 투명도)',
              bub_anim and 0 < bub_anim['e']['op'] < 1, bub_anim and bub_anim['e'])
        l_greet0 = p8.evaluate("() => TT.lockGreetings.current()")
        p8.wait_for_timeout(3100)
        l_greet1 = p8.evaluate("() => TT.lockGreetings.current()")
        check('잠금 인사는 3초 안에 저절로 다음 문구로 넘어간다(2.8초 주기)',
              l_greet0 != l_greet1 and l_greet1 in LOCK_GREET_LINES, (l_greet0, l_greet1))
        check('잠금 사진에도 둥실 모션(toriFloat)',
              'toriFloat' in (p8.evaluate("() => getComputedStyle(document.querySelector('.lock-logo')).animationName") or ''),)
        check('잠금 말풍선은 카드 안·비밀번호 입력창과 겹치지 않는다',
              inside(st['lock'], st['card']) and st['lock']['bottom'] <= st['field']['y'] + 0.5,
              (st['lock'], st['card'], st['field']))
        check('1440 잠금 화면 가로 넘침 없음', st['scrollW'] <= st['win'][0] + 1, (st['scrollW'], st['win']))
        arrows = p8.evaluate("""() => {
            const l = document.querySelector('.lock-bg-arrows');
            if (!l) return null;
            const card = document.querySelector('.lock-card');
            const a = l.querySelector('.arr');
            const mid = document.elementFromPoint(innerWidth / 2, innerHeight / 2);
            return { n: l.querySelectorAll('.arr').length, z: getComputedStyle(l).zIndex,
                     pe: getComputedStyle(l).pointerEvents, anim: getComputedStyle(a).animationName,
                     dur: getComputedStyle(a).animationDuration, cardZ: getComputedStyle(card).zIndex,
                     cardHit: !!(mid && mid.closest && mid.closest('.lock-card')) };
        }""")
        check('잠금 배경에 빨간 상승 화살표 16개 이상', arrows and arrows['n'] >= 16, arrows and arrows['n'])
        check('화살표는 카드 뒤(z 0 < 1)·클릭 방해 없음',
              arrows and arrows['z'] == '0' and arrows['cardZ'] == '1' and arrows['pe'] == 'none' and arrows['cardHit'], arrows)
        check('화살표가 위로 솟는 애니메이션', arrows and arrows['anim'] == 'arrowRise' and arrows['dur'] not in ('0s', ''), arrows)

        # --- 파란 화살표(음봉) 쳐내기 — ? 멈칫 → 팍! → 화면 밖으로
        print('\n[12b-2] 잠금 화살표 — 파란 화살표가 내려오면 빨간 화살표가 ? 를 띄우고 쳐낸다')
        FX_STATE = """() => {
            const q = (s) => Array.from(document.querySelectorAll(s));
            const bx = (e) => { const r = e.getBoundingClientRect();
                return {x: r.x, y: r.y, w: r.width, h: r.height, right: r.right, bottom: r.bottom,
                        cx: r.x + r.width / 2, cy: r.y + r.height / 2}; };
            const layer = document.querySelector('#lock-fx');
            const blues = q('#lock-fx .fx-blue');
            const reds = q('#lock-fx .fx-arrow:not(.fx-blue)');
            return { layer: !!layer, layerZ: layer ? getComputedStyle(layer).zIndex : '',
                     layerPe: layer ? getComputedStyle(layer).pointerEvents : '',
                     blues: blues.map(function (e) { return {box: bx(e), cls: e.className,
                         color: getComputedStyle(e).color, txt: e.textContent}; }),
                     reds: reds.map(function (e) { return {box: bx(e), color: getComputedStyle(e).color}; }),
                     qs: q('#lock-fx .fx-q').map(function (e) { return {box: bx(e), txt: e.textContent}; }),
                     hits: q('#lock-fx .fx-hit').length,
                     win: [innerWidth, innerHeight] };
        }"""

        def fx_run(pg, pattern):
            pg.evaluate("() => { TT.lockFx.autoOff(); TT.lockFx.run('%s'); }" % pattern)

        def fx_watch(pg, seconds, every=0.12):
            """이벤트가 도는 동안 프레임마다 상태를 모은다."""
            out = []
            t0 = time.time()
            while time.time() - t0 < seconds:
                out.append((round(time.time() - t0, 2), pg.evaluate(FX_STATE)))
                pg.wait_for_timeout(int(every * 1000))
            return out

        lf = p8.evaluate("""() => ({ z: getComputedStyle(document.querySelector('.lock-fx')).zIndex,
            pe: getComputedStyle(document.querySelector('.lock-fx')).pointerEvents,
            cardZ: getComputedStyle(document.querySelector('.lock-card')).zIndex })""")
        check('잠금 화살표 이벤트 레이어는 카드 뒤(z 2 < 카드 1 아닌 같은 층)·클릭 방해 없음',
              lf['pe'] == 'none' and lf['cardZ'] == '1', lf)
        check('잠금 화살표 레이어는 prefers-reduced-motion 이 아닐 때 보인다',
              p8.evaluate("() => getComputedStyle(document.querySelector('.lock-fx')).display") != 'none')

        # 자동으로 주기적으로 파란 화살표가 내려온다
        pg_auto = p8.evaluate("() => { TT.lockFx.start(); return 1; }")
        auto_frames = fx_watch(p8, 9.0)
        auto_blue = [f for f in auto_frames if f[1]['blues']]
        auto_q = [f for f in auto_frames if f[1]['qs']]
        auto_red = [f for f in auto_frames if f[1]['reds']]
        check('가만히 있어도 잠금 화면에 파란 화살표가 내려온다(9초 안)', bool(auto_blue),
              len(auto_blue))
        # 자동 이벤트는 deflect(72%)와 convert(28%)가 섞인다 — convert로 바뀐 화살표는 빨강 ↑ 가 정답
        auto_blues = [b for f in auto_blue for b in f[1]['blues']]
        check('파란 화살표는 파란색·아래 화살표(↓), 바뀌면 빨강 ↑',
              bool(auto_blues) and all(
                  ('fx-blue' in b['cls'] and b['txt'] == '↓' and '98, 160, 255' in b['color'])
                  or ('fx-blue' in b['cls'] and 'turned' in b['cls'] and b['txt'] == '↑'
                      and '255, 102, 102' in b['color'])
                  for b in auto_blues),
              auto_blues[:2])
        check('파란 화살표가 내려오면 빨간 화살표가 다가와 멈춰 서고 ? 가 뜬다',
              bool(auto_red) and bool(auto_q) and all(q['txt'] == '?' for f in auto_q for q in f[1]['qs']),
              (len(auto_red), len(auto_q)))
        def fx_idle(pg, timeout=14000):
            """돌고 있는 이벤트(자동 포함)가 끝날 때까지 기다리고 레이어를 비운다."""
            try:
                pg.wait_for_function("() => TT.lockFx.busy() === 0", timeout=timeout)
            except Exception:
                pass
            pg.evaluate("() => { TT.lockFx.autoOff(); document.querySelector('#lock-fx').textContent = ''; }")
            pg.wait_for_timeout(120)

        check('? 는 빨간 화살표 머리 위에 뜬다',
              bool(auto_q) and all(
                  any(abs(q['box']['cx'] - r['box']['cx']) < 70 and q['box']['bottom'] <= r['box']['y'] + 5
                      for r in f[1]['reds'])
                  for f in auto_q for q in f[1]['qs']),
              auto_q[0][1]['qs'] if auto_q else '')

        # 패턴 1 — ? 멈칫 → 팍팍 → 화면 옆 테두리 밖으로
        fx_idle(p8)
        fx_run(p8, 'deflect')
        dfr = fx_watch(p8, 7.0)
        dq = [f for f in dfr if f[1]['qs']]
        dhits = [f for f in dfr if f[1]['hits']]
        dout = [f for f in dfr if f[1]['blues'] and (f[1]['blues'][0]['box']['right'] < 6
                                                       or f[1]['blues'][0]['box']['x'] > f[1]['win'][0] - 6)]
        check('튕겨내기 패턴 — ? 가 먼저 뜬 뒤에 친다(? 뒤에 타격)',
              bool(dq) and bool(dhits) and dq[0][0] <= dhits[0][0] + 0.4, (dq and dq[0][0], dhits and dhits[0][0]))
        check('튕겨내기 패턴 — 파란 화살표가 화면 좌/우 테두리 밖으로 날아간다', bool(dout),
              dout and dout[0][1]['blues'][0]['box'])
        fx_idle(p8, 8000)
        check('이벤트가 끝나면 잠금 화살표 레이어가 깨끗해진다',
              p8.evaluate("() => document.querySelectorAll('#lock-fx .fx-arrow').length") == 0)

        # 패턴 2 — 가끔은 빨갛게 바뀌어 함께 상승
        fx_run(p8, 'convert')
        cfr = fx_watch(p8, 7.5)
        turned = [f for f in cfr if any('turned' in b['cls'] for b in f[1]['blues'])]
        if turned:
            t_start = turned[0][0]
            t_blue0 = turned[0][1]['blues'][0]
            t_later = [f for f in cfr if f[0] > t_start + 1.0 and any('turned' in b['cls'] for b in f[1]['blues'])]
            check('전환 패턴 — 파란 화살표가 빨간색(↑)으로 바뀐다',
                  'turned' in t_blue0['cls'] and t_blue0['txt'] == '↑'
                  and '255, 102, 102' in t_blue0['color'],
                  (t_blue0['cls'], t_blue0['txt'], t_blue0['color']))
            check('전환 패턴 — 바뀐 뒤 함께 위로 올라간다',
                  bool(t_later) and t_later[0][1]['blues'][0]['box']['y'] < t_blue0['box']['y'] - 40,
                  (t_blue0['box'], t_later and t_later[0][1]['blues'][0]['box']))
        else:
            check('전환 패턴 — 파란 화살표가 빨간색(↑)으로 바뀐다', False, '전환 프레임 없음')

        p8.evaluate("() => { document.querySelector('#lock-fx').textContent = ''; TT.lockFx.autoOff(); }")


        # 로그인하면 언제나 오늘(KST) 화면
        unlock(p8)
        p8.wait_for_timeout(900)
        p8.evaluate("() => { TT.setDate('2026-11-15'); }")
        p8.wait_for_timeout(200)
        check('시험용으로 11월 15일을 보는 중', p8.evaluate("() => TT.state.ui.date + '/' + TT.state.ui.month") == '2026-11-15/2026-11')
        p8.click('#btn-lock')
        p8.wait_for_timeout(300)
        check('잠금 버튼을 누르면 잠금 화면', p8.evaluate("() => document.documentElement.hasAttribute('data-locked')"))
        p8.fill('#lock-input', '1119')
        p8.click('#lock-submit')
        p8.wait_for_function("() => !document.documentElement.hasAttribute('data-locked')", timeout=8000)
        p8.wait_for_timeout(900)
        after = p8.evaluate("""() => ({date: TT.state.ui.date, month: TT.state.ui.month,
            input: document.querySelector('#date-input').value,
            cal: document.querySelector('#calendar .cal-title').textContent,
            open: TT.cal.openDate(), today: TT.todayKst()})""")
        check('로그인하면 오늘 기준 가장 최근 개장일로 연다', after['date'] == after['open'] and after['today'] == TODAY, after)
        check('달력 월도 그 개장일 달로 맞춘다', after['month'] == after['open'][:7]
              and (after['open'][:4] + '년 ' + str(int(after['open'][5:7])) + '월') in after['cal'], (after['month'], after['cal']))
        check('날짜 입력칸도 그 개장일', after['input'] == after['open'], after['input'])

        hb = p8.evaluate(BUBBLE)
        check('헤더 말풍선 주기는 그대로 8초 — 빠른 주기는 잠금 화면에만 적용',
              p8.evaluate("() => getComputedStyle(document.querySelector('.tori-bubble.is-header'))"
                          ".animationDuration") == '8s',
              p8.evaluate("() => getComputedStyle(document.querySelector('.tori-bubble.is-header'))"
                          ".animationDuration"))
        check('1440 헤더 말풍선은 인사 대신 순환 문구로 시작한다',
              (hb['textHeader'] or '').strip() != LOCK_TEXT and (hb['textHeader'] or '').strip() != 'Hi, 난 토리야',
              hb['textHeader'])
        check('1440 헤더 말풍선 — 토리 사진 바로 오른쪽(왼쪽 꼬리)에 붙어 있다',
              hb['header'] and hb['avatar'] and inside(hb['header'], hb['topbar'])
              and hb['header']['x'] >= hb['avatar']['right'] - 0.5 and hb['header']['x'] - hb['avatar']['right'] <= 20
              and hb['tail'] and hb['tail']['br'] != 'rgba(0, 0, 0, 0)' and hb['tail']['bt'] == 'rgba(0, 0, 0, 0)',
              (hb['header'], hb['avatar'], hb['tail']))
        check('1440 제목·부제는 헤더 맨 우측 끝에 우측 정렬',
              hb['title'] and hb['inner'] and hb['titleAlign'] == 'right'
              and abs(hb['title']['right'] - (hb['inner']['right'] - 20)) <= 1.5
              and hb['title']['x'] >= hb['header']['right'] + 40,
              (hb['title'], hb['inner'], hb['titleAlign'], hb['header']))
        check('1440 액션 버튼은 제목 아래 줄에서 같은 오른쪽 끝에 맞춰진다',
              hb['actions'] and hb['title'] and inside(hb['actions'], hb['topbar'])
              and hb['actions']['y'] >= hb['title']['bottom'] - 0.5
              and abs(hb['actions']['right'] - hb['title']['right']) <= 1.5,
              (hb['actions'], hb['title']))
        check('1440 왼쪽 토리 사진이 커졌다(62px급)',
              hb['avatar'] and 60 <= hb['avatar']['w'] <= 70, hb['avatar'])

        # 헤더 말풍선 — 주식 멘트 · 강아지 토리 일상 · 오늘 날씨 순환
        bub = p8.evaluate("""() => ({ pool: TT.bubble.pool(), stock: TT.bubble.stock, dog: TT.bubble.dog,
            guest: TT.bubble.guest, weather: TT.bubble.weather(), cur: TT.bubble.current(),
            src: (document.querySelector('.brand-ring .tori-talk') || {}).getAttribute
                 ? document.querySelector('.brand-ring .tori-talk').getAttribute('src') : '',
            baseSrc: document.querySelector('#brand-avatar-img').getAttribute('src') })""")
        check('헤더 말풍선 풀 — 주식 고수 멘트 30개 이상', len(bub['stock']) >= 30, len(bub['stock']))
        check('헤더 말풍선 풀 — 강아지 토리 일상·고구마 멘트 20개 이상', len(bub['dog']) >= 20, len(bub['dog']))
        check('헤더 말풍선 풀 — 게스트(형 친구) 맞이 멘트 10개 이상', len(bub['guest']) >= 10, len(bub['guest']))
        all_lines = list(bub['stock']) + list(bub['dog']) + list(bub['guest'])
        check('“주인님” 호칭은 전부 사라졌다', not any('주인님' in t for t in all_lines)
              and '주인님' not in open(os.path.join(harness.ROOT, 'index.html'), encoding='utf-8').read(),
              [t for t in all_lines if '주인님' in t])
        check('호칭은 “우리 형”으로 통일한다', any('우리 형' in t for t in all_lines),
              [t for t in all_lines if '우리 형' in t][:3])
        check('대사 풀이 50개 이상(요청: 최소 50)', len(all_lines) >= 50, len(all_lines))
        need = ['나는 고구마를 좋아해요', '우리 형, 나 고구마 하나만...',
                '오늘 산책 두 번 시켜주면 상한가 기운 불어넣어 줄게', '간식 값 벌었으면 소고기 가자 우리 형!',
                '파란불은 못 본 척하는 게 국룰이에요', '눌림목 잡았어? 난 지금 간식 눌림목 대기 중',
                '우리 형 오늘 단타 폼 미쳤다', '손절은 짧게, 고구마는 길게!', '하한가? 내가 앞발로 쳐내 줄게!',
                '형 친구분들 어서 와요! 우리 형 실력 괜찮죠?', '구경만 하지 말고 박수 한 번 쳐주고 가요 🐾',
                '비밀번호 2027 맞히고 들어오셨군요, 환영해요!']
        miss = [x for x in need if x not in all_lines]
        check('요청한 고구마·주식·게스트 멘트가 모두 들어 있다', not miss, miss)
        check('헤더 풀에 오늘 날씨 한 줄이 들어 있다(market.json weather)',
              bool(bub['weather']) and bub['weather'] in bub['pool']
              and any(x.startswith('오늘') for x in [bub['weather']]), bub['weather'])
        check('헤더 풀 문구는 한 줄로 읽히게 짧다(30자 이내)',
              all(len(x) <= 30 for x in bub['pool']), max(len(x) for x in bub['pool']))
        check('대시보드 기본 아바타는 tori-avatar.jpg, 말하는 프레임은 tori-avatar-talk.jpg',
              bub['baseSrc'] == 'tori-avatar.jpg' and bub['src'] == 'tori-avatar-talk.jpg', (bub['baseSrc'], bub['src']))

        seq = p8.evaluate("""() => {
            const out = []; const seen = {}; const n = TT.bubble.pool().length + 6;
            for (let i = 0; i < n; i++) { const v = TT.bubble.next(); out.push(v); seen[v] = 1; }
            return { out: out, uniq: Object.keys(seen), pool: TT.bubble.pool(), stock: TT.bubble.stock,
                     dog: TT.bubble.dog, guest: TT.bubble.guest, weather: TT.bubble.weather() };
        }""")
        pool_set = set(seq['pool'])
        check('순환을 돌리면 풀의 모든 문구가 한 번씩 나온다', set(seq['uniq']) == pool_set,
              (len(seq['uniq']), len(pool_set)))
        check('같은 문구가 바로 다음에 또 나오지 않는다',
              all(a != b for a, b in zip(seq['out'], seq['out'][1:])),
              [i for i, (a, b) in enumerate(zip(seq['out'], seq['out'][1:])) if a == b][:3])
        cats = []
        for t in seq['out']:
            cats.append('날씨' if t == seq['weather'] else
                        ('주식' if t in seq['stock'] else ('손님' if t in seq['guest'] else '강아지')))
        worst = 1
        run = 1
        for i in range(1, len(cats)):
            run = run + 1 if cats[i] == cats[i - 1] else 1
            worst = max(worst, run)
        check('주식·강아지·손님·날씨 멘트가 골고루 섞인다(같은 갈래 3연속 없음)', worst <= 2, (worst, cats[:12]))
        check('주식 멘트와 강아지 멘트가 둘 다 충분히 나온다',
              cats.count('주식') >= 25 and cats.count('강아지') >= 18 and cats.count('손님') >= 8,
              (cats.count('주식'), cats.count('강아지'), cats.count('손님')))

        t1 = p8.evaluate("() => TT.bubble.current()")
        p8.wait_for_timeout(8400)
        t2 = p8.evaluate("() => TT.bubble.current()")
        check('8초마다 다음 문구로 자동 교체된다(animationiteration)', t1 != t2, (t1, t2))

        # 가장 긴 문구도 1440에서 잘리지 않고 우측 버튼을 가리지 않는다
        wide = p8.evaluate("""() => {
            const el = document.querySelector('.tori-bubble.is-header');
            const old = el.textContent; let worst = null;
            TT.bubble.pool().forEach(function (t) {
                el.textContent = t;
                const r = el.getBoundingClientRect();
                const row = { t: t, w: Math.round(r.width), right: Math.round(r.right),
                              clip: el.scrollWidth > el.clientWidth + 1 };
                if (!worst || row.right > worst.right) worst = row;
            });
            el.textContent = old;
            const a = document.querySelector('.brand-text').getBoundingClientRect();
            return { worst: worst, titleX: Math.round(a.x), win: innerWidth };
        }""")
        check('1440에서 가장 긴 문구도 잘리지 않고 우측 제목 앞에서 끝난다',
              wide['worst'] and not wide['worst']['clip'] and wide['worst']['right'] <= wide['titleX'] - 1
              and wide['worst']['right'] <= wide['win'], wide)

        # 말하는 프레임 — 말풍선이 떠 있는 동안 입이 220~260ms 간격으로 움직인다
        talk = p8.evaluate("""() => new Promise((resolve) => {
            const t = document.querySelector('.brand-ring .tori-talk');
            const base = document.querySelector('#brand-avatar-img');
            const seen = {}; const t0 = performance.now();
            const tick = () => {
                seen[getComputedStyle(t).opacity] = 1;
                if (performance.now() - t0 < 3200) setTimeout(tick, 40);
                else { const b = t.getBoundingClientRect(), c = base.getBoundingClientRect();
                    resolve({ seen: Object.keys(seen), nat: t.naturalWidth, baseNat: base.naturalWidth,
                              sameBox: Math.abs(b.width - c.width) < 1.5 && Math.abs(b.height - c.height) < 1.5,
                              anim: getComputedStyle(t).animationName }); }
            };
            tick();
        })""")
        check('말풍선이 뜬 동안 토리 입이 벌렸다 다물린다(투명도 0↔1 전환)',
              sorted(talk['seen']) == ['0', '1'], talk['seen'])
        check('말하는 프레임은 기본 사진과 같은 크기·자리에 겹친다',
              talk['sameBox'] and talk['nat'] == talk['baseNat'] == 256, (talk['sameBox'], talk['nat'], talk['baseNat']))
        rest = p8.evaluate("""() => new Promise((resolve) => {
            const t = document.querySelector('.brand-ring .tori-talk');
            const an = t.getAnimations()[0];
            const phase = an.currentTime % 8000;
            const wait = ((7300 - phase) + 8000) % 8000;
            setTimeout(() => resolve(getComputedStyle(t).opacity), wait + 50);
        })""")
        check('말풍선이 사라진 대기 시간에는 기본 사진으로 쉰다', rest == '0', rest)

        # 내 사진을 올렸을 때는 말하는 프레임을 쓰지 않는다
        custom = p8.evaluate("""() => {
            const before = getComputedStyle(document.querySelector('.brand-ring .tori-talk')).display;
            const keep = TT.state.settings.avatar;
            TT.state.settings.avatar = 'data:image/jpeg;base64,AAAA';
            TT.renderAll();
            const on = getComputedStyle(document.querySelector('.brand-ring .tori-talk')).display;
            const cls = document.documentElement.classList.contains('has-custom-avatar');
            TT.state.settings.avatar = keep || '';
            TT.renderAll();
            const off = getComputedStyle(document.querySelector('.brand-ring .tori-talk')).display;
            return {before: before, on: on, off: off, cls: cls};
        }""")
        check('내 사진을 쓰면 말하는 프레임을 숨긴다(기본 사진일 때만)',
              custom['before'] == 'block' and custom['on'] == 'none' and custom['cls'] and custom['off'] == 'block', custom)
        check('1440 가로 넘침 없음', hb['scrollW'] <= hb['win'][0] + 1, (hb['scrollW'], hb['win']))
        check('헤더 로고 사진 둥실 모션(toriFloat)', 'toriFloat' in (hb['ringAnim'] or ''), hb['ringAnim'])

        # 월간 매매일지 모아보기 (12월 → 11월)
        img_b64 = base64.b64encode(open(os.path.join(ASSETS, 'chart.png'), 'rb').read()).decode()
        p8.evaluate("""(b64) => {
            const src = 'data:image/png;base64,' + b64;
            ['2026-12-01','2026-12-02','2026-11-20'].forEach(function (d) {
                const e = TT.entryOf(d); e.journal.good = []; e.journal.bad = []; e.journal.legacy = [];
                e.journal.review = ''; e.journal.study = '';
            });
            const a = TT.entryOf('2026-12-01');
            a.journal.good = [{id: 'mg1', name: '익절 차트', src: src, w: 640, h: 400, ts: 1}];
            a.journal.bad = [{id: 'mb1', name: '손절 차트', src: src, w: 640, h: 400, ts: 2}];
            a.journal.review = '눌림에서 진입해 절반 익절.';
            const b = TT.entryOf('2026-12-02');
            b.journal.good = [{id: 'mg2', name: '차트2', src: src, w: 640, h: 400, ts: 3}];
            b.journal.review = '오늘은 관망.';
            TT.entryOf('2026-11-20').journal.review = '11월 복기 메모';
            TT.setDate('2026-12-02'); TT.renderAll();
        }""", img_b64)
        p8.wait_for_timeout(300)
        kpi_card = p8.evaluate("""() => {
            const c = document.querySelector('#kpis [data-act=\"open-monthlog\"]');
            if (!c) return null;
            return { label: c.querySelector('.kpi-label').textContent.trim(),
                     more: (c.querySelector('.kpi-more') || {}).textContent || '',
                     cursor: getComputedStyle(c).cursor };
        }""")
        check('첫 KPI “12월 매매일지”는 누를 수 있는 카드',
              bool(kpi_card) and kpi_card['label'].startswith('12월 매매일지') and '전체 보기' in kpi_card['more']
              and kpi_card['cursor'] == 'pointer', kpi_card)
        p8.click('#kpis [data-act="open-monthlog"]')
        p8.wait_for_timeout(500)
        ml = p8.evaluate("""() => {
            const box = (s) => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect();
                return {x: r.x, y: r.y, w: r.width, h: r.height, right: r.right, bottom: r.bottom}; };
            return { open: !document.querySelector('#monthlog').hidden,
                     title: document.querySelector('#monthlog-title').textContent,
                     sub: document.querySelector('#monthlog-sub').textContent,
                     days: Array.from(document.querySelectorAll('#monthlog .ml-day')).map(e => e.dataset.date),
                     thumbs: document.querySelectorAll('#monthlog .ml-thumb').length,
                     badges: Array.from(document.querySelectorAll('#monthlog .ml-badge')).map(e => e.textContent),
                     review: document.querySelector('#monthlog .ml-review') ? document.querySelector('#monthlog .ml-review').textContent : '',
                     card: box('.monthlog-card'), win: [innerWidth, innerHeight],
                     scrollW: document.documentElement.scrollWidth };
        }""")
        check('12월 매매일지 클릭 → 모달이 열린다', ml['open'] and '12월 매매일지' in ml['title'], ml['title'])
        check('12월 기록 날짜가 최신순으로 모인다', ml['days'] == ['2026-12-02', '2026-12-01'], ml['days'])
        check('12월 차트 3장(G·B 배지)과 복기가 보인다',
              ml['thumbs'] == 3 and 'Good-T' in ml['badges'] and 'Bad-T' in ml['badges'] and '관망' in ml['review'],
              (ml['thumbs'], ml['badges'], ml['review']))
        check('모달이 화면 안에 들어온다', inside(ml['card'], {'x': 0, 'y': 0, 'right': ml['win'][0], 'bottom': ml['win'][1]})
              and ml['scrollW'] <= ml['win'][0] + 1, (ml['card'], ml['win']))
        p8.screenshot(path=os.path.join(OUT, 'monthlog-desktop.png'))
        p8.click('#monthlog .ml-thumb')
        p8.wait_for_timeout(500)
        check('모아보기 썸네일 → 기존 라이트박스로 크게 보기',
              p8.is_visible('#viewer') and '12/02' in text(p8, '#viewer-title'), text(p8, '#viewer-title'))
        p8.keyboard.press('Escape')
        p8.wait_for_timeout(300)
        check('Escape는 라이트박스만 닫고 모아보기는 남는다',
              not p8.is_visible('#viewer') and p8.evaluate("() => !document.querySelector('#monthlog').hidden"))
        p8.click('#monthlog .ml-day[data-date="2026-12-01"] .ml-date')
        p8.wait_for_timeout(600)
        jump = p8.evaluate("() => ({date: TT.state.ui.date, tab: TT.state.ui.tab, ml: document.querySelector('#monthlog').hidden})")
        check('날짜 제목 클릭 → 그 날짜 일지로 이동',
              jump['date'] == '2026-12-01' and jump['tab'] == 'journal' and jump['ml'], jump)

        p8.click('[data-act="month-prev"]')
        p8.wait_for_timeout(300)
        check('달력을 11월로 넘기면 KPI도 11월', '11월 매매일지' in text(p8, '#kpis'), text(p8, '#kpis')[:60])
        p8.click('#kpis [data-act="open-monthlog"]')
        p8.wait_for_timeout(400)
        ml2 = p8.evaluate("""() => ({open: !document.querySelector('#monthlog').hidden,
            title: document.querySelector('#monthlog-title').textContent,
            days: Array.from(document.querySelectorAll('#monthlog .ml-day')).map(e => e.dataset.date),
            review: document.querySelector('#monthlog .ml-review') ? document.querySelector('#monthlog .ml-review').textContent : ''})""")
        check('11월로 넘긴 뒤 “11월 매매일지” 클릭 → 11월 모아보기',
              ml2['open'] and '11월 매매일지' in ml2['title'] and ml2['days'] == ['2026-11-20'] and '11월 복기' in ml2['review'], ml2)
        p8.click('[data-act="monthlog-close"]')
        p8.wait_for_timeout(200)
        check('모아보기 닫기', p8.evaluate("() => document.querySelector('#monthlog').hidden"))
        c6.close()

        # 게스트 모드에서도 같은 모아보기
        cg2 = new_context(browser, mobile=True)
        cg2.route('**/guest/data.json*', lambda route: route.fulfill(
            status=200, headers={'content-type': 'application/json'}, body=json.dumps(GUEST_PAYLOAD, ensure_ascii=False)))
        cg2.route('**/guest/images/**', lambda route: route.fulfill(
            status=200, headers={'content-type': 'image/png'}, body=open(os.path.join(ASSETS, 'chart.png'), 'rb').read()))
        g2 = cg2.new_page()
        collect_errors(g2, errs)
        g2.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(g2, '2027')
        g2.wait_for_timeout(1200)
        check('게스트 모드 상단 KPI도 누를 수 있다',
              g2.evaluate("() => getComputedStyle(document.querySelector('#kpis [data-act=\"open-monthlog\"]')).cursor") == 'pointer')
        g2.click('#kpis [data-act="open-monthlog"]')
        g2.wait_for_timeout(600)
        gm = g2.evaluate("""() => ({ open: !document.querySelector('#monthlog').hidden,
            title: document.querySelector('#monthlog-title').textContent,
            days: Array.from(document.querySelectorAll('#monthlog .ml-day')).map(e => e.dataset.date),
            thumbs: document.querySelectorAll('#monthlog .ml-thumb').length,
            src: (document.querySelector('#monthlog .ml-thumb img') || {}).src || '',
            review: document.querySelector('#monthlog .ml-review') ? document.querySelector('#monthlog .ml-review').textContent : '' })""")
        check('게스트 모드에서도 모아보기가 열린다', gm['open'] and '12월 매매일지' in gm['title'] and gm['days'] == ['2026-12-01'], gm)
        check('게스트 모아보기 썸네일은 공개 이미지로 뜬다', gm['thumbs'] == 2 and '/guest/images/' in gm['src'], (gm['thumbs'], gm['src']))
        check('게스트 모아보기에 복기 글이 보인다', '게스트 복기 내용' in gm['review'], gm['review'])
        g2.screenshot(path=os.path.join(OUT, 'monthlog-guest-mobile.png'))
        g2.click('#monthlog .ml-thumb')
        g2.wait_for_timeout(500)
        check('게스트 모아보기 썸네일 → 라이트박스', g2.is_visible('#viewer') and '12/01' in text(g2, '#viewer-title'), text(g2, '#viewer-title'))
        g2.keyboard.press('Escape')
        g2.wait_for_timeout(200)
        g2.click('[data-act="monthlog-close"]')
        cg2.close()

        # 모바일 390 × 844 — 말풍선이 잘리거나 겹치지 않는다
        c7 = new_context(browser, mobile=True)
        c7.route('**/market.json*', lambda route: route.fulfill(
            status=200, headers={'content-type': 'application/json'},
            body=market_body('2020-01-01', weather='오늘 광교 눈 · 길 조심!')))   # 지난 날씨는 오늘로 쓰지 않는다
        p9 = c7.new_page()
        collect_errors(p9, errs)
        p9.goto(harness.ORIGIN + '/index.html', wait_until='load')
        p9.wait_for_timeout(1200)
        mlock = p9.evaluate(BUBBLE)
        p9.screenshot(path=os.path.join(OUT, 'motion-lock-mobile.png'))
        check('390 잠금 말풍선은 “Hi~ 어서와 난 토리야~❤️”', (mlock['textLock'] or '').strip() == LOCK_TEXT, mlock['textLock'])
        check('390 잠금 말풍선이 화면 오른쪽으로 잘리지 않고 비밀번호 입력창과 겹치지 않는다',
              mlock['lock'] and mlock['lock']['x'] >= 0 and mlock['lock']['right'] <= mlock['win'][0]
              and mlock['lock']['bottom'] <= mlock['field']['y'] + 0.5
              and mlock['scrollW'] <= mlock['win'][0] + 1,
              (mlock['lock'], mlock['win']))
        greet390 = p9.evaluate("""() => {
            const list = TT.lockGreetings.list;
            for (let k = 0; k < list.length && TT.lockGreetings.current() !== list[0]; k++) TT.lockGreetings.next();
            const out = [];
            for (let i = 0; i < list.length; i++) {
                if (i) TT.lockGreetings.next();
                const b = document.querySelector('.tori-bubble.is-lock');
                const t = b.querySelector('.tb-txt');
                const card = document.querySelector('.lock-card');
                const range = document.createRange(); range.selectNodeContents(t);
                const tops = Array.from(new Set(Array.from(range.getClientRects())
                    .filter(x => x.width > 0).map(x => Math.round(x.top))));
                out.push({ t: t.textContent.trim(), lines: tops.length,
                           right: +(b.offsetLeft + b.offsetWidth).toFixed(1),
                           cardW: card.clientWidth, win: window.innerWidth, font: t.style.fontSize || '' });
            }
            TT.lockGreetings.next();   /* 첫 인사로 되돌린다 */
            return out;
        }""")
        check('390 잠금 1번째 인사는 한 줄로 카드 안에 들어온다',
              greet390[0]['t'] == LOCK_GREET_LINES[0] and greet390[0]['lines'] == 1
              and greet390[0]['right'] <= greet390[0]['cardW'] + 0.5, greet390[0])
        check('390 잠금 2번째 인사는 한 줄로 카드 안에 들어온다',
              greet390[1]['t'] == LOCK_GREET_LINES[1] and greet390[1]['lines'] == 1
              and greet390[1]['right'] <= greet390[1]['cardW'] + 0.5, greet390[1])
        check('390 잠금 3번째 인사는 2~3줄로 자연스럽게 접힌다',
              greet390[2]['t'] == LOCK_GREET_LINES[2] and 2 <= greet390[2]['lines'] <= 3
              and greet390[2]['right'] <= greet390[2]['cardW'] + 0.5, greet390[2])
        check('390 잠금 4번째 인사는 2~3줄로 자연스럽게 접힌다',
              greet390[3]['t'] == LOCK_GREET_LINES[3] and 2 <= greet390[3]['lines'] <= 3
              and greet390[3]['right'] <= greet390[3]['cardW'] + 0.5, greet390[3])
        unlock(p9)
        p9.wait_for_timeout(1400)
        mh = p9.evaluate(BUBBLE)
        p9.screenshot(path=os.path.join(OUT, 'motion-header-mobile.png'))
        check('390 헤더 말풍선 — 토리 사진 바로 오른쪽에 붙어 화면 안에 있다',
              mh['header'] and mh['topbar'] and mh['avatar'] and inside(mh['header'], mh['topbar'])
              and mh['header']['x'] >= mh['avatar']['right'] - 0.5
              and mh['header']['right'] <= mh['win'][0] + 0.5 and mh['scrollW'] <= mh['win'][0] + 1,
              (mh['header'], mh['avatar'], mh['win']))
        check('390 제목·부제는 사진과 같은 줄에서 화면 맨 우측에 우측 정렬(말풍선 오른쪽)',
              mh['title'] and mh['titleAlign'] == 'right'
              and abs(mh['title']['right'] - (mh['win'][0] - 13)) <= 1.5
              and mh['title']['y'] < mh['avatar']['bottom']
              and mh['title']['x'] >= mh['header']['right'] + 2,
              (mh['title'], mh['titleAlign'], mh['header'], mh['avatar']))
        check('390 액션 버튼은 제목 아래 줄에 있다',
              mh['actions'] and inside(mh['actions'], mh['topbar'])
              and mh['actions']['y'] >= mh['title']['bottom'] - 0.5,
              (mh['actions'], mh['title']))
        check('390에서도 잠금 말풍선은 문구별 2.8/3.0초 주기', mh['anim'][:2] in (['toriBubble', '2.8s'], ['toriBubble', '3s'])
              and mh['anim'][2] == 'infinite', mh['anim'])
        check('390 왼쪽 토리 사진이 커졌다(52px급)',
              mh['avatar'] and 50 <= mh['avatar']['w'] <= 60, mh['avatar'])
        check('390 헤더에서도 토리 입이 움직이는 프레임이 준비돼 있다',
              bool(mh['headTalk']) and mh['headTalk']['src'].endswith('tori-avatar-talk.jpg')
              and mh['headTalk']['anim'] == 'toriTalk', mh['headTalk'])
        mstale = p9.evaluate("""() => {
            const el = document.querySelector('.tori-bubble.is-header');
            const old = el.textContent; let worst = null, tallest = null;
            const acts = document.querySelector('.top-actions').getBoundingClientRect();
            TT.bubble.pool().forEach(function (t) {
                el.textContent = t;
                const r = el.getBoundingClientRect();
                const row = { t: t, w: Math.round(r.width), right: Math.round(r.right),
                              bottom: Math.round(r.bottom), lines: Math.round(r.height),
                              clip: el.scrollWidth > el.clientWidth + 1 };
                if (!worst || row.right > worst.right) worst = row;
                if (!tallest || row.bottom > tallest.bottom) tallest = row;
            });
            el.textContent = old;
            return { worst: worst, tallest: tallest, acts: Math.round(acts.y), pool: TT.bubble.pool(),
                     weather: TT.bubble.weather(), win: innerWidth,
                     scrollW: document.documentElement.scrollWidth };
        }""")
        check('390에서 가장 긴 문구도 잘리지 않고 화면 안에 끝난다',
              mstale['worst'] and not mstale['worst']['clip']
              and mstale['worst']['right'] <= mstale['win'] and mstale['scrollW'] <= mstale['win'] + 1, mstale['worst'])
        check('390 긴 대사는 말풍선 안에서 두 줄로 접히고 버튼 줄을 덮지 않는다',
              mstale['tallest'] and mstale['tallest']['lines'] <= 42
              and mstale['tallest']['bottom'] <= mstale['acts'] + 0.5,
              (mstale['tallest'], mstale['acts']))
        check('지난 날짜(market.json weather_date)의 날씨는 “오늘” 말풍선에 넣지 않는다',
              mstale['weather'] == '' and '오늘 광교 눈 · 길 조심!' not in mstale['pool'], mstale['weather'])
        c7.close()

        # reduced motion — 움직임·화살표를 멈춘다
        c8 = browser.new_context(viewport={'width': 390, 'height': 844}, reduced_motion='reduce')
        p10 = c8.new_page()
        collect_errors(p10, errs)
        p10.goto(harness.ORIGIN + '/index.html', wait_until='load')
        p10.wait_for_timeout(500)
        rm = p10.evaluate("""() => ({ arrow: getComputedStyle(document.querySelector('.lock-bg-arrows')).display,
            ring: getComputedStyle(document.querySelector('.lock-logo')).animationName,
            bubble: getComputedStyle(document.querySelector('.tori-bubble.is-lock')).animationName,
            opacity: getComputedStyle(document.querySelector('.tori-bubble.is-lock')).opacity,
            talk: getComputedStyle(document.querySelector('.lock-logo .tori-talk')).animationName,
            talkOp: getComputedStyle(document.querySelector('.lock-logo .tori-talk')).opacity })""")
        check('prefers-reduced-motion: 화살표·둥실·말풍선 애니메이션 정지',
              rm['arrow'] == 'none' and rm['ring'] == 'none' and rm['bubble'] == 'none', rm)
        check('prefers-reduced-motion: 입 모양 전환도 멈추고 기본 사진으로 둔다',
              rm['talk'] == 'none' and rm['talkOp'] == '0', rm)
        check('reduced motion에서도 말풍선 문구는 보인다', rm['opacity'] == '1', rm['opacity'])
        unlock(p10)
        p10.wait_for_timeout(900)
        rmh = p10.evaluate("""() => ({ vis: getComputedStyle(document.querySelector('.tori-bubble.is-header')).opacity,
            text: document.querySelector('.tori-bubble.is-header').textContent,
            talk: getComputedStyle(document.querySelector('.brand-ring .tori-talk')).opacity })""")
        check('reduced motion에서도 헤더 말풍선 문구는 보인다(움직임 없이)',
              rmh['vis'] == '1' and rmh['text'] and rmh['text'] != LOCK_TEXT and rmh['talk'] == '0', rmh)
        t_a = p10.evaluate("() => TT.bubble.current()")
        p10.wait_for_timeout(8300)
        t_b = p10.evaluate("() => TT.bubble.current()")
        check('reduced motion에서도 8초마다 문구는 바뀐다(타이머)', t_a != t_b, (t_a, t_b))
        c8.close()


        # ---------------------------------------------------------------- 12c. 헤더 배치 · 메인으로 버튼
        print('\n[12c] 헤더 토리 사진 내리기·가운데 정렬 · 어디서든 메인 첫 화면으로')

        HDRBOX = """() => {
            const bx = (s) => { const e = document.querySelector(s); if (!e) return null;
                const r = e.getBoundingClientRect();
                return {x: r.x, y: r.y, w: r.width, h: r.height, right: r.right, bottom: r.bottom}; };
            const bub = document.querySelector('.tori-bubble.is-header');
            const txt = bub.querySelector('.tb-txt');
            const old = txt.textContent;
            let worst = null, over = 0;
            TT.bubble.pool().forEach(function (t) {
                txt.textContent = t;
                const r = bub.getBoundingClientRect();
                if (!worst || r.right > worst.right) worst = {t: t, right: r.right, w: r.width};
                if (r.right > document.querySelector('.brand-text').getBoundingClientRect().x + 0.5) over++;
            });
            txt.textContent = old;
            return { topbar: bx('.topbar'), inner: bx('.topbar-inner'), avatar: bx('.brand-left'),
                     ring: bx('.brand-ring'), title: bx('.brand-text'), bubble: bx('.tori-bubble.is-header'),
                     actions: bx('.top-actions'), worst: worst, over: over,
                     scrollW: document.documentElement.scrollWidth, win: [innerWidth, innerHeight] };
        }"""

        def header_checks(st, tag):
            av, ti, bub = st['avatar'], st['title'], st['bubble']
            check(tag + ' 토리 사진이 헤더 꼭대기에 붙지 않는다(위 여백 14px 이상)', av['y'] >= 14, round(av['y'], 1))
            check(tag + ' 사진과 제목이 같은 줄에서 나란히', ti['y'] < av['bottom'] and ti['x'] >= av['right'],
                  (ti, av))
            avc, tic = av['y'] + av['h'] / 2, ti['y'] + ti['h'] / 2
            check(tag + ' 사진이 제목과 세로 가운데에 맞춰진다(±6px)', abs(avc - tic) <= 6, (round(avc, 1), round(tic, 1)))
            check(tag + ' 사진 위·아래로 헤더 여백이 남는다(사진이 헤더 밖으로 안 나감)',
                  av['y'] >= 14 and 8 <= st['topbar']['bottom'] - av['bottom'], (av, st['topbar']))
            check(tag + ' 말풍선이 제목을 덮지 않는다(모든 멘트)', st['over'] == 0, st['worst'])
            check(tag + ' 말풍선이 사진 바로 옆·헤더 안에 있다',
                  inside(bub, st['topbar']) and bub['x'] >= av['right'] - 0.5, (bub, av, st['topbar']))
            check(tag + ' 가로 넘침 없음', st['scrollW'] <= st['win'][0] + 1, (st['scrollW'], st['win']))

        FAB = """() => { const el = document.querySelector('#home-fab'); if (!el) return null;
            const cs = getComputedStyle(el); const r = el.getBoundingClientRect();
            return { cls: el.className, op: parseFloat(cs.opacity), pe: cs.pointerEvents, z: cs.zIndex,
                     aria: el.getAttribute('aria-hidden'), tab: el.tabIndex, txt: el.innerText.replace(/\\s+/g, ' ').trim(),
                     label: el.getAttribute('aria-label'), box: [r.x, r.y, r.width, r.height],
                     right: r.right, bottom: r.bottom, win: [innerWidth, innerHeight] }; }"""

        def fab_on(v):
            return v and 'is-on' in v['cls'] and v['op'] > .8 and v['pe'] == 'auto' and v['aria'] == 'false'

        def fab_off(v):
            return v and 'is-on' not in v['cls'] and v['op'] <= 0.02 and v['pe'] == 'none' and v['aria'] == 'true'

        # --- 모바일 390 ---
        cm = new_context(browser, mobile=True)
        m = cm.new_page()
        collect_errors(m, errs)
        m.goto(harness.ORIGIN + '/index.html', wait_until='load')
        m.wait_for_timeout(900)
        lock_fab = m.evaluate(FAB)
        check('잠금 화면에서는 “메인으로” 버튼이 보이지 않는다',
              m.evaluate("() => getComputedStyle(document.querySelector('#home-fab')).display") == 'none', lock_fab)
        unlock(m)
        m.wait_for_timeout(1100)
        mh = m.evaluate(HDRBOX)
        header_checks(mh, '390')
        check('390 제목은 누를 수 있는 버튼이다(메인으로)',
              m.evaluate("() => { const e = document.querySelector('.brand-text'); return [e.tagName, e.dataset.act]; }") == ['BUTTON', 'go-home'],
              m.evaluate("() => document.querySelector('.brand-text').tagName"))
        f0 = m.evaluate(FAB)
        check('390 메인 첫 화면에서는 버튼이 숨는다', fab_off(f0) and f0['tab'] == -1, f0)
        check('390 버튼은 화면 오른쪽 아래 안쪽에 놓인다',
              f0['box'][0] > f0['win'][0] * 0.6 and f0['right'] <= f0['win'][0] and f0['bottom'] <= f0['win'][1],
              (f0['box'], f0['win']))
        m.evaluate("() => window.scrollTo(0, 900)")
        m.wait_for_timeout(500)
        f1 = m.evaluate(FAB)
        check('390 스크롤을 내리면 “↑ 맨 위로”가 또렷해진다',
              fab_on(f1) and '맨 위로' in f1['txt'] and f1['label'] == '맨 위로', f1)
        m.screenshot(path=os.path.join(OUT, 'home-fab-mobile-scrolled.png'))
        m.click('#home-fab')
        m.wait_for_timeout(600)
        f2 = m.evaluate(FAB)
        check('390 “맨 위로”를 누르면 맨 위로 가고 버튼은 다시 숨는다',
              m.evaluate("() => window.scrollY") == 0 and fab_off(f2), (m.evaluate("() => window.scrollY"), f2))

        m.evaluate("() => { TT.setDate('2026-11-20'); window.scrollTo(0, 300); }")
        m.wait_for_timeout(500)
        f3 = m.evaluate(FAB)
        check('390 다른 날짜를 보면 “🏠 메인으로”가 뜬다', fab_on(f3) and '메인으로' in f3['txt'], f3)
        m.click('#home-fab')
        m.wait_for_timeout(700)
        home1 = m.evaluate("""() => ({date: TT.state.ui.date, month: TT.state.ui.month, y: window.scrollY,
            fab: document.querySelector('#home-fab').className,
            open: TT.cal.openDate(),
            hour: new Date().getHours(),
            tab: TT.state.ui.tab, hdr: document.querySelector('#date-input').value})""")
        CHECK_TAB = 'scenario' if 7 <= home1['hour'] < 12 else 'journal'
        check('390 버튼 한 번으로 오늘(최근 개장일) 날짜·맨 위·시간대 첫 탭으로 돌아온다',
              home1['date'] == home1['open'] and home1['hdr'] == home1['open'] and home1['y'] == 0
              and home1['tab'] == CHECK_TAB and 'is-on' not in home1['fab'], home1)

        # 모달이 열렸을 때 — 모바일은 모달을 가리지 않게 숨는다
        m.evaluate("() => { TT.setDate('2026-12-02'); }")
        m.wait_for_timeout(300)
        m.click('#btn-settings')
        m.wait_for_timeout(500)
        fm = m.evaluate(FAB)
        sheet = m.evaluate("""() => { const e = document.querySelector('#settings .sheet');
            const r = e.getBoundingClientRect(); return {x: r.x, y: r.y, right: r.right, bottom: r.bottom}; }""")
        covered = (fm['right'] > sheet['x'] and fm['box'][0] < sheet['right']
                   and fm['bottom'] > sheet['y'] and fm['box'][1] < sheet['bottom'])
        check('390 모달이 열리면 버튼이 모달을 가리지 않는다(숨는다)', not fab_on(fm), (fm, sheet))
        m.click('#settings .s-close')
        m.wait_for_timeout(400)
        m.evaluate("() => window.scrollTo(0, 500)")
        m.wait_for_timeout(300)
        m.click('.brand-text')
        m.wait_for_timeout(700)
        hm = m.evaluate("""() => ({date: TT.state.ui.date, y: window.scrollY,
            open: TT.cal.openDate(),
            settings: document.querySelector('#settings').hidden, ov: document.body.style.overflow,
            fab: document.querySelector('#home-fab').className})""")
        check('390 제목을 누르면 오늘(최근 개장일) 날짜·맨 위로 돌아온다',
              hm['date'] == hm['open'] and hm['y'] == 0 and hm['settings'] and hm['ov'] == '', hm)

        # 모달 안(설정)에서 날짜가 달라진 채 닫으면 버튼이 남아 있다
        m.evaluate("() => { TT.setDate('2026-11-20'); }")
        m.wait_for_timeout(400)
        fm2 = m.evaluate(FAB)
        check('390 어제 기록을 보는 동안에는 “메인으로”가 계속 보인다', fab_on(fm2) and '메인으로' in fm2['txt'], fm2)
        cm.close()

        # --- 데스크톱 1440 ---
        cd = browser.new_context(viewport={'width': 1440, 'height': 900})
        d = cd.new_page()
        collect_errors(d, errs)
        d.goto(harness.ORIGIN + '/index.html', wait_until='load')
        d.wait_for_timeout(700)
        unlock(d)
        d.wait_for_timeout(1000)
        dh = d.evaluate(HDRBOX)
        header_checks(dh, '1440')
        d0 = d.evaluate(FAB)
        check('1440 메인 첫 화면에서는 버튼이 숨는다', fab_off(d0), d0)
        d.evaluate("() => window.scrollTo(0, 800)")
        d.wait_for_timeout(500)
        d1 = d.evaluate(FAB)
        check('1440 스크롤을 내리면 “맨 위로”가 뜬다', fab_on(d1) and '맨 위로' in d1['txt'], d1)
        d.click('#home-fab')
        d.wait_for_timeout(800)
        check('1440 맨 위로 복귀', d.evaluate("() => window.scrollY") == 0 and fab_off(d.evaluate(FAB)))
        d.click('#btn-settings')
        d.wait_for_timeout(500)
        try:
            d.wait_for_function("() => parseFloat(getComputedStyle(document.querySelector('#home-fab')).opacity) > 0.99", timeout=1500)
        except Exception:
            pass
        d2 = d.evaluate(FAB)
        dsheet = d.evaluate("""() => { const e = document.querySelector('#settings .sheet');
            const r = e.getBoundingClientRect(); return {x: r.x, y: r.y, right: r.right, bottom: r.bottom}; }""")
        dcovered = (d2['right'] > dsheet['x'] and d2['box'][0] < dsheet['right']
                    and d2['bottom'] > dsheet['y'] and d2['box'][1] < dsheet['bottom'])
        check('1440 모달이 열리면 버튼이 보이고 모달 카드는 가리지 않는다',
              fab_on(d2) and not dcovered and int(d2['z']) > 70, (d2, dsheet))
        d.click('#home-fab')
        d.wait_for_timeout(700)
        dh2 = d.evaluate("""() => ({date: TT.state.ui.date, y: window.scrollY, s: document.querySelector('#settings').hidden,
            open: TT.cal.openDate(),
            ov: document.body.style.overflow, fab: document.querySelector('#home-fab').className})""")
        check('1440 모달을 보다가 버튼 한 번이면 모달이 닫히고 오늘(최근 개장일) 첫 화면으로',
              dh2['date'] == dh2['open'] and dh2['y'] == 0 and dh2['s'] and dh2['ov'] == '' and 'is-on' not in dh2['fab'], dh2)
        d.evaluate("() => { TT.setDate('2026-11-20'); window.scrollTo(0, 400); }")
        d.wait_for_timeout(400)
        d.click('.brand-text')
        d.wait_for_timeout(700)
        dh3 = d.evaluate("() => ({date: TT.state.ui.date, y: window.scrollY, d: document.querySelector('#date-input').value, open: TT.cal.openDate()})")
        check('1440 제목을 눌러도 오늘(최근 개장일) 첫 화면으로', dh3['date'] == dh3['open'] and dh3['d'] == dh3['open'] and dh3['y'] == 0, dh3)
        cd.close()

        # ---------------------------------------------------------------- 12d. 모바일 KPI 3열 · 기록 일수 리더
        print('\n[12d] 모바일 KPI 3열 한 줄(기록 일수·매매일지·승률) ·  기록 일수 시나리오/일지 리더')
        ck = new_context(browser, mobile=True)
        kp = ck.new_page()
        collect_errors(kp, errs)
        kp.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(kp)
        kp.wait_for_timeout(900)
        kp.evaluate(READER_SEED)
        kp.wait_for_timeout(350)
        k = kp.evaluate("""() => {
            const pick = (s) => Array.from(document.querySelectorAll(s));
            const boxes = pick('#kpis .kpi').map(c => { const b = c.getBoundingClientRect(); return {cls: c.className, x: b.x, y: b.y, w: b.width, h: b.height}; });
            const three = pick('#kpis .kpi-days, #kpis .kpi-month, #kpis .kpi-rate').map(c => {
                const cb = c.getBoundingClientRect();
                const lab = c.querySelector('.kpi-label'), val = c.querySelector('.kpi-value');
                const lb = lab.getBoundingClientRect(), vb = val.getBoundingClientRect();
                return {y: cb.y, oy: c.offsetTop, x: cb.x, w: cb.width, right: cb.right, left: cb.left,
                        labW: lb.width, labH: lb.height, labIn: lb.left >= cb.left - 0.5 && lb.right <= cb.right + 0.5,
                        valW: vb.width, valH: vb.height, valIn: vb.left >= cb.left - 0.5 && vb.right <= cb.right + 0.5,
                        labTxt: lab.textContent.trim(), valTxt: val.textContent.trim()};
            });
            const chips = pick('#kpis .kpi-days .kf-chip').map(c => { const b = c.getBoundingClientRect();
                const cb = document.querySelector('#kpis .kpi-days').getBoundingClientRect();
                return {l: b.left, r: b.right, w: b.width, inCard: b.left >= cb.left - 0.5 && b.right <= cb.right + 0.5, txt: c.textContent.trim()}; });
            return {boxes, three, chips, docW: document.documentElement.scrollWidth, win: innerWidth};
        }""")
        th = k['three']
        check('390px — KPI는 기록 일수·12월 매매일지·승률 세 장만',
              len(k['boxes']) == 3 and sorted(b['cls'].split()[-1] for b in k['boxes']) == ['kpi-days', 'kpi-month', 'kpi-rate'],
              [b['cls'] for b in k['boxes']])
        check('390px — 순서가 기록 일수 → 매매일지 → 승률',
              len(th) == 3 and th[0]['labTxt'].startswith('기록 일수') and th[1]['labTxt'].startswith('12월 매매일지')
              and th[2]['labTxt'].startswith('승률') and th[0]['x'] < th[1]['x'] < th[2]['x'],
              [(c['labTxt'], round(c['x'])) for c in th])
        check('390px — 세 카드가 같은 y(한 줄 3열)',
              len(th) == 3 and len({c['oy'] for c in th}) == 1, [(c['labTxt'], c['oy'], round(c['w'])) for c in th])
        check('390px — 세 카드 폭이 같다(3열 균등)', max(c['w'] for c in th) - min(c['w'] for c in th) <= 1.5,
              [round(c['w']) for c in th])
        check('390px — 카드 라벨·숫자가 잘리지 않고 한 줄',
              all(c['labIn'] and c['valIn'] and c['labH'] < 20 and c['valH'] < 34 for c in th),
              [(c['labTxt'], round(c['labH'], 1), round(c['valH'], 1)) for c in th])
        check('390px — 기록 일수 카드의 시나리오·일지 칩이 카드 안에 들어온다',
              len(k['chips']) == 2 and all(c['inCard'] and c['w'] > 0 for c in k['chips']), k['chips'])
        check('390px — 가로 넘침 없음(스크롤폭 = 화면폭)', k['docW'] <= k['win'] + 1, (k['docW'], k['win']))
        kp.screenshot(path=os.path.join(SHOTS_DIR, 'kpi-3col-mobile.png'), clip=kp.evaluate("""() => {
            const a = document.querySelector('#kpis').getBoundingClientRect();
            return {x: 0, y: Math.max(0, a.y - 6), width: innerWidth, height: Math.min(a.height + 12, innerHeight)}; }"""))

        # --- 시장뷰 코스피·코스닥·선물지수도 한 줄 3열 (지수·등락률·기준 시각이 칸 안에)
        kp.evaluate("""() => { const e = TT.entryOf(TT.state.ui.date);
            e.scenario.kospi = { value: '5,241.55', pct: -5.01, trend: 'down', asOf: '12/04 장 마감', status: 'CLOSE' };
            e.scenario.kosdaq = { value: '732.20', pct: -3.87, trend: 'down', asOf: '12/04 장 마감', status: 'CLOSE' };
            e.scenario.futures = { value: '830.80', pct: 0, trend: 'flat', asOf: '12/04 장 마감', status: 'CLOSE' };
            TT.renderAll(); window.scrollTo(0, 0); }""")
        kp.wait_for_timeout(400)
        mkv = kp.evaluate("""() => { const cards = [...document.querySelectorAll('.mf-grid .mcard')].map(c => {
            const b = c.getBoundingClientRect();
            const inp = c.querySelector('.mc-input'), pct = c.querySelector('.mc-pct'), nm = c.querySelector('.mc-name'), ft = c.querySelector('.mc-foot');
            const ib = inp.getBoundingClientRect(), pb = pct.getBoundingClientRect(), nb = nm.getBoundingClientRect(), fb = ft.getBoundingClientRect();
            return { key: c.dataset.key, x: b.x, y: b.y, w: b.width, right: b.right,
              inpIn: ib.left >= b.left - 0.5 && ib.right <= b.right + 0.5, inpSW: inp.scrollWidth, inpCW: inp.clientWidth,
              pctIn: pb.left >= b.left - 0.5 && pb.right <= b.right + 0.5, pctH: Math.round(pb.height),
              nameOverlap: nb.right > pb.left + 0.5, footIn: fb.left >= b.left - 0.5 && fb.right <= b.right + 0.5,
              footSW: ft.scrollWidth, footCW: ft.clientWidth, val: inp.value };
          });
          return { cards, win: innerWidth, docW: document.documentElement.scrollWidth }; }""")
        mc2 = mkv['cards']
        check('390px — 시장뷰 코스피·코스닥·선물지수가 세로로 쌓이지 않고 한 줄 3열',
              len(mc2) == 3 and len({round(c['y']) for c in mc2}) == 1 and max(c['w'] for c in mc2) - min(c['w'] for c in mc2) <= 1.5,
              [(c['key'], round(c['x']), round(c['y']), round(c['w'])) for c in mc2])
        check('390px — 지수 숫자·등락률·기준 시각이 칸 안에 들어간다(겹침 없음)',
              all(c['inpIn'] and c['pctIn'] and c['footIn'] and not c['nameOverlap']
                  and c['pctH'] >= 12 and c['inpSW'] <= c['inpCW'] + 1 for c in mc2), mkv)
        check('390px — 시장뷰도 가로 넘침 없음', mkv['docW'] <= mkv['win'] + 1, (mkv['docW'], mkv['win']))
        check('390px — 지수 값이 실제로 보인다', [c['val'] for c in mc2] == ['5,241.55', '732.20', '830.80'], [c['val'] for c in mc2])
        kp.screenshot(path=os.path.join(SHOTS_DIR, 'datebar-3btn-mobile.png'))
        check('datebar-3btn-mobile.png 저장(날짜 바 3버튼 + KPI 3열 + 시장뷰 3열)',
              os.path.exists(os.path.join(SHOTS_DIR, 'datebar-3btn-mobile.png')))

        chip = kp.evaluate("""() => [...document.querySelectorAll('.kf-chip')].map(e => ({txt: e.textContent.trim(), act: e.dataset.act,
            h: e.getBoundingClientRect().height, cur: getComputedStyle(e).cursor}))""")
        st = kp.evaluate("() => TT.monthStats('2026-12')")
        check('기록 일수 카드의 🌅 시나리오 · 🌆 일지가 눌러지는 칩',
              len(chip) == 2 and chip[0]['act'] == 'open-scenario-reader' and chip[1]['act'] == 'open-journal-reader'
              and all(c['cur'] == 'pointer' and c['h'] >= 20 for c in chip), chip)
        check('칩 숫자 = 그 달 시나리오·일지 기록 일수',
              str(st['scDays']) in chip[0]['txt'] and str(st['jDays']) in chip[1]['txt'], (chip, st['scDays'], st['jDays']))

        # --- 시나리오 리더: 시나리오 내용만 · 좌우 순차 넘김
        kp.click('[data-act="open-scenario-reader"]')
        kp.wait_for_timeout(400)
        r1 = kp.evaluate("""() => ({open: !document.querySelector('#reader').hidden,
            title: document.querySelector('#reader-title').textContent,
            body: document.querySelector('#reader-sheet').innerText,
            pos: document.querySelector('#reader-pos').textContent,
            dates: [...document.querySelectorAll('#reader-dates .rd-chip')].map(c => c.dataset.date),
            prev: document.querySelector('#reader-prev').disabled, next: document.querySelector('#reader-next').disabled})""")
        check('시나리오 칩 → 시나리오 리더가 열린다', r1['open'] and '시나리오' in r1['title'], r1['title'])
        check('첫 화면에 그 달 시나리오 내용(메모·관심종목·매매원칙)',
              '12/02 시나리오 메모' in r1['body'] and '오늘의 관심종목' in r1['body'] and '매매원칙' in r1['body'], r1['body'][:80])
        check('시나리오 리더에는 일지 내용이 섞이지 않는다',
              '매매복기' not in r1['body'] and '공부방' not in r1['body'], r1['body'][:80])
        check('날짜 칩 목록 · 위치 표시', len(r1['dates']) == 3 and r1['pos'].startswith('2 / 3'), (r1['dates'], r1['pos']))
        kp.click('[data-act="reader-next"]')
        kp.wait_for_timeout(300)
        check('› 버튼 → 다음 날짜로', kp.inner_text('#reader-pos').startswith('3 / 3')
              and kp.evaluate("() => document.querySelector('#reader-next').disabled"), kp.inner_text('#reader-pos'))
        kp.keyboard.press('ArrowLeft')
        kp.wait_for_timeout(300)
        check('← 키 → 이전 날짜로', kp.inner_text('#reader-pos').startswith('2 / 3'), kp.inner_text('#reader-pos'))
        kp.click('#reader-dates .rd-chip[data-date="2026-12-01"]')
        kp.wait_for_timeout(300)
        s1 = kp.inner_text('#reader-sheet')
        check('날짜 칩으로 12/01 바로 점프 — 그날 시나리오만',
              kp.inner_text('#reader-pos').startswith('1 / 3') and '12/01 시나리오 메모' in s1 and '삼성전자' in s1
              and '침착하게' in s1 and '5,300.12' in s1, s1[:80])
        check('12/01 시나리오 리더에 12/02 복기가 없다', '12/02 매매복기' not in s1)

        def reader_swipe(pg, direction, dx=120):
            return pg.evaluate("""(dir) => {
                const sheet = document.querySelector('#reader-sheet');
                const b = sheet.getBoundingClientRect();
                const y0 = b.top + Math.min(120, b.height / 2);
                const x0 = dir === 'left' ? b.right - 30 : b.left + 30;
                const mk = (x) => new Touch({identifier: 11, target: sheet, clientX: x, clientY: y0, pageX: x, pageY: y0,
                                              screenX: x, screenY: y0, radiusX: 2, radiusY: 2, force: 1});
                const send = (type, touches, changed) => sheet.dispatchEvent(new TouchEvent(type, {
                    touches: touches, targetTouches: touches, changedTouches: changed, bubbles: true, cancelable: true}));
                const x1 = dir === 'left' ? x0 - 120 : x0 + 120;
                send('touchstart', [mk(x0)], [mk(x0)]);
                [0.4, 0.8, 1].forEach(t => send('touchmove', [mk(x0 + (x1 - x0) * t)], [mk(x0 + (x1 - x0) * t)]));
                send('touchend', [], [mk(x1)]);
                return true;
            }""", direction)

        reader_swipe(kp, 'left')
        kp.wait_for_timeout(350)
        check('모바일 스와이프(왼쪽) → 다음 날짜', kp.inner_text('#reader-pos').startswith('2 / 3'), kp.inner_text('#reader-pos'))
        reader_swipe(kp, 'right')
        kp.wait_for_timeout(350)
        check('모바일 스와이프(오른쪽) → 이전 날짜', kp.inner_text('#reader-pos').startswith('1 / 3'), kp.inner_text('#reader-pos'))
        kp.click('#reader-dates .rd-chip[data-date="2026-12-01"]')
        kp.wait_for_timeout(300)
        kp.screenshot(path=os.path.join(SHOTS_DIR, 'scenario-reader-modal.png'))
        kp.keyboard.press('Escape')
        kp.wait_for_timeout(300)
        check('Esc로 리더 닫힘 · 스크롤 잠금 해제',
              kp.evaluate("() => document.querySelector('#reader').hidden") and kp.evaluate("() => document.body.style.overflow") == '')

        # --- 일지 리더
        kp.click('[data-act="open-journal-reader"]')
        kp.wait_for_timeout(400)
        j1 = kp.evaluate("""() => ({title: document.querySelector('#reader-title').textContent,
            body: document.querySelector('#reader-sheet').innerText,
            pos: document.querySelector('#reader-pos').textContent,
            thumbs: document.querySelectorAll('#reader-sheet .ml-thumb').length})""")
        check('일지 칩 → 매매일지 리더가 열린다', '매매일지' in j1['title'], j1['title'])
        check('첫 화면에 그날 복기·공부방·Good/Bad-T·적중 여부',
              '12/02 매매복기 본문' in j1['body'] and '12/02 공부방 기준봉' in j1['body']
              and 'Good-T' in j1['body'] and '시나리오' in j1['body'] and j1['thumbs'] == 2, j1['body'][:100])
        check('적중 여부가 ❌로 보인다', '어김' in j1['body'], j1['body'][:80])
        kp.screenshot(path=os.path.join(SHOTS_DIR, 'journal-reader-modal.png'))
        kp.click('[data-act="reader-prev"]')
        kp.wait_for_timeout(300)
        check('‹ 버튼 → 이전 날짜(12/01) 일지', kp.inner_text('#reader-pos').startswith('1 / 3')
              and '12/01 복기 내용' in kp.inner_text('#reader-sheet') and '시나리오대로' in kp.inner_text('#reader-sheet'),
              kp.inner_text('#reader-pos'))
        check('일지 리더에 그날 시나리오 메모 본문은 없다', '12/01 시나리오 메모' not in kp.inner_text('#reader-sheet'))
        kp.click('[data-act="reader-goto"]')
        kp.wait_for_timeout(500)
        check('“이 날 화면으로” → 리더를 닫고 그 날짜 화면으로',
              kp.evaluate("() => document.querySelector('#reader').hidden") and kp.evaluate("() => TT.state.ui.date") == '2026-12-01',
              kp.evaluate("() => TT.state.ui.date"))

        # --- 1440도 같은 세 장이 한 줄
        kp.set_viewport_size({'width': 1440, 'height': 950})
        kp.evaluate("() => TT.renderAll()")
        kp.wait_for_timeout(400)
        desk = kp.evaluate("""() => { const c = [...document.querySelectorAll('#kpis .kpi')];
            return {n: c.length, y: [...new Set(c.map(e => e.offsetTop))], w: c.map(e => Math.round(e.getBoundingClientRect().width)),
                    order: c.map(e => e.querySelector('.kpi-label').textContent.trim())}; }""")
        check('1440px는 기록 일수·매매일지·승률 세 장이 한 줄(3열)',
              desk['n'] == 3 and len(desk['y']) == 1 and max(desk['w']) - min(desk['w']) <= 1.5, desk)
        ck.close()

        # --- 게스트(2027)에서도 같은 리더
        cgr = new_context(browser, mobile=True)
        cgr.route('**/guest/data.json*', lambda route: route.fulfill(
            status=200, headers={'content-type': 'application/json'}, body=json.dumps(GUEST_PAYLOAD, ensure_ascii=False)))
        cgr.route('**/guest/images/**', lambda route: route.fulfill(
            status=200, headers={'content-type': 'image/png'}, body=open(os.path.join(ASSETS, 'chart.png'), 'rb').read()))
        gr = cgr.new_page()
        collect_errors(gr, errs)
        gr.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(gr, '2027')
        gr.wait_for_timeout(1000)
        gr.evaluate("() => TT.setDate('2026-12-01')")
        gr.wait_for_timeout(300)
        gr.click('[data-act="open-scenario-reader"]')
        gr.wait_for_timeout(400)
        gs = gr.evaluate("""() => ({body: document.querySelector('#reader-sheet').innerText,
            pos: document.querySelector('#reader-pos').textContent,
            prev: document.querySelector('#reader-prev').disabled, next: document.querySelector('#reader-next').disabled})""")
        check('게스트도 시나리오 리더 — 발행된 시나리오 내용',
              '게스트 시나리오 메모' in gs['body'] and '삼성전자' in gs['body'], gs['body'][:80])
        check('게스트는 하루치뿐 — 위치 1/1, 좌우 버튼 비활성', gs['pos'].startswith('1 / 1') and gs['prev'] and gs['next'], gs['pos'])
        gr.keyboard.press('Escape')
        gr.click('[data-act="open-journal-reader"]')
        gr.wait_for_timeout(400)
        gj = gr.inner_text('#reader-sheet')
        check('게스트 일지 리더 — 복기·공부방·차트',
              '게스트 복기 내용' in gj and '게스트 공부방 기준봉 메모' in gj and 'Good-T' in gj, gj[:80])
        check('게스트 리더도 읽기 전용(입력칸 없음)',
              gr.evaluate("() => document.querySelectorAll('#reader textarea, #reader input').length") == 0)
        cgr.close()

        # ---------------------------------------------------------------- 13. 미리보기 스크린샷
        print('\n[13] 미리보기 스크린샷')
        pv = new_context(browser)
        p3 = pv.new_page()
        collect_errors(p3, errs)
        p3.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(p3)
        p3.wait_for_timeout(900)
        p3.evaluate("() => { TT.setDate('2026-12-02'); TT.setTab('scenario'); TT.renderAll(); }")
        p3.wait_for_timeout(300)
        p3.screenshot(path=os.path.join(OUT, 'preview-desktop-scenario.png'), full_page=True)
        p3.click('#tab-journal')
        p3.wait_for_timeout(200)
        add_image(p3, '#block-good [data-act="pick"]')
        p3.wait_for_timeout(600)
        add_image(p3, '#block-good [data-act="pick"]')
        p3.wait_for_timeout(600)
        add_image(p3, '#block-bad [data-act="pick"]')
        p3.wait_for_timeout(700)
        p3.evaluate("() => { document.querySelector('#block-good .t-mark').click(); }")
        p3.wait_for_timeout(300)
        p3.screenshot(path=os.path.join(OUT, 'preview-desktop-journal.png'), full_page=True)
        p3.click('[data-act="open-best"]')
        p3.wait_for_timeout(400)
        p3.screenshot(path=os.path.join(OUT, 'preview-gallery.png'))
        p3.click('[data-act="gallery-close"]')
        p3.click('#block-good .t-open')
        p3.wait_for_timeout(400)
        p3.screenshot(path=os.path.join(OUT, 'preview-viewer.png'))
        p3.keyboard.press('Escape')
        p3.click('#btn-settings')
        p3.wait_for_timeout(400)
        p3.screenshot(path=os.path.join(OUT, 'preview-settings.png'))
        p3.click('.sheet-head .s-close')
        p3.wait_for_timeout(200)
        p3.evaluate("() => { document.documentElement.setAttribute('data-theme', 'light'); }")
        p3.wait_for_timeout(300)
        p3.screenshot(path=os.path.join(OUT, 'preview-light.png'), full_page=True)
        p3.evaluate("() => { document.documentElement.setAttribute('data-theme', 'dark'); }")

        pv2 = new_context(browser, mobile=True)
        p4 = pv2.new_page()
        collect_errors(p4, errs)
        p4.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(p4)
        p4.wait_for_timeout(900)
        p4.evaluate("() => { TT.setDate('2026-12-02'); TT.setTab('scenario'); TT.renderAll(); }")
        p4.wait_for_timeout(300)
        p4.screenshot(path=os.path.join(OUT, 'preview-mobile-scenario.png'), full_page=True)
        p4.click('#tab-journal')
        p4.wait_for_timeout(200)
        add_image(p4, '#block-good [data-act="pick"]')
        p4.wait_for_timeout(600)
        add_image(p4, '#block-bad [data-act="pick"]')
        p4.wait_for_timeout(700)
        p4.screenshot(path=os.path.join(OUT, 'preview-mobile-journal.png'), full_page=True)
        hdr = p4.evaluate("() => { const r = document.querySelector('.top-actions').getBoundingClientRect(); return [Math.round(r.right), window.innerWidth]; }")
        check('모바일 상단 버튼이 화면 밖으로 나가지 않음', hdr[0] <= hdr[1] + 1, hdr)
        pv2.close()
        pv.close()
        ctx.close()

        # ---------------------------------------------------------------- 13b. 잠금 화면 — 첫 터치로 바로 입력 · 인사 표시 시간
        print('\n[13b] 잠금 화면 — 자물쇠를 누르기 전에 비밀번호 칸을 눌러도 즉시 입력 · 인사 2.8/2.8/3.0/2.8초')
        ACTIVE = "() => document.activeElement ? (document.activeElement.id || document.activeElement.tagName) : null"
        VALUE = "() => document.querySelector('#lock-input').value"

        # (1) 데스크톱 — 페이지를 연 직후 클릭만으로 포커스·타자
        lctx = browser.new_context(viewport={'width': 1280, 'height': 950})
        lpg = lctx.new_page()
        collect_errors(lpg, errs)
        lpg.goto(harness.ORIGIN + '/index.html', wait_until='load')
        lpg.wait_for_selector('#lock-input', state='visible')
        lpg.wait_for_timeout(800)
        check('데스크톱 — 첫 화면에서 비밀번호 칸을 저절로 잡아 두지 않는다(iOS 키보드 먹통 원인 제거)',
              lpg.evaluate(ACTIVE) != 'lock-input', lpg.evaluate(ACTIVE))
        dbox = lpg.query_selector('#lock-input').bounding_box()
        lpg.mouse.click(dbox['x'] + dbox['width'] / 2, dbox['y'] + dbox['height'] / 2)
        lpg.wait_for_timeout(150)
        check('데스크톱 — 첫 클릭으로 activeElement=#lock-input', lpg.evaluate(ACTIVE) == 'lock-input', lpg.evaluate(ACTIVE))
        lpg.keyboard.type('1119')
        check('데스크톱 — 클릭 직후 타자가 바로 들어간다', lpg.evaluate(VALUE) == '1119', lpg.evaluate(VALUE))
        lpg.keyboard.press('Enter')
        try:
            lpg.wait_for_function("() => !document.documentElement.hasAttribute('data-locked')", timeout=8000)
            unlocked_desktop = True
        except Exception:
            unlocked_desktop = False
        check('데스크톱 — 클릭·타자·Enter 만으로 잠금이 풀린다', unlocked_desktop)
        lctx.close()

        # (2) 모바일 390 터치 — 자물쇠 버튼 없이 입력칸을 탭만 해도 포커스
        mctx = new_context(browser, mobile=True)
        mpg = mctx.new_page()
        collect_errors(mpg, errs)
        mpg.goto(harness.ORIGIN + '/index.html', wait_until='load')
        mpg.wait_for_selector('#lock-input', state='visible')
        mpg.wait_for_timeout(800)
        check('390 — 첫 화면에서 비밀번호 칸이 미리 포커스되어 있지 않다', mpg.evaluate(ACTIVE) != 'lock-input', mpg.evaluate(ACTIVE))
        cover = mpg.evaluate("""() => { const i = document.querySelector('#lock-input'); const r = i.getBoundingClientRect();
            const top = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
            return { top: top ? (top.id || top.tagName) : null, pe: getComputedStyle(i).pointerEvents,
                     us: getComputedStyle(i).userSelect }; }""")
        check('390 — 입력칸 한가운데를 덮는 레이어가 없다', cover['top'] == 'lock-input' and cover['pe'] == 'auto', cover)
        mbox = mpg.query_selector('#lock-input').bounding_box()
        mcx, mcy = mbox['x'] + mbox['width'] / 2, mbox['y'] + mbox['height'] / 2
        mpg.touchscreen.tap(mcx, mcy)
        mpg.wait_for_timeout(200)
        check('390 — 자물쇠를 누르기 전 입력칸을 탭하면 바로 #lock-input 포커스',
              mpg.evaluate(ACTIVE) == 'lock-input', mpg.evaluate(ACTIVE))
        mpg.keyboard.type('1119')
        check('390 — 탭 직후 타자가 바로 들어간다', mpg.evaluate(VALUE) == '1119', mpg.evaluate(VALUE))
        mpg.touchscreen.tap(mbox['x'] + 15, mcy)   # 입력칸 왼쪽 테두리 안쪽을 다시 탭
        mpg.wait_for_timeout(150)
        check('390 — 입력칸 안쪽 여백을 다시 탭해도 계속 포커스 유지', mpg.evaluate(ACTIVE) == 'lock-input', mpg.evaluate(ACTIVE))
        # 카드 여백(입력칸·제목 밖)을 탭해도 입력칸으로 — iOS 히트테스트가 어긋나도 입력 가능
        mpg.evaluate("() => { const i = document.querySelector('#lock-input'); i.blur(); }")
        card = mpg.query_selector('.lock-card').bounding_box()
        mpg.touchscreen.tap(card['x'] + 6, card['y'] + card['height'] / 2)   # 카드 왼쪽 여백(입력칸 밖)
        mpg.wait_for_timeout(200)
        check('390 — 카드 여백을 탭해도 비밀번호 칸으로 포커스(안전망)', mpg.evaluate(ACTIVE) == 'lock-input', mpg.evaluate(ACTIVE))
        mpg.evaluate("() => { const i = document.querySelector('#lock-input'); i.value = ''; }")
        mpg.touchscreen.tap(mcx, mcy)
        mpg.wait_for_timeout(150)
        mpg.keyboard.type('1119')
        mpg.keyboard.press('Enter')
        try:
            mpg.wait_for_function("() => !document.documentElement.hasAttribute('data-locked')", timeout=8000)
            unlocked_mobile = True
        except Exception:
            unlocked_mobile = False
        check('390 — 입력칸 탭 → 타자 → Enter 만으로 잠금이 풀린다', unlocked_mobile)
        mctx.close()

        # (3) 인사 표시 시간 — 1번 2.8초 · 2번 2.8초 · 3번 3.0초 · 4번 2.8초
        gctx = browser.new_context(viewport={'width': 1440, 'height': 900})
        gpg = gctx.new_page()
        collect_errors(gpg, errs)
        gpg.goto(harness.ORIGIN + '/index.html', wait_until='load')
        gpg.wait_for_selector('#lock-input', state='visible')
        meta = gpg.evaluate("() => ({ ms: TT.lockGreetings.ms, list: TT.lockGreetings.list })")
        check('잠금 인사 표시 시간은 [2.8, 2.8, 3.0, 2.8초]', meta['ms'] == [2800, 2800, 3000, 2800], meta['ms'])
        check('잠금 인사 목록 4개(순서대로)', meta['list'] == list(LOCK_GREET_LINES), meta['list'])
        GREET = """(sec) => new Promise((resolve) => {
            const el = document.querySelector('.tori-bubble.is-lock');
            const txt = el && (el.querySelector('.tb-txt') || el);
            if (!txt) return resolve(null);
            const t0 = performance.now();
            const out = [{ ms: 0, t: txt.textContent.trim(), dur: getComputedStyle(el).animationDuration }];
            const mo = new MutationObserver(() => {
                out.push({ ms: Math.round(performance.now() - t0), t: txt.textContent.trim(),
                           dur: getComputedStyle(el).animationDuration });
            });
            mo.observe(txt, { childList: true, characterData: true, subtree: true });
            setTimeout(() => { mo.disconnect(); resolve({ changes: out }); }, sec * 1000);
        })"""
        gr = gpg.evaluate(GREET, 12.2)
        ch = (gr or {}).get('changes') or []
        gaps = [round((ch[i + 1]['ms'] - ch[i]['ms']) / 1000.0, 2) for i in range(len(ch) - 1)]
        order = [c['t'] for c in ch]
        check('잠금 인사는 12초 안에 네 문구를 순서대로 지나 첫 인사로 돌아온다',
              order[:5] == list(LOCK_GREET_LINES) + [LOCK_GREET_LINES[0]], order)
        want = {t: w for t, w in zip(meta['list'], meta['ms'])}
        bad = [(order[i], gaps[i], want.get(order[i], 0) / 1000.0) for i in range(len(gaps))
               if abs(gaps[i] - want.get(order[i], 0) / 1000.0) > 0.35]
        check('문구마다 제 시간(2.8/2.8/3.0/2.8초)만큼 머문다', not bad, bad or gaps)
        durs = [(order[i], ch[i]['dur']) for i in range(len(ch))]
        check('문구별 말풍선 animation-duration 도 그 문구의 시간을 따른다',
              all(abs(float(d.rstrip('s')) - want.get(t, 0) / 1000.0) < 0.01 for t, d in durs), durs)
        gctx.close()

        # ---------------------------------------------------------------- 13c. 주말·공휴일(휴장일) 제외 · 개장일 전용 이동
        print('\n[13c] 주말·공휴일(휴장일) 제외 — 개장일로만 열리고 이동한다')
        ct = new_context(browser)
        tp = ct.new_page()
        collect_errors(tp, errs)
        tp.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(tp)
        tp.wait_for_timeout(900)
        rules = tp.evaluate("""() => ({
            sun: TT.cal.latestTradingDay('2026-12-06'),
            xmas: TT.cal.latestTradingDay('2026-12-25'),
            eoy: TT.cal.latestTradingDay('2026-12-31'),
            constitution: TT.cal.latestTradingDay('2026-07-17'),
            seollal: TT.cal.latestTradingDay('2026-02-17'),
            seollal27: TT.cal.latestTradingDay('2027-02-09'),
            next: TT.cal.nextTradingDay('2026-12-24'),
            prev: TT.cal.prevTradingDay('2026-12-07'),
            fromFri: TT.cal.nextTradingDay('2026-12-04'),
            sat: TT.cal.isTradingDay('2026-12-05'),
            fri: TT.cal.isTradingDay('2026-12-04'),
            gaecheon: TT.cal.isTradingDay('2026-10-05'),
            chuseok: TT.cal.isTradingDay('2026-09-25'),
            election: TT.cal.isTradingDay('2026-06-03'),
            laborDay: TT.cal.isTradingDay('2026-05-01'),
            xmas27: TT.cal.isTradingDay('2027-12-27'),
            rule1231: TT.cal.isTradingDay('2028-12-31'),
            rule0101: TT.cal.isTradingDay('2028-01-01'),
            rule0501: TT.cal.isTradingDay('2028-05-01'),
            plain: TT.cal.isTradingDay('2028-05-02'),
            reasonSun: TT.cal.holidayReason('2026-12-06'),
            reasonXmas: TT.cal.holidayReason('2026-12-25')
        })""")
        check('일요일 2026-12-06 → 직전 개장일 2026-12-04(금)', rules['sun'] == '2026-12-04', rules['sun'])
        check('성탄절 2026-12-25 → 12-24(목)', rules['xmas'] == '2026-12-24', rules['xmas'])
        check('연말 휴장 2026-12-31 → 12-30(수)', rules['eoy'] == '2026-12-30', rules['eoy'])
        check('제헌절 2026-07-17(2026년부터 공휴일) → 7-16(목)', rules['constitution'] == '2026-07-16', rules['constitution'])
        check('설 연휴 2026-02-17 → 2-13(금)', rules['seollal'] == '2026-02-13', rules['seollal'])
        check('2027 설날 대체 2027-02-09 → 2-05(금)', rules['seollal27'] == '2027-02-05', rules['seollal27'])
        check('다음 개장일 — 12-24 → 12-28 (성탄절·주말 건너뜀)', rules['next'] == '2026-12-28', rules['next'])
        check('이전 개장일 — 12-07 → 12-04 (주말 건너뜀)', rules['prev'] == '2026-12-04', rules['prev'])
        check('금요일 다음은 월요일', rules['fromFri'] == '2026-12-07', rules['fromFri'])
        check('토요일은 휴장일', not rules['sat'] and rules['reasonSun'] == '주말', (rules['sat'], rules['reasonSun']))
        check('평일 개장일 12-04는 거래일', rules['fri'] is True)
        check('개천절 대체(10-05)·추석(09-25)·지방선거(06-03)·노동절(05-01) 휴장',
              not rules['gaecheon'] and not rules['chuseok'] and not rules['election'] and not rules['laborDay'],
              rules)
        check('성탄절 대체 2027-12-27 휴장', not rules['xmas27'])
        check('표에 없는 해도 1/1 · 5/1 · 12/31 은 휴장 규칙으로 처리',
              not rules['rule1231'] and not rules['rule0101'] and not rules['rule0501'] and rules['plain'], rules)

        # 처음 열리는 날짜 = 오늘 기준 가장 최근 개장일
        op = tp.evaluate("""() => ({date: TT.state.ui.date, open: TT.cal.openDate(), today: TT.todayKst(),
            trading: TT.cal.isTradingDay(TT.state.ui.date), input: document.querySelector('#date-input').value,
            sub: document.querySelector('#date-sub').textContent,
            todayTitle: document.querySelector('.datebar [data-act=\"today\"]').title})""")
        check('앱을 열면 오늘 기준 가장 최근 개장일이 선택돼 있다', op['date'] == op['open'] and op['trading'], op)
        check('날짜칸도 그 개장일', op['input'] == op['open'], op)
        if not tp.evaluate("() => TT.cal.isTradingDay(TT.todayKst())"):
            check('오늘이 휴장일이면 선택된 날짜에 “최근 개장일”로 알려 준다', '최근 개장일' in op['sub'], op['sub'])
            check('“오늘” 버튼 툴팁에 휴장일 · 최근 개장일 안내', '휴장일' in op['todayTitle']
              and op['open'].replace('-', '.') in op['todayTitle'], op['todayTitle'])

        # < > · 키보드 · 오늘
        def dnow():
            return tp.evaluate("() => TT.state.ui.date")
        tp.evaluate("() => TT.setDate('2026-12-07')")
        tp.click('.datebar [data-act=\"prev-day\"]')
        tp.wait_for_timeout(180)
        check('‹ 이전 날 — 월요일에서 주말을 건너 금요일(12-04)로', dnow() == '2026-12-04', dnow())
        tp.click('.datebar [data-act=\"next-day\"]')
        tp.wait_for_timeout(180)
        check('› 다음 날 — 금요일에서 주말 건너 월요일(12-07)로', dnow() == '2026-12-07', dnow())
        tp.evaluate("() => TT.setDate('2026-12-24')")
        tp.click('.datebar [data-act=\"next-day\"]')
        tp.wait_for_timeout(180)
        check('› 다음 날 — 성탄절·주말을 건너 12-28(월)로', dnow() == '2026-12-28', dnow())
        tp.evaluate("() => TT.setDate('2026-12-07')")
        tp.keyboard.press('ArrowLeft')
        tp.wait_for_timeout(180)
        check('← 키도 이전 개장일로', dnow() == '2026-12-04', dnow())
        tp.click('.datebar [data-act=\"today\"]')
        tp.wait_for_timeout(180)
        check('“오늘” 버튼은 오늘이 휴장일이면 최근 개장일로', dnow() == tp.evaluate("() => TT.cal.openDate()"), dnow())

        # 날짜 직접 선택 — 휴장일을 고르면 직전 개장일로
        tp.evaluate("""() => { const i = document.querySelector('#date-input');
            i.value = '2026-12-25'; i.dispatchEvent(new Event('change', {bubbles: true})); }""")
        tp.wait_for_timeout(250)
        pickd = tp.evaluate("""() => ({d: TT.state.ui.date, toast: (document.querySelector('#toast')||{}).textContent || ''})""")
        check('날짜칸에 휴장일(12-25)을 넣으면 직전 개장일(12-24)로 바뀐다', pickd['d'] == '2026-12-24', pickd)
        check('휴장일이라 이동했다고 알려 준다', '휴장일' in pickd['toast'] and '12.24' in pickd['toast'], pickd['toast'])

        # 달력 — 주말·공휴일 칸은 눌리지 않는다
        tp.evaluate("() => TT.setDate('2026-12-04')")
        tp.wait_for_timeout(250)
        cal = tp.evaluate("""() => {
            const cell = (ds) => document.querySelector('#calendar .cal-cell[data-date="' + ds + '"]');
            const offCell = (n) => Array.from(document.querySelectorAll('#calendar .cal-cell.off'))
                .find(function (c) { const lbl = c.getAttribute('aria-label') || ''; return lbl.indexOf('12월 ' + n + '일') >= 0; });
            const c5 = offCell(5), c6 = offCell(6), c25 = offCell(25), c31 = offCell(31);
            return { n5: !!c5, n6: !!c6, n25: !!c25, n31: !!c31,
                     dis5: c5 && c5.disabled, dis6: c6 && c6.disabled, dis25: c25 && c25.disabled, dis31: c31 && c31.disabled,
                     title25: c25 && c25.title, title6: c6 && c6.title,
                     text6: c6 && c6.innerText.replace(/\s+/g, ' '),
                     aria25: c25 && c25.getAttribute('aria-disabled'),
                     pick5: !!cell('2026-12-05'), pick4: !!cell('2026-12-04'), pick25: !!cell('2026-12-25'),
                     offN: document.querySelectorAll('#calendar .cal-cell.off').length,
                     legend: (document.querySelector('#calendar .cal-legend') || {}).innerText || '' };
        }""")
        check('달력에서 토·일 칸이 휴장일로 잠긴다', cal['n5'] and cal['n6'] and cal['dis5'] and cal['dis6'], cal)
        check('달력 휴장 칸 툴팁에 사유 — 12/06 “주말”, 12/25 “성탄절”',
              '휴장일' in (cal['title6'] or '') and '주말' in (cal['title6'] or '')
              and '휴장일' in (cal['title25'] or '') and '성탄절' in (cal['title25'] or ''), (cal['title6'], cal['title25']))
        check('달력 휴장 칸은 흐리게 “휴장”으로 보인다', '휴장' in (cal['text6'] or ''), cal['text6'])
        check('연말 휴장 12/31 도 잠긴다', cal['n31'] and cal['dis31'], cal)
        check('휴장 칸에는 날짜 선택 동작이 없다(disabled)', not cal['pick5'] and not cal['pick25'] and cal['aria25'] == 'true', cal)
        check('개장일 12/04 칸은 그대로 선택된다', cal['pick4'], cal)
        check('12월 휴장 칸 10개(주말 8 + 성탄절 + 연말)', cal['offN'] == 10, cal['offN'])
        check('달력 범례에 휴장일 표시', '휴장일' in (cal['legend'] or ''), cal['legend'])
        before = dnow()
        tp.evaluate("() => { const b = Array.from(document.querySelectorAll('#calendar .cal-cell.off'))[0]; b.click(); }")
        tp.wait_for_timeout(200)
        check('휴장 칸을 눌러도 날짜가 바뀌지 않는다', dnow() == before, (before, dnow()))

        # 게스트도 휴장일 칸은 잠긴다
        cg2 = new_context(browser, mobile=True)
        gq = cg2.new_page()
        collect_errors(gq, errs)
        gq.route('**/guest/data.json*', lambda route: route.fulfill(
            status=200, headers={'content-type': 'application/json'}, body=json.dumps(GUEST_PAYLOAD, ensure_ascii=False)))
        gq.route('**/guest/images/**', lambda route: route.fulfill(
            status=200, headers={'content-type': 'image/png'}, body=open(os.path.join(ASSETS, 'chart.png'), 'rb').read()))
        gq.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(gq, '2027')
        gq.wait_for_timeout(1100)
        gcal = gq.evaluate("""() => ({ mode: TT.state.mode, date: TT.state.ui.date, open: TT.cal.openDate(),
            off: document.querySelectorAll('#calendar .cal-cell.off').length,
            dis: Array.from(document.querySelectorAll('#calendar .cal-cell.off')).every(function (c) { return c.disabled; }),
            docW: document.documentElement.scrollWidth, win: innerWidth })""")
        check('게스트도 최근 개장일로 열린다', gcal['mode'] == 'guest' and gcal['date'] == gcal['open'], gcal)
        check('게스트 달력도 휴장일 칸이 모두 잠겨 있다', gcal['off'] >= 8 and gcal['dis'], gcal)
        check('390 달력이 가로로 넘치지 않는다', gcal['docW'] <= gcal['win'], gcal)
        gq.screenshot(path=os.path.join(SHOTS_DIR, 'trading-day-guest-390.png'))
        cg2.close()
        ct.close()

        # ---------------------------------------------------------------- 13b. 마케뷰 — 최신 지수 자동 반영 · 게스트 버튼 · 쨍한 숫자
        print('\n[13b] 마케뷰 최신 지수 · 게스트 버튼 · 숫자 색상')
        import copy as _cp
        _mk = json.load(open(os.path.join(harness.ROOT, 'market.json'), encoding='utf-8'))
        _mkv = [(_mk.get(k) or {}).get('value') for k in ('kospi', 'kosdaq', 'futures')]

        def guest_stale(newer=False):
            g = _cp.deepcopy(GUEST_PAYLOAD)
            sc = {
                'kospi': {'value': '5,518.27', 'pct': 3.17, 'trend': 'up', 'asOf': '12/03 장 마감', 'status': 'CLOSE'},
                'kosdaq': {'value': '756.13', 'pct': 3.27, 'trend': 'up', 'asOf': '12/03 장 마감', 'status': 'CLOSE'},
                'futures': {'value': '855.75', 'pct': 3.0, 'trend': 'up', 'asOf': '12/03 15:22 장중', 'status': 'OPEN'},
                'stamp': '12/03 15:42', 'at': '2026-12-03T15:42:46+09:00', 'source': 'naver',
                'us': {'note': '', 'issues': ['12/03 미국장 이슈'], 'up': [], 'down': [],
                       'indices': [{'name': '다우', 'value': '51,156.87', 'pct': -0.2}],
                       'asOf': '12/03 마감(미국)', 'edited': False},
                'watchlist': [], 'rules': [], 'memo': '',
            }
            if newer:
                sc.update({'stamp': '12/06 17:30', 'at': '2026-12-06T17:30:00+09:00'})
                for k, v in (('kospi', '5,999.99'), ('kosdaq', '799.99'), ('futures', '899.99')):
                    sc[k] = dict(sc[k], value=v)
            g['entries']['2026-12-04'] = {'demo': False, 'updatedAt': 1796484001097,
                                          'scenario': sc, 'journal': {}}
            return g

        MK_STATE = """() => {
            const q = (s) => document.querySelector(s);
            return { date: TT.state.ui.date, mode: TT.state.mode,
                vals: ['kospi','kosdaq','futures'].map(k => (q('.mcard[data-key="' + k + '"] input') || {}).value),
                feet: Array.from(document.querySelectorAll('.mc-foot')).map(e => e.innerText.trim()),
                stamp: (q('.mk-stamp') || {}).innerText || '',
                us: (q('.us-box') || {}).innerText ? q('.us-box').innerText.replace(/\\n/g, ' ') : '',
                btn: !!q('#btn-market'), btnShown: !!(q('#btn-market') || {}).offsetParent,
                btnCls: (q('#btn-market') || {}).className || '',
                btnTxt: (q('#btn-market') || {}).innerText || '' };
        }"""

        def open_guest(payload, route_market=None):
            ctx = new_context(browser, mobile=True)
            ctx.route('**/guest/data.json*', lambda r: r.fulfill(
                status=200, headers={'content-type': 'application/json'},
                body=json.dumps(payload, ensure_ascii=False)))
            ctx.route('**/guest/images/**', lambda r: r.fulfill(
                status=200, headers={'content-type': 'image/png'},
                body=open(os.path.join(ASSETS, 'chart.png'), 'rb').read()))
            if route_market:
                ctx.route('**/market.json*', route_market)
            pg = ctx.new_page()
            collect_errors(pg, errs)
            pg.goto(harness.ORIGIN + '/index.html', wait_until='load')
            unlock(pg, '2027')
            pg.wait_for_timeout(1300)
            return ctx, pg

        _cgm, _g0 = open_guest(guest_stale())
        _auto = _g0.evaluate(MK_STATE)
        info('게스트 12/04 마켓뷰: ' + str(_auto['vals']) + ' / ' + _auto['stamp'])
        check('게스트 — 12/04 엔트리에 12/03 값이 남아 있어도 market.json 최신 지수를 보여 준다',
              _auto['date'] == '2026-12-04' and _auto['vals'] == _mkv, (_auto['vals'], _mkv))
        check('게스트 — 지수 기준 시각도 12/04 장 마감',
              all('12/04' in x for x in _auto['feet']), _auto['feet'])
        check('게스트 — 나스닥 아침 소식도 market.json 최신(12/04 미국장)',
              '50,760.79' in _auto['us'] and '12/04' in _auto['us'] and '51,156.87' not in _auto['us'],
              _auto['us'][:160])
        check('게스트 화면에도 [📡 현재 지수 불러오기] 버튼이 보인다(admin-only 아님)',
              _auto['btn'] and _auto['btnShown'] and 'admin-only' not in _auto['btnCls'],
              (_auto['btnShown'], _auto['btnCls']))
        _g0.screenshot(path=os.path.join(SHOTS_DIR, 'market-auto-latest-guest-390.png'))

        # 버튼을 직접 눌러도(게스트) 값이 그대로 - 읽기 전용 새로고침
        _g0.evaluate("() => document.querySelector('#btn-market').click()")
        _g0.wait_for_timeout(1100)
        _after = _g0.evaluate(MK_STATE)
        check('게스트가 버튼을 눌러도 최신 지수 그대로 · 저장되지 않는다',
              _after['vals'] == _mkv and _after['mode'] == 'guest', (_after['vals'], _after['mode']))

        # 색상 — 어두운 화면에서 쨍한 레드/시안 블루(발광)
        _col = _g0.evaluate("""() => {
            const e = TT.entryOf(TT.state.ui.date).scenario;
            e.kospi = { value: '5,999.99', pct: 3.17, trend: 'up', asOf: '12/04 장 마감', status: 'CLOSE' };
            e.kosdaq = { value: '799.99', pct: -3.27, trend: 'down', asOf: '12/04 장 마감', status: 'CLOSE' };
            TT.renderAll();
            const cs = (sel) => getComputedStyle(document.querySelector(sel));
            const dark = { inpUp: cs('.mcard[data-key="kospi"] .mc-input').color,
                           pctUp: cs('.mcard[data-key="kospi"] .mc-pct').color,
                           pctUpBg: cs('.mcard[data-key="kospi"] .mc-pct').backgroundColor,
                           shadow: cs('.mcard[data-key="kospi"] .mc-input').textShadow,
                           inpDown: cs('.mcard[data-key="kosdaq"] .mc-input').color,
                           pctDown: cs('.mcard[data-key="kosdaq"] .mc-pct').color,
                           pctDownBg: cs('.mcard[data-key="kosdaq"] .mc-pct').backgroundColor };
            document.documentElement.dataset.theme = 'light';
            const light = { pctUpBg: cs('.mcard[data-key="kospi"] .mc-pct').backgroundColor,
                            pctUp: cs('.mcard[data-key="kospi"] .mc-pct').color,
                            inpUp: cs('.mcard[data-key="kospi"] .mc-input').color,
                            pctDownBg: cs('.mcard[data-key="kosdaq"] .mc-pct').backgroundColor };
            document.documentElement.dataset.theme = 'dark';
            TT.renderAll();
            return { dark, light };
        }""")
        _d = _col['dark']
        check('어두운 화면 숫자 — 상승 고채도 레드 #FF4355', _d['inpUp'] == 'rgb(255, 67, 85)', _d['inpUp'])
        check('어두운 화면 숫자 — 하락 시안 블루 #57C8FF', _d['inpDown'] == 'rgb(87, 200, 255)', _d['inpDown'])
        check('어두운 화면 등락률 — 상승 #FF4A5C + 붉은 발광',
              _d['pctUp'] == 'rgb(255, 74, 92)' and 'rgba(255, 44, 62' in _d['pctUpBg'], (_d['pctUp'], _d['pctUpBg']))
        check('어두운 화면 등락률 — 하락 #5CCAFF + 파란 발광',
              _d['pctDown'] == 'rgb(92, 202, 255)' and 'rgba(26, 150, 255' in _d['pctDownBg'], (_d['pctDown'], _d['pctDownBg']))
        check('숫자에 발광(text-shadow)이 걸린다', 'rgba(255, 67, 85' in _d['shadow'] or 'rgba(255,67,85' in _d['shadow'], _d['shadow'])
        check('라이트 화면에서도 또렷하다 — 흰 글씨 + 진한 빨강/파랑 배경',
              _col['light']['pctUp'] == 'rgb(255, 255, 255)' and _col['light']['pctUpBg'] == 'rgb(238, 22, 38)'
              and _col['light']['pctDownBg'] == 'rgb(10, 118, 240)', _col['light'])

        # 엔트리가 오히려 더 새로우면 그대로 둔다
        _cg3, _g3 = open_guest(guest_stale(newer=True))
        _keep = _g3.evaluate(MK_STATE)
        check('저장된 값(12/06 17:30)이 market.json 보다 새로우면 그대로 둔다',
              _keep['vals'] == ['5,999.99', '799.99', '899.99'], _keep['vals'])
        _cg3.close()

        # 탭으로 돌아오면 조용히 최신 market.json — 5분 폴링
        _live = {'doc': _cp.deepcopy(_mk)}
        _cgv, _gv = open_guest(guest_stale(), route_market=lambda r: r.fulfill(
            status=200, headers={'content-type': 'application/json'},
            body=json.dumps(_live['doc'], ensure_ascii=False)))
        _poll = _gv.evaluate("""() => ({ ms: TT.market.pollMs,
            mon: TT.market.liveWindow(new Date('2026-12-07T10:00:00+09:00').getTime()),
            sun: TT.market.liveWindow(new Date('2026-12-06T10:00:00+09:00').getTime()),
            early: TT.market.liveWindow(new Date('2026-12-07T07:00:00+09:00').getTime()),
            late: TT.market.liveWindow(new Date('2026-12-07T16:30:00+09:00').getTime()) })""")
        check('장중 자동 폴링은 5분 간격', _poll['ms'] == 300000, _poll)
        check('폴링 창은 평일 08:30~16:10 · 주말·새벽·밤은 쉼',
              _poll['mon'] and not _poll['sun'] and not _poll['early'] and not _poll['late'], _poll)
        _live['doc']['generated_at'] = '2026-12-04T16:05:00+09:00'
        _live['doc']['stamp'] = '12/04 16:05'
        _live['doc']['kospi'] = dict(_live['doc']['kospi'], value='5,250.00', change_pct=-4.85, as_of='12/04 장 마감')
        _gv.evaluate("() => document.dispatchEvent(new Event('visibilitychange'))")
        _gv.wait_for_timeout(1400)
        _vv = _gv.evaluate(MK_STATE)
        check('탭으로 돌아오면 market.json 을 조용히 다시 받아 최신 값으로',
              _vv['vals'][0] == '5,250.00' and '12/04' in _vv['stamp'], (_vv['vals'], _vv['stamp']))
        _cgv.close()
        _cgm.close()

        # 관리자 — 빈 지난 개장일에 지수를 깔아 “기록 있는 날”로 만들지 않는다 · 버튼은 보인다
        _cga = new_context(browser)
        _ga = _cga.new_page()
        collect_errors(_ga, errs)
        _ga.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(_ga, '1119')
        _ga.wait_for_timeout(1300)
        _adm = _ga.evaluate("""() => ({ date: TT.state.ui.date, mode: TT.state.mode,
            scDays: TT.monthStats('2026-12').scDays,
            kospi: TT.entryOf('2026-12-04').scenario.kospi.value,
            btnShown: !!(document.querySelector('#btn-market') || {}).offsetParent }) """)
        check('관리자 화면에도 [📡 현재 지수 불러오기] 버튼이 보인다', _adm['btnShown'], _adm)
        check('빈 지난 개장일에 지수를 채워 기록 일수로 세지 않는다',
              _adm['scDays'] == 0 and not _adm['kospi'], _adm)
        _pres = _ga.evaluate("""() => { const e = TT.entryOf('2026-12-04');
            e.scenario.kospi = { value: '5,518.27', pct: 3.17, trend: 'up', asOf: '12/03 장 마감', status: 'CLOSE' };
            e.scenario.stamp = '12/03 15:42'; e.scenario.at = '2026-12-03T15:42:46+09:00';
            e.updatedAt = 111;
            const ok = TT.market.syncLatest({ save: false });
            return { ok: ok, kospi: e.scenario.kospi.value, at: e.updatedAt }; }""")
        check('관리자 지수 자동 반영은 수정 시각(updatedAt)을 바꾸지 않는다(다른 기기 글을 가리지 않게)',
              _pres['ok'] and _pres['kospi'] == _mkv[0] and _pres['at'] == 111, _pres)
        _cga.close()

        browser.close()

    httpd.shutdown()

    print('\n[14] 콘솔 오류')
    js_errs = [e for e in errs if e[0] == 'pageerror']
    net_errs = [e for e in errs if e[0] == 'error']
    # 저장소에 아직 없는 파일(첫 동기화·이미지)을 조회할 때 나는 404는 정상 흐름이다.
    expected = [e for e in net_errs if 'Failed to load resource' in e[1] and '404' in e[1] and 'api.github.com' in (e[2] or '')]
    real = [e for e in net_errs if e not in expected]
    check('JS 예외 0건', not js_errs, js_errs[:6])
    check('콘솔 오류 0건 (신규 저장소 404 제외)', not real, real[:8])
    check('예상 밖 4xx 없음', len(expected) <= 40, len(expected))

    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n결과: %d / %d 통과' % (ok, len(RESULTS)))
    fails = [n for n, o, _ in RESULTS if not o]
    if fails:
        print('실패: ' + ', '.join(fails))
    return 0 if ok == len(RESULTS) else 1


if __name__ == '__main__':
    sys.exit(run())
