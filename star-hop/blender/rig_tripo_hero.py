# Blender script: takes the cleaned Tripo hero (hero_tripo_clean.glb), repairs the grey left eye by
# mirroring the good eye's texture, gives every vertex bone weights (legs / body / head / outstretched arm)
# and exports a compact JSON + WebP texture for three.js (SkinnedMesh with procedural animation).
# run: Blender --background --python rig_tripo_hero.py -- in.glb OUTDIR
import bpy, bmesh, sys, os, json, base64, struct, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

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
TEXA = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)   # rows bottom-up, linear-ish floats

def sample(uv):
    x = min(W - 1, max(0, int(uv[0] % 1 * W))); y = min(H - 1, max(0, int(uv[1] % 1 * H)))
    return TEXA[y, x, :3]

# ---------- 1. find the grey eye (left of the face as seen from the front = -X) ----------
V = np.array([v.co[:] for v in me.vertices])
cols = np.zeros((len(V), 3)); cnt = np.zeros(len(V))
for poly in me.polygons:
    for li in poly.loop_indices:
        vi = me.loops[li].vertex_index; cols[vi] += sample(uvl[li].uv); cnt[vi] += 1
cols /= np.maximum(cnt, 1)[:, None]
mx, mn = cols.max(1), cols.min(1); sat = (mx - mn) / np.maximum(mx, 1e-4)
face_zone = (V[:, 2] > .6) & (V[:, 2] < .98) & (V[:, 1] < -.12)
# the good eye (+X side) is the dark blob on the face; the bad eye is its mirror image
dark = face_zone & (V[:, 0] > .02) & (V[:, 0] < .25) & (mx < .1)
print('dark verts', int(dark.sum()))
EYE_FIX = None
if dark.sum() >= 4:
    ge = V[dark]; c = ge.mean(0) * np.array([-1, 1, 1])
    r = float(np.percentile(np.linalg.norm(ge - ge.mean(0), axis=1), 95)) * 1.35
    EYE_FIX = (c, r)
    print('good eye', ge.mean(0).round(3), 'fix centre', c.round(3), 'radius', round(r, 3))
    bvh = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
    polys = me.polygons
    newtex = TEXA.copy()
    REGIONS = [(c, r), (np.array([-.26, -.16, .74]), .16)]
    for poly in polys:
      vs = [V[me.loops[li].vertex_index] for li in poly.loop_indices]
      for c, r in REGIONS:
        if min(np.linalg.norm(v - c) for v in vs) > r: continue
        uvs = [Vector((*uvl[li].uv, 0)) for li in poly.loop_indices]
        p3 = [Vector(v) for v in vs]
        xs = [u.x * W for u in uvs]; ys = [u.y * H for u in uvs]
        for py in range(int(min(ys)), int(max(ys)) + 2):
            for px in range(int(min(xs)), int(max(xs)) + 2):
                q = Vector(((px + .5) / W, (py + .5) / H, 0))
                # inside test via barycentric weights
                d = (uvs[1] - uvs[0]).cross(uvs[2] - uvs[0]).z
                if abs(d) < 1e-12: continue
                w1 = (q - uvs[0]).cross(uvs[2] - uvs[0]).z / d; w2 = (uvs[1] - uvs[0]).cross(q - uvs[0]).z / d
                if w1 < -.02 or w2 < -.02 or w1 + w2 > 1.02: continue
                P = p3[0] + (p3[1] - p3[0]) * w1 + (p3[2] - p3[0]) * w2
                if (Vector(c) - P).length > r: continue
                M = Vector((-P.x, P.y, P.z))
                hit, nrm, fi, dist = bvh.find_nearest(M)
                if hit is None: continue
                f2 = polys[fi]; li2 = list(f2.loop_indices)
                t = [Vector(me.vertices[me.loops[l].vertex_index].co) for l in li2]
                u2 = [Vector((*uvl[l].uv, 0)) for l in li2]
                uvm = barycentric_transform(hit, t[0], t[1], t[2], u2[0], u2[1], u2[2])
                if 0 <= px < W and 0 <= py < H:
                    sx = min(W - 1, max(0, int(uvm.x * W))); sy = min(H - 1, max(0, int(uvm.y * H)))
                    newtex[py, px] = TEXA[sy, sx]
    TEXA = newtex

