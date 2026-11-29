# Draws the first and third story pages (the tiny planets joined by "star roots", bright and dark),
# so that both show exactly the same sky before and after the starlight is taken.
# run (in star-hop/): ComfyUI/.venv/bin/python blender/story_planets.py
import numpy as np, random, math
from PIL import Image, ImageDraw, ImageFilter
W, H, S = 1344, 768, 2
PL = [(250, 330, 118, (96, 196, 92)), (640, 215, 82, (232, 150, 72)), (1055, 300, 132, (110, 150, 235)), (820, 480, 66, (225, 105, 160)), (470, 510, 52, (150, 120, 220))]
LINK = [(0, 1), (1, 2), (0, 4), (4, 3), (3, 2), (1, 3)]
def bez(a, b, c, t): return tuple((1-t)**2*a[i] + 2*(1-t)*t*b[i] + t*t*c[i] for i in range(2))
for bright in (True, False):
    random.seed(7)
    y = np.linspace(0, 1, H)[:, None, None]
    top, bot = (np.array([14, 16, 70]), np.array([96, 58, 150])) if bright else (np.array([5, 6, 18]), np.array([24, 24, 46]))
    base = np.tile((top*(1-y) + bot*y), (1, W, 1)).astype(np.uint8)
    im = Image.fromarray(base).resize((W*S, H*S)).convert('RGBA')
    glow = Image.new('RGBA', im.size); g = ImageDraw.Draw(glow)
    d = ImageDraw.Draw(im)
    if bright:
        for cx, cy, r, c in ((330, 150, 260, (80, 150, 255, 60)), (1000, 600, 300, (255, 110, 190, 55)), (690, 380, 330, (255, 200, 90, 40))):
            neb = Image.new('RGBA', im.size); ImageDraw.Draw(neb).ellipse([(cx-r)*S, (cy-r*.6)*S, (cx+r)*S, (cy+r*.6)*S], fill=c)
            im.alpha_composite(neb.filter(ImageFilter.GaussianBlur(90*S)))
        d = ImageDraw.Draw(im)
        for i in range(520):
            x, yy, r = random.random()*W*S, random.random()*H*S, random.choice([1, 1, 2, 2, 3])*S*.8
            d.ellipse([x-r, yy-r, x+r, yy+r], fill=(255, 245, 215, random.randint(150, 255)))
        for i in range(26):
            x, yy, r = random.random()*W*S, random.random()*H*S*.9, random.uniform(7, 17)*S
            p = [(x + math.cos(k*math.pi/4)*(r if k % 2 == 0 else r*.2), yy + math.sin(k*math.pi/4)*(r if k % 2 == 0 else r*.2)) for k in range(8)]
            d.polygon(p, fill=(255, 238, 170, 255)); g.ellipse([x-r, yy-r, x+r, yy+r], fill=(255, 220, 120, 150))
    # star roots
    roots = Image.new('RGBA', im.size); rd = ImageDraw.Draw(roots)
    for n, (a, b) in enumerate(LINK):
        A, C = PL[a][:2], PL[b][:2]; B = ((A[0]+C[0])/2 + (n % 3 - 1)*40, max(A[1], C[1]) + 70 - (n % 2)*150)
        pts = [bez(A, B, C, t/120) for t in range(121)]
        pts = [((px + math.sin(t*.22 + n)*7)*S, (py + math.cos(t*.19 + n*2)*7)*S) for t, (px, py) in enumerate(pts)]
        rd.line(pts, fill=(255, 222, 110, 255) if bright else (92, 86, 108, 255), width=(7 if bright else 5)*S, joint='curve')
        if bright:
            g.line(pts, fill=(255, 190, 60, 230), width=24*S, joint='curve')
            for t in range(8, 118, 13):
                px, py = pts[t]; rd.ellipse([px-7*S, py-7*S, px+7*S, py+7*S], fill=(255, 250, 215, 255))
        else:
            for t in range(10, 115, 16):
                px, py = pts[t]; rd.line([(px, py), (px + (t % 3 - 1)*14*S, py + 18*S)], fill=(80, 74, 94, 255), width=3*S)
    if bright: im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(14*S)))
    im.alpha_composite(roots)
    # planets, each with a little house and trees
    for k, (cx, cy, r, col) in enumerate(PL):
        c = np.array(col, float)
        if not bright: c = c*.16 + np.array([34, 34, 52])*.65
        if bright:
            h = Image.new('RGBA', im.size); ImageDraw.Draw(h).ellipse([(cx-r*1.25)*S, (cy-r*1.25)*S, (cx+r*1.25)*S, (cy+r*1.25)*S], fill=(*col, 130))
            im.alpha_composite(h.filter(ImageFilter.GaussianBlur(20*S)))
        deco = Image.new('RGBA', im.size); dd = ImageDraw.Draw(deco)
        def at(ang, up, side): 
            a = math.radians(ang); return ((cx + math.sin(a)*(r+up) + math.cos(a)*side)*S, (cy - math.cos(a)*(r+up) + math.sin(a)*side)*S)
        u = r/100
        ha = -20 + k*13
        wall = (250, 226, 190) if bright else (50, 48, 64); roof = (226, 84, 70) if bright else (38, 34, 50); win = (255, 224, 110) if bright else ((255, 170, 70) if k == 0 else (22, 22, 34))
        dd.polygon([at(ha, -6, -22*u), at(ha, 34*u, -22*u), at(ha, 34*u, 22*u), at(ha, -6, 22*u)], fill=wall)
        dd.polygon([at(ha, 32*u, -30*u), at(ha, 58*u, 0), at(ha, 32*u, 30*u)], fill=roof)
        dd.polygon([at(ha, 10*u, -8*u), at(ha, 24*u, -8*u), at(ha, 24*u, 8*u), at(ha, 10*u, 8*u)], fill=win)
        leaf = (70, 175, 90) if bright else (32, 40, 46)
        for ta, sz in ((ha+48, 1.0), (ha-44, .75)):
            dd.line([at(ta, -4, 0), at(ta, 24*u*sz, 0)], fill=(130, 84, 52) if bright else (40, 34, 40), width=int(7*u*sz*S)+1)
            q = at(ta, 36*u*sz, 0); rr = 19*u*sz*S; dd.ellipse([q[0]-rr, q[1]-rr, q[0]+rr, q[1]+rr], fill=leaf)
        im.alpha_composite(deco)
        n = int(r*2*S); yy, xx = np.mgrid[0:n, 0:n]; nx = xx/n*2-1; ny = yy/n*2-1; rr = np.sqrt(nx*nx+ny*ny)
        li = np.clip(1.12 - np.hypot(nx+.38, ny+.42)*.52, .38, 1.12)[:, :, None]
        band = (1 + .07*np.sin(ny*11 + np.sin(nx*5)*1.6))[:, :, None]
        rgb = np.clip(c*li*band, 0, 255).astype(np.uint8); al = (np.clip((1-rr)*r*S*.8, 0, 1)*255).astype(np.uint8)
        im.alpha_composite(Image.fromarray(np.dstack([rgb, al])), (int((cx-r)*S), int((cy-r)*S)))
    im.convert('RGB').resize((W, H), Image.LANCZOS).save(f"art/story/{'intro1' if bright else 'intro3'}.png")
