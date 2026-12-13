#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""대전 서구 사이트 로컬 자체검증 — Playwright (384px·390px) + 정적 페이지."""
import json, os, re, threading, http.server, socketserver, functools, time

ROOT = '/workspace/work/daejeon-seogu'
PORT = 8803
WIDTHS = (384, 390)
PAGES = ['/guide/', '/guide/dong/', '/guide/hospital/', '/guide/mart/', '/guide/sports/',
         '/guide/kids/', '/guide/trip/', '/guide/event/', '/guide/deal/', '/guide/bus/',
         '/guide/dong/dunsan-dong/', '/guide/dong/gwanjeo-dong/', '/guide/dong/tanbang-dong/']
ASSETS = ['/sitemap.xml', '/robots.txt', '/manifest.webmanifest', '/sw.js', '/data-clinic.js',
          '/banner.jpg', '/og.jpg', '/icon-192.png', '/icon-512.png', '/.nojekyll']


def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.4)


def main():
    serve()
    R = {'widths': {}, 'tabs': {}, 'tabcards': {}, 'errors': [], 'pages': {},
         'undef': 0, 'nan': 0, 'tel010': 0, 'other_region': {}, 'geo': {}, 'overflow': [],
         'townrow': {}}
    SHOTS = os.path.join(ROOT, 'verify-shots')
    os.makedirs(SHOTS, exist_ok=True)
    from playwright.sync_api import sync_playwright
    exe = os.environ.get('PW_CHROME')
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=exe, args=['--no-sandbox', '--disable-dev-shm-usage'],
                              env=dict(os.environ)) if exe else p.chromium.launch()
        for w in WIDTHS:
            ctx = b.new_context(viewport={'width': w, 'height': 860}, is_mobile=True, has_touch=True, locale='ko-KR')
            pg = ctx.new_page()
            console, perr = [], []
            pg.on('console', lambda m: console.append(m.text) if m.type == 'error' else None)
            pg.on('pageerror', lambda e: perr.append(str(e)))
            pg.goto(f'http://127.0.0.1:{PORT}/', wait_until='load', timeout=120000)
            pg.wait_for_timeout(2500)
            R['widths'][str(w)] = (pg.evaluate('document.documentElement.scrollWidth'),
                                   pg.evaluate('window.innerWidth'))
            pg.screenshot(path=os.path.join(SHOTS, f'root-{w}.png'))
            tabs = pg.eval_on_selector_all('#tabs [role=tab]', 'els=>els.map(e=>e.textContent.trim())')
            R['tabs'][str(w)] = tabs
            detail = {}
            ntab = pg.eval_on_selector_all('#tabs [role=tab]', 'e=>e.length')
            for ti in range(ntab):
                loc = pg.locator('#tabs [role=tab]').nth(ti)
                label = loc.inner_text().strip().split('\n')[0]
                loc.click()
                pg.wait_for_timeout(500)
                cards = pg.eval_on_selector_all(
                    '#list .card, #list .dcard, #list .tcard, #list .hd-card, #list .acc', 'e=>e.length')
                sw = pg.evaluate('document.documentElement.scrollWidth')
                iw = pg.evaluate('window.innerWidth')
                if sw > iw + 1:
                    R['overflow'].append((w, label, sw, iw))
                detail[label] = cards
                if w == 384:
                    nm = {'🏥 병의원·약국': 'clinic', '🛒 마트·편의': 'mart', '🚗 나들이': 'kids',
                          '🎉 축제·공연': 'events', '🎁 내주변할인': 'deal', '🚌 버스노선표': 'bus',
                          '🛝 놀이터·키즈': 'park', '실시간핫딜': 'hotdeal', '💪 운동·체육': 'fitness'}.get(label, label)
                    pg.screenshot(path=os.path.join(SHOTS, f'{nm}-384.png'), full_page=False)
            R['tabcards'][str(w)] = detail

            # 동 필터 — 둔산동 선택 후 병의원 탭 건수 변화
            pg.locator('#tabs [role=tab]').nth(0).click()
            pg.wait_for_timeout(400)
            before = pg.eval_on_selector_all('#list .card', 'e=>e.length')
            btn = pg.query_selector('#townrow button[data-town="둔산동"]')
            if btn:
                btn.click()
                pg.wait_for_timeout(700)
                after = pg.eval_on_selector_all('#list .card', 'e=>e.length')
                cnt = pg.inner_text('#count')
                tw = pg.evaluate("(() => {const r=document.getElementById('townrow'); if(!r) return null;"
                                 "const cs=getComputedStyle(r);"
                                 "return {wrap:cs.flexWrap, ox:cs.overflowX, sw:r.scrollWidth, cw:r.clientWidth,"
                                 " btnRadius:getComputedStyle(r.querySelector('button')).borderRadius,"
                                 " n:r.querySelectorAll('button').length,"
                                 " order:[...r.querySelectorAll('button')].slice(0,5).map(x=>x.textContent)};})()")
                R['townrow'][str(w)] = {'before': before, 'after': after, 'count': cnt, **tw}
                if w == 384:
                    pg.screenshot(path=os.path.join(SHOTS, 'townrow-384.png'))
                btn2 = pg.query_selector('#townrow button[data-town="all"]')
                if btn2:
                    btn2.click()
                    pg.wait_for_timeout(600)
                    R['townrow'][str(w)]['after_all'] = pg.eval_on_selector_all('#list .card', 'e=>e.length')

            body = pg.inner_text('body')
            R['undef'] += len(re.findall(r'\bundefined\b', body))
            R['nan'] += len(re.findall(r'\bNaN\b', body))
            R['tel010'] += len(re.findall(r'010-\d{4}-\d{4}', body))
            for k in ('유성구', '대덕구', '동구 ', '중구 ', '서산', '전주', '천안'):
                c = body.count(k)
                if c:
                    R['other_region'][f'{w}:{k}'] = c
            R['errors'].append({'width': w, 'console': console[:8], 'pageerror': perr[:8]})
            for path in PAGES:
                resp = pg.goto(f'http://127.0.0.1:{PORT}{path}', wait_until='load')
                R['pages'][path] = resp.status if resp else None
            import urllib.request
            for path in ASSETS:
                try:
                    with urllib.request.urlopen(f'http://127.0.0.1:{PORT}{path}', timeout=60) as rr:
                        R['pages'][path] = rr.status
                except Exception as e:
                    R['pages'][path] = 'ERR:' + str(e)[:40]
            ctx.close()
        b.close()
    print(json.dumps(R, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
