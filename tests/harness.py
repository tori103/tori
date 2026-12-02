#!/usr/bin/env python3
"""테스트 공용 도구 — 로컬 HTTP 서버 + Playwright 브라우저 + GitHub API 목.

실제 저장소·토큰 없이 동기화/발행 흐름을 검사할 수 있도록
api.github.com 요청을 메모리 저장소(FakeGitHub)로 잇습니다.
"""
import base64
import functools
import json
import os
import socketserver
import threading
import time

_PW_LIBS = '/workspace/.cache/pw-libs/root/usr/lib/x86_64-linux-gnu'
if os.path.isdir(_PW_LIBS):
    os.environ['LD_LIBRARY_PATH'] = _PW_LIBS + (':' + os.environ['LD_LIBRARY_PATH'] if os.environ.get('LD_LIBRARY_PATH') else '')

from playwright.sync_api import sync_playwright  # noqa: E402,F401
import http.server  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # work/tori-publish
OUT = os.path.join(ROOT, 'tests', 'out')
ASSETS = os.path.join(ROOT, 'tests', 'assets')
PORT = 8099
ORIGIN = 'http://127.0.0.1:%d' % PORT


class _Server(socketserver.TCPServer):
    allow_reuse_address = True


class _Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    global ORIGIN, PORT
    os.makedirs(OUT, exist_ok=True)
    handler = functools.partial(_Handler, directory=ROOT)
    httpd = None
    for port in range(8099, 8140):
        try:
            httpd = _Server(('127.0.0.1', port), handler)
            PORT = port
            ORIGIN = 'http://127.0.0.1:%d' % port
            break
        except OSError:
            continue
    if httpd is None:
        raise RuntimeError('no free port')
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def b64(data):
    return base64.b64encode(data).decode()


