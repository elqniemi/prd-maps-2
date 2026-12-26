"""Review pictures without labels: stack.py DIR OUT [reduce] stacks DIR/base and DIR/cut with their network layers for the editions L, R, R0,
day and night, and writes OUT_{mode}_{day|night}.jpg reduced by the given factor (4)."""
import json, os, re, sys
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
D, O = sys.argv[1:3]; F = int(sys.argv[3]) if len(sys.argv) > 3 else 4
T = sorted({tuple(map(int, m.groups())) for f in os.listdir(D + "/base") if (m := re.fullmatch(r"base_(-?\d+)_(-?\d+)\.jpg", f))}); c0, r0 = min(c for c, _ in T), min(r for _, r in T); c1, r1 = max(c for c, _ in T), max(r for _, r in T)
S = dict(L=["lines", "uc"], R=["ghost", "ghost_uc"], R0=["ghost", "ghost_uc"]); G = 2048 // F
for mode, lay in S.items():
    o = {n: Image.new("RGB", ((c1 - c0 + 1) * G, (r1 - r0 + 1) * G)) for n in ("day", "night")}
    for c, r in T:
        cut = mode != "R0" and os.path.exists(f"{D}/cut/cut_{c}_{r}.jpg"); d, p = (D + "/cut", "cut") if cut else (D + "/base", "base")
        L = [Image.open(f"{d}/{k}_{c}_{r}.png").convert("RGBA") for k in lay if os.path.exists(f"{d}/{k}_{c}_{r}.png")]
        for n, q in (("day", p), ("night", p + "n")):
            i = Image.open(f"{d}/{q}_{c}_{r}.jpg").convert("RGBA"); [i.alpha_composite(l) for l in L]; o[n].paste(i.convert("RGB").resize((G, G), Image.LANCZOS), ((c - c0) * G, (r - r0) * G))
    for n, i in o.items(): i.save(f"{O}_{mode}_{n}.jpg", quality=90); print(f"{O}_{mode}_{n}.jpg", i.size)
