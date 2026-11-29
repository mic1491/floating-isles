# Blender script: turns a raw Hunyuan3D mesh (geometry only) into a game-ready character:
# voxel remesh + decimate, colour by projecting the concept art on the front (flat swatches for
# hidden sides, see char_atlas.py), bone weights, blink-lid positions; writes NAME_game.json.
# run: Blender --background --python rig_hunyuan_char.py -- NAME raw.glb ATLASDIR out.json
import bpy, bmesh, sys, json, base64, struct, os
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

NAME, SRC, ADIR, OUT = sys.argv[sys.argv.index('--') + 1:][:4]
info = json.load(open(os.path.join(ADIR, NAME + '_atlas.json')))
img = np.load(os.path.join(ADIR, NAME + '_img.npy'))          # RGBA concept cutout, rows top-down
(ox, oy, side), (x0, x1, y0, y1), SW = info['crop'], info['bbox'], info['swatch']

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in bpy.context.scene.objects: o.select_set(o in objs)
bpy.context.view_layer.objects.active = objs[0]
if len(objs) > 1: bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
if ob.data.has_custom_normals: bpy.ops.mesh.customdata_custom_splitnormals_clear()

def normalise():
    V = np.array([v.co[:] for v in ob.data.vertices]); lo, hi = V.min(0), V.max(0); s = 1.2 / (hi[2] - lo[2])
    off = np.array([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
    for v in ob.data.vertices: v.co = Vector((np.array(v.co[:]) + off) * s)
normalise()
def apply(kind, **kw):
    md = ob.modifiers.new('m', kind)
    for k, v in kw.items(): setattr(md, k, v)
    bpy.ops.object.modifier_apply(modifier=md.name)
apply('REMESH', mode='VOXEL', voxel_size=.006)
apply('SMOOTH', factor=.6, iterations=6)
tris = len(ob.data.polygons) * 2
apply('DECIMATE', ratio=min(1.0, 17000 / tris), use_collapse_triangulate=True)
bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.triangulate(bm, faces=bm.faces)
# keep the biggest island only
bm.faces.ensure_lookup_table(); seen = set(); isl = []
for f in bm.faces:
    if f.index in seen: continue
    st = [f]; cur = []
    while st:
        x = st.pop()
        if x.index in seen: continue
        seen.add(x.index); cur.append(x)
        for e in x.edges: st.extend(g for g in e.link_faces if g.index not in seen)
    isl.append(cur)
isl.sort(key=len, reverse=True)
bmesh.ops.delete(bm, geom=[f for c in isl[1:] if len(c) < 300 for f in c], context='FACES')
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(ob.data); bm.free(); normalise()
me = ob.data
for p in me.polygons: p.use_smooth = True
me.update()
V = np.array([v.co[:] for v in me.vertices]); XMIN, XMAX = V[:, 0].min(), V[:, 0].max()

def to_img(p):
    return (x0 + (p[0] - XMIN) / (XMAX - XMIN) * (x1 - x0), y1 - p[2] / 1.2 * (y1 - y0))
def mesh_x(ix): return XMIN + (ix - x0) / (x1 - x0) * (XMAX - XMIN)
def pix(ix, iy):
    return img[int(min(img.shape[0] - 1, max(0, iy))), int(min(img.shape[1] - 1, max(0, ix)))]
def is_skin(ix, iy):
    r, g, b, al = [int(c) for c in pix(ix, iy)]
    return al > 100 and r > 200 and g > 150 and b > 120 and r - b > 20 and r - g > 8
def is_orange(ix, iy):
    r, g, b, al = [int(c) for c in pix(ix, iy)]
    return al > 100 and r > 190 and 45 < g < 190 and b < 90

CX = mesh_x(512)
def back_part(ix, iy, y):
    d = abs(ix - 512)
    if NAME == 'luya':
        if ix > 640 and iy < 235: return 'leaf'
        if iy < 478: return 'hairD' if iy > 385 else 'hair'
        if 540 < iy < 665 and d > 135 and y < .06 and is_skin(ix, iy): return 'skin'
        if 755 < iy < 856 and d < 105 and y < .04: return 'skin'
        if iy >= 856 and d < 125 and y < .07: return 'boot'
        return 'capeD' if iy > 720 else 'cape'
    if 355 < iy < 450 and d > 132 and is_skin(ix, iy): return 'skin'
    if iy < 425: return 'hair' if iy < 380 else 'hairD'
    if iy < 452: return 'skin' if d < 105 else 'hairD'
    if iy < 548: return 'scarf' if d < 135 else 'jacket'
    if 690 < iy < 775 and d > 142 and is_skin(ix, iy): return 'skin'
    if iy < 724: return 'jacket'
    if iy < 748: return 'hem'
    if iy < 866: return 'pants'
    return 'boot'

CFG = {
    'luya': dict(neck=.645, hip=(.235, .30), leg=.08, arm=.15, eyes=[(418, 362), (581, 362)], ew=.055, eh=.058,
                 bones={'legL': (-.07, .02, .28), 'legR': (.07, .02, .28), 'body': (0, .02, .28), 'head': (0, 0, .64),
                        'armL': (-.13, -.04, .55), 'armR': (.13, -.04, .55), 'scarf': (0, -.12, .6)},
                 neckBack=(0, .08, .62), skin='#fde0cc', scarfCol='#8fae10', tail=False),
    'ahui': dict(neck=.69, hip=(.22, .29), leg=.06, arm=.15, eyes=[(436, 378), (572, 382)], ew=.047, eh=.05,
                 bones={'legL': (-.07, -.01, .29), 'legR': (.07, -.01, .29), 'body': (0, -.01, .29), 'head': (0, 0, .69),
                        'armL': (-.15, -.01, .56), 'armR': (.15, -.01, .56), 'scarf': (0, -.17, .62)},
                 neckBack=(0, .13, .64), skin='#fbe2cc', scarfCol='#fa6a05', tail=True),
}[NAME]
BONES = {'root': ((0, 0, 0), None)}
PAR = {'legL': 'root', 'legR': 'root', 'body': 'root', 'head': 'body', 'armL': 'body', 'armR': 'body', 'scarf': 'body'}
for k, par in PAR.items():
    p = CFG['bones'][k]; BONES[k] = ((p[0] + CX, p[1], p[2]), par)
NAMES = list(BONES)
def ss(e0, e1, x):
    t = min(1, max(0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)
def weights(p):
    x, y, z = p[0] - CX, p[1], p[2]; ix, iy = to_img(p); w = {}
    lw = 1 - ss(CFG['hip'][0], CFG['hip'][1], z)
    aw = sw = 0
    if NAME == 'luya':
        if abs(x) > .17 or y > CFG['leg'] + .03: lw = 0          # the cape stays with the body
        if .33 < z < .6 and y < .07:                              # arms stick out in front of the cape
            aw = ss(.135, .19, abs(x)) * (1 - ss(.55, .6, z)) * ss(.33, .37, z)
            if not any(is_skin(ix + dx, iy + dy) for dx in (-9, 0, 9) for dy in (-9, 0, 9)): aw = 0
    else:
        aw = ss(.125, .165, abs(x)) * ss(.22, .26, z) * (1 - ss(.52, .59, z))
        if aw: lw *= 1 - aw
        if .37 < z < .6 and y < -.1 and abs(x) < .12 and is_orange(ix, iy): sw = ss(.62, .52, z)
    hw = ss(CFG['neck'] - .025, CFG['neck'] + .03, z)
    if sw: hw = 0
    bw = max(0, 1 - lw - hw - aw - sw)
    for k, v in (('legL' if x < 0 else 'legR', lw), ('head', hw), ('armL' if x < 0 else 'armR', aw), ('scarf', sw), ('body', bw)):
        if v > 1e-3: w[k] = w.get(k, 0) + v
    top = sorted(w.items(), key=lambda kv: -kv[1])[:2]; s = sum(v for _, v in top)
    return [(NAMES.index(k), v / s) for k, v in top]

bvh = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
def to3(v): return (v[0], v[2], -v[1])
Q = 8000
key = {}; P = []; N = []; U = []; S = []; I = []; nback = 0
vn = [v.normal.copy() for v in me.vertices]
for poly in me.polygons:
    c = poly.center; n = poly.normal
    back = n.y > .38
    if not back and n.y > -.55:       # hidden behind something else when seen from the front
        o = c + n * .006
        if bvh.ray_cast(o + Vector((0, -.012, 0)), Vector((0, -1, 0)))[0] is not None: back = True
    if back:
        nback += 1
        ix, iy = to_img(c); part = back_part(ix, iy, c.y); u0, u1, vt, vb = SW[part]
    for li in poly.loop_indices:
        vi = me.loops[li].vertex_index; co = me.vertices[vi].co
        if back:
            u = u0 + (u1 - u0) * min(1, max(0, (co.x - XMIN) / (XMAX - XMIN)))
            zt = min(1, max(0, 1 - co.z / 1.2)); v = vt + (vb - vt) * zt
        else:
            ix, iy = to_img(co)
            u = (ix - ox) / side * .5; v = 1 - (iy - oy) / side
        p = to3(co); nn = to3(vn[vi])
        qp = tuple(int(round(a * Q)) for a in p); qn = tuple(int(round(a * 127)) for a in nn)
        qu = (int(round(min(1, max(0, u)) * 65535)), int(round(min(1, max(0, v)) * 65535)))
        k = qp + qn + qu
        if k not in key:
            key[k] = len(P); P.append(qp); N.append(qn); U.append(qu)
            ws = weights(co); b0, w0 = ws[0]; b1 = ws[1][0] if len(ws) > 1 else b0
            S.append((b0, b1, int(round(w0 * 255))))
        I.append(key[k])
assert len(P) < 65536, len(P)
hp = Vector(BONES['head'][0]); eyes = []
for ix, iy in CFG['eyes']:
    x = mesh_x(ix); z = (y1 - iy) / (y1 - y0) * 1.2
    hit, nrm, fi, dist = bvh.ray_cast(Vector((x, -2, z)), Vector((0, 1, 0)))
    nrm = (nrm + Vector((0, -2, 0))).normalized()
    eyes.append({'p': [round(a, 4) for a in to3(hit - hp)], 'n': [round(a, 4) for a in to3(nrm)], 'w': CFG['ew'], 'h': CFG['eh']})
b64 = lambda fmt, arr: base64.b64encode(struct.pack('<%d%s' % (len(arr), fmt), *arr)).decode()
tex = 'data:image/webp;base64,' + base64.b64encode(open(os.path.join(ADIR, NAME + '_atlas.webp'), 'rb').read()).decode()
nb = CFG['neckBack']
out = {'q': Q, 'v': b64('h', [c for p in P for c in p]), 'n': b64('b', [c for n in N for c in n]),
       'uv': b64('H', [c for u in U for c in u]), 's': b64('B', [c for s in S for c in s]), 'i': b64('H', I),
       'bones': [{'name': k, 'parent': par, 'pivot': [round(c, 4) for c in to3(Vector(pv) - (Vector(BONES[par][0]) if par else Vector()))]}
                 for k, (pv, par) in BONES.items()],
       'eyes': eyes, 'skin': CFG['skin'], 'scarfCol': CFG['scarfCol'], 'tail': CFG['tail'],
       'neckBack': [round(c, 4) for c in to3(Vector((nb[0] + CX, nb[1], nb[2])) - Vector(BONES['body'][0]))], 'tex': tex}
json.dump(out, open(OUT, 'w'), separators=(',', ':'))
print('EXPORT', NAME, 'verts', len(P), 'tris', len(I) // 3, 'backfaces', nback, 'json KB', os.path.getsize(OUT) // 1024)
