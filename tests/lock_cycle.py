#!/usr/bin/env python3
"""잠금 화면 토리 인사 순환 실측 — 문구가 몇 초마다 바뀌는지 시간축으로 찍는다.

문구별 표시 시간은 LOCK_GREET_MS(2.8 · 2.8 · 3.0 · 2.8초)를 따른다.

사용:
    python3 tests/lock_cycle.py                        # 로컬 index.html
    python3 tests/lock_cycle.py https://tori30.com/    # 라이브
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness  # noqa: E402
from harness import sync_playwright  # noqa: E402

ROOT = harness.ROOT
SHOTS = os.path.join(ROOT, 'tests', 'out')
URL = sys.argv[1] if len(sys.argv) > 1 else None
SECONDS = float(sys.argv[2]) if len(sys.argv) > 2 else 10.5
WIDTH = int(sys.argv[3]) if len(sys.argv) > 3 else 1440

# 페이지 안에서 직접 바뀐 시각을 잰다(스크린샷·폴링 지연이 섞이지 않게)
WATCH = """(sec) => new Promise((resolve) => {
    const el = document.querySelector('.tori-bubble.is-lock');
    const txt = el && (el.querySelector('.tb-txt') || el);
    if (!txt) return resolve(null);
    const cs = getComputedStyle(el);
    const t0 = performance.now();
    const out = [{ ms: 0, t: txt.textContent.trim(), dur: cs.animationDuration }];
    const mo = new MutationObserver(() => {
        out.push({ ms: Math.round(performance.now() - t0), t: txt.textContent.trim(),
                   dur: getComputedStyle(el).animationDuration });
    });
    mo.observe(txt, { childList: true, characterData: true, subtree: true });
    setTimeout(() => {
        mo.disconnect();
        resolve({ anim: [cs.animationName, cs.animationDuration], op: cs.opacity,
                  win: innerWidth, changes: out,
                  ms: (window.TT && TT.lockGreetings && TT.lockGreetings.ms) || null,
                  list: (window.TT && TT.lockGreetings && TT.lockGreetings.list) || null });
    }, sec * 1000);
})"""


def main():
    os.makedirs(SHOTS, exist_ok=True)
    httpd = harness.serve()
    url = URL or (harness.ORIGIN + '/index.html')
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        ctx = b.new_context(viewport={'width': WIDTH, 'height': 844 if WIDTH < 500 else 900})
        pg = ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(url, wait_until='load')
        pg.wait_for_timeout(200)
        res = pg.evaluate(WATCH, SECONDS)
        print('url:', url)
        if not res:
            print('RESULT: FAIL — 잠금 화면 말풍선을 찾지 못했다')
            return 1
        print('animation:', res['anim'], '보이는 중 opacity:', res['op'])
        print('문구별 표시 시간(ms):', res['ms'])
        for c in res['changes']:
            print('  %6.2fs  %-4s %s' % (c['ms'] / 1000.0, c['dur'], c['t']))
        gaps = [round((res['changes'][i + 1]['ms'] - res['changes'][i]['ms']) / 1000.0, 2)
                for i in range(len(res['changes']) - 1)]
        print('간격(초):', gaps)
        # 각 간격은 그 순간 떠 있던 문구의 표시 시간과 같아야 한다 (첫 간격은 관측이 주기 중간에 시작돼 짧다)
        want = res['ms'] or []
        lines = res['list'] or []
        steady, bad = [], []
        for i in range(len(gaps)):
            line = res['changes'][i]['t']
            idx = lines.index(line) if line in lines else i % max(len(want), 1)
            exp = (want[idx] if idx < len(want) else 0) / 1000.0
            steady.append((line[:12], gaps[i], exp))
            if i >= 1 and abs(gaps[i] - exp) > 0.35:
                bad.append((line[:12], gaps[i], exp))
        print('기대 간격:', [round(w / 1000.0, 2) for w in want])
        # 문구가 다 펼쳐진 순간의 화면을 문구 수만큼 남긴다
        for i in range(len(lines) or 3):
            try:
                pg.wait_for_function(
                    "(prev) => { const t = document.querySelector('.tori-bubble.is-lock .tb-txt');"
                    " return t && t.textContent.trim() !== prev; }",
                    arg=pg.evaluate("() => document.querySelector('.tori-bubble.is-lock .tb-txt').textContent.trim()"),
                    timeout=4500)
            except Exception:
                pass
            pg.wait_for_timeout(350)
            pg.screenshot(path=os.path.join(SHOTS, 'lock-cycle-%d-%dpx.png' % (i + 1, WIDTH)))
        print('errors:', errs[:4])
        b.close()
    httpd.shutdown()
    ok = len(gaps) >= 2 and not bad
    print('RESULT:', 'OK — %s 순서로 %d개 문구가 이어진다'
          % (' → '.join('%.1f초' % (w / 1000.0) for w in want), len(want)) if ok
          else 'FAIL — 주기를 확인하세요 (%s)' % (bad or gaps,))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
