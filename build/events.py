#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""대전 서구 축제·공연 — 대전광역시 행사안내(2026-12-12 기준) 수집분을 서구청 기준으로 다시 계산.

- 2026-12 ~ 2027-02 에 끝나는 일정만(3개월 제한)
- 서구청(둔산서로 100) 출발 차로 2시간 이내만
"""
import json, os, re, time, urllib.parse, urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, 'data', 'events.json')
SRC = '/workspace/downloads/daejeon_data.json'
ORIGIN = (36.35549872, 127.38378972)
UA = 'Mozilla/5.0 (Linux; Android 13) Chrome/120 Mobile'


def kakao(q):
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


def drive(lat, lng):
    url = f'https://router.project-osrm.org/route/v1/driving/{ORIGIN[1]},{ORIGIN[0]};{lng},{lat}?overview=false'
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'seogu-build/1.0'}), timeout=30) as r:
                js = json.loads(r.read().decode())
            return max(1, round(js['routes'][0]['duration'] / 60 * 1.03))
        except Exception as e:
            print('osrm', e, flush=True)
            time.sleep(2)
    return None


def main():
    src = json.load(open(SRC, encoding='utf-8'))['events']
    out = []
    for e in src:
        months = [m for m in (e.get('months') or []) if m in ('2026-12', '2027-01', '2027-02')]
        if not months:
            continue
        venue = (e.get('venue') or '').strip()
        co = kakao((venue + ' 대전').strip())
        if not co:
            co = kakao('대전 ' + (e.get('address') or venue))
        if co:
            lat, lng, addr = co
            mins = drive(lat, lng)
            e.update({'lat': round(lat, 6), 'lng': round(lng, 6),
                      'address': e.get('address') or addr})
        else:
            lat = lng = None
            mins = 10          # 대전 시내 행사 — 좌표 미확인 시 시내 평균값으로 두지 않고 비운다
            mins = None
        if mins is not None and mins > 120:
            print('skip far', venue, mins, flush=True)
            continue
        e['months'] = months
        e['drive_from'] = '서구청'
        e['drive_min'] = mins or 0
        addr = e.get('address') or ''
        e['region'] = '서구' if '서구' in addr else '대전'
        out.append(e)
        print(mins, venue[:30], flush=True)
        time.sleep(0.2)
    order = {'festival': 0, 'perf': 1, 'exhibition': 2}
    out.sort(key=lambda x: (x.get('a') or '', order.get(x.get('kind'), 9)))
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('events', len(out))


if __name__ == '__main__':
    main()