# grey raised fist: recolour its low-saturation texels with the skin tone of the other hand
hand = (np.linalg.norm(V - np.array([.33, -.06, .4]), axis=1) < .07)
skin = np.median(cols[hand & (sat > .15)], axis=0) if (hand & (sat > .15)).sum() > 3 else np.array([.9, .62, .45])
fist_c = np.array([-.34, -.18, .79])
for poly in me.polygons:
    vs = [V[me.loops[li].vertex_index] for li in poly.loop_indices]
    if min(np.linalg.norm(v - fist_c) for v in vs) > .1: continue
    uvs = [uvl[li].uv for li in poly.loop_indices]
    x0, x1 = int(min(u[0] for u in uvs) * W), int(max(u[0] for u in uvs) * W) + 1
    y0, y1 = int(min(u[1] for u in uvs) * H), int(max(u[1] for u in uvs) * H) + 1
    blk = TEXA[max(0, y0):y1 + 1, max(0, x0):x1 + 1, :3]
    bmx, bmn = blk.max(2), blk.min(2); g = ((bmx - bmn) / np.maximum(bmx, 1e-4) < .16) & (bmx > .15)
    shade = (bmx / max(skin.max(), 1e-3))[..., None]
    blk[g] = (skin[None, None, :] * np.clip(shade, .6, 1.1))[g]
print('skin', skin.round(3))

# ---------- 2. bone weights ----------
BONES = {  # name: (pivot in Blender coords, parent)
    'root': ((0, 0, 0), None), 'legL': ((-.06, -.15, .24), 'root'), 'legR': ((.12, -.15, .24), 'root'),
    'body': ((.02, -.06, .24), 'root'), 'head': ((.02, -.04, .53), 'body'), 'arm': ((.17, -.06, .43), 'body'),
    'armUp': ((-.15, -.06, .47), 'body'), 'scarf': ((-.06, -.19, .52), 'body')}
