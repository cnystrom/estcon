#!/usr/bin/env python3
"""screen.py PNG...  read a DOSBox text-mode screenshot (640x400, 8x16 cells)
back into characters by matching each cell's glyph bitmap against glyphs
learned from screens whose text is known (glyphs.json). Observation only:
it reads what the original put on the screen."""
import json, os, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
GL = os.path.join(HERE, "glyphs.json")

def cells(path):
    im = Image.open(path).convert("RGB")
    px = im.load()
    out = []
    for r in range(25):
        row = []
        for c in range(80):
            cols = {}
            for y in range(16):
                for x in range(8):
                    p = px[c * 8 + x, r * 16 + y]
                    cols[p] = cols.get(p, 0) + 1
            bg = max(cols, key=cols.get)
            bits = "".join("1" if px[c * 8 + x, r * 16 + y] != bg else "0"
                           for y in range(16) for x in range(8))
            fg = [p for p in cols if p != bg]
            row.append((bits, bg, fg[0] if fg else None))
        out.append(row)
    return out

def load():
    return json.load(open(GL)) if os.path.exists(GL) else {}

def learn(path, rows):
    """rows: {row number: the text known to be on that row}"""
    g = load()
    cs = cells(path)
    for r, text in rows.items():
        for c, ch in enumerate(text.ljust(80)[:80]):
            if ch != " ":
                g.setdefault(cs[r][c][0], ch)
    json.dump(g, open(GL, "w"))

def read(path, unknown="\u00bf"):
    g = load()
    lines = []
    for row in cells(path):
        lines.append("".join(" " if b == "0" * 128 else g.get(b, unknown) for b, _, _ in row))
    return lines

if __name__ == "__main__":
    for p in sys.argv[1:]:
        print("\n".join(read(p)))
