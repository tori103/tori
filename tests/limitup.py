#!/usr/bin/env python3
"""🔥 상한가 집계 탭(KPI·모달) · 차트별 체크 · 게스트 발행 · 인사 문구 테스트.

검사 항목
  · 잠금 인사 'Hi~ 어서와 난 토리야~❤️' (쉼표 없음) + 2.8초 순환(기본 → 새 문구 2개)
  · 헤더 말풍선 순환 목록에 새 문구 2개(게스트 맞이 포함) · 강아지 멘트는 잠금 3번째 인사와 같은 문구
  · 승률 옆 🔥 상한가 KPI 카드(이번 달 누적 건수) · 날짜 바 빠른 진입
  · 차트 카드·라이트박스에서 원클릭 체크/해제(+썸네일 🔥 뱃지, 스파크)
  · Best 10과 달리 개수 제한 없이 누적(12건)
  · 모아보기 모달 → 라이트박스 연속 넘김
  · 새로고침 후 유지 · 원격 병합(합집합·삭제 기억) · 월 페이로드 포함
  · 게스트(2027) 읽기 전용 열람 · build_guest.py 발행 결과에 limitUp 포함
  · 콘솔 오류 0건 · 스크린샷(limitup-desktop/mobile/modal)
"""
import base64
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from harness import serve, new_context, collect_errors, unlock, OUT, ASSETS, FakeGitHub
from playwright.sync_api import sync_playwright

RESULTS = []
HERE = harness.ROOT
SHOTS = os.path.join(os.path.dirname(HERE), 'shots')   # work/shots
LU1 = '여긴 우리 형이 매일의 성장을 기록하는 곳이야 🐾'   # 옛 게스트 문구 — 게스트 맞이 목록(헤더 풀)에서 빠져야 한다
LUN = '원칙을 지키려는 노력이 조용히 쌓이고 있는 곳이야 🐾'   # 잠금 화면 2번째 인사
LU2 = '내가 옆에서 기록해 주고 있어 🐶'   # 헤더 강아지 일상 멘트 — 잠금 3번째 인사와 같은 문구
LU2_OLD = '내가 옆에서 다 기록해 두고 있어 🐶'   # 헤더에서 걷어낸 옛 문구
LOCK2 = '내가 옆에서 기록해 주고 있어 🐶'   # 잠금 화면 3번째 인사
LOCK0 = 'Hi~ 어서와 난 토리야~❤️'


def check(name, ok, detail=''):
    RESULTS.append((name, bool(ok), detail))
    print(('  OK   ' if ok else '  FAIL ') + name + (' — ' + str(detail) if detail else ''))


def info(msg):
    print('  · ' + msg)


CHART_B64 = base64.b64encode(open(os.path.join(ASSETS, 'chart.png'), 'rb').read()).decode()
CHART_SRC = 'data:image/png;base64,' + CHART_B64


def seed_doc(days=12, remote=False):
    """2026-12-01 … 12-N 에 Good-T 차트 1장씩 있는 기록."""
    entries = {}
    for i in range(days):
        d = '2026-12-%02d' % (i + 1)
        im = {'id': 'img-%02d' % (i + 1), 'name': '상한가 후보 %02d' % (i + 1),
              'w': 640, 'h': 400, 'ts': 1764600000000 + i,
              'coach': '10:05 기준봉 돌파 진입 · +30% 익절'}
        if remote:
            im['remote'] = 'images/%s/img-%02d.png' % (d, i + 1)
        else:
            im['src'] = CHART_SRC
        entries[d] = {
            'updatedAt': 1764600000000 + i,
            'scenario': {'memo': '%s 상한가 시나리오' % d},
            'journal': {'good': [im], 'bad': [], 'legacy': [], 'review': '', 'study': ''}
        }
    return {'app': 'tori-trade-setup-log', 'schema': 3, 'settings': {'rules': [], 'avatar': ''},
            'entries': entries, 'deleted': {}, 'gallery': {}, 'galTomb': {}, 'pub': {}}


def goto_seeded(pg, doc):
    """페이지를 먼저 연 뒤 기록을 한 번만 심고 새로고침한다(새로고침해도 덮어쓰지 않게)."""
    pg.goto(harness.ORIGIN + '/index.html', wait_until='load')
    pg.evaluate("(s) => { try { localStorage.setItem('ttsl.v3.data', s); } catch (e) {} }",
                json.dumps(doc, ensure_ascii=False))
    pg.reload(wait_until='load')
    pg.wait_for_timeout(700)     # IndexedDB로 이미지 옮기기(첫 마이그레이션) 끝난 뒤
    pg.reload(wait_until='load')  # 그 목록으로 한 번 더 열면 이미지가 IndexedDB에서 채워진다


def toggle_lu(pg, ds, img_id):
    pg.evaluate("(d) => TT.setDate(d)", ds)
    pg.wait_for_timeout(90)
    pg.click('[data-act="toggle-mark"][data-mark="limitUp"][data-id="%s"]' % img_id)
    pg.wait_for_timeout(110)


