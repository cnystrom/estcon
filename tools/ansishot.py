#!/usr/bin/env python3
# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Render captured ANSI terminal output to a PNG (80x25 screen), for docs.
Usage: ansishot.py in.txt out.png   (needs Pillow; not used by the game)"""
import re
import sys

from PIL import Image, ImageDraw, ImageFont

PAL = [(0, 0, 0), (0, 0, 170), (0, 170, 0), (0, 170, 170), (170, 0, 0), (170, 0, 170),
       (170, 85, 0), (170, 170, 170), (85, 85, 85), (85, 85, 255), (85, 255, 85),
       (85, 255, 255), (255, 85, 85), (255, 85, 255), (255, 255, 85), (255, 255, 255)]
MAP = {30: 0, 31: 4, 32: 2, 33: 6, 34: 1, 35: 5, 36: 3, 37: 7}
W, H = 80, 25


def render(text: str):
    scr = [[(" ", 7, 0) for _ in range(W)] for _ in range(H)]
    x = y = 0
    fg, bg, bold = 7, 0, False

    def scroll():
        scr.pop(0)
        scr.append([(" ", 7, 0) for _ in range(W)])

    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "\x1b":
            m = re.match(r"\x1b\[([0-9;]*)([A-Za-z])", text[i:])
            if m:
                args, cmd = m.group(1), m.group(2)
                if cmd == "m":
                    for a in [int(v) if v else 0 for v in args.split(";")]:
                        if a == 0:
                            fg, bg, bold = 7, 0, False
                        elif a == 1:
                            bold = True
                        elif a == 22:
                            bold = False
                        elif 30 <= a <= 37:
                            fg = MAP[a]
                        elif 40 <= a <= 47:
                            bg = MAP[a - 10]
                elif cmd == "J":
                    scr = [[(" ", 7, 0) for _ in range(W)] for _ in range(H)]
                elif cmd == "H":
                    x = y = 0
                i += len(m.group(0))
                continue
        if ch == "\r":
            x = 0
        elif ch == "\n":
            x = 0
            y += 1
            if y >= H:
                scroll()
                y = H - 1
        else:
            if x >= W:
                x = 0
                y += 1
                if y >= H:
                    scroll()
                    y = H - 1
            scr[y][x] = (ch, fg + (8 if bold and fg < 8 else 0), bg)
            x += 1
        i += 1
    return scr


def to_png(scr, path):
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 14)
    cw, ch = 8, 16
    img = Image.new("RGB", (W * cw, H * ch), PAL[0])
    d = ImageDraw.Draw(img)
    for yy, row in enumerate(scr):
        for xx, (c, fg, bg) in enumerate(row):
            if bg:
                d.rectangle([xx * cw, yy * ch, xx * cw + cw - 1, yy * ch + ch - 1], fill=PAL[bg])
            if c != " ":
                d.text((xx * cw, yy * ch), c, font=font, fill=PAL[fg])
    img.save(path)


if __name__ == "__main__":
    to_png(render(open(sys.argv[1], encoding="utf-8").read()), sys.argv[2])
