#!/usr/bin/env python3
"""market.json — 코스피 · 코스닥 · 코스피200 선물 · 미국 3대 지수 · 오늘 날씨 수집기.

대시보드(`index.html`)의 `📡 현재 지수 불러오기`가 이 파일을 읽습니다.
  · 코스피 · 코스닥 · 코스피200 선물 : 네이버 금융 모바일 API (m.stock.naver.com)
  · 나스닥 · 다우 · S&P 500         : 야후 파이낸스 차트 API
  · 관심종목 현재가                  : watchlist.txt + stock-journal--data 최신 날짜 watchlist 의 이름 → 네이버 자동완성/시세
  · 오늘 날씨 한 줄(광교)            : Open-Meteo 현재 날씨 (API 키 없음)

원칙
  · 조회하지 못한 지수는 파일에 넣지 않습니다. 수치를 지어내지 않습니다.
  · 국내 지수(코스피·코스닥)를 둘 다 실패하면 기존 market.json 을 덮어쓰지 않습니다.
  · us_summary 의 핵심 이슈·상승/하락 섹터·한 줄 요약은 사람이 적는 값이라,
    같은 미국장(as_of) 안에서는 기존 market.json 값을 그대로 보존하고(10분 자동 갱신이 문장을 덮어쓰지 않게),
    새 미국장이 시작됐거나 비어 있을 때만 새로 읽은 값으로 채웁니다.
  · 관심종목 시세(watchlist_quotes)도 기존 값을 보존하고, 새로 읽은 것만 덮어씁니다.
  · 관심종목 이름은 watchlist.txt(이 기기 개인 목록, gitignore)와 함께
    stock-journal--data 의 가장 최근 날짜 엔트리에 적힌 scenario.watchlist 를 동적으로 읽습니다.
    (2026-12-23: 12/23 관심종목 11종목이 watchlist.txt 에 없어 시세가 비어 있던 것을 보완)
    기본 실행(이름 목록 인자 없음)에서는 현재 목록에 없는 지난 시세는 정리해 파일이 커지지 않게 합니다.
  · 날씨는 지수를 모두 읽은 뒤에 5초 타임아웃으로 조회합니다 — 날씨가 늦거나 실패해도
    지수 수집을 막지 않고, 실패하면 기존 weather 값을 그대로 둡니다.
  · 표준 라이브러리만 사용합니다(워크플로에서 pip 설치 불필요).

사용 예
  python3 scripts/fetch_market.py                # 저장소 루트의 market.json 갱신
  python3 scripts/fetch_market.py --dry-run      # 파일을 쓰지 않고 결과만 출력
  python3 scripts/fetch_market.py --out a.json   # 다른 경로에 저장
  python3 scripts/fetch_market.py --watchlist "삼성전자,SK하이닉스"
  python3 scripts/fetch_market.py --no-journal   # 매매일지 최신 관심종목 이름 조회는 건너뛴다
  python3 scripts/fetch_market.py --no-weather   # 날씨 조회는 건너뛴다
"""
import argparse
import datetime
import json
import os
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

KST = datetime.timezone(datetime.timedelta(hours=9))

NAVER_INDEX = 'https://m.stock.naver.com/api/index/{code}/basic'
NAVER_STOCK = 'https://m.stock.naver.com/api/stock/{code}/basic'
NAVER_AC = 'https://ac.stock.naver.com/ac?q={q}&target=stock'
YAHOO_CHART = 'https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range=1d'
UA = 'Mozilla/5.0 (compatible; ToriTradeSetupLog/1.0; +https://tori103.github.io/tori/)'

# 매매일지 데이터 저장소(비공개) — 최신 날짜의 관심종목 목록을 여기서 읽는다.
JOURNAL_REPO = 'tori103/stock-journal--data'
JOURNAL_DIR = 'journal/v3'

US_INDICES = [
    ('^DJI', '다우'),
    ('^IXIC', '나스닥'),
    ('^GSPC', 'S&P 500'),
]

