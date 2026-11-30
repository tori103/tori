#!/usr/bin/env python3
"""market.json — 코스피 · 코스닥 · 나스닥 최신 지수 수집기.

대시보드(`index.html`)의 `📡 현재 지수 불러오기`가 이 파일을 읽습니다.
  · 코스피 · 코스닥 : 네이버 금융 모바일 API (m.stock.naver.com)
  · 나스닥 종합     : 야후 파이낸스 차트 API

원칙
  · 조회하지 못한 지수는 파일에 넣지 않습니다. 수치를 지어내지 않습니다.
  · 코스피·코스닥이 둘 다 실패하면 기존 market.json 을 덮어쓰지 않습니다.
  · 표준 라이브러리만 사용합니다(워크플로에서 pip 설치 불필요).

사용 예
  python3 scripts/fetch_market.py                # 저장소 루트의 market.json 갱신
  python3 scripts/fetch_market.py --dry-run      # 파일을 쓰지 않고 결과만 출력
  python3 scripts/fetch_market.py --out a.json   # 다른 경로에 저장
"""
import argparse
import datetime
import json
import os
import sys
import tempfile
import time
import urllib.error
import urllib.request

KST = datetime.timezone(datetime.timedelta(hours=9))

NAVER_INDEX = 'https://m.stock.naver.com/api/index/{code}/basic'
YAHOO_NASDAQ = 'https://query1.finance.yahoo.com/v8/finance/chart/%5EIXIC?interval=1d&range=1d'
UA = 'Mozilla/5.0 (compatible; ToriTradeSetupLog/1.0; +https://tori103.github.io/tori/)'


def http_json(url, timeout=15, tries=2):
    """JSON을 읽는다. 실패하면 예외를 그대로 올린다(가짜 값 금지)."""
    last = None
    for n in range(tries):
        try:
            req = urllib.request.Request(url, headers={
                'User-Agent': UA,
                'Accept': 'application/json',
                'Accept-Language': 'ko-KR,ko;q=0.9,en;q=0.8',
                'Cache-Control': 'no-cache',
            })
            with urllib.request.urlopen(req, timeout=timeout) as res:
                return json.loads(res.read().decode('utf-8'))
        except Exception as exc:                      # noqa: BLE001 — 재시도 후 보고
            last = exc
            if n + 1 < tries:
                time.sleep(1.5)
    raise last


def trend_of(pct):
    if pct is None:
        return ''
    if pct > 0:
        return 'up'
    if pct < 0:
        return 'down'
    return 'flat'


def to_float(v):
    if v is None:
        return None
    try:
        return float(str(v).replace(',', '').replace('%', '').strip())
    except ValueError:
        return None


def fmt_index(v):
    """지수 표시용 — 소수 둘째 자리, 천 단위 쉼표."""
    return '{:,.2f}'.format(float(v))


def status_label(status):
    k = str(status or '').upper()
    if k in ('CLOSE', 'AFTER_HOURS'):
        return '마감'
    if k in ('OPEN', 'REGULAR'):
        return '장중'
    if k in ('PRE_OPEN', 'PRE'):
        return '장전'
    return ''


def as_of_label(traded_at, status):
    """'11/30 장 마감' 처럼 사람이 읽는 기준 시각."""
    if not traded_at:
        return ''
    try:
        dt = datetime.datetime.fromisoformat(str(traded_at).replace('Z', '+00:00'))
    except ValueError:
        return ''
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=KST)
    dt = dt.astimezone(KST)
    label = status_label(status)
    if label == '마감':
        return dt.strftime('%m/%d') + ' 장 마감'
    if label == '장중':
        return dt.strftime('%m/%d %H:%M') + ' 장중'
    return dt.strftime('%m/%d')


def naver_index(code, name):
    data = http_json(NAVER_INDEX.format(code=code))
    value = data.get('closePrice')
    if value in (None, ''):
        raise ValueError('%s: closePrice 없음' % code)
    pct = to_float(data.get('fluctuationsRatio'))
    status = data.get('marketStatus') or ''
    traded_at = data.get('localTradedAt') or ''
    return {
        'name': data.get('stockName') or name,
        'value': str(value).strip(),
        'change_pct': pct,
        'trend': trend_of(pct),
        'status': status,
        'status_label': status_label(status),
        'as_of': as_of_label(traded_at, status),
        'traded_at': traded_at,
        'source': 'naver',
    }


