import os, render as R
from PIL import Image
out = "/home/claude/work/ig_out"; os.makedirs(out, exist_ok=True)
pts = [(f"ig{i}", f"IG{i}", None) for i in range(1, 20)]
R.render(pts, out, R.DEFAULTS, dbg=True)
# même format que P1.png : RGBA 355x354
for i in range(1, 20):
    p = f"{out}/IG{i}.png"
    im = Image.open(p).convert("RGBA"); assert im.size == (355, 354), im.size
    im.save(p, optimize=True)
print("done")
