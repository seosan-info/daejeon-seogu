#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""대전 서구 아이 나들이 — 인근 지역 사이트의 아이 나들이 풀을 모아 서구청 기준으로 다시 계산.

1) 대전·천안·아산·세종·공주·보령·예산·내포·서천·논산부여·금산·청주·옥천·영동·군산·익산·전주·김제·태안 사이트의 kids 풀
2) 서구청(36.35549872, 127.38378972) 출발 OSRM 실제 도로 소요시간
3) 1h(≤60분)·2h(≤120분)·3h(≤180분) 밴드, 3시간 초과 제외
"""
import json, math, os, re, time, urllib.parse, urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, 'data', 'kids_raw.json')
CACHE = os.path.join(BASE, 'raw', 'kids_pools.json')
ORIGIN = (36.35549872, 127.38378972)   # 대전광역시 서구청(둔산서로 100)
UA = 'Mozilla/5.0 (Linux; Android 13) Chrome/120 Mobile'

SITES = ['daejeon', 'cheonan', 'asan', 'sejong', 'gongju', 'boryeong', 'yesan', 'naepo',
         'seocheon', 'nonsan-buyeo', 'geumsan', 'cheongju', 'okcheon', 'yeongdong',
         'gunsan', 'iksan', 'jeonju', 'gimje', 'taean', 'hongseong', 'jinan-muju']


def fetch(slug):
    url = f'https://seosan-info.github.io/{slug}/'
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode('utf-8', 'replace')
        except Exception as e:
            print('fetch retry', slug, e, flush=True)
            time.sleep(2)
    return ''


def extract_data(txt):
    i = txt.find('const DATA')
    if i < 0:
        return None
    j = txt.index('{', i)
    depth = 0
    k = j
    instr = esc = False
    while k < len(txt):
        c = txt[k]
        if instr:
            if esc:
                esc = False
            elif c == '\\':
                esc = True
            elif c == '"':
                instr = False
        else:
            if c == '"':
                instr = True
            elif c == '{':
                depth += 1
            elif c == '}':
                depth -= 1
                if depth == 0:
                    break
        k += 1
    try:
        return json.loads(txt[j:k + 1])
    except Exception as e:
        print('json fail', e)
        return None


def norm(s):
    return re.sub(r'[\s()\[\]\-·.,]', '', s or '').lower()


def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, [a[0], a[1], b[0], b[1]])
    d = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(d))


BAD_RE = re.compile(r'(차로|기준)\s*약?\s*\d+분|에서\s*차로')
LOCAL = ('대전', '서구')


def clean_desc(x, mins, km):
    d = (x.get('desc') or '').strip()
    if d and not BAD_RE.search(d) and len(d) < 180 and '서구청' not in d:
        return d
    kind = x.get('kind') or '나들이'
    reg = x.get('region') or ''
    return f"{reg}에 있는 {kind} 명소입니다. 대전 서구청에서 차로 약 {mins}분({km}km) 거리입니다."


def main():
    pools = {}
    if os.path.exists(CACHE):
        pools = json.load(open(CACHE, encoding='utf-8'))
    for slug in SITES:
        if slug in pools:
            continue
        txt = fetch(slug)
        d = extract_data(txt) if txt else None
        kids = (d or {}).get('kids') or []
        pools[slug] = kids
        print('pool', slug, len(kids), flush=True)
        json.dump(pools, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False)
    items, best = [], {}
    for slug, kids in pools.items():
        for x in kids:
            try:
                lat, lng = float(x['lat']), float(x['lng'])
            except Exception:
                continue
            if not (33 < lat < 39 and 124 < lng < 132):
                continue
            n = (x.get('n') or '').strip()
            if not n:
                continue
            k = norm(n)
            score = (bool(x.get('fee')) + bool(x.get('hours')) + bool(x.get('age')) + bool(x.get('addr'))
                     + bool(x.get('kakao')))
            if k in best and best[k][0] >= score:
                continue
            it = dict(x, _src=slug)
            best[k] = (score, it)
    items = [v[1] for v in best.values()]
    print('unique', len(items))

    cand = [x for x in items if hav(ORIGIN, (float(x['lat']), float(x['lng']))) <= 200]
    print('within 200km', len(cand))

    coords = [ORIGIN] + [(float(x['lat']), float(x['lng'])) for x in cand]
    dur = [None] * len(cand)
    B = 90
    for s in range(0, len(coords), B):
        chunk = coords[s:s + B]
        path = ';'.join(f'{lo:.6f},{la:.6f}' for la, lo in chunk)
        url = f'https://router.project-osrm.org/table/v1/driving/{path}?sources=0&annotations=duration,distance'
        for attempt in range(3):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'seogu-build/1.0'}), timeout=60) as r:
                    js = json.loads(r.read().decode())
                for i, (du, di) in enumerate(zip(js['durations'][0][1:], js['distances'][0][1:])):
                    idx = s + i - 1
                    if 0 <= idx < len(dur):
                        dur[idx] = (du, di)
                break
            except Exception as e:
                print('osrm retry', s, e, flush=True)
                time.sleep(3 + attempt)
        time.sleep(0.4)
    ok = [(x, d) for x, d in zip(cand, dur) if d and d[0] is not None]
    print('routed', len(ok))

    out = []
    for x, (sec, m) in ok:
        mins = max(1, round(sec / 60 * 1.03))
        km = round(m / 1000, 1)
        band = '1h' if mins <= 60 else ('2h' if mins <= 120 else ('3h' if mins <= 180 else None))
        if not band:
            continue
        fee = (x.get('fee') or '').strip()
        hours = (x.get('hours') or '').strip()
        age = (x.get('age') or '').strip()
        n = x['n'].strip()
        item = {
            'n': n, 'region': x.get('region') or '', 'min': mins, 'km': km, 'band': band,
            'g': band,
            'age': age if age and '확인' not in age else '전체',
            'fee': fee if fee and '확인' not in fee else '요금 확인 필요',
            'hours': hours if hours and '확인' not in hours else '운영시간 확인 필요',
            'addr': x.get('addr') or '', 'lat': float(x['lat']), 'lng': float(x['lng']),
            'indoor': bool(x.get('indoor')), 'kind': x.get('kind') or '나들이',
            'kt': x.get('kt') or 'etc', 'cat': 'kids',
            'desc': clean_desc(x, mins, km),
            'drive_from': '서구청',
            'note': f"거리·시간: 서구청 출발 OSRM 도로경로 ×1.03 보정 = {mins}분 · {km}km (2026-12-13 기준)",
            'naver': x.get('naver') or ('https://map.naver.com/p/search/' + urllib.parse.quote(n)),
            'kakao': x.get('kakao') or ('https://map.kakao.com/?q=' + urllib.parse.quote(n)),
            'src': '카카오맵·지방자치단체 공식 안내 확인',
        }
        out.append(item)
    order = {'1h': 0, '2h': 1, '3h': 2}
    out.sort(key=lambda z: (order[z['band']], z['min'], z['n']))
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    from collections import Counter
    print('kept', len(out), Counter(z['band'] for z in out))
    print('local', sum(1 for z in out if '서구' in (z['region'] or '') or '대전' in (z['region'] or '')))


if __name__ == '__main__':
    main()
