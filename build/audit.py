#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""대전 서구 사이트 정적 감사 — 구조·중복 id·데이터 정합·가로 넘침 위험·자산 참조."""
import json, os, re, sys
from collections import Counter
from html.parser import HTMLParser

ROOT = '/workspace/work/daejeon-seogu'
html = open(f'{ROOT}/index.html', encoding='utf-8').read()
issues, notes = [], []


class Balance(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.errors = [], []
        self.ids = Counter()
        self.void = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta',
                     'param', 'source', 'track', 'wbr'}

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k == 'id' and v:
                self.ids[v] += 1
        if tag not in self.void:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in self.void:
            return
        if self.stack and self.stack[-1] == tag:
            self.stack.pop()
        elif tag in self.stack:
            while self.stack and self.stack[-1] != tag:
                self.errors.append('unclosed <%s>' % self.stack.pop())
            if self.stack:
                self.stack.pop()
        else:
            self.errors.append('stray </%s>' % tag)


b = Balance()
b.feed(html)
if b.stack:
    b.errors.append('left open: ' + ','.join(b.stack[-6:]))
issues += b.errors[:10]
dups = {k: v for k, v in b.ids.items() if v > 1}
if dups:
    issues.append('duplicate ids: ' + json.dumps(dups, ensure_ascii=False))
notes.append('ids %d, dup %d' % (len(b.ids), len(dups)))

# 필수 요소·자산
for need in ('id="tabs"', 'id="list"', 'id="subs"', 'id="count"', 'id="townrow"', 'id="q"',
             'id="geobtn"', 'id="locmodal"', 'id="installBtn"', 'data-hotdeal-topbar="1"',
             'class="dealdock"', 'ID="HD_APP"' if False else 'const HD_APP'):
    if need not in html:
        issues.append('missing ' + need)
for ref in re.findall(r'<script src="([^"]+)"', html) + re.findall(r'<link rel="manifest" href="([^"]+)"', html):
    if ref.startswith('http'):
        continue
    if not os.path.exists(os.path.join(ROOT, ref)):
        issues.append('missing asset ' + ref)

# 데이터
i = html.index('const DATA = ')
j = html.index('\n', i)
data = json.loads(html[i + 13:j].rstrip(' ;'))
clin = json.loads(open(os.path.join(ROOT, 'data-clinic.js'), encoding='utf-8').read()
                  .split('window.SEOGU_CLINIC = ', 1)[1].rstrip(' ;\n'))
places = data['places'] + clin
print('DATA places', len(data['places']), 'clinics', len(clin), 'kids', len(data['kids']),
      'events', len(data['events']), 'brands', len(data['deals']['brands']))
bad_geo = [p['n'] for p in places if not p.get('lat') or not p.get('lng')]
if bad_geo:
    issues.append('no geo %d e.g. %s' % (len(bad_geo), bad_geo[:3]))
bad_town = [p['n'] for p in places if not (p.get('town') or '')]
if bad_town:
    issues.append('no town %d e.g. %s' % (len(bad_town), bad_town[:3]))
bad_addr = [p['n'] for p in places if '대전 서구' not in (p.get('addr') or '')]
if bad_addr:
    issues.append('addr outside 서구 %d e.g. %s' % (len(bad_addr), bad_addr[:3]))
tel010 = [p['n'] for p in places if re.match(r'^01[016789]', (p.get('tel') or '').replace('-', ''))]
if tel010:
    issues.append('mobile tel %d' % len(tel010))
null_links = [p['n'] for p in places if 'null' in (p.get('naver') or '') + (p.get('kakao') or '')]
if null_links:
    issues.append('null link %d' % len(null_links))
# 할인 지점이 서구인지
outs = [(bd['name'], s['n']) for bd in data['deals']['brands'] for s in bd['stores']
        if '서구' not in (s.get('addr') or '')]
if outs:
    issues.append('deal stores outside 서구 %d e.g. %s' % (len(outs), outs[:2]))
# 축제 기간
for e in data['events']:
    if not set(e.get('months') or []) <= {'2026-12', '2027-01', '2027-02'}:
        issues.append('event month outside 3개월: ' + e['name'][:20])
    if e.get('b', '') >= '2027-03-01':
        issues.append('event ends after 2027-03: ' + e['name'][:20])
# 아이 나들이 밴드
from collections import Counter as C
print('kids bands', C(k['band'] for k in data['kids']), 'kids max min', max(k['min'] for k in data['kids']))
if max(k['min'] for k in data['kids']) > 180:
    issues.append('kid band over 180min')

# 가로 넘침 위험 — 스크롤 컨테이너 밖 고정폭
wide = []
for m in re.finditer(r'([^{}]+)\{([^}]*)\}', html):
    sel, body = m.group(1).strip(), m.group(2)
    for w in re.finditer(r'(?<!max-)(?<!min-)width:\s*(\d{3,4})px', body):
        if int(w.group(1)) > 392:
            wide.append((sel[-40:], w.group(1)))
if wide:
    notes.append('fixed width >392px: %d e.g. %s' % (len(wide), wide[:4]))
if 'overflow-wrap:anywhere' not in html:
    issues.append('no overflow-wrap guard for long names')

print('towns', len(re.findall(r'data-town="', html)), 'tabs in HTML?', 'renderTabs' in html)
print('issues', len(issues))
for x in issues:
    print(' -', x)
for n in notes:
    print(' *', n)
sys.exit(1 if issues else 0)
