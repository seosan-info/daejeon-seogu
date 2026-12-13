#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""대전 서구 생활정보 — 히어로 배너(banner.jpg 1400×933)와 공유 이미지(og.jpg 1200×630) 생성.

한밭수목원의 잔디마당과 갑천, 둔산의 도시 실루엣을 수채화풍으로 그린다.
"""
import os, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_R = '/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf'
FONT_B = '/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf'
if not os.path.exists(FONT_B):
    FONT_B = FONT_R


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def scene(w, h, scale=2):
    W, H = w * scale, h * scale
    img = Image.new('RGB', (W, H), 'white')
    d = ImageDraw.Draw(img)
    # 하늘 — 겨울 오후의 옅은 청록에서 크림색으로
    top, mid, low = (196, 219, 214), (232, 238, 226), (250, 243, 226)
    for y in range(H):
        t = y / H
        c = lerp(top, mid, t / 0.55) if t < 0.55 else lerp(mid, low, (t - 0.55) / 0.45)
        d.line([(0, y), (W, y)], fill=c)
    # 해 — 옅은 빛무리
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([W * 0.64, H * 0.06, W * 0.92, H * 0.06 + W * 0.28], fill=(255, 244, 210, 90))
    img = Image.alpha_composite(img.convert('RGBA'), glow.filter(ImageFilter.GaussianBlur(scale * 18))).convert('RGB')
    d = ImageDraw.Draw(img)
    d.ellipse([W * 0.70, H * 0.12, W * 0.86, H * 0.12 + W * 0.16], fill=(255, 240, 200))
    # 먼 산 — 계룡산 자락
    d.polygon([(0, H * 0.46), (W * 0.18, H * 0.34), (W * 0.33, H * 0.44), (W * 0.48, H * 0.33),
               (W * 0.66, H * 0.45), (W * 0.82, H * 0.36), (W, H * 0.46), (W, H), (0, H)],
              fill=(178, 198, 186))
    # 도시 실루엣 — 둔산
    random.seed(7)
    x = W * 0.02
    while x < W * 0.98:
        bw = random.uniform(W * 0.012, W * 0.028)
        bh = random.uniform(H * 0.05, H * 0.13)
        if x > W * 0.55 or random.random() < 0.55:
            d.rectangle([x, H * 0.47 - bh, x + bw, H * 0.50], fill=(150, 172, 166))
            for wy in range(3):
                d.rectangle([x + bw * 0.2, H * 0.47 - bh + bh * (0.2 + wy * 0.25),
                             x + bw * 0.28, H * 0.47 - bh + bh * (0.26 + wy * 0.25)], fill=(226, 232, 222))
        x += bw * random.uniform(1.7, 3.2)
    # 갑천 — 강
    d.polygon([(0, H * 0.62), (W * 0.22, H * 0.58), (W * 0.55, H * 0.63), (W, H * 0.57),
               (W, H * 0.72), (0, H * 0.70)], fill=(168, 200, 206))
    for i in range(14):
        y = H * (0.60 + i * 0.008)
        d.line([(W * random.uniform(0.02, 0.3), y), (W * random.uniform(0.6, 0.98), y + H * 0.004)],
               fill=(196, 219, 221), width=max(1, int(scale * 1.2)))
    # 잔디마당 — 수목원
    d.polygon([(0, H * 0.70), (W, H * 0.72), (W, H), (0, H)], fill=(150, 178, 132))
    d.polygon([(0, H * 0.74), (W * 0.45, H * 0.72), (W, H * 0.78), (W, H), (0, H)], fill=(132, 163, 113))
    # 나무 — 갈색 기둥과 둥근 수관
    random.seed(21)
    for i in range(16):
        tx = random.uniform(W * 0.03, W * 0.97)
        tb = H * random.uniform(0.74, 0.90)
        th = H * random.uniform(0.10, 0.19)
        tw = th * 0.10
        d.rectangle([tx - tw / 2, tb - th * 0.35, tx + tw / 2, tb], fill=(116, 96, 72))
        r = th * random.uniform(0.34, 0.46)
        col = random.choice([(96, 132, 92), (112, 146, 104), (84, 120, 84)])
        d.ellipse([tx - r, tb - th * 0.55 - r, tx + r, tb - th * 0.55 + r], fill=col)
        d.ellipse([tx - r * 0.7, tb - th * 0.75 - r * 0.7, tx + r * 0.55, tb - th * 0.75 + r * 0.4], fill=col)
    # 산책로 — 잔디마당을 가로지르는 흙길
    d.polygon([(W * 0.02, H * 0.965), (W * 0.34, H * 0.845), (W * 0.46, H * 0.85),
               (W * 0.20, H * 0.99), (W * 0.02, H)], fill=(214, 199, 170))
    # 수채화 느낌 — 살짝 흐리게
    img = img.filter(ImageFilter.GaussianBlur(scale * 1.1))
    return img.resize((w, h), Image.LANCZOS)


def main():
    banner = scene(1400, 933)
    banner.save(os.path.join(BASE, 'banner.jpg'), quality=88, optimize=True)

    og = scene(1200, 630, scale=2).convert('RGB')
    veil = Image.new('RGBA', og.size, (18, 40, 32, 60))
    og = Image.alpha_composite(og.convert('RGBA'), veil).convert('RGB')
    d = ImageDraw.Draw(og)
    f1 = ImageFont.truetype(FONT_B, 74)
    f2 = ImageFont.truetype(FONT_R, 34)
    d.text((70, 250), '대전 서구 생활정보', font=f1, fill=(255, 253, 246))
    d.text((72, 350), '병의원·약국 · 마트 · 놀이터 · 아이 나들이 · 축제 · 할인 · 버스', font=f2, fill=(226, 238, 224))
    d.text((72, 402), '둔산 · 탄방 · 관저 · 월평 · 갈마 · 도마 · 가수원 · 도안', font=f2, fill=(206, 224, 204))
    og.save(os.path.join(BASE, 'og.jpg'), quality=88, optimize=True)
    print('banner', os.path.getsize(os.path.join(BASE, 'banner.jpg')),
          'og', os.path.getsize(os.path.join(BASE, 'og.jpg')))


if __name__ == '__main__':
    main()
