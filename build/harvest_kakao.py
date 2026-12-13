#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""대전 서구 공원·놀이터·키즈카페·전통시장·공공체육 보강 — 카카오맵 공개 검색."""
import json, os, re, time, urllib.parse, urllib.request
from collections import Counter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, 'data', 'kakao_extra.json')
UA = 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36'
AREA = '대전 서구'

QUERIES = [
    ('park_play', '대전 서구 어린이공원'), ('park_play', '대전 서구 근린공원'),
    ('park_play', '대전 서구 공원'), ('park_play', '대전 서구 놀이터'),
    ('park_play', '대전 서구 물놀이장'), ('park_play', '대전 서구 소공원'),
    ('park_play', '대전 서구 체육공원'), ('park_play', '대전 서구 수변공원'),
    ('park_kids', '대전 서구 키즈카페'), ('park_kids', '대전 서구 실내놀이터'),
    ('park_kids', '대전 서구 어린이놀이시설'), ('park_kids', '대전 서구 트램폴린'),
    ('park_kids', '대전 서구 볼풀'), ('park_kids', '대전 서구 키즈'),
    ('mart_market', '대전 서구 전통시장'), ('mart_market', '대전 서구 시장'),
    ('mart_market', '대전 서구 도마시장'), ('mart_market', '대전 서구 관저시장'),
    ('mart_market', '대전 서구 가수원시장'),
    ('mart_big', '대전 서구 이마트'), ('mart_big', '대전 서구 홈플러스'),
    ('mart_big', '대전 서구 롯데마트'), ('mart_big', '대전 서구 하나로마트'),
    ('mart_big', '대전 서구 코스트코'), ('mart_big', '대전 서구 메가마트'),
    ('mart_big', '대전 서구 농협하나로마트'), ('mart_big', '대전 서구 노브랜드'),
    ('fit_public', '대전 서구 수영장'), ('fit_public', '대전 서구 국민체육센터'),
    ('fit_public', '대전 서구 체육관'), ('fit_public', '대전 서구 테니스장'),
    ('fit_public', '대전 서구 축구장'), ('fit_public', '대전 서구 배드민턴장'),
    ('fit_public', '대전 서구 실내체육관'), ('fit_public', '대전 서구 풋살장'),
]

DESC = {
    'park_play': '근린공원·놀이터', 'park_kids': '키즈카페·실내놀이터',
    'mart_market': '전통시장', 'mart_big': '대형마트·슈퍼', 'fit_public': '공공체육·수영 시설',
}


def search(q, page=1):
    url = 'https://search.map.kakao.com/mapsearch/map.daum?q=' + urllib.parse.quote(q) + f'&page={page}'
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode('utf-8', 'replace')).get('place') or []
        except Exception as e:
            print('err', q, page, e, flush=True)
            time.sleep(1 + attempt)
    return []


def dong_of(v):
    for f in ('address', 'new_address'):
        m = re.search(r'서구\s+(\S+(?:동|가))', v.get(f) or '')
        if m:
            return m.group(1)
    m = re.search(r'\(([^)]+(?:동|가))\)', v.get('address') or '')
    return m.group(1) if m else '서구'


def desc_of(g, dong, v):
    n = v.get('name') or ''
    if g == 'park_play':
        return f"{dong}에 있는 근린공원·놀이터입니다. 어린이 놀이시설과 산책로를 갖춘 곳이 많습니다."
    if g == 'park_kids':
        return f"{dong}에 있는 키즈카페·실내놀이터입니다. 이용 요금과 연령 기준은 방문 전에 확인하세요."
    if g == 'mart_market':
        return f"{dong} 일대의 전통시장입니다. 장날과 영업 시간은 시장 안내를 확인하세요."
    if g == 'mart_big':
        return f"{dong}에 있는 대형마트·슈퍼입니다. 휴무일과 영업시간은 매장 안내를 확인하세요."
    return f"{dong}에 있는 공공체육·수영 시설입니다. 이용 시간과 요금은 시설 안내를 확인하세요."


def main():
    cache = {}
    for g, q in QUERIES:
        got = 0
        for page in range(1, 6):
            places = search(q, page)
            if not places:
                break
            stop = True
            for p in places:
                addr = (p.get('address') or '') + ' ' + (p.get('new_address') or '')
                if '서구' not in addr or '대전' not in addr:
                    continue
                stop = False
                name = (p.get('name') or '').strip()
                d2 = p.get('cate_name_depth2') or ''
                d3 = p.get('cate_name_depth3') or ''
                if not name or not p.get('lat'):
                    continue
                # 분류 확인 — 검색어만 믿지 않는다
                if g == 'park_play' and not ('공원' in d2 or '공원' in name or '놀이터' in name or d3 in ('공원', '놀이터')):
                    continue
                if g == 'park_kids' and not (d2 in ('유아', '놀이시설') or '키즈' in name or '놀이' in name
                                             or '트램폴린' in name or '볼풀' in name):
                    continue
                if g == 'mart_market' and '시장' not in d2 and '시장' not in name:
                    continue
                if g == 'mart_big' and not (d2 in ('대형마트', '슈퍼마켓') or '마트' in name):
                    continue
                if g == 'mart_big' and ('이마트24' in name or 'GS25' in name or 'CU' in name):
                    continue
                if g == 'fit_public' and not (d2 in ('수영,수상', '테니스', '축구', '스포츠시설') or
                                              any(w in name for w in ('수영장', '체육센터', '체육관', '테니스', '축구', '풋살', '배드민턴'))):
                    continue
                pid = p.get('confirmid')
                if not pid:
                    continue
                dong = dong_of(p)
                cache[pid] = {
                    'n': name, 'g': g, 'sub': DESC[g],
                    'addr': (p.get('new_address') or p.get('address') or '').replace('대전광역시', '대전'),
                    'jibun': dong, 'town': dong,
                    'tel': p.get('tel') or '', 'desc': desc_of(g, dong, p),
                    'tags': f"{name} {DESC[g]} {dong} 대전 서구".strip(),
                    'naver': 'https://map.naver.com/p/search/' + urllib.parse.quote(f"{name} {dong} 대전 서구"),
                    'kakao': f"https://place.map.kakao.com/{pid}",
                    'lat': float(p['lat']), 'lng': float(p['lon']),
                    'cat': 'park' if g.startswith('park') else ('mart' if g.startswith('mart') else 'fit'),
                    'gu': '서구', 'src': '카카오맵 공개 검색(2026-12-13)',
                }
                got += 1
            if stop:
                break
            time.sleep(0.15)
        print(g, q, got, flush=True)
    out = list(cache.values())
    out.sort(key=lambda x: (x['g'], x['town'], x['n']))
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('total', len(out), Counter(x['g'] for x in out).most_common())


if __name__ == '__main__':
    main()
