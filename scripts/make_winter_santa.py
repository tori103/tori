#!/usr/bin/env python3
"""산타 눈썰매 일러스트(검은 배경) → 투명 PNG.

1) 네 귀퉁이에서 검은 배경을 flood-fill 로 찾고(썰매·루돌프 안쪽 어두운 색은 남김)
2) 배경 영역은 밝기 램프로 알파를 부드럽게 깎아 별가루·글로우를 자연스럽게 페더링
3) 타이트 크롭 → 가로 440px 리사이즈 → assets/santa-sleigh.png
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = '/workspace/downloads/santa-sleigh-raw.png'
OUT = os.path.join(ROOT, 'assets', 'santa-sleigh.png')
TARGET_W = 440


def main():
    im = Image.open(SRC).convert('RGB')
    w, h = im.size
    arr = np.array(im)
    # 빨간 벨벳·금빛이 어둡게 죽지 않도록 휘도는 max 채널 기준
    mx = arr.max(axis=2)

    # ── 1) 배경 마스크: 테두리에서 이어진 어두운 영역만
    gray = Image.fromarray(mx, 'L')
    seed_hi = int(mx[0, 0])
    thresh = 56  # 이보다 밝은 픽셀은 배경 flood-fill 이 멈춘다(오브젝트 보존)
    seeds = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1),
             (w // 2, 0), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2)]
    buf = gray.copy()
    for xy in seeds:
        ImageDraw.floodfill(buf, xy, 255, thresh=thresh - seed_hi)
    bg = np.array(buf) == 255

    # 별가루 알갱이처럼 배경 안에 떠 있는 밝은 점은 배경 flood 에서 빠진다 →
    # 배경에 둘러싸인 작은 고립 영역은 배경으로 흡수(별가루는 글로우와 함께 남긴다)
    # 여기서는 flood 결과를 그대로 쓰되, 1px 구멍은 메운다.
    pad = np.pad(bg, 1, mode='edge')
    neigh = (pad[:-2, :-2] | pad[:-2, 1:-1] | pad[:-2, 2:] |
             pad[1:-1, :-2] | pad[1:-1, 2:] |
             pad[2:, :-2] | pad[2:, 1:-1] | pad[2:, 2:])
    bg = bg | (neigh & (mx <= thresh))

    # 고삐·다리·안장에 둘러싸여 테두리와 끊긴 순수 검정(사이 빈 하늘)도 배경으로.
    # 오브젝트의 어두운 홈은 빨강·금색이 섞여 max 채널이 20을 넘으므로 거의 걸리지 않는다.
    near_black = mx <= 18
    padn = np.pad(near_black, 1, mode='edge')
    nneigh = (padn[:-2, :-2] | padn[:-2, 1:-1] | padn[:-2, 2:] |
              padn[1:-1, :-2] | padn[1:-1, 2:] |
              padn[2:, :-2] | padn[2:, 1:-1] | padn[2:, 2:])
    bg = bg | (near_black & nneigh) | (bg & (mx <= 40))

    # ── 2) 알파: 배경은 밝기 램프로 부드럽게
    t0, t1 = 5.0, 62.0
    ramp = np.clip((mx.astype(np.float32) - t0) / (t1 - t0), 0.0, 1.0) ** 1.35
    alpha = np.full(mx.shape, 255, dtype=np.float32)
    alpha[bg] = ramp[bg] * 255.0

    # 배경/오브젝트 경계를 살짝만 부드럽게(경계선 뭉개짐 방지: 알파만 0.6px)
    a_img = Image.fromarray(alpha.astype(np.uint8), 'L').filter(ImageFilter.GaussianBlur(0.6))
    alpha = np.array(a_img).astype(np.float32)

    rgba = np.dstack([arr, np.clip(alpha, 0, 255).astype(np.uint8)])
    out = Image.fromarray(rgba, 'RGBA')

    # ── 3) 타이트 크롭
    bbox = out.getchannel('A').point(lambda v: 255 if v > 10 else 0).getbbox()
    out = out.crop(bbox)
    tw = TARGET_W
    th = max(1, round(out.height * tw / out.width))
    out = out.resize((tw, th), Image.LANCZOS)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    out.save(OUT, 'PNG', optimize=True)
    print('saved', OUT, out.size, os.path.getsize(OUT), 'bytes')

    # 검토용 합성: 다크 네이비 / 흰 배경
    for name, bgc in (('dark', (11, 16, 32)), ('light', (246, 244, 240))):
        c = Image.new('RGB', out.size, bgc)
        c.paste(out, (0, 0), out)
        c.save(os.path.join('/workspace/work/tori-publish/tests/out', 'santa-preview-%s.png' % name))


if __name__ == '__main__':
    sys.exit(main())