# 미국 섹터 ETF — 상승/하락 섹터를 자동으로 골라내는 데 쓴다.
US_SECTORS = [
    ('XLK', '반도체·기술'),
    ('XLF', '금융'),
    ('XLE', '에너지'),
    ('XLV', '헬스케어'),
    ('XLY', '경기소비재'),
    ('XLP', '필수소비재'),
    ('XLI', '산업재'),
    ('XLB', '소재'),
    ('XLRE', '부동산'),
    ('XLU', '유틸리티'),
    ('XLC', '커뮤니케이션'),
]

NEWS_RSS = 'https://news.google.com/rss/search?q={q}&hl=ko&gl=KR&ceid=KR:ko'
NEWS_QUERY = '미국 증시 나스닥'

# 오늘 날씨 — 광교(수원 영통) 좌표. API 키가 필요 없는 Open-Meteo.
WEATHER_URL = ('https://api.open-meteo.com/v1/forecast'
               '?latitude=37.2860&longitude=127.0470'
               '&current=temperature_2m,weather_code'
               '&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max'
               '&timezone=Asia%2FSeoul&forecast_days=1')
WEATHER_PLACE = '광교'
WEATHER_TIMEOUT = 5          # 초 — 날씨가 지수 수집을 막지 않게 짧게 끊는다
WMO_RAIN = {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99}
WMO_SNOW = {71, 73, 75, 77, 85, 86}
WMO_FOG = {45, 48}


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
    """지수 표시용 — 천 단위 쉼표, 소수 둘째 자리."""
    try:
        return '{:,.2f}'.format(float(v))
    except (TypeError, ValueError):
        return str(v)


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
    """네이버 지수/선물 기본 정보 → 대시보드용 dict."""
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


def yahoo_quote(symbol):
    """야후 차트 → (현재가, 등락률, 기준시각 ISO, 읽기 좋은 기준일)."""
    data = http_json(YAHOO_CHART.format(symbol=urllib.parse.quote(symbol)))
    result = ((data or {}).get('chart') or {}).get('result') or []
    if not result:
        raise ValueError('야후: chart.result 없음 (%s)' % symbol)
    meta = result[0].get('meta') or {}
    price = meta.get('regularMarketPrice')
    if price is None:
        raise ValueError('야후: regularMarketPrice 없음 (%s)' % symbol)
    pct = to_float(meta.get('regularMarketChangePercent'))
    ts = meta.get('regularMarketTime')
    offset = int(meta.get('gmtoffset') or 0)
    as_of = ''
    traded_at = ''
    if ts:
        local = datetime.datetime.fromtimestamp(int(ts), datetime.timezone.utc) + datetime.timedelta(seconds=offset)
        as_of = local.strftime('%m/%d') + ' 마감(미국)'
        traded_at = local.replace(tzinfo=datetime.timezone(datetime.timedelta(seconds=offset))).isoformat()
    return price, pct, traded_at, as_of


def yahoo_nasdaq():
    price, pct, traded_at, as_of = yahoo_quote('^IXIC')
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


def us_news(limit=3):
    """구글 뉴스 RSS에서 미국 증시 헤드라인 3개 (제목만, 기사 내용은 가져오지 않는다)."""
    import re
    url = NEWS_RSS.format(q=urllib.parse.quote(NEWS_QUERY))
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'ko-KR,ko;q=0.9'})
    with urllib.request.urlopen(req, timeout=15) as res:
        xml = res.read().decode('utf-8', 'ignore')
    raw = re.findall(r'<item>.*?<title>(.*?)</title>', xml, re.S)
    out = []
    for t in raw:
        t = re.sub(r'<!\[CDATA\[(.*?)\]\]>', r'\1', t, flags=re.S)
        t = re.sub(r'\s+-\s+[^-]{1,30}$', '', t).strip()   # “ - 연합뉴스” 꼬리 제거
        if not t or t in out:
            continue
        out.append(t)
        if len(out) >= limit:
            break
    return out


