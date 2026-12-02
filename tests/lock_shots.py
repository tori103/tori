#!/usr/bin/env python3
"""잠금 화면 수정 확인 — 데스크톱·모바일 스크린샷과 24시간 유지 검사."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness  # noqa: E402
from harness import sync_playwright, serve, new_context, OUT, ORIGIN  # noqa: E402

os.makedirs(OUT, exist_ok=True)


def main():
    httpd = serve()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            for label, mobile in (('desktop', False), ('mobile', True)):
                ctx = new_context(browser, mobile=mobile)
                pg = ctx.new_page()
                pg.goto(ORIGIN + '/index.html', wait_until='load')
                pg.wait_for_timeout(600)
                info = pg.evaluate("""() => {
                    const logo = document.querySelector('.lock-logo');
                    const img = logo.querySelector('img');
                    const btn = document.querySelector('#lock-submit');
                    const card = document.querySelector('.lock-card').getBoundingClientRect();
                    return {
                      logo: [logo.getBoundingClientRect().width, logo.getBoundingClientRect().height],
                      imgNatural: [img.naturalWidth, img.naturalHeight],
                      sub: !!document.querySelector('.lock-sub'),
                      note: !!document.querySelector('.lock-note'),
                      label: document.querySelector('.lock-keep span').textContent,
                      btnText: btn.innerText.trim(),
                      btnAria: btn.getAttribute('aria-label'),
                      iconSize: getComputedStyle(btn.querySelector('.lock-ico')).fontSize,
                      card: [Math.round(card.x), Math.round(card.y), Math.round(card.width), Math.round(card.height)],
                    };
                }""")
                print(label, info)
                path = os.path.join(OUT, 'lock-%s-final.png' % label)
                pg.locator('#lock-screen').screenshot(path=path)
                print('  →', path)

                # 24시간 유지: 체크 후 해제 → 저장된 만료 시각이 약 24시간 뒤인지
                pg.check('#lock-keep')
                pg.fill('#lock-input', '1119')
                pg.click('#lock-submit')
                pg.wait_for_function("() => !document.documentElement.hasAttribute('data-locked')", timeout=8000)
                keep = pg.evaluate("""() => {
                    const until = parseInt(localStorage.getItem('tori.stockjournal.lockuntil') || '0', 10);
                    return Math.round((until - Date.now()) / 3600000 * 10) / 10;
                }""")
                print('  유지 시간(시간):', keep)
                ctx.close()
            browser.close()
    finally:
        httpd.shutdown()


if __name__ == '__main__':
    main()
