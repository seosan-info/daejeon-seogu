#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""대전 서구 마트·운동·놀이터·키즈 — 대전광역시 사이트 수집분(소상공인 상가정보·카카오맵)에서 서구만 추린다."""
import json, os, re
from collections import Counter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = '/workspace/downloads/daejeon_data.json'
OUT = os.path.join(BASE, 'data', 'shops.json')


def main():
    src = json.load(open(SRC, encoding='utf-8'))['places']
    out, seen = [], set()
    for p in src:
        addr = p.get('addr') or ''
        if p.get('gu') != '서구' or '대전 서구' not in addr:
            continue
        name = (p.get('n') or '').strip()
        if not name or not p.get('lat') or not p.get('lng'):
            continue
        key = (p.get('g'), re.sub(r'\s', '', name), round(float(p['lat']), 5))
        if key in seen:
            continue
        seen.add(key)
        p['town'] = p.get('town') or p.get('jibun') or ''
        p['gu'] = '서구'
        out.append(p)
    out.sort(key=lambda x: (x['g'], x['town'], x['n']))
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('total', len(out), Counter(x['g'] for x in out).most_common())
    print('towns', Counter(x['town'] for x in out).most_common(30))


if __name__ == '__main__':
    main()