NAMES = list(BONES)
def ss(e0, e1, x):  # smoothstep
    t = min(1, max(0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)
FIST_A, FIST_B = Vector((-.15, -.06, .47)), Vector((-.37, -.2, .82))
def seg_dist(p, a, b):
    ab = b - a; t = max(0, min(1, (p - a).dot(ab) / ab.length_squared)); return (a + ab * t - p).length
HEAD_C, HEAD_R = Vector((.02, -.03, .83)), Vector((.33, .28, .36))
def in_head(p):
    d = p - HEAD_C; return (d.x / HEAD_R.x) ** 2 + (d.y / HEAD_R.y) ** 2 + (d.z / HEAD_R.z) ** 2
red = (cols[:, 0] > .45) & (cols[:, 1] < .3 * cols[:, 0]) & (cols[:, 2] < .3 * cols[:, 0])
SCARF_V = set(np.where(red & (V[:, 2] < .53) & (V[:, 2] > .2) & (V[:, 1] < -.08))[0].tolist())
if SCARF_V:
    sv = V[list(SCARF_V)]; topc = sv[sv[:, 2] > sv[:, 2].max() - .05].mean(0)
    BONES['scarf'] = (tuple(topc.round(3)), 'body')
    print('scarf pivot', topc.round(3)); print('scarf flap verts', len(SCARF_V), 'top', sv[sv[:, 2].argmax()].round(3), 'zmin', sv[:, 2].min().round(3))
def is_arm(p, vi):
    if (p - FIST_B).length < .12 and in_head(p) > .8: return True     # the whole fist, whatever its colour
    if not (seg_dist(p, FIST_A, FIST_B) < .1 and p.x < -.14 and in_head(p) > .9): return False
    if vi < 0: return True
    c = cols[vi]   # only skin or white-sleeve coloured vertices (not the orange hair / yellow hood beside the fist)
    return sat[vi] < .25 or (c[0] - c[2] < .5 and c[0] > .45) or c.max() < .4
def weights(p, vi=-1):
    p = Vector(p); w = {}
    leg = 'legL' if p.x < .03 else 'legR'
    lw = 1 - ss(.19, .29, p.z)                      # legs below the shorts
    hw = ss(.5, .57, p.z)                           # head above the scarf
    ab = FIST_B - FIST_A; t = max(0, min(1, (p - FIST_A).dot(ab) / ab.length_squared))
    uw = 0
    if is_arm(p, vi):
        uw = ss(.05, .3, t); hw = 0                 # the raised arm: removed and rebuilt hanging down in the game
    aw = ss(.17, .23, p.x) * (1 - ss(.5, .56, p.z)) * ss(.27, .31, p.z)
    sw_ = ss(.52, .45, p.z) if vi in SCARF_V else 0  # front scarf flap
    if sw_: hw = 0
    bw = max(0, 1 - lw - hw - aw - uw - sw_)
    for k, v in ((leg, lw), ('head', hw), ('arm', aw), ('armUp', uw), ('scarf', sw_), ('body', bw)):
        if v > 1e-3: w[k] = w.get(k, 0) + v
    top = sorted(w.items(), key=lambda kv: -kv[1])[:2]; s = sum(v for _, v in top)
    return [(NAMES.index(k), v / s) for k, v in top]

# ---------- 3. export ----------
def to3(v): return (v[0], v[2], -v[1])
Q = 8000
key = {}; P = []; N = []; U = []; S = []; I = []
ARMV = set(vi for vi in range(len(me.vertices)) if is_arm(Vector(me.vertices[vi].co), vi) and
           ss(.05, .3, max(0, min(1, (Vector(me.vertices[vi].co) - FIST_A).dot(FIST_B - FIST_A) / (FIST_B - FIST_A).length_squared))) > .5)
print('raised-arm verts removed', len(ARMV))
bm = bmesh.new(); bm.from_mesh(me)
oid = bm.verts.layers.int.new('oid')
for v in bm.verts: v[oid] = v.index
bm.verts.ensure_lookup_table()
dead = [f for f in bm.faces if all(v.index in ARMV for v in f.verts)]
bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bnd = [e for e in bm.edges if e.is_boundary and min(seg_dist(Vector(v.co), FIST_A, FIST_B) for v in e.verts) < .16]
res = bmesh.ops.holes_fill(bm, edges=bnd, sides=0)
uvL = bm.loops.layers.uv.active
cheek_v = min(bm.verts, key=lambda v: (Vector(v.co) - Vector((.17, -.24, .66))).length)
cheek_uv = cheek_v.link_loops[0][uvL].uv.copy()
for f in res['faces']:
    for lp in f.loops: lp[uvL].uv = cheek_uv
bmesh.ops.triangulate(bm, faces=res['faces'])
print('hole faces filled', len(res['faces']))
bm.to_mesh(me); bm.free(); me.update(); uvl = me.uv_layers.active.data
OID = [a.value for a in me.attributes['oid'].data]
ARMV = set()
for poly in me.polygons:
    if all(me.loops[li].vertex_index in ARMV for li in poly.loop_indices): continue
    for li in poly.loop_indices:
        l = me.loops[li]; v = me.vertices[l.vertex_index]
        p = to3(v.co); n = to3(l.normal); uv = uvl[li].uv
        qp = tuple(int(round(c * Q)) for c in p); qn = tuple(int(round(c * 127)) for c in n)
        qu = (int(round(min(1, max(0, uv[0])) * 65535)), int(round(min(1, max(0, uv[1])) * 65535)))
        k = qp + qn + qu
        if k not in key:
            key[k] = len(P); P.append(qp); N.append(qn); U.append(qu)
            ws = weights(v.co, OID[l.vertex_index]); b0, w0 = ws[0]; b1 = ws[1][0] if len(ws) > 1 else b0
            S.append((b0, b1, int(round(w0 * 255))))
        I.append(key[k])
# texture -> webp
img.pixels[:] = TEXA.ravel().tolist()
png = os.path.join(OUT, 'hero_tex.png'); img.filepath_raw = png; img.file_format = 'PNG'; img.save()
b64 = lambda fmt, arr: base64.b64encode(struct.pack('<%d%s' % (len(arr), fmt), *arr)).decode()
out = {'q': Q,
       'v': b64('h', [c for p in P for c in p]), 'n': b64('b', [c for n in N for c in n]),
       'uv': b64('H', [c for u in U for c in u]), 's': b64('B', [c for s in S for c in s]), 'i': b64('H', I),
       'bones': [{'name': k, 'parent': par, 'pivot': [round(c, 4) for c in to3(Vector(pv) - (Vector(BONES[par][0]) if par else Vector()))]}
                 for k, (pv, par) in BONES.items()]}
bvh2 = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
hp = Vector(BONES['head'][0])
dk = face_zone & (np.abs(V[:, 0]) < .25) & (mx < .1)
eyes = []
for sgn in (-1, 1):
    side = dk & (np.sign(V[:, 0]) == sgn) if sgn > 0 else None
    ge = V[dk & (V[:, 0] > .02)].mean(0)
    c = Vector((ge[0] * sgn, ge[1], ge[2]))
    hit, nrm, fi, dist = bvh2.find_nearest(c)
    eyes.append({'p': [round(x, 4) for x in to3(hit - hp)], 'n': [round(x, 4) for x in to3(nrm)]})
def hexc(c): return '#%02x%02x%02x' % tuple(int(max(0, min(1, x)) * 255) for x in c)
cheek = (np.minimum(np.linalg.norm(V - np.array([.05, -.27, .69]), axis=1), np.linalg.norm(V - np.array([-.05, -.27, .69]), axis=1)) < .05) & (mx > .55)
skin_c = np.median(cols[cheek], axis=0) if cheek.sum() > 3 else np.array([.95, .78, .66])
scarf_c = np.median(cols[red & (V[:, 2] < .55)], axis=0)
out['eyes'] = eyes; out['skin'] = hexc(skin_c); out['scarfCol'] = hexc(scarf_c)
out['neckBack'] = [round(x, 4) for x in to3(Vector((-.02, .12, .52)) - Vector(BONES['body'][0]))]
print('eyes', eyes, 'skin', out['skin'], 'scarf', out['scarfCol'])
json.dump(out, open(os.path.join(OUT, 'hero_tripo.json'), 'w'), separators=(',', ':'))
print('EXPORT verts', len(P), 'tris', len(I) // 3, 'eye_fix', EYE_FIX is not None)
