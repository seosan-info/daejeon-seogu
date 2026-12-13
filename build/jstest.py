#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""quickjs + 최소 DOM 셰임으로 index.html 인라인 JS 를 실제로 실행해 탭 렌더를 확인한다.

브라우저(Chromium/Firefox)가 이 샌드박스에서 시스템 라이브러리 부족으로 뜨지 않아,
렌더 함수(renderTabs/renderSubs/render)와 동 필터를 스크립트 그대로 돌려 본다.
"""
import json, re, sys
import quickjs

ROOT = '/workspace/work/daejeon-seogu'
html = open(f'{ROOT}/index.html', encoding='utf-8').read()
blocks = [b for b in re.findall(r'<script(?![^>]*\bsrc=)(?![^>]*ld\+json)[^>]*>(.*?)</script>', html, re.S)]

SHIM = r"""
var __els = {};
function El(id){ this.id=id; this.innerHTML=''; this.textContent=''; this.value=''; this.style={};
  this.dataset={}; this.children=[]; this.scrollWidth=360; this.clientWidth=360; this.offsetTop=0;
  this.classList={add:function(){},remove:function(){},toggle:function(){},contains:function(){return false}};
  this.getBoundingClientRect=function(){return {top:0,left:0,width:360,height:100}};
}
El.prototype.addEventListener=function(){}; El.prototype.removeEventListener=function(){};
El.prototype.querySelector=function(){return null}; El.prototype.querySelectorAll=function(){return []};
El.prototype.closest=function(){return null}; El.prototype.setAttribute=function(){}; El.prototype.removeAttribute=function(){};
El.prototype.getAttribute=function(){return null}; El.prototype.focus=function(){}; El.prototype.append=function(){};
El.prototype.insertBefore=function(){}; El.prototype.remove=function(){}; El.prototype.toggleAttribute=function(){};
El.prototype.contains=function(){return false}; El.prototype.scrollIntoView=function(){};
function getEl(id){ if(!__els[id]) __els[id]=new El(id); return __els[id]; }
var document={ getElementById:getEl, querySelector:function(s){ return s==='.georow'?getEl('georow'):null },
  querySelectorAll:function(){return []}, createElement:function(){return new El('x')},
  addEventListener:function(){}, documentElement:{style:{},scrollWidth:360,dataset:{},classList:{add:function(){},remove:function(){},toggle:function(){}}}, body:new El('body'),
  head:new El('head'), readyState:'complete', title:'', visibilityState:'visible' };
var localStorage={getItem:function(){return null},setItem:function(){},removeItem:function(){}};
var navigator={userAgent:'quickjs-test',webdriver:false,language:'ko-KR',onLine:true,
  serviceWorker:{register:function(){return {then:function(){return this},catch:function(){return this}}}}};
function hdHttp(){ return null; }
var fetch=function(){ return {then:function(){return this},catch:function(){return this},finally:function(){return this}} };
var window={ addEventListener:function(){}, matchMedia:function(){return {matches:false,addEventListener:function(){}}},
  scrollTo:function(){}, location:{href:'http://127.0.0.1/',search:'',pathname:'/'}, innerWidth:384,
  scrollY:0, devicePixelRatio:2, localStorage:localStorage, navigator:navigator, fetch:fetch,
  setTimeout:function(){}, clearTimeout:function(){}, setInterval:function(){}, clearInterval:function(){},
  Promise:Promise, IntersectionObserver:function(){return {observe:function(){},disconnect:function(){}}} };
var matchMedia=window.matchMedia, location=window.location;
var IntersectionObserver=window.IntersectionObserver;
function requestAnimationFrame(f){ }
var performance={now:function(){return 0}};
var alert=function(){};
var setTimeout=function(f){return 0}, clearTimeout=function(){}, setInterval=function(){return 0}, clearInterval=function(){};
var crypto={getRandomValues:function(a){return a}};
"""


def run():
    ctx = quickjs.Context()
    ctx.eval(SHIM)
    for i, b in enumerate(blocks):
        try:
            ctx.eval(b)
        except Exception as e:
            print(f'BLOCK {i} FAIL: {e}')
            return 1
    out = {}
    try:
        ctx.eval('renderAll();')
    except Exception as e:
        print('renderAll FAIL:', e)
        return 1
    JS = r"""
    (function(){
      const res = {tabs: TIERS.map(t=>t.label), per:{}};
      const cardsOf = s => (s.match(/class="card|class="dcard|class="tcard|class="hd-card|class="acc /g)||[]).length;
      const txt = s => s.replace(/<[^>]+>/g,'').replace(/\s+/g,' ').trim();
      for (const t of TIERS){
        try{
          selectTier(t.id);
          const body = document.getElementById('list').innerHTML;
          res.per[t.id] = {html: body.length, cards: cardsOf(body), count: txt(document.getElementById('count').innerHTML).slice(0,80),
                           undef: (body.match(/undefined/g)||[]).length, nan: (body.match(/NaN/g)||[]).length};
        }catch(e){ res.per[t.id] = {error: String(e).slice(0,120)}; }
      }
      selectTier('clinic'); state.town='둔산동'; renderAll();
      res.dunsan = {cards: cardsOf(document.getElementById('list').innerHTML), count: txt(document.getElementById('count').innerHTML).slice(0,80)};
      state.town='all'; renderAll();
      res.all = {cards: cardsOf(document.getElementById('list').innerHTML), count: txt(document.getElementById('count').innerHTML).slice(0,80)};
      state.q='소아청소년과'; renderAll();
      res.search = {count: txt(document.getElementById('count').innerHTML).slice(0,90)};
      state.q=''; selectTier('clinic'); state.sub='night'; renderSubs(); render();
      res.night = {count: txt(document.getElementById('count').innerHTML).slice(0,90)};
      try{ selectTier('bus'); state.sub='inter'; renderSubs(); render();
        res.inter = {cards: cardsOf(document.getElementById('list').innerHTML), count: txt(document.getElementById('count').innerHTML).slice(0,90)};
      }catch(e){ res.inter = {error: String(e).slice(0,120)}; }
      return JSON.stringify(res);
    })()
    """
    out = json.loads(ctx.eval(JS))
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(run())