def us_sector_moves():
    """섹터 ETF 등락률 → 상승 상위 3 / 하락 하위 3 섹터 이름."""
    rows = []
    for symbol, name in US_SECTORS:
        try:
            _price, pct, _t, _label = yahoo_quote(symbol)
            if pct is not None:
                rows.append((name, pct))
        except Exception:                             # noqa: BLE001 — 섹터는 참고값
            continue
    if len(rows) < 4:
        return [], []
    rows.sort(key=lambda r: r[1], reverse=True)
    up = ['%s %+.1f%%' % (n, p) for n, p in rows[:3] if p > 0]
    down = ['%s %+.1f%%' % (n, p) for n, p in rows[-3:] if p < 0]
    down.reverse()
    return up, down


def us_summary(existing):
    """미국 3대 지수 · 핵심 이슈(헤드라인) · 상승/하락 섹터를 담는다."""
    old = existing if isinstance(existing, dict) else {}
    indices = []
    as_of = ''
    for symbol, name in US_INDICES:
        try:
            price, pct, _traded_at, label = yahoo_quote(symbol)
            indices.append({
                'name': name,
                'value': fmt_index(price),
                'change_pct': None if pct is None else round(pct, 2),
            })
            if symbol == '^IXIC' and label:
                as_of = label
        except Exception as exc:                      # noqa: BLE001
            print('  ✗ %-8s 조회 실패 — %s: %s' % (name, type(exc).__name__, exc), file=sys.stderr)
    if not indices:
        return None

    try:
        issues = us_news(3)
    except Exception as exc:                          # noqa: BLE001
        issues = []
        print('  ✗ 뉴스 헤드라인 조회 실패 — %s: %s' % (type(exc).__name__, exc), file=sys.stderr)
    up, down = us_sector_moves()

    old_as_of = str(old.get('as_of') or '')
    new_as_of = as_of or old_as_of
    same_session = bool(old_as_of) and new_as_of == old_as_of

    def keep_list(key, fresh):
        """같은 미국장(as_of) 안에서는 기존 한국어 이슈·섹터를 그대로 둔다.
        10분마다 도는 자동 갱신이 사람이 적어 둔 문장을 덮어쓰지 않게."""
        old_list = [str(x) for x in (old.get(key) or []) if str(x).strip()]
        if same_session and old_list:
            return old_list
        return fresh or old_list

    return {
        'as_of': new_as_of,
        'indices': indices,
        'issues': keep_list('issues', issues),
        'sectors_up': keep_list('sectors_up', up),
        'sectors_down': keep_list('sectors_down', down),
        'note': str(old.get('note') or ''),
    }


def weather_phrase(code, temp, prob):
    """WMO 코드 → 대시보드 말풍선에 넣을 짧은 한 줄(18자 이내 — 390px 모바일에서도 한 줄)."""
    place = WEATHER_PLACE
    t = None if temp is None else int(round(float(temp)))
    temp_txt = ('' if t is None else ' · %d°C' % t)
    if code in WMO_SNOW:
        return '오늘 %s 눈 · 길 조심!' % place
    if code in WMO_RAIN:
        return '오늘 %s 비 · 우산 챙겨!' % place
    if code in WMO_FOG:
        return '오늘 %s 안개 · 서행!' % place
    if code == 0:
        return '오늘 %s 맑음%s' % (place, temp_txt)
    if code in (1, 2):
        return '오늘 %s 구름조금%s' % (place, temp_txt)
    if code == 3:
        return '오늘 %s 흐림%s' % (place, temp_txt)
    if prob is not None and prob >= 60:
        return '오늘 %s 비 · 우산 챙겨!' % place
    return '오늘 %s 구름조금%s' % (place, temp_txt)


