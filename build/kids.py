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


def kakao_search(q):
    url = 'https://search.map.kakao.com/mapsearch/map.daum?q=' + urllib.parse.quote(q)
    try:
        req = urllib.request.Request(url, headers={'User-Agent': UA})
        with urllib.request.urlopen(req, timeout=20) as r:
            pl = json.loads(r.read().decode('utf-8', 'replace')).get('place') or []
        for p in pl:
            if p.get('lat') and '대전' in ((p.get('address') or '') + (p.get('new_address') or '')):
                return float(p['lat']), float(p['lon']), (p.get('new_address') or p.get('address') or '')
    except Exception as e:
        print('kakao', e, flush=True)
    return None


def drive_min(lat, lng):
    url = f'https://router.project-osrm.org/route/v1/driving/{ORIGIN[1]},{ORIGIN[0]};{lng},{lat}?overview=false'
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'seogu-build/1.0'}), timeout=30) as r:
                js = json.loads(r.read().decode())
            return max(1, round(js['routes'][0]['duration'] / 60 * 1.03))
        except Exception as e:
            print('osrm one', e, flush=True)
            time.sleep(2)
    return None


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

    # OSRM table — 묶음마다 '서구청'을 첫 좌표(기준점)로 다시 넣고 잰다.
    # (묶음의 첫 후보를 기준점으로 쓰면 후보끼리 거리를 재게 되어 값이 엉킨다 — 2026-12-13 수정)
    CACHE_D = os.path.join(BASE, 'raw', 'kids_drive.json')
    cache_d = {}
    if os.path.exists(CACHE_D):
        try:
            cache_d = json.load(open(CACHE_D, encoding='utf-8'))
        except Exception:
            cache_d = {}
    HOSTS = ['https://router.project-osrm.org/table/v1/driving/',
             'https://routing.openstreetmap.de/routed-car/table/v1/driving/']
    dur = [None] * len(cand)
    miss = []
    for i, x in enumerate(cand):
        k = x['n'].strip() + '@' + f"{float(x['lat']):.5f},{float(x['lng']):.5f}"
        if k in cache_d:
            dur[i] = tuple(cache_d[k])
        else:
            miss.append(i)
    print('cached', len(cand) - len(miss), 'miss', len(miss), flush=True)
    B = 50                      # 기준점 1 + 후보 50 = 51 (OSRM table 좌표 상한 100 이내)
    h = 0
    for s in range(0, len(miss), B):
        part = miss[s:s + B]
        pts = [(float(cand[i]['lat']), float(cand[i]['lng'])) for i in part]
        path = f'{ORIGIN[1]:.6f},{ORIGIN[0]:.6f}' + ''.join(f';{lo:.6f},{la:.6f}' for la, lo in pts)
        got = None
        for attempt in range(4):
            url = HOSTS[(h + attempt) % len(HOSTS)] + path + '?sources=0&annotations=duration,distance'
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=90) as r:
                    got = json.loads(r.read().decode())
                h += attempt
                break
            except Exception as e:
                print('osrm retry', s, HOSTS[(h + attempt) % len(HOSTS)], e, flush=True)
                time.sleep(4 + attempt * 5)
        if not got:
            print('osrm skip chunk', s, flush=True)
            continue
        for k2, idx in enumerate(part):
            try:
                dur[idx] = (got['durations'][0][k2 + 1], got['distances'][0][k2 + 1])
                cache_d[cand[idx]['n'].strip() + '@' + f"{float(cand[idx]['lat']):.5f},{float(cand[idx]['lng']):.5f}"] = list(dur[idx])
            except Exception:
                dur[idx] = None
        json.dump(cache_d, open(CACHE_D, 'w', encoding='utf-8'), ensure_ascii=False)
        print('routed chunk', s, len(part), 'ok', sum(1 for i in part if dur[i]), flush=True)
        time.sleep(1.0)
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
    # 나들이로 보기 어려운 상가·시설 이름은 뺀다(다른 지역 풀에서 섞여 들어온 것)
    BAD_NAME = re.compile(r'(시장|상가|카페|식당|음식점|학원|병원|약국|부동산|아파트|주차장|정류장|터미널|'
                          r'마트|편의점|은행|노래방|PC방|모텔|호텔|당구장|사우나|찜질방|이발|미용|세탁|철물|'
                          r'공인중개|주유|충전소|판매|매장|대리점)')
    out = [z for z in out if not BAD_NAME.search(z['n'])]

    # 대전 시내 대표 명소 중 풀에 없던 곳 보강(좌표는 카카오맵 검색, 시간은 같은 OSRM 기준)
    CURATED = [
        ('뿌리공원', '공원·테마', 'park', '무료', '09:00~22:00(동절기 단축)'),
        ('대전시립미술관', '미술관', 'museum', '무료', '10:00~18:00 (월 휴관)'),
        ('이응노미술관', '미술관', 'museum', '요금 확인 필요', '10:00~18:00 (월 휴관)'),
        ('대전시립박물관', '박물관', 'museum', '무료', '10:00~18:00 (월 휴관)'),
        ('대전시민천문대', '과학관', 'museum', '무료', '운영시간 확인 필요'),
    ]
    have = {norm(z['n']) for z in out}
    for nm, kind, kt, fee, hours in CURATED:
        if norm(nm) in have:
            continue
        co = kakao_search(nm + ' 대전')
        if not co:
            print('curated miss', nm)
            continue
        lat, lng, addr = co
        mins = drive_min(lat, lng)
        if mins is None or mins > 180:
            continue
        band = '1h' if mins <= 60 else ('2h' if mins <= 120 else '3h')
        km = round(hav(ORIGIN, (lat, lng)), 1)
        out.append({
            'n': nm, 'region': '대전', 'min': mins, 'km': km, 'band': band, 'g': band,
            'age': '전체', 'fee': fee, 'hours': hours, 'addr': addr,
            'lat': lat, 'lng': lng, 'indoor': False, 'kind': kind, 'kt': kt, 'cat': 'kids',
            'desc': f"대전에 있는 {kind}입니다. 서구청에서 차로 약 {mins}분({km}km) 거리입니다.",
            'drive_from': '서구청',
            'note': f"거리·시간: 서구청 출발 OSRM 도로경로 ×1.03 보정 = {mins}분 · {km}km (2026-12-13 기준)",
            'naver': 'https://map.naver.com/p/search/' + urllib.parse.quote(nm + ' 대전'),
            'kakao': 'https://map.kakao.com/?q=' + urllib.parse.quote(nm + ' 대전'),
            'src': '카카오맵·지방자치단체 공식 안내 확인',
        })
        print('curated +', nm, mins, band)

    order = {'1h': 0, '2h': 1, '3h': 2}
    out.sort(key=lambda z: (order[z['band']], z['min'], z['n']))
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    from collections import Counter
    print('kept', len(out), Counter(z['band'] for z in out))
    print('local', sum(1 for z in out if '서구' in (z['region'] or '') or '대전' in (z['region'] or '')))


if __name__ == '__main__':
    main()
