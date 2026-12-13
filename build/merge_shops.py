#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""카카오 보강분 + 기존 수집분에서 상가·시설물 잡음을 걷어내고 shops.json 을 확정한다.

- 공원: 주차장·화장실·운동장 같은 시설물과 공원이 아닌 시설 제외
- 키즈: 어린이집·유치원·학원·아동복 매장 제외, 키즈카페·실내놀이터만
- 전통시장: '시장'으로 끝나는 실제 시장만(상인회·주차장·점포 제외)
- 공공체육: 구·공공이 운영하는 체육센터·수영장·테니스장 등만(볼링장·개인 아카데미 제외)
- 대형마트: 확인된 브랜드 지점만(주차장·충전소·무인발급기·유사상호 제외)
"""
import json, os, re
from collections import Counter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOPS = os.path.join(BASE, 'data', 'shops.json')
EXTRA = os.path.join(BASE, 'data', 'kakao_extra.json')

BAD_PARK = re.compile(r'(주차장|화장실|관리사무소|게이트|상인회|고객센터|충전소|운동장|농구장|인공암벽|'
                      r'진입광장|광장|X게임장|자연마당|잔디광장|전기차|스토아|매표소|안내소|정류장|택시|'
                      r'예술의전당|수목원|생태둔치|전당|미술관|박물관|안내도)')
PARK_BAD_NAMES = {'뽑기놀이터', '문구놀이터', '지기지기놀이터', '뇌발달놀이터', '놀이터 배재대점'}
PARK_OK = re.compile(r'(공원|놀이터|유원지)')
KID_BAD = re.compile(r'(어린이집|유치원|학원|치과|의원|백화점|롯데|갤러리아|이마트|세이브존|아울렛|'
                     r'키즈스쿨|영재|교육|서점|문구|의류|패션|키즈모터스|키즈코리아|두진키즈|스노우키즈)')
KID_OK = re.compile(r'(키즈카페|키즈룸|키즈풀|트램폴린|볼풀|놀이방|노리터|키즈클럽|플레이5|하하플레이|'
                    r'바운스팡팡|아쿠아마을|동물마을|구조대마을|빛나는마을|풀마망|키즈랜드)')
MARKET_BAD = re.compile(r'(주차장|상인회|화장실|고객센터|충전소|스토아|맛집|시장형|점$|지점|대리점|금고|'
                        r'폰|닭집|정육점|마트$|car zone|G car)')
FIT_OK = re.compile(r'(국민체육센터|국민생활관|체육센터|체육관|수영장|테니스장|축구장|풋살장|풋살구장|'
                    r'배드민턴장|파도풀장|게이트볼장|실내빙상장|다목적체육관)')
FIT_BAD = re.compile(r'(볼링|키즈|클럽|아카데미|컨설팅|인재개발원|청사|법원|공소청|우정청|교통공사|전기차|주차장|'
                     r'아파트|학교|대학교|예정|PT|특수체육|스포츠클럽|연맹|역도|씨름|복싱|태권도|'
                     r'주짓수|합기도|유도|검도|탑스테이|워터파크|리조트)')
BIG_OK = re.compile(r'(^이마트 |^이마트에브리데이|이마트 둔산|^홈플러스 |^홈플러스익스프레스 |롯데마트|'
                    r'트레이더스|코스트코|^노브랜드 |하나로마트 |^하나로마트$|메가마트)')
BIG_BAD = re.compile(r'(주차장|충전소|무인|쏘카|투루카|선정지소|팝마트|발급|코너|분사|이마트24|도서|'
                     r'한울|아이마트|제이마트|에이마트|스카이마트|송이마트|쌍둥이마트)')


def norm(s):
    return re.sub(r'[\s()\[\]\-·.,&]', '', s or '').lower()


def keep(p):
    n, g = p['n'].strip(), p['g']
    if g == 'park_play':
        return bool(PARK_OK.search(n)) and not BAD_PARK.search(n) and n not in PARK_BAD_NAMES
    if g == 'park_kids':
        return bool(KID_OK.search(n)) and not KID_BAD.search(n)
    if g == 'mart_market':
        return n.endswith('시장') and not MARKET_BAD.search(n)
    if g == 'fit_public':
        return bool(FIT_OK.search(n)) and not FIT_BAD.search(n)
    if g == 'mart_big':
        return bool(BIG_OK.search(n)) and not BIG_BAD.search(n)
    # 상가정보에서 분류가 끝난 나머지(편의점·동네마트·헬스·요가·골프·무예)는 그대로 둔다
    return g in ('mart_cvs', 'mart_small', 'fit_gym', 'fit_yoga', 'fit_golf', 'fit_martial')


def main():
    base = json.load(open(SHOPS, encoding='utf-8')) if os.path.exists(SHOPS) else []
    extra = json.load(open(EXTRA, encoding='utf-8'))
    out, seen = [], set()
    dropped = Counter()
    for p in base + extra:
        if p.get('g', '').startswith('park') and not (p.get('town') or '').strip():
            dropped['no-town-' + p['g']] += 1      # 행정동·주소를 확인할 수 없는 공원은 싣지 않는다
            continue
        if not keep(p):
            dropped[p['g']] += 1
            continue
        key = (p['g'], norm(p['n']), p['town'])
        if key in seen:
            dropped['dup-' + p['g']] += 1
            continue
        seen.add(key)
        out.append(p)

    # 같은 동네에 이름이 더 긴 같은 가게(지점명 포함)가 있으면 짧은 쪽을 버린다
    for g in ('park_kids', 'mart_big', 'mart_market'):
        items = [p for p in out if p['g'] == g]
        drop = set()
        for a in items:
            na = norm(a['n'])
            for b in items:
                if a is b or a['town'] != b['town']:
                    continue
                nb = norm(b['n'])
                if len(na) < len(nb) and nb.startswith(na):
                    drop.add(id(a))
                    break
        if drop:
            out = [p for p in out if id(p) not in drop]
            dropped['prefix-' + g] = len(drop)
    out.sort(key=lambda x: (x['g'], x['town'], x['n']))
    json.dump(out, open(SHOPS, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('total', len(out), Counter(x['g'] for x in out).most_common())
    print('dropped', dropped.most_common())


if __name__ == '__main__':
    main()
