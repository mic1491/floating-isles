# Builds the texture atlas for a Hunyuan3D character from its concept art (background removed).
# Left half = the concept art itself (front projection), right half = flat colour swatches
# sampled from the art, used for the surfaces the picture cannot see (back and hidden sides).
# run: ComfyUI/.venv/bin/python char_atlas.py NAME cutout.png OUTDIR
import sys, json, os
import numpy as np
from PIL import Image
from scipy import ndimage

name, cut, out = sys.argv[1:4]
im = np.asarray(Image.open(cut).convert('RGBA')).copy()
fg = im[:, :, 3] > 127
ys, xs = np.nonzero(fg)
x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
side = int(max(x1 - x0, y1 - y0) * 1.04)
ox, oy = (x0 + x1 - side) // 2, (y0 + y1 - side) // 2
# bleed the edge colours outwards so no white halo shows up on the sides of the model
core = ndimage.binary_erosion(fg, iterations=3)
_, (iy, ix) = ndimage.distance_transform_edt(~core, return_indices=True)
bled = im[iy, ix, :3]
S = 768
front = Image.fromarray(bled).crop((ox, oy, ox + side, oy + side)).resize((S, S), Image.LANCZOS)

# swatches: (sample point in the concept image) per material
SW = {
    'luya': {'hair': (330, 250), 'hairD': (340, 330), 'cape': (300, 760), 'capeD': (680, 790), 'skin': (440, 800),
             'boot': (440, 880), 'leaf': (690, 110)},
    'ahui': {'hair': (640, 262), 'hairD': (645, 300), 'skin': (445, 420), 'scarf': (420, 520), 'jacket': (440, 650),
             'hem': (560, 735), 'pants': (455, 800), 'boot': (445, 925), 'streak': (505, 190)},
}[name]
atlas = Image.new('RGB', (S * 2, S), (128, 128, 128))
atlas.paste(front, (0, 0))
a = np.asarray(atlas).copy()
rects, cols = {}, 4
cw = S // cols
for k, (key, (px, py)) in enumerate(SW.items()):
    patch = bled[py - 7:py + 8, px - 7:px + 8].reshape(-1, 3)
    c = np.median(patch, axis=0)
    cx, cy = S + (k % cols) * cw, (k // cols) * cw
    shade = np.linspace(1.04, .82, cw)[:, None, None]       # light at the top of a part, darker below
    a[cy:cy + cw, cx:cx + cw] = np.clip(c[None, None, :] * shade, 0, 255).astype(np.uint8)
    # inner rectangle of the swatch, in atlas UV space (v up): u0, u1, v_top, v_bottom
    rects[key] = [(cx + 8) / (S * 2), (cx + cw - 8) / (S * 2), 1 - (cy + 8) / S, 1 - (cy + cw - 8) / S]
    print(key, c.astype(int).tolist())
os.makedirs(out, exist_ok=True)
Image.fromarray(a).save(os.path.join(out, name + '_atlas.png'))
Image.fromarray(a).save(os.path.join(out, name + '_atlas.webp'), quality=86, method=6)
small = np.asarray(Image.fromarray(im).resize((256, 256)))
np.save(os.path.join(out, name + '_img.npy'), np.asarray(Image.fromarray(im).convert('RGBA')))
json.dump({'crop': [ox, oy, side], 'bbox': [x0, x1, y0, y1], 'swatch': rects},
          open(os.path.join(out, name + '_atlas.json'), 'w'))
print('crop', ox, oy, side, 'bbox', x0, x1, y0, y1)
