# Cuts the three concept pictures out of their backdrops and writes the 2D portraits
# (art/characters/*_portrait.webp) that story_assets.py turns into story figures and faces.
# run (in star-hop/): ComfyUI/.venv/bin/python blender/char_portraits.py
import base64, io, math, numpy as np, cv2
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFilter
SRC = {'hoshi': 'art/hero_concept_spiky.png', 'luya': 'art/characters/luya_concept.png', 'ahui': 'art/characters/ahui_concept.png'}
# hand-traced areas that are surely part of the figure (pale hair, white clothes and shoes)
POLY = {'hoshi': [[(240,300),(290,180),(380,115),(500,92),(600,115),(690,180),(735,260),(745,380),(690,460),(630,505),(610,545),(615,640),(620,690),(625,770),(366,772),(366,690),(372,570),(370,520),(330,500),(262,420)],
                  [(504,862),(540,854),(580,862),(602,900),(600,928),(500,928),(496,900)], [(408,860),(450,854),(478,868),(486,900),(482,928),(392,928),(392,884)]],
        'luya': [[(298,262),(318,185),(360,122),(432,84),(510,72),(580,82),(642,112),(700,172),(738,250),(746,330),(730,415),(690,452),(630,474),(606,430),(420,430),(392,478),(345,462),(298,398),(288,330)]],
        'ahui': [[(350,290),(366,232),(420,184),(480,155),(528,114),(568,80),(579,92),(598,104),(602,132),(594,178),(638,218),(664,272),(668,320),(656,368),(636,388),(384,388),(354,320)]]}
FLOOR = {'hoshi': 936, 'luya': 936, 'ahui': 957}
def cutout(name):
    im = cv2.imread(SRC[name]); im = cv2.resize(im, (1024, 1024)) if im.shape[:2] != (1024, 1024) else im
    a = im.astype(np.int16); mx = a.max(2); mn = a.min(2)
    pale = ((mx - mn) < 28) & (mn > 150)
    mask = np.where(pale, cv2.GC_PR_BGD, cv2.GC_PR_FGD).astype(np.uint8)
    mask[cv2.erode((~pale).astype(np.uint8), np.ones((7,7), np.uint8)) > 0] = cv2.GC_FGD
    mask[:50] = cv2.GC_BGD; mask[:, :150] = cv2.GC_BGD; mask[:, 875:] = cv2.GC_BGD; mask[FLOOR[name]:] = cv2.GC_BGD
    P = np.zeros(mask.shape, np.uint8)
    for p in POLY[name]: cv2.fillPoly(P, [np.array(p)], 1)
    mask[cv2.erode(P, np.ones((5,5), np.uint8)) > 0] = cv2.GC_FGD
    b = np.zeros((1,65)); f = np.zeros((1,65))
    cv2.grabCut(im, mask, None, b, f, 6, cv2.GC_INIT_WITH_MASK)
    fg = ((mask == 1) | (mask == 3)).astype(np.uint8)
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((3,3), np.uint8))
    lab, n = ndimage.label(fg); sizes = ndimage.sum(fg, lab, range(1, n + 1)); fg = (lab == 1 + np.argmax(sizes))
    if name == 'luya': fg[898:, :405] = False; fg[898:, 622:] = False   # floor shadow beside the boots
    if name == 'hoshi': mask_gap = np.zeros(fg.shape, np.uint8); cv2.fillPoly(mask_gap, [np.array([(488,790),(500,790),(494,872),(489,900),(484,872)])], 1); fg[(mask_gap > 0) & pale] = False
    # smooth, anti-aliased edge, pulled in by a pixel so no backdrop colour is left around it
    big = cv2.GaussianBlur(fg.astype(np.float32), (0, 0), 2.2)
    al = np.clip((big - .56) * 3.2 + .5, 0, 1)
    rgb = cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
    return Image.fromarray(np.dstack([rgb, (al * 255).astype(np.uint8)]))
def star(size, cx, cy, R, rot):
    S = 3; lay = Image.new('RGBA', (size * S, size * S)); d = ImageDraw.Draw(lay)
    def pts(r): return [((cx + math.sin(rot + i * math.pi / 5) * r * (1 if i % 2 == 0 else .54)) * S,
                         (cy - math.cos(rot + i * math.pi / 5) * r * (1 if i % 2 == 0 else .54)) * S) for i in range(10)]
    for r, c in ((R + 12, (150, 80, 0, 255)), (R, (255, 196, 24, 255)), (R * .78, (255, 218, 52, 255)), (R * .4, (255, 236, 130, 255))):
        p = pts(r); d.polygon(p, fill=c); d.line(p + p[:2], fill=c, width=26, joint='curve')
    return lay.resize((size, size), Image.LANCZOS)
figs = {}
for name in SRC:
    c = cutout(name)
    if name == 'hoshi':                                             # her big star backpack goes behind her
        s = star(1024, 520, 575, 295, .12); s.alpha_composite(c); c = s
    figs[name] = c
# same crop height and foot line for all three, so they stand level on their cards
out = {}
for name, c in figs.items():
    foot = 936 if name != 'ahui' else 958
    box = (162, foot + 12 - 900, 862, foot + 12)
    p = c.crop(box).resize((525, 675), Image.LANCZOS)
    p.save(f'art/characters/{name}_portrait.webp', quality=90, method=6)
    buf = io.BytesIO(); p.save(buf, 'WEBP', quality=88, method=6)
    out[name] = 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()
    print(name, len(buf.getvalue()) // 1024, 'KB')
sheet = Image.new('RGB', (1575, 675), (50, 30, 90))
for i, n in enumerate(figs):
    p = Image.open(f'art/characters/{n}_portrait.webp').convert('RGBA'); sheet.paste(p, (i * 525, 0), p)
sheet.save('art/characters/portraits_sheet.jpg')
