# -*- coding: utf-8 -*-
"""生成 exe 图标：深色底 + 金边卡片 + 一个「亿」字。"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

S = 1024
BG = (14, 13, 11)
CARD_TOP = (34, 31, 25)
CARD_BOT = (20, 19, 16)
GOLD = (201, 162, 39)
GOLD_HI = (232, 200, 106)


def font(size):
    for name in ('msyhbd.ttc', 'msyh.ttc', 'simhei.ttf', 'simsun.ttc'):
        p = Path('C:/Windows/Fonts') / name
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    return ImageFont.load_default()


def main():
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # 圆角底板
    r = int(S * 0.20)
    d.rounded_rectangle([0, 0, S - 1, S - 1], radius=r, fill=BG + (255,))

    # 卡片本体（内缩，带一点上下渐变）
    pad = int(S * 0.13)
    box = [pad, int(S * 0.09), S - pad, S - int(S * 0.09)]
    card = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    h = box[3] - box[1]
    for i in range(h):
        t = i / max(1, h - 1)
        col = tuple(int(CARD_TOP[j] + (CARD_BOT[j] - CARD_TOP[j]) * t) for j in range(3))
        cd.line([(box[0], box[1] + i), (box[2], box[1] + i)], fill=col + (255,))
    mask = Image.new('L', (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle(box, radius=int(S * 0.08), fill=255)
    img.paste(card, (0, 0), mask)

    # 金色描边
    w = max(3, int(S * 0.012))
    d.rounded_rectangle(box, radius=int(S * 0.08), outline=GOLD + (255,), width=w)

    # 内框细线，模仿卡牌的装饰边
    inset = int(S * 0.035)
    d.rounded_rectangle([box[0] + inset, box[1] + inset, box[2] - inset, box[3] - inset],
                        radius=int(S * 0.05), outline=(90, 75, 35, 140), width=max(2, w // 2))

    # 居中「亿」
    txt = '亿'
    f = font(int(S * 0.44))
    bb = d.textbbox((0, 0), txt, font=f)
    tx = (S - (bb[2] - bb[0])) / 2 - bb[0]
    ty = (S - (bb[3] - bb[1])) / 2 - bb[1]
    d.text((tx, ty), txt, font=f, fill=GOLD_HI + (255,))

    out = Path(__file__).resolve().parent.parent / 'build' / 'app.ico'
    img.resize((256, 256), Image.LANCZOS).save(
        out, format='ICO',
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    img.resize((256, 256), Image.LANCZOS).save(out.with_suffix('.png'))
    print('icon', out, out.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