def today_weather():
    """오늘 광교 날씨 한 줄. 읽지 못하면 예외를 그대로 올린다(가짜 값 금지)."""
    data = http_json(WEATHER_URL, timeout=WEATHER_TIMEOUT, tries=1)
    cur = data.get('current') or {}
    daily = data.get('daily') or {}
    code = cur.get('weather_code')
    if code is None:
        codes = daily.get('weather_code') or []
        code = codes[0] if codes else None
    if code is None:
        raise ValueError('날씨: weather_code 없음')
    code = int(code)
    temp = cur.get('temperature_2m')
    if temp is None:
        highs = daily.get('temperature_2m_max') or []
        temp = highs[0] if highs else None
    probs = daily.get('precipitation_probability_max') or []
    prob = probs[0] if probs else None
    line = weather_phrase(code, temp, prob)
    if len(line) > 22:
        line = line[:21].rstrip() + '…'
    return {
        'weather': line,
        'weather_date': datetime.datetime.now(KST).strftime('%Y-%m-%d'),
        'weather_place': WEATHER_PLACE,
        'weather_source': 'open-meteo',
        'weather_code': code,
        'weather_temp': None if temp is None else round(float(temp), 1),
    }


def apply_weather(doc, existing, enabled):
    """지수를 다 읽은 뒤 날씨를 붙인다. 실패하면 기존 값을 그대로 둔다."""
    old = {k: existing[k] for k in ('weather', 'weather_date', 'weather_place', 'weather_source')
           if existing.get(k)}
    if not enabled:
        doc.update(old)
        if old:
            print('  · 날씨  건너뜀 (--no-weather) — 기존 값 유지')
        return
    try:
        w = today_weather()
        doc.update(w)
        print('  ✓ 날씨  %s' % w['weather'])
    except Exception as exc:                          # noqa: BLE001 — 날씨는 참고값
        doc.update(old)
        print('  ✗ 날씨  조회 실패 — %s: %s%s' % (type(exc).__name__, exc,
              ' (기존 값 유지)' if old else ' (생략)'), file=sys.stderr)


def read_watchlist(path):
    """watchlist.txt — 한 줄에 종목명 하나, '#'은 주석."""
    if not path or not os.path.exists(path):
        return []
    out = []
    with open(path, encoding='utf-8') as fh:
        for line in fh:
            name = line.split('#')[0].strip()
            if name and name not in out:
                out.append(name)
    return out


def _journal_via_gh(path):
    """비공개 데이터 저장소(stock-journal--data)의 JSON을 gh CLI로 읽는다. 실패하면 None."""
    try:
        import subprocess
        out = subprocess.run(['gh', 'api', '-H', 'Accept: application/vnd.github.raw',
                              'repos/%s/contents/%s' % (JOURNAL_REPO, path)],
                             capture_output=True, timeout=20)
        if out.returncode != 0 or not out.stdout.strip():
            return None
        return json.loads(out.stdout.decode('utf-8'))
    except Exception:                                 # noqa: BLE001 — gh가 없거나 오프라인
        return None


def _journal_local(root, path):
    """로컬 clone(work/data-pub 등)에서 같은 파일을 읽는다. 없으면 None."""
    for cand in (os.environ.get('TORI_JOURNAL_DATA'),
                 os.path.join(root, '..', 'data-pub'),
                 os.path.join(root, '..', 'data-recovery')):
        if not cand:
            continue
        p = os.path.join(cand, *path.split('/'))
        if os.path.exists(p):
            try:
                with open(p, encoding='utf-8') as fh:
                    return json.load(fh)
            except Exception:                         # noqa: BLE001
                return None
    return None


def _journal_entries(doc):
    es = doc.get('entries') if isinstance(doc, dict) else None
    if isinstance(es, dict):
        return list(es.items())
    if isinstance(es, list):
        return [(str(e.get('date') or ''), e) for e in es if isinstance(e, dict)]
    return []