class FakeGitHub:
    """api.github.com 목 — repos/{owner}/{repo} 파일을 메모리에 둔다."""

    def __init__(self):
        self.repos = {}      # 'owner/repo' -> {branch: {path: bytes}}
        self.calls = []
        self.fail_status = None
        self.blobs = {}
        self._pending = {}
        self.delay = 0       # 응답을 늦춰 '동기화 전 첫 화면'을 검사할 때 쓴다(초)

    # ---------- 준비 ----------
    def store(self, repo, path, data, branch='main'):
        self.repos.setdefault(repo, {}).setdefault(branch, {})[path] = data if isinstance(data, bytes) else str(data).encode()

    def files(self, repo, branch='main'):
        return self.repos.get(repo, {}).get(branch, {})

    def read_json(self, repo, path, branch='main'):
        raw = self.files(repo, branch).get(path)
        return json.loads(raw.decode()) if raw else None

    def route(self, context):
        context.route('https://api.github.com/**', self._handle)

    # ---------- 처리 ----------
    def _json(self, route, status, obj):
        route.fulfill(status=status, headers={'content-type': 'application/json'}, body=json.dumps(obj))

    def _handle(self, route, request):
        if self.delay:
            time.sleep(self.delay)
        url = request.url.replace('https://api.github.com', '')
        path_only, _, query = url.partition('?')
        method = request.method
        self.calls.append((method, url))
        if self.fail_status:
            self._json(route, self.fail_status[0], {'message': self.fail_status[1]})
            return
        parts = [p for p in path_only.strip('/').split('/') if p]
        if len(parts) < 3 or parts[0] != 'repos':
            self._json(route, 200, {'ok': True})
            return
        repo = parts[1] + '/' + parts[2]
        rest = parts[3:]
        q = {}
        for kv in query.split('&'):
            if '=' in kv:
                k, v = kv.split('=', 1)
                q[k] = v

        if not rest:
            self._json(route, 200, {'full_name': repo, 'private': repo.endswith('--data'), 'default_branch': 'main',
                                    'permissions': {'admin': True, 'push': True, 'pull': True}})
            return

        if rest[0] == 'contents':
            path = '/'.join(rest[1:])
            branch = q.get('ref', 'main')
            store = self.files(repo, branch)
            if method == 'GET':
                if path in store:
                    data = store[path]
                    self._json(route, 200, {'sha': 'sha:' + path, 'path': path, 'size': len(data),
                                            'encoding': 'base64', 'content': b64(data)})
                elif not path or any(k.startswith(path.rstrip('/') + '/') for k in store):
                    names = sorted(set(k[len(path.rstrip('/')) + 1:].split('/')[0] for k in store
                                       if k.startswith(path.rstrip('/') + '/')))
                    self._json(route, 200, [{'name': n, 'type': 'file'} for n in names])
                else:
                    self._json(route, 404, {'message': 'Not Found'})
                return
            if method == 'PUT':
                body = json.loads(request.post_data or '{}')
                data = base64.b64decode(body.get('content') or '')
                target = q.get('ref') or 'main'
                self.store(repo, path, data, target)
                self._json(route, 201, {'content': {'path': path}, 'commit': {'sha': 'c' + path}})
                return

        if rest[0] == 'git':
            sub = rest[1:]
            branch = sub[-1] if len(sub) > 1 else 'main'
            if sub[0] in ('ref', 'refs'):
                if method == 'PATCH':
                    body = json.loads(request.post_data or '{}')
                    refs = self._pending.pop(body.get('sha'), None)
                    if refs:
                        for p, data in refs.items():
                            self.store(repo, p, data, branch)
                    self._json(route, 200, {'ref': 'refs/heads/' + branch, 'object': {'sha': 'merged'}})
                else:
                    self._json(route, 200, {'ref': 'refs/heads/' + branch, 'object': {'sha': 'parent-' + branch}})
                return
            if sub[0] == 'commits':
                if method == 'POST':
                    body = json.loads(request.post_data or '{}')
                    entries = self._pending.pop('tree:' + str(body.get('tree')), {})
                    sha = 'commit-%d' % (len(self.calls))
                    self._pending[sha] = entries
                    self._json(route, 201, {'sha': sha, 'tree': {'sha': body.get('tree')}})
                else:
                    self._json(route, 200, {'sha': 'parent-' + branch, 'tree': {'sha': 'tree-' + branch}})
                return
            if sub[0] == 'trees':
                if method == 'POST':
                    body = json.loads(request.post_data or '{}')
                    entries = {}
                    for item in body.get('tree', []):
                        entries[item['path']] = self.blobs.get(item['sha'], b'')
                    sha = 'tree-%d' % len(self.calls)
                    self._pending['tree:' + sha] = entries
                    self._json(route, 201, {'sha': sha})
                else:
                    branch = sub[1] if len(sub) > 1 else 'main'
                    self._json(route, 200, {'tree': [{'path': p, 'type': 'blob'} for p in self.files(repo, branch)]})
                return
            if sub[0] == 'blobs':
                if method == 'POST':
                    body = json.loads(request.post_data or '{}')
                    data = base64.b64decode(body.get('content') or '')
                    sha = 'blob-%d' % len(self.calls)
                    self.blobs[sha] = data
                    self._json(route, 201, {'sha': sha})
                else:
                    sha = sub[1]
                    data = self.blobs.get(sha, b'')
                    self._json(route, 200, {'content': b64(data), 'encoding': 'base64'})
                return
        self._json(route, 200, {'ok': True})


def new_context(browser, mobile=False, gh=None, init_script=None):
    if mobile:
        ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True,
                                  user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
    else:
        ctx = browser.new_context(viewport={'width': 1280, 'height': 950})
    if gh:
        ctx.add_init_script("try{localStorage.setItem('tori.stockjournal.github', JSON.stringify(%s));}catch(e){}"
                            % json.dumps({'owner': 'tori103', 'repo': 'stock-journal--data', 'branch': 'main',
                                          'token': 'github_pat_testtoken'}))
    if init_script:
        ctx.add_init_script(init_script)
    return ctx


def collect_errors(page, sink):
    def on_console(m):
        if m.type == 'error':
            loc = getattr(m, 'location', None) or {}
            sink.append((m.type, m.text, loc.get('url', '')))
    page.on('console', on_console)
    page.on('pageerror', lambda e: sink.append(('pageerror', str(e), '')))


def unlock(page, password='1119'):
    page.wait_for_selector('#lock-input', state='visible')
    page.fill('#lock-input', password)
    page.click('#lock-submit')
    page.wait_for_function("() => !document.documentElement.hasAttribute('data-locked')", timeout=8000)


def wait_text(page, text, timeout=8000):
    page.wait_for_function(
        "(t) => document.body.innerText.indexOf(t) >= 0", arg=text, timeout=timeout)