def run():
    httpd = serve()
    errs = []
    os.makedirs(SHOTS, exist_ok=True)
    html = open(os.path.join(HERE, 'index.html'), encoding='utf-8').read()

    print('\n[0] 코드 — 인사 문구·목록')
    check('잠금 기본 인사에서 쉼표를 뺐다', '어서와, 난 토리야' not in html and LOCK0 in html)
    check('잠금 인사 목록: 기본 → 새 문구 2개 순서',
          "const LOCK_GREETINGS = [\n  'Hi~ 어서와 난 토리야~❤️',\n  '원칙을 지키려는 노력이 조용히 쌓이고 있는 곳이야 🐾',\n  '내가 옆에서 기록해 주고 있어 🐶'\n]" in html)
    check('잠금 2번째 인사는 노력이 뒤에 쉼표 없이 한 문장, “매일” 없이', LUN in html and '노력이, 매일' not in html and '노력이 매일' not in html)
    check('잠금 3번째 인사는 “다”를 빼고 “기록해 주고”로', LOCK2 in html and '다 기록해' not in html[html.find('const LOCK_GREETINGS'):html.find('const LOCK_GREET_MS')])
    i_dog = html.find('const TORI_DOG_LINES')
    check('잠금 말풍선 주기는 2.8초(CSS animation-duration:2.8s)',
          '.tori-bubble.is-lock{' in html and 'animation-duration:2.8s' in html)
    check('헤더 말풍선 주기는 8초 그대로', 'animation:toriBubble 8s' in html)
    check('reduced motion 잠금 인사 타이머도 문구별 2.8·3.8·2.8초(LOCK_GREET_MS = [2800, 3800, 2800])',
          'const LOCK_GREET_MS = [2800, 3800, 2800];' in html
          and 'lockGreetTimer = setTimeout(' in html and 'setInterval(lockGreetNext' not in html)
    check('잠금 인사 2번째 멘트만 +1초 — 문구 교체 때 animation-duration 을 문구 시간으로 다시 잡는다',
          'el.style.animationDuration = (lockGreetMs(lockGreetIdx) / 1000) + \'s\';' in html)
    i_guest = html.find('const TORI_GUEST_LINES')
    check('강아지 말풍선 목록 뒤에 “내가 옆에서 기록해 주고 있어 🐶” (잠금 3번째 인사와 같은 문구)',
          i_dog >= 0 and LU2 in html[i_dog:i_guest] and LU2_OLD not in html[i_dog:i_guest])
    check('옛 헤더 문구 “내가 옆에서 다 기록해 두고 있어” 는 문서 전체에서 사라졌다',
          LU2_OLD not in html)
    g_block = html[i_guest:i_guest + 2600] if i_guest >= 0 else ''
    check('게스트 맞이 목록에는 옛 문구 “여긴 우리 형이 매일의 성장을 기록하는 곳이야 🐾” 가 없다',
          i_guest >= 0 and LU1 not in g_block, g_block.count(LU1))
    check('옛 문구는 문서 전체에서도 사라졌다(잠금 인사는 새 문구 그대로)',
          LU1 not in html and LUN in html)
    check('잠금 제목에 화이트·샴페인 실버 그라데이션(다크) — 220%·clip:text·투명 글자',
          'linear-gradient(90deg,#ffffff 0%,#f5e2ba 35%,#cbd5e1 62%,#ffffff 85%,#f5e2ba 100%)' in html
          and 'background-size:220% auto' in html and '-webkit-background-clip:text' in html
          and 'background-clip:text' in html and 'color:transparent' in html)
    check('잠금 제목이 7초에 걸쳐 은은히 흐른다(lockTitleFlow 7s ease-in-out infinite)',
          'animation:lockTitleFlow 7s ease-in-out infinite' in html and '@keyframes lockTitleFlow{' in html)
    check('라이츠 모드 잠금 제목은 진한 슬레이트·샴페인 그라데이션으로 대비 유지',
          'html[data-theme="light"] .lock-card h1{' in html
          and 'linear-gradient(90deg,#141b2b 0%,#7d5f28 35%,#42506a 62%,#141b2b 85%,#7d5f28 100%)' in html)
    check('모션 감소 설정에서 제목 흐름을 멈춘다',
          '.lock-card h1{animation:none;background-position:50% 50%}' in html)

    with sync_playwright() as pw:
        b = pw.chromium.launch()

        # ---------------------------------------------------------------- 1. 잠금 인사 순환
        print('\n[1] 잠금 화면 인사 순환')
        ctx = b.new_context(viewport={'width': 1440, 'height': 900})
        pg = ctx.new_page()
        collect_errors(pg, errs)
        pg.goto(harness.ORIGIN + '/index.html', wait_until='load')
        pg.wait_for_timeout(700)
        lock = pg.evaluate("""() => ({ t: document.querySelector('.tori-bubble.is-lock').textContent.trim(),
            list: TT.lockGreetings.list, anim: getComputedStyle(document.querySelector('.tori-bubble.is-lock')).animationName })""")
        check('잠금 첫 인사는 “Hi~ 어서와 난 토리야~❤️”', lock['t'] == LOCK0, lock['t'])
        h1s = pg.evaluate("""() => { const el = document.querySelector('.lock-card h1'); const cs = getComputedStyle(el);
            return { text: el.textContent.trim(), clip: cs.webkitBackgroundClip || cs.backgroundClip,
                     fill: cs.webkitTextFillColor, color: cs.color, size: cs.backgroundSize,
                     anim: cs.animationName, dur: cs.animationDuration, iter: cs.animationIterationCount,
                     bg: cs.backgroundImage, rect: el.getBoundingClientRect().width }; }""")
        check('잠금 제목은 “Tori Trade Setup & Log” — 글자가 그라데이션으로 잘따인다(clip:text·투명)',
              h1s['text'] == 'Tori Trade Setup & Log' and h1s['clip'] == 'text'
              and h1s['color'] == 'rgba(0, 0, 0, 0)', {k: h1s[k] for k in ('clip', 'color', 'fill')})
        check('잠금 제목 그라데이션은 흰색·샴페인·실버 3색, 7초 무한 흐름',
              'rgb(245, 226, 186)' in h1s['bg'] and 'rgb(203, 213, 225)' in h1s['bg']
              and h1s['anim'] == 'lockTitleFlow' and h1s['dur'] == '7s' and h1s['iter'] == 'infinite',
              (h1s['bg'][:80], h1s['anim'], h1s['dur'], h1s['iter']))
        check('잠금 제목 배경은 220% 로 넓혀 흐를 여지를 만든다', h1s['size'].startswith('220%') or '220%' in h1s['size'], h1s['size'])
        moved = pg.evaluate("""() => { const el = document.querySelector('.lock-card h1');
            const a = getComputedStyle(el).backgroundPosition;
            return new Promise(r => setTimeout(() => r([a, getComputedStyle(el).backgroundPosition]), 900)); }""")
        check('시간이 지나면 그라데이션 위치가 실제로 움직인다', moved[0] != moved[1], moved)
        lt = pg.evaluate("""() => { document.documentElement.setAttribute('data-theme', 'light');
            const cs = getComputedStyle(document.querySelector('.lock-card h1'));
            return { bg: cs.backgroundImage, color: cs.color }; }""")
        check('라이츠 모드에서는 진한 슬레이트·샴페인 그라데이션으로 바뀌어 흰 배경에서도 보인다',
              'rgb(20, 27, 43)' in lt['bg'] and 'rgb(125, 95, 40)' in lt['bg'] and lt['color'] == 'rgba(0, 0, 0, 0)', lt['bg'][:90])
        pg.evaluate("() => document.documentElement.removeAttribute('data-theme')")
        check('잠금 인사 목록 3개(기본 + 새 문구 2개)', lock['list'] == [LOCK0, LUN, LOCK2], lock['list'])
        seq = pg.evaluate("""() => { const out = [TT.lockGreetings.current()];
            out.push(TT.lockGreetings.next()); out.push(TT.lockGreetings.next()); out.push(TT.lockGreetings.next());
            return out; }""")
        check('다음 인사가 새 문구 2개를 차례로 보여 주고 기본으로 돌아온다',
              seq == [LOCK0, LUN, LOCK2, LOCK0], seq)
        before = pg.evaluate("() => TT.lockGreetings.current()")
        pg.wait_for_timeout(3000)   # 2.8초 애니메이션 한 주기 넘게
        t_after = pg.evaluate("() => TT.lockGreetings.current()")
        check('3초 안에 잠금 인사가 저절로 다음 문구로 바뀐다(2.8초 주기)',
              t_after in (LOCK0, LUN, LOCK2) and t_after != before, (before, t_after))
        g_ms = pg.evaluate("() => TT.lockGreetings.ms")
        check('잠금 인사 표시 시간은 문구별 2.8·3.8·2.8초', g_ms == [2800, 3800, 2800], g_ms)
        g2 = pg.evaluate("() => { const el = document.querySelector('.tori-bubble.is-lock');\n            return { t: el.textContent.trim(), dur: getComputedStyle(el).animationDuration }; }")
        check('2번째 인사가 떠 있는 동안 말풍선 주기가 3.8초로 늘어난다',
              g2['t'] == LUN and g2['dur'] == '3.8s', g2)
        g3 = pg.evaluate("""() => { TT.lockGreetings.next(); const el = document.querySelector('.tori-bubble.is-lock');
            return { t: el.textContent.trim(), dur: getComputedStyle(el).animationDuration }; }""")
        check('3번째 인사는 다시 2.8초', g3['t'] == LOCK2 and g3['dur'] == '2.8s', g3)
        pg.evaluate("() => { TT.lockGreetings.next(); }")
        g1 = pg.evaluate("() => getComputedStyle(document.querySelector('.tori-bubble.is-lock')).animationDuration")
        check('첫 인사로 돌아오면 다시 2.8초', g1 == '2.8s', g1)

        # ---------------------------------------------------------------- 2. 헤더 말풍선 풀
        print('\n[2] 헤더 말풍선 순환 목록')
        unlock(pg)
        pg.wait_for_timeout(900)
        pool = pg.evaluate("() => ({ pool: TT.bubble.pool(), guest: TT.bubble.guest, dog: TT.bubble.dog })")
        check('헤더 순환 풀에 옛 문구 “여긴 우리 형이…” 가 없다', LU1 not in pool['pool'])
        check('헤더 순환 풀에 “내가 옆에서 기록해 주고 있어 🐶” 가 들어 있다',
              LU2 in pool['pool'] and LU2_OLD not in pool['pool'])
        check('게스트 맞이 멘트 목록은 13개로 남고 옛 문구가 없다',
              LU1 not in pool['guest'] and len(pool['guest']) == 13, (len(pool['guest']), [t for t in pool['guest'] if LU1 in t]))
        check('강아지 일상 멘트 목록에 “내가 옆에서…” 가 들어 있다', LU2 in pool['dog'])
        check('문구는 한 줄로 짧다(30자 이내)', max(len(x) for x in pool['pool']) <= 30,
              max(len(x) for x in pool['pool']))
        seen = pg.evaluate("""() => { const out = []; for (let i = 0; i < TT.bubble.pool().length; i++) out.push(TT.bubble.next()); return out; }""")
        check('순환을 끝까지 돌려도 옛 문구는 나오지 않고 “내가 옆에서…” 는 나온다',
              LU1 not in seen and LU2 in seen, [t for t in seen if LU1 in t])
        ctx.close()

        # ---------------------------------------------------------------- 3. 날짜 바 3버튼 · 모달 열기
        print('\n[3] 날짜 바 🔥 상한가 버튼 · 모달 열기')
        ctx = new_context(b)
        pg = ctx.new_page()
        collect_errors(pg, errs)
        goto_seeded(pg, seed_doc())
        unlock(pg)
        pg.wait_for_timeout(800)
        pg.evaluate("() => { TT.setDate('2026-12-05'); TT.setTab('journal'); TT.renderAll(); }")
        pg.wait_for_timeout(300)
        cards = pg.evaluate("""() => Array.from(document.querySelectorAll('#kpis .kpi')).map(function (e) {
            const r = e.getBoundingClientRect();
            return { cls: e.className, x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width),
                     label: (e.querySelector('.kpi-label') || {}).textContent || '',
                     value: (e.querySelector('.kpi-value') || {}).textContent || '' }; })""")
        check('KPI 카드는 3장(기록 일수·매매일지·승률) — 상한가·Best KPI 카드는 없다',
              len(cards) == 3 and not any('kpi-limit' in c['cls'] or 'kpi-gal' in c['cls'] for c in cards),
              [c['label'] for c in cards])
        check('KPI 순서는 기록 일수 → 매매일지 → 승률',
              [c['label'].strip() for c in cards][0].startswith('기록 일수')
              and cards[1]['label'].strip().startswith('12월 매매일지') and cards[2]['label'].strip().startswith('승률'),
              [c['label'] for c in cards])
        check('데스크톱 한 줄 3칸으로 나란히', len(set(c['y'] for c in cards)) == 1 and
              all(abs(cards[i + 1]['x'] - (cards[i]['x'] + cards[i]['w'] + 12)) < 1.5 for i in range(2)),
              [(c['x'], c['y'], c['w']) for c in cards])
        check('날짜 바에 🔥 상한가 빠른 진입 버튼', pg.is_visible('[data-act="open-limitup"].btn-pick') and
              pg.inner_text('#cnt-limitu').strip() == '0')
        pg.click('[data-act="open-limitup"].btn-pick')
        pg.wait_for_timeout(300)
        modal = pg.evaluate("""() => ({ open: !document.querySelector('#gallery').hidden,
            title: document.querySelector('#gallery-title').textContent.trim(),
            mark: document.querySelector('#gallery').getAttribute('data-mark'),
            empty: (document.querySelector('#gallery .g-empty') || {}).textContent || '' })""")
        check('카드를 누르면 상한가 모달이 열린다(Best 10과 같은 틀)', modal['open'] and modal['mark'] == 'limitUp' and modal['title'] == '🔥 상한가', modal)
        check('비어 있을 때 안내 문구', '🔥 상한가' in modal['empty'], modal['empty'][:40])
        pg.click('[data-act="gallery-close"]')
        pg.wait_for_timeout(200)

        # ---------------------------------------------------------------- 4. 차트 카드 체크
        print('\n[4] 차트 카드 원클릭 체크 · 제한 없음')
        pg.evaluate("() => TT.setDate('2026-12-01')")
        pg.wait_for_timeout(200)
        btn = pg.evaluate("""() => { const e = document.querySelector('.thumb [data-act="toggle-mark"][data-mark="limitUp"]');
            if (!e) return null; const r = e.getBoundingClientRect(); return {t: e.textContent.trim(), x: r.x, y: r.y, h: r.height}; }""")
        check('차트 카드에 🔥 상한가 버튼', btn and '상한가' in btn['t'], btn)
        pg.click('[data-act="toggle-mark"][data-mark="limitUp"][data-id="img-01"]')
        pg.wait_for_timeout(250)
        after = pg.evaluate("""() => ({ cnt: document.querySelector('#cnt-limitu').textContent.trim(),
            kpi: document.querySelectorAll('#kpis .kpi-limit').length,
            on: !!document.querySelector('.thumb [data-mark="limitUp"].on'),
            flag: (document.querySelector('.thumb .t-lu-flag') || {}).textContent || '',
            sparks: document.querySelectorAll('#spark-layer .spark-dot').length,
            n: TT.limitUp.count('2026-12') })""")
        check('체크하면 이번 달 카운트가 1건', after['cnt'] == '1' and after['n'] == 1, after)
        check('날짜 바 버튼 숫자도 1건으로 바뀐다(KPI에는 상한가 카드 없음)', after['cnt'] == '1' and after['kpi'] == 0, after)
        check('버튼이 켜지고 썸네일에 🔥 상한가 뱃지', after['on'] and '상한가' in after['flag'], after['flag'])
        check('체크 순간 붉은/금빛 스파크가 터진다', after['sparks'] > 0, after['sparks'])
        pg.wait_for_timeout(900)
        check('스파크는 잠깐 뒤 스스로 사라진다',
              pg.evaluate("() => document.querySelectorAll('#spark-layer .spark-dot').length") == 0)

        for i in range(2, 13):
            toggle_lu(pg, '2026-12-%02d' % i, 'img-%02d' % i)
        bulk = pg.evaluate("""() => ({ n: TT.limitUp.count('2026-12'), cnt: document.querySelector('#cnt-limitu').textContent.trim(),
            best: (TT.galleryOf('2026-12').best || []).length,
            dates: (TT.galleryOf('2026-12').limitUp || []).map(function (x) { return x.date; }) })""")
        check('Best 10의 10장 제한과 달리 12건이 모두 누적된다', bulk['n'] == 12 and bulk['cnt'] == '12', bulk)
        check('Best 10 목록은 그대로(상한가와 섞이지 않음)', bulk['best'] == 0, bulk['best'])
        check('상한가 목록은 최근 날짜가 위로 정렬', bulk['dates'] == sorted(bulk['dates'], reverse=True), bulk['dates'][:4])

        # ---------------------------------------------------------------- 5. 모아보기 모달 → 라이트박스
        print('\n[5] 상한가 모아보기 모달 · 라이트박스 연속 넘김')
        pg.click('[data-act="open-limitup"].btn-pick')
        pg.wait_for_timeout(350)
        mm = pg.evaluate("""() => { const g = document.querySelector('#gallery');
            const items = Array.from(g.querySelectorAll('.g-thumb'));
            return { open: !g.hidden, title: document.querySelector('#gallery-title').textContent.trim(),
                sub: document.querySelector('#gallery-sub').textContent.trim(),
                n: items.length,
                metas: items.slice(0, 3).map(function (e) { return e.querySelector('.g-meta').innerText.replace(/\\n/g, ' · '); }),
                flags: g.querySelectorAll('.g-thumb .g-lu').length,
                slots: getComputedStyle(document.querySelector('#gallery-slots')).display,
                add: getComputedStyle(g.querySelector('[data-act="gallery-add"]')).display,
                note: document.querySelector('#gallery-note').textContent.trim() }; }""")
        check('모달에 12건이 모두 보인다', mm['open'] and mm['n'] == 12, mm['n'])
        check('제목·부제 “🔥 상한가 · 12월 · 12건”', mm['title'] == '🔥 상한가' and '12건' in mm['sub'], (mm['title'], mm['sub']))
        check('각 항목에 날짜·종목·타점 코칭', all(len(m) > 8 for m in mm['metas']) and
              any('12.' in m for m in mm['metas']) and any('익절' in m for m in mm['metas']), mm['metas'])
        check('썸네일에 🔥 상한가 표시', mm['flags'] == 12, mm['flags'])
        check('개수 제한 칸(슬롯)·이미지 첨부는 숨긴다', mm['slots'] == 'none' and mm['add'] == 'none', (mm['slots'], mm['add']))
        pg.click('#gallery .g-thumb img')
        pg.wait_for_timeout(400)
        vw = pg.evaluate("""() => {
            const btn = (id) => { const b = document.getElementById(id); return b ? { vis: b.offsetParent !== null,
                pressed: b.getAttribute('aria-pressed'), on: b.classList.contains('on'), text: b.textContent.trim() } : null; };
            return { open: !document.querySelector('#viewer').hidden,
                title: document.querySelector('#viewer-title').innerText.replace(/\\n/g, ' · '),
                strip: document.querySelectorAll('#viewer-strip, #viewer .vstrip-item').length,
                lu: btn('viewer-limitu'), best: btn('viewer-mark'), worst: btn('viewer-worst') };
        }""")
        check('썸네일을 누르면 라이트박스로 열린다(1 / 12)', vw['open'] and '1 / 12' in vw['title'], vw['title'])
        check('🔥 상한가 구분 표시', '상한가' in vw['title'], vw['title'])
        check('상단 Good-T 배지 옆 🔥 상한가 토글이 켜짐으로 보인다',
              vw['lu'] and vw['lu']['vis'] and vw['lu']['pressed'] == 'true' and vw['lu']['on'], vw['lu'])
        check('상한가 보기에서도 ★ Best · ⚠ Worst 토글이 함께 보인다', vw['best'] and vw['best']['vis'] and vw['worst']['vis'],
              (vw['best'], vw['worst']))
        check('맨 아래 썸네일 띠는 없다', vw['strip'] == 0, vw['strip'])
        pg.click('[data-act="viewer-next"]')
        pg.wait_for_timeout(250)
        t2 = pg.evaluate("() => document.querySelector('#viewer-title').innerText.replace(/\\n/g, ' · ')")
        check('연속 넘김(2 / 12)', '2 / 12' in t2, t2)
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, 'limitup-modal.png'))
        pg.keyboard.press('Escape')
        pg.wait_for_timeout(200)
        pg.keyboard.press('Escape')
        pg.wait_for_timeout(250)

        # 라이트박스에서 해제 → 11건
        pg.evaluate("() => TT.setDate('2026-12-12'); TT.setTab('journal'); TT.renderAll();")
        pg.wait_for_timeout(200)
        pg.click('#block-good .t-open')
        pg.wait_for_timeout(350)
        luv = pg.evaluate("""() => { const b = document.querySelector('#viewer-limitu');
            return { t: b.textContent.trim(), vis: b.offsetParent !== null, pressed: b.getAttribute('aria-pressed') }; }""")
        check('일반 차트 라이트박스에도 🔥 상한가 토글이 켜져 있다', luv['vis'] and luv['pressed'] == 'true', luv)
        pg.click('#viewer-limitu')
        pg.wait_for_timeout(300)
        un = pg.evaluate("""() => { const b = document.querySelector('#viewer-limitu');
            return { n: TT.limitUp.count('2026-12'), pressed: b.getAttribute('aria-pressed'), on: b.classList.contains('on'),
                cnt: document.querySelector('#cnt-limitu').textContent.trim() }; }""")
        check('라이트박스에서 해제하면 11건 · 토글도 꺼짐', un['n'] == 11 and un['cnt'] == '11'
              and un['pressed'] == 'false' and not un['on'], un)
        pg.keyboard.press('Escape')
        pg.wait_for_timeout(250)

        # ---------------------------------------------------------------- 6. 새로고침 유지
        print('\n[6] 새로고침 후 유지')
        pg.reload(wait_until='load')
        pg.wait_for_timeout(400)
        if pg.evaluate("() => document.documentElement.hasAttribute('data-locked')"):
            unlock(pg)
        pg.wait_for_timeout(900)
        kept = pg.evaluate("""() => ({ n: TT.limitUp.count('2026-12'), cnt: document.querySelector('#cnt-limitu').textContent.trim(),
            dates: (TT.galleryOf('2026-12').limitUp || []).map(function (x) { return x.date; }),
            ls: (function () { try { const d = JSON.parse(localStorage.getItem('ttsl.v3.data') || '{}');
              const g = (d.gallery || {})['2026-12'] || {}; return (g.limitUp || []).length; } catch (e) { return -1; } })() })""")
        check('새로고침해도 11건 그대로', kept['n'] == 11 and kept['cnt'] == '11', kept)
        check('localStorage에도 11건이 남는다', kept['ls'] == 11, kept['ls'])
        check('해제한 12/12는 목록에 없다', '2026-12-12' not in kept['dates'], kept['dates'][:3])

        # ---------------------------------------------------------------- 7. 원격 병합
        print('\n[7] 기기 사이 병합(합집합 · 삭제 기억)')
        merged = pg.evaluate("""() => {
            const before = TT.limitUp.count('2026-12');
            const remote = { month: '2026-12', entries: {}, deleted: {},
                gallery: { best: [], worst: [], limitUp: [
                    { id: 'r-new', date: '2026-12-20', imageId: 'img-20', name: '원격에서 체크', remote: 'images/x.png', addedAt: 5 },
                    { id: 'r-dup', date: '2026-12-01', imageId: 'img-01', name: '같은 차트', remote: 'images/y.png', addedAt: 6 },
                    { id: 'r-back', date: '2026-12-12', imageId: 'img-12', name: '지운 차트', remote: 'images/z.png', addedAt: 7 } ] },
                galleryTomb: {} };
            const changed = TT.applyRemoteMonth(remote);
            const g = TT.galleryOf('2026-12').limitUp;
            return { before: before, changed: changed, n: g.length,
                     dates: g.map(function (x) { return x.date; }),
                     dup: g.filter(function (x) { return x.imageId === 'img-01'; }).length };
        }""")
        check('원격의 새 상한가는 합집합으로 더해진다(11 → 12)', merged['n'] == 12 and '2026-12-20' in merged['dates'], merged)
        check('같은 차트(날짜+이미지)는 한 칸으로 모인다', merged['dup'] == 1, merged['dup'])
        tomb = pg.evaluate("""() => {
            const g = TT.galleryOf('2026-12');
            const item = g.limitUp.find(function (x) { return x.date === '2026-12-20'; });
            TT.state.galTomb['2026-12'] = {}; TT.state.galTomb['2026-12']['i:' + item.imageId + '@' + item.date] = Date.now();
            g.limitUp = g.limitUp.filter(function (x) { return x.date !== '2026-12-20'; });
            const remote = { month: '2026-12', entries: {}, deleted: {},
                gallery: { best: [], worst: [], limitUp: [ { id: 'r-new', date: '2026-12-20', imageId: 'img-20', name: '원격에서 체크', remote: 'images/x.png', addedAt: 5 } ] },
                galleryTomb: TT.state.galTomb['2026-12'] };
            TT.applyRemoteMonth(remote);
            return { n: TT.limitUp.count('2026-12'), has: TT.galleryOf('2026-12').limitUp.some(function (x) { return x.date === '2026-12-20'; }) };
        }""")
        check('지운 항목은 동기화로 되살아나지 않는다', tomb['n'] == 11 and not tomb['has'], tomb)
        payload = pg.evaluate("""() => { const p = TT.monthPayload('2026-12');
            return { keys: Object.keys(p.gallery || {}), n: (p.gallery.limitUp || []).length,
                     hasDate: (p.gallery.limitUp || []).every(function (x) { return !!x.date && !!x.imageId; }),
                     tomb: Object.keys(p.galleryTomb || {}).length }; }""")
        check('월 동기화 파일에 limitUp 목록이 들어간다', 'limitUp' in payload['keys'] and payload['n'] == 11, payload)
        check('항목마다 date·imageId를 함께 저장', payload['hasDate'])
        check('삭제 기억도 함께 올린다', payload['tomb'] >= 1, payload['tomb'])

        # ---------------------------------------------------------------- 8. 스크린샷
        print('\n[8] 스크린샷')
        pg.evaluate("() => { TT.setDate('2026-12-11'); TT.setTab('journal'); TT.renderAll(); window.scrollTo(0, 0); }")
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(SHOTS, 'limitup-desktop.png'))
        check('limitup-desktop.png 저장', os.path.exists(os.path.join(SHOTS, 'limitup-desktop.png')))
        mod = pg.evaluate("""() => { const g = document.querySelectorAll('#kpis .kpi');
            const last = g[g.length - 1].getBoundingClientRect();
            return { right: Math.round(g[g.length - 1].right || last.right), win: innerWidth,
                     docW: document.documentElement.scrollWidth }; }""")
        check('1440 가로 넘침 없음', mod['docW'] <= mod['win'] + 1, mod)
        pg.click('[data-act="open-limitup"].btn-pick')
        pg.wait_for_timeout(350)
        pg.screenshot(path=os.path.join(SHOTS, 'limitup-modal.png'))
        pg.click('[data-act="gallery-close"]')
        pg.wait_for_timeout(200)

        # ---------------------------------------------------------------- 8b. 시장뷰 지수 색
        print('\n[8b] 시장뷰 — 상승 빨강 · 하락 파랑, 등락률 배지 확대')
        pg.evaluate("""() => { const e = TT.entryOf('2026-12-11');
            e.scenario.kospi = { value: '5,348.86', pct: 1.22, trend: 'up', asOf: '12/11 장 마감', status: 'CLOSE' };
            e.scenario.kosdaq = { value: '732.20', pct: -0.47, trend: 'down', asOf: '12/11 장 마감', status: 'CLOSE' };
            e.scenario.futures = { value: '830.80', pct: 0, trend: 'flat', asOf: '12/11 장중', status: 'LIVE' };
            TT.renderAll(); window.scrollTo(0, 0); }""")
        pg.wait_for_timeout(400)
        MK = """() => { const g = (k) => { const c = document.querySelector('.mcard[data-key="' + k + '"]');
            const inp = c.querySelector('.mc-input'), pct = c.querySelector('.mc-pct');
            const cs = getComputedStyle(inp), ps = getComputedStyle(pct);
            return { value: inp.value, color: cs.color, pctColor: ps.color, pctBg: ps.backgroundColor,
                     pctSize: parseFloat(ps.fontSize), pctWeight: ps.fontWeight,
                     pctH: Math.round(pct.getBoundingClientRect().height), tone: c.getAttribute('data-tone') }; };
            return { kospi: g('kospi'), kosdaq: g('kosdaq'), futures: g('futures'),
                     theme: document.documentElement.getAttribute('data-theme') || 'dark' }; }"""
        dark = pg.evaluate(MK)

        def rgb_red(c):
            n = [int(x) for x in c.replace('rgb(', '').replace(')', '').split(',')]
            return n[0] > n[1] + 60 and n[0] > n[2] + 60
        def rgb_blue(c):
            n = [int(x) for x in c.replace('rgb(', '').replace(')', '').split(',')]
            return n[2] > n[0] + 60 and n[2] >= n[1]
        check('코스피(상승) 지수 숫자가 빨간색', rgb_red(dark['kospi']['color']), dark['kospi']['color'])
        check('코스닥(하락) 지수 숫자가 파란색', rgb_blue(dark['kosdaq']['color']), dark['kosdaq']['color'])
        check('선물지수(보합)는 중립색', not rgb_red(dark['futures']['color']) and not rgb_blue(dark['futures']['color']), dark['futures']['color'])
        check('등락률 배지도 상승 빨강 / 하락 파랑', rgb_red(dark['kospi']['pctColor']) and rgb_blue(dark['kosdaq']['pctColor']),
              (dark['kospi']['pctColor'], dark['kosdaq']['pctColor']))
        check('등락률 배지 글자가 12px·굵게 커졌다', dark['kospi']['pctSize'] >= 12 and int(dark['kospi']['pctWeight']) >= 850 and dark['kospi']['pctH'] >= 22,
              (dark['kospi']['pctSize'], dark['kospi']['pctWeight'], dark['kospi']['pctH']))
        pg.screenshot(path=os.path.join(SHOTS, 'market-colors-dark.png'))
        pg.evaluate("() => document.documentElement.setAttribute('data-theme', 'light')")
        pg.wait_for_timeout(300)
        light = pg.evaluate(MK)
        check('라이트 테마에서도 상승 빨강 / 하락 파랑',
              rgb_red(light['kospi']['color']) and rgb_blue(light['kosdaq']['color']), (light['kospi']['color'], light['kosdaq']['color']))
        def rgb_solid_bg(c):
            n = [int(x) for x in c.replace('rgb(', '').replace(')', '').split(',')]
            return len(n) == 3
        check('라이트 테마 등락률 배지는 빨강·파랑 배경에 흰 글씨로 선명',
              rgb_solid_bg(light['kospi']['pctBg']) and rgb_red(light['kospi']['pctBg'])
              and rgb_solid_bg(light['kosdaq']['pctBg']) and rgb_blue(light['kosdaq']['pctBg'])
              and light['kospi']['pctColor'] == 'rgb(255, 255, 255)',
              (light['kospi']['pctBg'], light['kosdaq']['pctBg'], light['kospi']['pctColor']))
        pg.screenshot(path=os.path.join(SHOTS, 'market-colors-light.png'))
        pg.evaluate("() => document.documentElement.setAttribute('data-theme', 'dark')")
        pg.wait_for_timeout(200)

        # ---------------------------------------------------------------- 8c. 날짜 이동 = 맨 위
        print('\n[8c] 날짜를 바꾸면 페이지 맨 위로 (데스크톱·모바일)')

        def scroll_probe(page, selector):
            page.evaluate("() => window.scrollTo(0, 1600)")
            page.wait_for_timeout(250)
            page.click(selector)
            page.wait_for_timeout(150)
            try:
                page.wait_for_function("() => window.scrollY === 0", timeout=5000)
                ok = True
            except Exception:
                ok = False
            return ok, page.evaluate("() => ({ y: window.scrollY, d: TT.state.ui.date })")

        ok1, st1 = scroll_probe(pg, '[data-act="pick-date"][data-date="2026-12-09"]')
        check('1440 캘린더 날짜를 누르면 그 날짜 + 맨 위로', ok1 and st1['d'] == '2026-12-09', st1)
        ok2, st2 = scroll_probe(pg, '[data-act="prev-day"]')
        check('1440 ‹ 이전 날 버튼도 맨 위로', ok2 and st2['d'] == '2026-12-08', st2)
        ok3, st3 = scroll_probe(pg, '[data-act="next-day"]')
        check('1440 › 다음 날 버튼도 맨 위로', ok3 and st3['d'] == '2026-12-09', st3)
        ok4, st4 = scroll_probe(pg, '[data-act="today"]')
        today = pg.evaluate("() => TT.cal.openDate()")
        check('1440 오늘 버튼도 맨 위로(오늘이 휴장일이면 최근 개장일)', ok4 and st4['d'] == today, (st4, today))

        guest_doc = pg.evaluate("() => TT.buildGuestPayload().doc")
        ctx.close()

        # 390 모바일
        ctx = new_context(b, mobile=True)
        pgm = ctx.new_page()
        collect_errors(pgm, errs)
        goto_seeded(pgm, seed_doc())
        unlock(pgm)
        pgm.wait_for_timeout(800)
        pgm.evaluate("""() => { ['2026-12-03', '2026-12-02', '2026-12-01'].forEach(function (d) {
            const id = 'img-' + d.slice(8);
            TT.limitUp.toggle('limitUp', d, id, { id: id, name: '상한가 후보 ' + d.slice(8), w: 640, h: 400, ts: 1,
                coach: '10:05 기준봉 돌파 진입 · +30% 익절' }); });
            TT.setDate('2026-12-03'); TT.setTab('journal'); TT.renderAll(); window.scrollTo(0, 0); }""")
        pgm.wait_for_timeout(600)
        mk = pgm.evaluate("""() => { const out = [];
            document.querySelectorAll('#kpis .kpi').forEach(function (e) { const r = e.getBoundingClientRect();
                out.push({ cls: e.className, x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width) }); });
            const btns = Array.from(document.querySelectorAll('.db-right .btn-pick')).map(function (e) { const r = e.getBoundingClientRect();
                return { txt: e.textContent.trim(), y: Math.round(r.y), w: Math.round(r.width), r: Math.round(r.right), sw: e.scrollWidth, cw: e.clientWidth }; });
            return { cards: out, btns: btns, docW: document.documentElement.scrollWidth, win: innerWidth,
                     datebar: Math.round(document.querySelector('.db-right').getBoundingClientRect().right) }; }""")
        check('390 KPI는 기록 일수·매매일지·승률 세 장이 한 줄 3열',
              len(mk['cards']) == 3 and any('kpi-days' in c['cls'] for c in mk['cards'])
              and not any('kpi-limit' in c['cls'] or 'kpi-gal' in c['cls'] for c in mk['cards'])
              and len({c['y'] for c in mk['cards']}) == 1,
              [(c['cls'].split()[-1], c['y'], c['w']) for c in mk['cards']])
        check('390 날짜 바 Best 10 · Worst 5 · 🔥 상한가 세 버튼이 한 줄',
              len(mk['btns']) == 3 and len({b['y'] for b in mk['btns']}) == 1
              and all(b['sw'] <= b['cw'] + 1 for b in mk['btns']),
              [(b['txt'], b['y'], b['w'], b['sw'], b['cw']) for b in mk['btns']])
        check('390 카드가 화면 안에 들어온다', all(c['x'] >= 0 and c['x'] + c['w'] <= mk['win'] + 1 for c in mk['cards']), mk['docW'])
        check('390 가로 넘침 없음', mk['docW'] <= mk['win'] + 1, mk['docW'])
        check('390 날짜 바 버튼도 화면 안', mk['datebar'] <= mk['win'] + 1, mk['datebar'])
        mc = pgm.evaluate("() => ({ cnt: document.querySelector('#cnt-limitu').textContent.trim(), kpi: document.querySelectorAll('#kpis .kpi-limit').length })")
        check('390 에서도 체크한 3건이 날짜 바 버튼에 보인다', mc['cnt'] == '3' and mc['kpi'] == 0, mc)
        pgm.screenshot(path=os.path.join(SHOTS, 'limitup-mobile.png'))
        pgm.evaluate("() => { const el = document.querySelector('#block-good'); if (el) el.scrollIntoView({ block: 'start' }); window.scrollBy(0, -80); }")
        pgm.wait_for_timeout(500)
        pgm.screenshot(path=os.path.join(SHOTS, 'limitup-mobile-chart.png'))
        check('limitup-mobile.png 저장', os.path.exists(os.path.join(SHOTS, 'limitup-mobile.png')))
        okm, stm = scroll_probe(pgm, '[data-act="pick-date"][data-date="2026-12-07"]')
        check('390 캘린더 날짜를 누르면 맨 위로 올라간다', okm and stm['d'] == '2026-12-07' and stm['y'] == 0, stm)
        okm2, stm2 = scroll_probe(pgm, '[data-act="today"]')
        check('390 오늘 버튼도 맨 위로', okm2 and stm2['y'] == 0, stm2)
        ctx.close()

        # ---------------------------------------------------------------- 9. 게스트(2027) 읽기 전용
        print('\n[9] 게스트 발행 · 읽기 전용 열람')
        gl = (guest_doc.get('gallery') or {}).get('2026-12') or {}
        check('게스트 페이로드는 best/worst/limitUp 세 목록 구조를 쓴다', gl == {} or 'limitUp' in gl, list(gl.keys()))

        ctx = new_context(b)
        pg2 = ctx.new_page()
        collect_errors(pg2, errs)
        goto_seeded(pg2, seed_doc(remote=True))
        unlock(pg2)
        pg2.wait_for_timeout(700)
        # 관리자에서 12건 체크 → 게스트 페이로드 생성
        pg2.evaluate("""() => { for (let i = 1; i <= 12; i++) {
            const d = '2026-12-' + String(i).padStart(2, '0');
            TT.limitUp.toggle('limitUp', d, 'img-' + String(i).padStart(2, '0'), { id: 'img-' + String(i).padStart(2, '0'),
                name: '상한가 후보 ' + String(i).padStart(2, '0'), w: 640, h: 400, ts: 1, remote: 'images/' + d + '/img-' + String(i).padStart(2, '0') + '.png',
                coach: '10:05 기준봉 돌파 · +30% 익절' });
        } TT.renderAll(); }""")
        pg2.wait_for_timeout(300)
        gdoc = pg2.evaluate("() => TT.buildGuestPayload().doc")
        g_lu = ((gdoc.get('gallery') or {}).get('2026-12') or {}).get('limitUp') or []
        check('게스트 문서에 상한가 12건·원격 경로 포함',
              len(g_lu) == 12 and all(x.get('remote') and x.get('date') and x.get('imageId') for x in g_lu), len(g_lu))
        ctx.close()

        ctx = b.new_context(viewport={'width': 390, 'height': 844})
        pg3 = ctx.new_page()
        collect_errors(pg3, errs)
        pg3.route('**/guest/data.json*', lambda r: r.fulfill(status=200, headers={'content-type': 'application/json'},
                                                              body=json.dumps(gdoc, ensure_ascii=False)))
        pg3.route('**/guest/images/**', lambda r: r.fulfill(status=200, headers={'content-type': 'image/png'},
                                                            body=base64.b64decode(CHART_B64)))
        pg3.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(pg3, '2027')
        pg3.wait_for_timeout(1200)
        gm = pg3.evaluate("""() => ({ mode: TT.state.mode,
            cnt: document.querySelector('#cnt-limitu').textContent.trim(),
            kpi: document.querySelectorAll('#kpis .kpi-limit').length,
            markBtns: Array.from(document.querySelectorAll('.thumb [data-act="toggle-mark"]')).filter(function (e) { return e.offsetParent !== null; }).length,
            markInDom: document.querySelectorAll('.thumb [data-act="toggle-mark"]').length })""")
        check('게스트도 상한가 12건을 본다', gm['mode'] == 'guest' and gm['cnt'] == '12' and gm['kpi'] == 0, gm)
        check('게스트는 체크 버튼이 보이지 않는다(읽기 전용)', gm['markBtns'] == 0 and gm['markInDom'] >= 0, gm)
        pg3.click('[data-act="open-limitup"].btn-pick')
        pg3.wait_for_timeout(400)
        gv = pg3.evaluate("""() => ({ n: document.querySelectorAll('#gallery .g-thumb').length,
            title: document.querySelector('#gallery-title').textContent.trim(),
            sub: document.querySelector('#gallery-sub').textContent.trim() })""")
        check('게스트도 상한가 모달 12건', gv['n'] == 12 and gv['title'] == '🔥 상한가', gv)
        pg3.click('#gallery .g-thumb img')
        pg3.wait_for_timeout(400)
        gv2 = pg3.evaluate("""() => ({ open: !document.querySelector('#viewer').hidden,
            t: document.querySelector('#viewer-title').innerText.replace(/\\n/g, ' · '),
            luVis: document.querySelector('#viewer-limitu') ? document.querySelector('#viewer-limitu').offsetParent !== null : false,
            img: (document.querySelector('#viewer-img') || {}).naturalWidth || 0 })""")
        check('게스트도 라이트박스로 넘겨 본다(이미지 로드)', gv2['open'] and '/ 12' in gv2['t'] and gv2['img'] > 0, gv2)
        check('게스트 라이트박스에는 체크 버튼이 없다', not gv2['luVis'])
        gmkt = pg3.evaluate("""() => { const b = document.querySelector('#btn-market');
            const inp = document.querySelector('.mcard .mc-input');
            return { btn: !!b, shown: !!(b && b.offsetParent), cls: (b || {}).className || '',
                     color: inp ? getComputedStyle(inp).color : '', cards: document.querySelectorAll('.mcard').length }; }""")
        check('게스트 390 — [📡 현재 지수 불러오기] 버튼이 보인다', gmkt['shown'] and 'admin-only' not in gmkt['cls'], gmkt)
        check('게스트 390 — 지수 카드 3개와 숫자가 그대로 렌더된다',
              gmkt['cards'] == 3 and gmkt['color'].startswith('rgb('), gmkt)
        pg3.screenshot(path=os.path.join(SHOTS, 'limitup-guest.png'))
        ctx.close()
        b.close()

    # ---------------------------------------------------------------- 10. build_guest.py
    print('\n[10] build_guest.py 발행 결과')
    base = os.path.join(os.path.dirname(HERE), 'tmp', 'lu', 'data')
    out = os.path.join(os.path.dirname(HERE), 'tmp', 'lu', 'pub')
    os.makedirs(os.path.join(base, 'journal', 'v3'), exist_ok=True)
    os.makedirs(os.path.join(base, 'images', '2026-12-01'), exist_ok=True)
    open(os.path.join(base, 'images', '2026-12-01', 'img-01.png'), 'wb').write(base64.b64decode(CHART_B64))
    json.dump({'months': ['2026-12'], 'settings': {'avatar': ''}},
              open(os.path.join(base, 'journal', 'v3', 'index.json'), 'w', encoding='utf-8'))
    month = {
        'month': '2026-12',
        'entries': {'2026-12-01': {'updatedAt': 1, 'scenario': {'memo': '상한가 시나리오'},
                                   'journal': {'good': [{'id': 'img-01', 'name': '상한가', 'remote': 'images/2026-12-01/img-01.png',
                                                         'w': 640, 'h': 400, 'ts': 1, 'coach': '기준봉 돌파'}],
                                               'bad': [], 'legacy': []}}},
        'deleted': {},
        'gallery': {'best': [], 'worst': [], 'limitUp': [
            {'id': 'g1', 'date': '2026-12-01', 'imageId': 'img-01', 'name': '상한가', 'w': 640, 'h': 400, 'ts': 1,
             'remote': 'images/2026-12-01/img-01.png', 'addedAt': 9}]},
        'galleryTomb': {}
    }
    json.dump(month, open(os.path.join(base, 'journal', 'v3', '2026-12.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(HERE), 'guest-tools', 'build_guest.py'), base, out],
                       capture_output=True, text=True)
    check('build_guest.py 실행 성공', r.returncode == 0, r.stderr[-400:])
    gd = json.load(open(os.path.join(out, 'guest', 'data.json'), encoding='utf-8'))
    glu = ((gd.get('gallery') or {}).get('2026-12') or {}).get('limitUp') or []
    check('발행 data.json 에 상한가 목록', len(glu) == 1 and glu[0]['remote'] == 'images/2026-12-01/img-01.png', glu)
    check('발행 이미지 파일도 함께 복사', os.path.exists(os.path.join(out, 'guest', 'images', '2026-12-01', 'img-01.png')))

    httpd.shutdown()

    print('\n[11] 콘솔 오류')
    js_errs = [e for e in errs if e[0] == 'pageerror']
    net_errs = [e for e in errs if e[0] == 'error']
    expected = [e for e in net_errs if 'Failed to load resource' in e[1] and '404' in e[1]]
    real = [e for e in net_errs if e not in expected]
    check('JS 예외 0건', not js_errs, js_errs[:6])
    check('콘솔 오류 0건(없는 파일 404 제외)', not real, real[:8])

    ok = sum(1 for _, o, _ in RESULTS if o)
    print('\n결과: %d / %d 통과' % (ok, len(RESULTS)))
    fails = [n for n, o, _ in RESULTS if not o]
    if fails:
        print('실패: ' + ', '.join(fails))
    return 0 if ok == len(RESULTS) else 1


if __name__ == '__main__':
    sys.exit(run())
