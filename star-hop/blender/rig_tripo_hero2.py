# Blender script: skins the cleaned Tripo hero (arms-down version) for three.js.
# Bones: root > legL, legR, body > head, armL, armR, scarf. Exports quantised mesh + bone weights,
# eye positions/sizes (for blink lids), skin and scarf colours, and the base-colour texture (PNG).
# run: Blender --background --python rig_tripo_hero2.py -- hero2_tripo_clean.glb OUTDIR
import bpy, bmesh, sys, os, json, base64, struct
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

a = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = a[0], a[1]
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
ob = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
me = ob.data
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
uvl = me.uv_layers.active.data
img = next(n.image for s in ob.material_slots for n in s.material.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)
W, H = img.size
TEXA = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)
def sample(uv):
    x = min(W - 1, max(0, int(uv[0] % 1 * W))); y = min(H - 1, max(0, int(uv[1] % 1 * H)))
    return TEXA[y, x, :3]
V = np.array([v.co[:] for v in me.vertices])
cols = np.zeros((len(V), 3)); cnt = np.zeros(len(V))
for poly in me.polygons:
    for li in poly.loop_indices:
        vi = me.loops[li].vertex_index; cols[vi] += sample(uvl[li].uv); cnt[vi] += 1
cols /= np.maximum(cnt, 1)[:, None]
mx, mn = cols.max(1), cols.min(1); sat = (mx - mn) / np.maximum(mx, 1e-4)

BONES = {'root': ((0, 0, 0), None), 'legL': ((-.05, -.13, .17), 'root'), 'legR': ((.05, -.13, .17), 'root'),
         'body': ((0, -.13, .17), 'root'), 'head': ((0, -.12, .42), 'body'),
         'armL': ((-.14, -.13, .38), 'body'), 'armR': ((.14, -.13, .38), 'body'), 'scarf': ((0, -.24, .43), 'body')}
NAMES = list(BONES)
def ss(e0, e1, x):
    t = min(1, max(0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)
red = (cols[:, 0] > .45) & (cols[:, 1] < .35 * cols[:, 0]) & (cols[:, 2] < .35 * cols[:, 0])
flap = red & (V[:, 2] < .42) & (V[:, 2] > .15) & (V[:, 1] < -.2)
if flap.sum():
    top = V[flap][V[flap][:, 2] > V[flap][:, 2].max() - .04].mean(0); BONES['scarf'] = (tuple(top.round(3)), 'body')
print('scarf flap verts', int(flap.sum()), 'pivot', BONES['scarf'][0])
def weights(p, vi):
    w = {}
    leg = 'legL' if p[0] < 0 else 'legR'
    lw = 1 - ss(.12, .19, p[2])
    hw = ss(.4, .46, p[2])
    side = 'armL' if p[0] < 0 else 'armR'
    aw = ss(.115, .16, abs(p[0])) * ss(.16, .2, p[2]) * (1 - ss(.4, .45, p[2])) * (1 - lw)
    sw = ss(.42, .36, p[2]) if flap[vi] else 0
    if sw: hw = 0
    bw = max(0, 1 - lw - hw - aw - sw)
    for k, v in ((leg, lw), ('head', hw), (side, aw), ('scarf', sw), ('body', bw)):
        if v > 1e-3: w[k] = w.get(k, 0) + v
    top = sorted(w.items(), key=lambda kv: -kv[1])[:2]; s = sum(v for _, v in top)
    return [(NAMES.index(k), v / s) for k, v in top]

def to3(v): return (v[0], v[2], -v[1])
Q = 8000
key = {}; P = []; N = []; U = []; S = []; I = []
for poly in me.polygons:
    for li in poly.loop_indices:
        l = me.loops[li]; v = me.vertices[l.vertex_index]
        p = to3(v.co); n = to3(l.normal); uv = uvl[li].uv
        qp = tuple(int(round(c * Q)) for c in p); qn = tuple(int(round(c * 127)) for c in n)
        qu = (int(round(min(1, max(0, uv[0])) * 65535)), int(round(min(1, max(0, uv[1])) * 65535)))
        k = qp + qn + qu
        if k not in key:
            key[k] = len(P); P.append(qp); N.append(qn); U.append(qu)
            ws = weights(v.co, l.vertex_index); b0, w0 = ws[0]; b1 = ws[1][0] if len(ws) > 1 else b0
            S.append((b0, b1, int(round(w0 * 255))))
        I.append(key[k])

# eyes: the darkest blobs on the front of the face, one per side
bvh = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
hp = Vector(BONES['head'][0])
face = (V[:, 2] > .5) & (V[:, 2] < .8) & (V[:, 1] < -.22) & (np.abs(V[:, 0]) < .25)
eyes = []
for sgn in (-1, 1):
    sel = face & (np.sign(V[:, 0]) == sgn) & (mx < .42) & (sat < .35)
    pts = V[sel]
    if len(pts) < 4: print('no eye found on side', sgn); continue
    c = pts.mean(0)
    hit, nrm, fi, dist = bvh.find_nearest(Vector(c))
    wdt = float(np.percentile(np.abs(pts[:, 0] - c[0]), 90)); hgt = float(np.percentile(np.abs(pts[:, 2] - c[2]), 90))
    eyes.append({'p': [round(x, 4) for x in to3(hit - hp)], 'n': [round(x, 4) for x in to3(nrm)], 'w': round(wdt * 1.25, 4), 'h': round(hgt * 1.25, 4)})
def hexc(c): return '#%02x%02x%02x' % tuple(int(max(0, min(1, x)) * 255) for x in c)
cheek = face & (V[:, 2] < .6) & (mx > .6) & (sat < .45) & (sat > .08)
skin_c = np.median(cols[cheek], axis=0) if cheek.sum() > 3 else np.array([.96, .82, .72])
scarf_c = np.median(cols[red], axis=0)
img.filepath_raw = os.path.join(OUT, 'hero2_tex.png'); img.file_format = 'PNG'; img.save()
b64 = lambda fmt, arr: base64.b64encode(struct.pack('<%d%s' % (len(arr), fmt), *arr)).decode()
out = {'q': Q, 'v': b64('h', [c for p in P for c in p]), 'n': b64('b', [c for n in N for c in n]),
       'uv': b64('H', [c for u in U for c in u]), 's': b64('B', [c for s in S for c in s]), 'i': b64('H', I),
       'bones': [{'name': k, 'parent': par, 'pivot': [round(c, 4) for c in to3(Vector(pv) - (Vector(BONES[par][0]) if par else Vector()))]}
                 for k, (pv, par) in BONES.items()],
       'eyes': eyes, 'skin': hexc(skin_c), 'scarfCol': hexc(scarf_c),
       'neckBack': [round(c, 4) for c in to3(Vector((0, .02, .44)) - Vector(BONES['body'][0]))]}
json.dump(out, open(os.path.join(OUT, 'hero2.json'), 'w'), separators=(',', ':'))
print('EXPORT verts', len(P), 'tris', len(I) // 3, 'eyes', eyes, 'skin', out['skin'], 'scarf', out['scarfCol'])