def read_journal_watchlist(root):
    """stock-journal--data 의 가장 최근 날짜 엔트리에 적힌 관심종목(scenario.watchlist) 이름.
    gh CLI로 최신 원본을 먼저 읽고, 안 되면 로컬 clone을 본다."""
    idx = _journal_via_gh(JOURNAL_DIR + '/index.json')
    use_gh = isinstance(idx, dict)
    if not use_gh:
        idx = _journal_local(root, JOURNAL_DIR + '/index.json')
    months = list(idx.get('months') or []) if isinstance(idx, dict) else []

    def get(path):
        doc = _journal_via_gh(path) if use_gh else None
        return doc if isinstance(doc, dict) else _journal_local(root, path)

    best_date, best_names = '', []
    for m in sorted(months)[-3:]:
        doc = get(JOURNAL_DIR + '/%s.json' % m)
        for ds, ent in _journal_entries(doc):
            wl = ((ent or {}).get('scenario') or {}).get('watchlist') or []
            names = []
            for w in wl:
                nm = str((w or {}).get('name') or '').strip()
                if nm and nm not in names:
                    names.append(nm)
            if names and ds > best_date:
                best_date, best_names = str(ds), names
    return best_names


def stock_quote(name):
    """이름 → 현재가·등락률 (네이버 자동완성으로 코드를 찾는다)."""
    data = http_json(NAVER_AC.format(q=urllib.parse.quote(name)))
    items = (data or {}).get('items') or []
    pick = None
    for it in items:
        if it.get('name') == name and it.get('nationCode') == 'KOR':
            pick = it
            break
    if pick is None and items:
        pick = items[0]
    if not pick or not pick.get('code'):
        raise ValueError('%s: 종목 코드를 찾지 못함' % name)
    basic = http_json(NAVER_STOCK.format(code=urllib.parse.quote(str(pick['code']))))
    price = basic.get('closePrice')
    if price in (None, ''):
        raise ValueError('%s: closePrice 없음' % name)
    pct = to_float(basic.get('fluctuationsRatio'))
    return pick.get('name') or name, {
        'name': pick.get('name') or name,
        'code': str(pick.get('code')),
        'value': str(price).strip(),
        'change_pct': pct,
        'trend': trend_of(pct),
        'as_of': as_of_label(basic.get('localTradedAt'), basic.get('marketStatus')),
    }


def watchlist_quotes(names, existing, prune=False):
    prev = existing if isinstance(existing, dict) else {}
    out = {} if prune else dict(prev)
    got = 0
    for name in names:
        try:
            key, quote = stock_quote(name)
            out[key] = quote
            got += 1
            print('  ✓ %-12s %s (%s)' % (key, quote['value'],
                  '—' if quote.get('change_pct') is None else '%+.2f%%' % quote['change_pct']))
        except Exception as exc:                      # noqa: BLE001
            # 읽지 못하면 같은 이름의 지난 시세가 있으면 그대로 둔다
            if name in prev:
                out[name] = prev[name]
            else:
                for k, v in prev.items():
                    if isinstance(v, dict) and str(v.get('name') or k).strip() == name:
                        out[k] = v
            print('  ✗ %-12s 시세 조회 실패 — %s: %s' % (name, type(exc).__name__, exc), file=sys.stderr)
    if prune and not out:
        return dict(prev) if prev else None
    return out if (got or out) else None


def load_existing(out_path):
    try:
        with open(out_path, encoding='utf-8') as fh:
            return json.load(fh)
    except Exception:                                 # noqa: BLE001
        return {}


