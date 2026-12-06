#!/usr/bin/env python3
"""저장 후 자동 게스트 발행 — 디바운스 · 병합 · 게스트 미실행 · 조용한 UI 테스트.

관리자 화면에서 기록을 고쳐 저장하면
  저장(0.7s) → 비공개 저장소 동기화(1.6s) → 4.5초 대기 → 게스트 발행
순서로 조용히 한 번 발행되는지, 연달아 고치면 마지막 한 번만 발행되는지,
발행 중에 또 고치면 끝난 뒤 한 번 더 발행되는지를 GitHub 목(FakeGitHub)으로 확인한다.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from harness import serve, new_context, collect_errors, unlock, FakeGitHub
from playwright.sync_api import sync_playwright

RESULTS = []
HERE = harness.ROOT
PUB = 'tori103/tori'
PRIV = 'tori103/stock-journal--data'
PNG = ('data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAE'
       'hQGAhKmMIQAAAABJRU5ErkJggg==')


def check(name, ok, detail=''):
    RESULTS.append((name, bool(ok), detail))
    print(('  OK   ' if ok else '  FAIL ') + name + (' — ' + str(detail) if detail != '' else ''))


def info(msg):
    print('  · ' + msg)


def seed_doc():
    entries = {}
    for i in range(3):
        d = '2026-12-%02d' % (5 + i)
        entries[d] = {
            'updatedAt': 1764600000000 + i,
            'scenario': {'memo': '%s 시나리오' % d},
            'journal': {'good': [{'id': 'img-%02d' % (i + 1), 'name': '차트 %d' % (i + 1),
                                  'w': 640, 'h': 400, 'ts': 1764600000000 + i, 'src': PNG}],
                        'bad': [], 'legacy': [], 'review': '', 'study': ''}
        }
    return {'app': 'tori-trade-setup-log', 'schema': 3, 'settings': {'rules': [], 'avatar': ''},
            'entries': entries, 'deleted': {}, 'gallery': {}, 'galTomb': {}, 'pub': {}}


def goto_seeded(pg, doc):
    pg.goto(harness.ORIGIN + '/index.html', wait_until='load')
    pg.evaluate("(s) => { try { localStorage.setItem('ttsl.v3.data', s); } catch (e) {} }",
                json.dumps(doc, ensure_ascii=False))
    pg.reload(wait_until='load')
    pg.wait_for_timeout(700)
    pg.reload(wait_until='load')


def pub_calls(gh):
    """공개 저장소(tori103/tori) 브랜치 ref 를 옮긴 횟수 — 발행 1회에 main·gh-pages 2번."""
    return sum(1 for (m, u) in gh.calls if m == 'PATCH' and '/repos/%s/git/refs/heads/' % PUB in u)


def toggle(pg, ds, img_id):
    pg.evaluate("(d) => TT.setDate(d)", ds)
    pg.wait_for_timeout(120)
    pg.click('[data-act="toggle-mark"][data-mark="limitUp"][data-id="%s"]' % img_id)


def run():
    httpd = serve()
    errs = []
    html = open(os.path.join(HERE, 'index.html'), encoding='utf-8').read()

    print('\n[0] 코드 — 자동 발행 배선')
    check('자동 발행 대기는 4.5초(AUTO_PUB_DELAY = 4500)', 'const AUTO_PUB_DELAY = 4500;' in html)
    check('동기화가 끝난 지점에서 자동 발행을 예약한다',
          'if (autoPubDirty) scheduleAutoGuestPublish();' in html)
    check('자동 발행은 조용한 모드로 발행한다(publishGuest({ quiet: true }))',
          'publishGuest({ quiet: true })' in html)
    check('발행 중 추가 변경은 autoPubPending 으로 한 번 더 실행',
          'if (autoPubPending) {' in html and 'scheduleAutoGuestPublish(800);' in html)
    check('게스트 모드·GitHub 미연결이면 예약하지 않는다',
          "'guest' && ghReady()" in html.replace('!==', '!==') and 'function autoPubAllowed()' in html)

    with sync_playwright() as pw:
        b = pw.chromium.launch()

        # ------------------------------------------------ 1. 저장 → 자동 발행 1회
        print('\n[1] 저장 후 자동 게스트 발행 (조용히 1회)')
        gh = FakeGitHub()
        ctx = new_context(b, gh=gh)
        gh.route(ctx)
        pg = ctx.new_page()
        collect_errors(pg, errs)
        goto_seeded(pg, seed_doc())
        unlock(pg)
        pg.wait_for_timeout(2800)          # 첫 동기화(이미지 업로드 포함)가 끝날 때까지
        base = pub_calls(gh)
        check('처음에는 게스트 발행을 하지 않는다', base == 0, base)
        check('자동 발행 대기 시간이 화면에도 노출된다', pg.evaluate("() => TT.autoPub.delayMs") == 4500)

        toggle(pg, '2026-12-07', 'img-03')
        pg.wait_for_timeout(500)
        check('체크 직후 바로 발행하지 않는다(디바운스)', pub_calls(gh) == base, pub_calls(gh))
        st1 = pg.evaluate("() => TT.autoPub.state()")
        check('체크하면 이 기기 내용이 바뀐 것으로 표시된다(dirty)', st1['dirty'] is True, st1)

        pg.wait_for_timeout(3200)          # 저장(0.7s) + 동기화(1.6s)가 끝난 뒤
        scheduled = pg.evaluate("() => TT.autoPub.state()")
        check('동기화가 끝나면 자동 발행 타이머가 잡힌다(아직 4.5초 대기 중)',
              scheduled['timer'] is True and scheduled['lastOk'] is None, scheduled)
        check('타이머가 잡힌 시점에도 아직 발행 전', pub_calls(gh) == base, pub_calls(gh))
        ui = pg.evaluate("""() => ({ modal: !document.querySelector('#publish').hidden,
            btn: (document.querySelector('#btn-publish-go') || {}).textContent,
            scroll: document.body.style.overflow })""")
        check('자동 발행 준비 중에도 발행 모달은 닫혀 있고 버튼은 그대로',
              (not ui['modal']) and ui['btn'].strip() == '발행하기', ui)

        pg.wait_for_timeout(9000)
        got = pub_calls(gh) >= base + 2
        dbg = pg.evaluate("() => ({ a: TT.autoPub.state(), pub: TT.autoPub.publishing(),\n            log: document.querySelector('#pub-log').innerText.slice(-160),\n            st: document.querySelector('#pub-state').textContent })")
        check('마지막 변경 뒤 게스트 발행이 저절로 한 번 실행된다(main·gh-pages 2커밋)',
              pub_calls(gh) == base + 2, (pub_calls(gh), dbg))
        doc = gh.read_json(PUB, 'guest/data.json')
        lu = (doc or {}).get('gallery', {}).get('2026-12', {}).get('limitUp', [])
        check('자동 발행된 guest/data.json 에 방금 체크한 상한가가 들어 있다',
              bool(got) and len(lu) == 1 and lu[0].get('date') == '2026-12-07', lu)
        check('발행 중에도 모달은 열리지 않는다', pg.evaluate("() => document.querySelector('#publish').hidden") is True)
        pst = pg.evaluate("() => ({ st: document.querySelector('#pub-state').textContent.trim(),\n            cls: document.querySelector('#pub-state').className,\n            btn: document.querySelector('#btn-publish-go').textContent.trim() })")
        check('#pub-state 가 자동 발행됨으로 바뀐다', '자동 발행됨' in pst['st'] and 'ok' in pst['cls'], pst)
        check('발행 버튼 글자는 그대로(수동 발행 흐름 유지)', pst['btn'] == '발행하기', pst['btn'])
        check('자동 발행 뒤 변경 표시가 내려간다', pg.evaluate("() => TT.autoPub.state()['dirty']") is False)

        # ------------------------------------------------ 2. 연달아 고치면 한 번만
        print('\n[2] 연달아 고치면 마지막 변경 뒤 한 번만')
        before = pub_calls(gh)
        toggle(pg, '2026-12-06', 'img-02')
        pg.wait_for_timeout(1400)
        toggle(pg, '2026-12-05', 'img-01')
        pg.wait_for_timeout(400)
        check('두 번째 체크 직후에도 아직 발행 전', pub_calls(gh) == before, pub_calls(gh))
        pg.wait_for_timeout(16000)         # 동기화 + 4.5초 대기 + 발행이 끝날 시간
        check('체크를 연달아 해도 발행은 한 번뿐(타이머 리셋)', pub_calls(gh) == before + 2, pub_calls(gh) - before)
        doc = gh.read_json(PUB, 'guest/data.json')
        lu = (doc or {}).get('gallery', {}).get('2026-12', {}).get('limitUp', [])
        check('한 번의 발행에 세 건이 모두 담긴다', len(lu) == 3, [x.get('date') for x in lu])

        # ------------------------------------------------ 3. 발행 중 추가 변경 → 한 번 더
        print('\n[3] 발행 중에 또 고치면 끝난 뒤 한 번 더')
        before = pub_calls(gh)
        gh.delay = 0.05                     # 발행이 길게 걸리도록 응답을 늦춘다
        pg.evaluate("() => { TT.autoPub.run(); }")
        pg.wait_for_timeout(500)
        pg.evaluate("() => { TT.autoPub.run(); }")     # publishing 중 → pending
        pg.wait_for_timeout(200)
        st3 = pg.evaluate("() => TT.autoPub.state()")
        check('발행 중에 들어온 요청은 pending 으로 잡힌다', st3['pending'] is True, st3)
        gh.delay = 0
        pg.wait_for_timeout(14000)          # 첫 발행 + 0.8초 뒤 한 번 더
        check('발행이 끝난 뒤 한 번 더 발행해 변경을 빠뜨리지 않는다', pub_calls(gh) == before + 4, pub_calls(gh) - before)

        errs_ctx = [e for e in errs if e[0] == 'pageerror']
        check('관리자 화면 JS 예외 없음', not errs_ctx, errs_ctx[:2])
        ctx.close()

        # ------------------------------------------------ 4. 게스트 모드에서는 안 한다
        print('\n[4] 게스트 모드 — 자동 발행 안 함')
        gh4 = FakeGitHub()
        ctx4 = new_context(b, mobile=True, gh=gh4)
        gh4.route(ctx4)
        pg4 = ctx4.new_page()
        collect_errors(pg4, errs)
        pg4.goto(harness.ORIGIN + '/index.html', wait_until='load')
        unlock(pg4, '2027')
        pg4.wait_for_timeout(1500)
        g4 = pg4.evaluate("() => ({ mode: TT.state.mode, sched: TT.autoPub.schedule(),\n            run: TT.autoPub.run() })")
        check('게스트 모드에서는 자동 발행을 예약하지 않는다', g4['mode'] == 'guest' and g4['sched'] is False, g4)
        pg4.wait_for_timeout(1500)
        check('게스트 모드에서도 발행 커밋이 없다', pub_calls(gh4) == 0, pub_calls(gh4))
        ctx4.close()

        b.close()
    httpd.shutdown()

    print('\n[5] 콘솔 오류')
    check('콘솔 오류 0건(없는 파일 404 제외)', not [e for e in errs if e[0] == 'error'
                                                 and '404' not in (e[1] or '')], errs[:2])

    ok = sum(1 for r in RESULTS if r[1])
    print('\n결과: %d / %d 통과' % (ok, len(RESULTS)))
    fails = [r[0] for r in RESULTS if not r[1]]
    if fails:
        print('실패: ' + ', '.join(fails))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(run())