def yahoo_nasdaq():
    data = http_json(YAHOO_NASDAQ)
    result = ((data or {}).get('chart') or {}).get('result') or []
    if not result:
        raise ValueError('야후: chart.result 없음')
    meta = result[0].get('meta') or {}
    price = meta.get('regularMarketPrice')
    if price is None:
        raise ValueError('야후: regularMarketPrice 없음')
    pct = to_float(meta.get('regularMarketChangePercent'))
    ts = meta.get('regularMarketTime')
    offset = int(meta.get('gmtoffset') or 0)
    as_of = ''
    traded_at = ''
    if ts:
        local = datetime.datetime.fromtimestamp(int(ts), datetime.timezone.utc) + datetime.timedelta(seconds=offset)
        as_of = local.strftime('%m/%d') + ' 마감(미국)'
        traded_at = local.replace(tzinfo=datetime.timezone(datetime.timedelta(seconds=offset))).isoformat()
    return {
        'name': '나스닥 종합',
        'value': fmt_index(price),
        'change_pct': None if pct is None else round(pct, 2),
        'trend': trend_of(pct),
        'status': 'CLOSE',
        'status_label': '마감',
        'as_of': as_of,
        'traded_at': traded_at,
        'source': 'yahoo',
    }


def build(out_path):
    now = datetime.datetime.now(KST)
    doc = {
        'app': 'stock-journal-market',
        'schema': 1,
        'source': '네이버 금융(코스피·코스닥) · 야후 파이낸스(나스닥)',
        'generated_at': now.replace(microsecond=0).isoformat(),
        'generated_at_kst': now.strftime('%Y-%m-%d %H:%M'),
        'stamp': now.strftime('%m/%d %H:%M'),
    }
    missing = []

    for key, fn in (
        ('kospi', lambda: naver_index('KOSPI', '코스피')),
        ('kosdaq', lambda: naver_index('KOSDAQ', '코스닥')),
        ('nasdaq', yahoo_nasdaq),
    ):
        try:
            doc[key] = fn()
            item = doc[key]
            print('  ✓ %-6s %s (%s) %s' % (key, item['value'],
                  '—' if item.get('change_pct') is None else '%+.2f%%' % item['change_pct'],
                  item.get('as_of') or ''))
        except Exception as exc:                      # noqa: BLE001
            missing.append(key)
            print('  ✗ %-6s 조회 실패 — %s: %s' % (key, type(exc).__name__, exc), file=sys.stderr)

    if 'kospi' in missing and 'kosdaq' in missing:
        # 국내 지수를 하나도 못 읽었으면 기존 파일을 지키고 실패로 끝낸다.
        if os.path.exists(out_path):
            print('코스피·코스닥을 모두 읽지 못했습니다 — 기존 %s 을 그대로 둡니다.' % out_path, file=sys.stderr)
            return None, missing
        print('코스피·코스닥을 모두 읽지 못했습니다 — 파일을 만들지 않습니다.', file=sys.stderr)
        return None, missing

    doc['missing'] = missing
    return doc, missing


def write_atomic(path, doc):
    d = os.path.dirname(os.path.abspath(path)) or '.'
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, prefix='.market-', suffix='.json')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as fh:
            json.dump(doc, fh, ensure_ascii=False, indent=2)
            fh.write('\n')
        os.replace(tmp, path)
        try:
            os.chmod(path, 0o644)
        except OSError:
            pass
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def main(argv=None):
    ap = argparse.ArgumentParser(description='코스피·코스닥·나스닥 최신 지수 → market.json')
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument('--out', default=os.path.join(os.path.dirname(here), 'market.json'),
                    help='저장 경로 (기본: 저장소 루트 market.json)')
    ap.add_argument('--dry-run', action='store_true', help='파일을 쓰지 않고 결과만 출력')
    args = ap.parse_args(argv)

    print('지수 조회 — %s' % datetime.datetime.now(KST).strftime('%Y-%m-%d %H:%M KST'))
    doc, missing = build(args.out)
    if doc is None:
        return 2

    text = json.dumps(doc, ensure_ascii=False, indent=2)
    if args.dry_run:
        print(text)
    else:
        write_atomic(args.out, doc)
        print('저장 — %s' % args.out)

    if missing:
        print('일부 지수를 읽지 못했습니다: %s' % ', '.join(missing), file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