def build(out_path, watch_names, weather=True, prune_watch=False):
    now = datetime.datetime.now(KST)
    existing = load_existing(out_path)
    doc = {
        'app': 'stock-journal-market',
        'schema': 2,
        'source': '네이버 금융(코스피·코스닥·코스피200 선물·관심종목) · 야후 파이낸스(미국 지수) · 오픈메테오(광교 날씨)',
        'generated_at': now.replace(microsecond=0).isoformat(),
        'generated_at_kst': now.strftime('%Y-%m-%d %H:%M'),
        'stamp': now.strftime('%m/%d %H:%M'),
    }
    missing = []

    for key, fn in (
        ('kospi', lambda: naver_index('KOSPI', '코스피')),
        ('kosdaq', lambda: naver_index('KOSDAQ', '코스닥')),
        ('futures', lambda: naver_index('FUT', '코스피 200 선물')),
        ('nasdaq', yahoo_nasdaq),
    ):
        try:
            doc[key] = fn()
            item = doc[key]
            print('  ✓ %-7s %s (%s) %s' % (key, item['value'],
                  '—' if item.get('change_pct') is None else '%+.2f%%' % item['change_pct'],
                  item.get('as_of') or ''))
        except Exception as exc:                      # noqa: BLE001
            missing.append(key)
            print('  ✗ %-7s 조회 실패 — %s: %s' % (key, type(exc).__name__, exc), file=sys.stderr)

    if 'kospi' in missing and 'kosdaq' in missing:
        if os.path.exists(out_path):
            print('코스피·코스닥을 모두 읽지 못했습니다 — 기존 %s 을 그대로 둡니다.' % out_path, file=sys.stderr)
            return None, missing
        print('코스피·코스닥을 모두 읽지 못했습니다 — 파일을 만들지 않습니다.', file=sys.stderr)
        return None, missing

    us = us_summary(existing.get('us_summary'))
    if us:
        doc['us_summary'] = us
        print('  ✓ 미국 지수 %d개 · 이슈 %d · 섹터 %d/%d' % (
            len(us['indices']), len(us['issues']), len(us['sectors_up']), len(us['sectors_down'])))
    else:
        missing.append('us_summary')

    if watch_names:
        quotes = watchlist_quotes(watch_names, existing.get('watchlist_quotes'), prune=prune_watch)
        if quotes:
            doc['watchlist_quotes'] = quotes
    elif existing.get('watchlist_quotes'):
        doc['watchlist_quotes'] = existing['watchlist_quotes']   # 이름 목록이 없으면 지난 시세 보존

    apply_weather(doc, existing, weather)                    # 지수를 다 읽은 뒤에 붙인다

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
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(here)
    ap = argparse.ArgumentParser(description='코스피·코스닥·코스피200 선물·미국 지수 → market.json')
    ap.add_argument('--out', default=os.path.join(root, 'market.json'),
                    help='저장 경로 (기본: 저장소 루트 market.json)')
    ap.add_argument('--watchlist', default='',
                    help='관심종목 이름을 쉼표로 (없으면 watchlist.txt 사용)')
    ap.add_argument('--watchlist-file', default=os.path.join(root, 'watchlist.txt'),
                    help='관심종목 이름 목록 파일 (기본: watchlist.txt)')
    ap.add_argument('--no-watchlist', action='store_true', help='관심종목 시세는 건너뛴다')
    ap.add_argument('--no-journal', action='store_true',
                    help='stock-journal--data 최신 날짜 watchlist 이름은 읽지 않는다')
    ap.add_argument('--no-weather', action='store_true', help='오늘 날씨 한 줄은 조회하지 않는다')
    ap.add_argument('--dry-run', action='store_true', help='파일을 쓰지 않고 결과만 출력')
    args = ap.parse_args(argv)

    names = []
    prune_watch = False
    if not args.no_watchlist:
        if args.watchlist.strip():
            names = [x.strip() for x in args.watchlist.split(',') if x.strip()]
        else:
            names = read_watchlist(args.watchlist_file)
            if not args.no_journal:
                jnames = read_journal_watchlist(root)
                for nm in jnames:
                    if nm not in names:
                        names.append(nm)
                if jnames:
                    print('  · 매매일지 최신 관심종목 %d종목을 함께 조회합니다: %s' % (len(jnames), ', '.join(jnames)))
            prune_watch = True          # 기본 실행 — 지금 목록에 없는 지난 시세는 정리

    print('지수 조회 — %s' % datetime.datetime.now(KST).strftime('%Y-%m-%d %H:%M KST'))
    doc, missing = build(args.out, names, weather=not args.no_weather, prune_watch=prune_watch)
    if doc is None:
        return 2

    text = json.dumps(doc, ensure_ascii=False, indent=2)
    if args.dry_run:
        print(text)
    else:
        write_atomic(args.out, doc)
        print('저장 — %s' % args.out)

    if missing:
        print('일부 항목을 읽지 못했습니다: %s' % ', '.join(missing), file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
