# Blender script: builds the toy-style Star Hop enemies (slime, hedge, bat, plant, boss),
# renders a preview line-up and exports compact meshes for three.js.
# run: Blender --background --python build_enemies.py -- OUTDIR [--norender]
import bpy, bmesh, math, sys, json, base64, struct, os
from mathutils import Vector

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp'
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

PAL = {
    'eye': '1c1420', 'hl': 'ffffff', 'white': 'fbfbf6', 'blush': 'ff9a98', 'mouth': '5a1420',
    'slime': '62d65c', 'slimeHi': 'd8ffd0',
    'boss': 'e8434c', 'bossHi': 'ffd0d0', 'crown': 'ffc626', 'gem': '38b8ff', 'brow': '3a1418',
    'hedge': '9a6340', 'belly': 'f4dcb8', 'spine': '5a3424', 'nose': '2a1a18',
    'bat': '8a55dc', 'wing': 'ff5a92', 'batEye': 'ffd84a',
    'petal': 'ff6fa8', 'pHead': 'ff9ac0', 'stem': '3aa84a', 'leaf': '5cd660',
}
ROUGH = {'slime': .18, 'boss': .18, 'crown': .25, 'gem': .1, 'eye': .15, 'hedge': .6, 'spine': .55, 'bat': .5, 'wing': .5}
def lin(c):
    c = c / 255
    return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
MATS = {}
for k, h in PAL.items():
    m = bpy.data.materials.new(k); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (lin(int(h[0:2], 16)), lin(int(h[2:4], 16)), lin(int(h[4:6], 16)), 1)
    b.inputs['Roughness'].default_value = ROUGH.get(k, .45)
    if k == 'hl':
        b.inputs['Emission Color'].default_value = (1, 1, 1, 1); b.inputs['Emission Strength'].default_value = 2
    MATS[k] = m

PARTS = []        # (obj, char, group, mat)
PIV = {}          # char -> {group: (pivot, parent)}
CH = None; OX = 0.0  # current character and its x offset in the line-up
def fin(o, group, mat, smooth=True, sub=0):
    o.data.materials.clear(); o.data.materials.append(MATS[mat])
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    if sub:
        md = o.modifiers.new('sub', 'SUBSURF'); md.levels = sub; md.render_levels = sub
    PARTS.append((o, CH, group, mat)); return o
def L(v): return (v[0] + OX, v[1], v[2])
def sph(loc, r, group, mat, rot=(0, 0, 0), seg=None, ring=None, shape=None):
    size = max(r)   # fewer faces for small parts (eyes, highlights, feet)
    if seg is None: seg = 10 if size < .05 else 14 if size < .1 else 20 if size < .25 else 28
    seg = min(seg, 32); ring = ring if ring and ring <= seg // 2 else max(6, seg // 2)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=1)
    o = bpy.context.object
    if shape:
        for v in o.data.vertices: shape(v)
    o.scale = r; o.location = L(loc); o.rotation_euler = rot
    return fin(o, group, mat)
def cone(loc, r1, r2, depth, group, mat, rot=(0, 0, 0), sub=1, verts=16):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=L(loc), rotation=rot)
    return fin(bpy.context.object, group, mat, sub=sub)
def cyl(loc, r, depth, group, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=r, depth=depth, location=L(loc), rotation=rot)
    return fin(bpy.context.object, group, mat, sub=1)
def cut(o, cutter):
    md = o.modifiers.new('cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cutter; md.solver = 'EXACT'
    cutter.hide_render = True; cutter.hide_viewport = True
def point_on(c, r, dirv, push=0.0):
    """point on ellipsoid (centre c, radii r) along direction dirv, plus yaw/pitch of its normal"""
    d = Vector(dirv).normalized()
    t = 1 / math.sqrt((d.x / r[0]) ** 2 + (d.y / r[1]) ** 2 + (d.z / r[2]) ** 2)
    p = Vector(c) + d * t
    n = Vector(((p.x - c[0]) / r[0] ** 2, (p.y - c[1]) / r[1] ** 2, (p.z - c[2]) / r[2] ** 2)).normalized()
    return p + n * push, math.atan2(n.x, -n.y), math.asin(max(-1, min(1, n.z))), n
def front(c, r, x, z, push=0.0):
    """point on the front (-Y) of an ellipsoid at offsets x, z from its centre"""
    u = 1 - (x / r[0]) ** 2 - (z / r[2]) ** 2
    return point_on(c, r, (x, -r[1] * math.sqrt(max(.02, u)), z), push)
def face_disc(c, r, x, z, sz, group, mat, push=-.01, seg=None, ring=None):
    """flattened ellipsoid lying on the front of a body ellipsoid at offsets x, z"""
    p, yaw, pit, n = front(c, r, x, z, push)
    return sph(tuple(p), sz, group, mat, rot=(-pit, 0, yaw), seg=seg, ring=ring)
def eyes(c, r, x, z, size, group, pupil='eye', white=False, look=(0, 0)):
    for s in (-1, 1):
        if white:
            face_disc(c, r, s * x, z, (size * 1.25, size * .45, size * 1.4), group, 'white', push=-.012)
        face_disc(c, r, s * x + look[0], z + look[1], (size * .8, size * .45, size), group, pupil, push=-.006)
        face_disc(c, r, s * x - size * .3, z + size * .45, (size * .3, size * .2, size * .32), group, 'hl', push=.006, seg=12, ring=6)
def smile(c, r, z, w, group, mat='mouth', thick=.012, down=True):
    p, yaw, pit, n = front(c, r, 0, z, -.004)
    bpy.ops.mesh.primitive_torus_add(major_radius=w, minor_radius=thick, major_segments=28, minor_segments=8, location=L(tuple(p)), rotation=(math.radians(90) - pit, 0, 0))
    mo = bpy.context.object; fin(mo, group, mat)
    bpy.ops.mesh.primitive_cube_add(size=1, location=L((p.x, p.y, p.z + (w * .7 if down else -w * .7))))
    cb = bpy.context.object; cb.scale = (w * 4, w * 4, w * 1.4); cut(mo, cb)
def brow(c, r, x, z, ang, group, w=.07):
    p, yaw, pit, n = front(c, r, x, z, .0)
    bpy.ops.mesh.primitive_cube_add(size=1, location=L(tuple(p)))
    o = bpy.context.object; o.scale = (w, .02, .018); o.rotation_euler = (-pit, ang, yaw)
    bv = o.modifiers.new('bv', 'BEVEL'); bv.width = .008; bv.segments = 2
    fin(o, group, 'brow')

def gumdrop(v):  # flat-bottomed blob
    if v.co.z < 0: v.co.z *= .45

# ================= slime =================
CH, OX = 'slime', -2.6
PIV[CH] = {'body': ((0, 0, 0), None)}
C, R = (0, 0, .205), (.5, .44, .45)
sph(C, R, 'body', 'slime', seg=40, ring=20, shape=gumdrop)
sph((-.2, -.18, .44), (.1, .05, .06), 'body', 'slimeHi', rot=(0, .4, .5))
eyes(C, R, .15, .08, .085, 'body')
for s in (-1, 1): face_disc(C, R, s * .29, -.04, (.06, .02, .035), 'body', 'blush')
smile(C, R, -.04, .05, 'body')

# ================= boss (slime king, scaled 3.2x in game) =================
CH, OX = 'boss', 2.6
PIV[CH] = {'body': ((0, 0, 0), None)}
C, R = (0, 0, .21), (.5, .45, .46)
sph(C, R, 'body', 'boss', seg=40, ring=20, shape=gumdrop)
sph((-.24, -.17, .47), (.09, .045, .055), 'body', 'bossHi', rot=(0, .4, .5))
eyes(C, R, .17, .08, .075, 'body', white=True, look=(0, -.015))
brow(C, R, -.16, .19, .5, 'body', .11); brow(C, R, .16, .19, -.5, 'body', .11)
p, yaw, pit, n = front(C, R, 0, -.11, -.03)
sph(tuple(p), (.22, .06, .1), 'body', 'mouth', rot=(-pit, 0, 0))
for i in range(6):
    x = -.15 + i * .06
    q, yaw, pit, n = front(C, R, x, -.05, .012)
    cone((q.x, q.y, q.z - .03), .028, .0, .06, 'body', 'white', rot=(math.radians(180), 0, yaw), sub=0, verts=10)
# crown
cz = .64
bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=.21, depth=.13, location=L((0, .02, cz)))
cr = bpy.context.object; fin(cr, 'body', 'crown', sub=0)
bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=.18, depth=.3, location=L((0, .02, cz + .05)))
cc = bpy.context.object; cut(cr, cc)
for i in range(5):
    a = math.radians(-90 + i * 72)
    x, y = math.cos(a) * .19, .02 + math.sin(a) * .19
    cone((x, y, cz + .13), .06, .01, .14, 'body', 'crown', sub=0, verts=12)
    sph((x, y, cz + .21), (.03, .03, .03), 'body', 'crown', seg=12, ring=6)
sph((0, -.19, cz), (.04, .025, .045), 'body', 'gem', seg=16, ring=8)

# ================= hedgehog =================
CH, OX = 'hedge', -1.3
PIV[CH] = {'body': ((0, 0, .1), None), 'footL': ((-.16, -.05, .1), None), 'footR': ((.16, -.05, .1), None)}
C, R = (0, .02, .38), (.4, .38, .34)
sph(C, R, 'body', 'hedge', seg=36, ring=18)
sph((0, -.17, .34), (.29, .2, .25), 'body', 'belly', seg=32, ring=16)
FC, FR = (0, -.17, .34), (.29, .2, .25)
eyes(FC, FR, .1, .07, .05, 'body')
brow(FC, FR, -.1, .14, .35, 'body', .06); brow(FC, FR, .1, .14, -.35, 'body', .06)
sph((0, -.38, .31), (.07, .06, .055), 'body', 'belly', seg=16, ring=8)
sph((0, -.44, .32), (.035, .03, .03), 'body', 'nose', seg=12, ring=6)
for s in (-1, 1): face_disc(FC, FR, s * .19, -.03, (.045, .015, .028), 'body', 'blush')
golden = math.pi * (3 - math.sqrt(5))
n_sp = 130
for i in range(n_sp):
    zz = 1 - (i + .5) / n_sp * 2; rr = math.sqrt(1 - zz * zz); a = golden * i
    d = Vector((math.cos(a) * rr, math.sin(a) * rr, zz))
    if d.y < -.05 or d.z < -.35: continue       # keep the face and belly clear
    p, yaw, pit, n = point_on(C, R, d, -.03)
    q = n.to_track_quat('Z', 'Y').to_euler()
    cone((p.x + n.x * .07, p.y + n.y * .07, p.z + n.z * .07), .065, .0, .18, 'body', 'spine', rot=q, sub=0, verts=8)
for s, g in ((-1, 'footL'), (1, 'footR')):
    sph((s * .16, -.12, .05), (.08, .1, .05), g, 'hedge', seg=16, ring=8)

# ================= bat (origin = body centre) =================
CH, OX = 'bat', 0.0
PIV[CH] = {'body': ((0, 0, 0), None), 'wingL': ((-.22, .03, .06), 'body'), 'wingR': ((.22, .03, .06), 'body')}
C, R = (0, 0, 0), (.3, .28, .28)
sph(C, R, 'body', 'bat', seg=32, ring=16)
for s in (-1, 1):
    cone((s * .14, .02, .3), .08, .01, .17, 'body', 'bat', rot=(0, s * math.radians(-20), 0))
    cone((s * .14, -.01, .29), .045, .005, .11, 'body', 'wing', rot=(0, s * math.radians(-20), 0))
for s in (-1, 1): face_disc(C, R, s * .1, .05, (.075, .02, .08), 'body', 'batEye', push=-.016)
eyes(C, R, .1, .05, .055, 'body')
for s in (-1, 1): face_disc(C, R, s * .19, -.07, (.045, .015, .028), 'body', 'blush')
smile(C, R, -.09, .04, 'body')
for s in (-1, 1):
    q, yaw, pit, n = front(C, R, s * .035, -.125, -.004)
    cone((q.x, q.y, q.z - .015), .016, .0, .04, 'body', 'white', rot=(math.radians(180), 0, 0), sub=0, verts=8)
WING = [(0, .1), (.16, .2), (.34, .26), (.52, .22), (.6, .1), (.5, .02), (.46, -.1), (.36, -.03), (.28, -.15), (.18, -.06), (.08, -.12), (0, -.06)]
for s, g in ((-1, 'wingL'), (1, 'wingR')):
    bm = bmesh.new(); vs = [bm.verts.new((s * x, 0, z)) for x, z in WING]
    bm.faces.new(vs if s > 0 else list(reversed(vs)))
    me = bpy.data.meshes.new(g); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(g, me); sc.collection.objects.link(o)
    o.location = L((s * .2, .04, .06))
    so = o.modifiers.new('so', 'SOLIDIFY'); so.thickness = .025; so.offset = 0
    fin(o, g, 'wing', smooth=False)

# ================= plant (spitter) =================
CH, OX = 'plant', 1.3
PIV[CH] = {'stem': ((0, 0, 0), None), 'head': ((0, 0, .62), 'stem')}
cyl((0, 0, .32), .05, .64, 'stem', 'stem')
for s in (-1, 1):
    def leafshape(v):
        if v.co.x * s < 0: v.co.x *= .3
    sph((s * .2, 0, .12), (.2, .05, .08), 'stem', 'leaf', rot=(0, s * math.radians(-25), 0), shape=leafshape)
sph((0, 0, .02), (.15, .15, .04), 'stem', 'leaf')
HC, HR = (0, 0, .86), (.27, .25, .26)
sph(HC, HR, 'head', 'pHead', seg=32, ring=16)
for i in range(8):
    a = i / 8 * math.pi * 2 + math.pi / 8
    x, z = math.cos(a) * .3, math.sin(a) * .3
    sph((x, .06, HC[2] + z), (.13, .045, .085), 'head', 'petal', rot=(0, -a, 0))
eyes(HC, HR, .09, .07, .05, 'head', white=True)
brow(HC, HR, -.09, .15, .45, 'head', .06); brow(HC, HR, .09, .15, -.45, 'head', .06)
p, yaw, pit, n = front(HC, HR, 0, -.12, -.035)
sph(tuple(p), (.13, .05, .075), 'head', 'mouth', rot=(-pit, 0, 0))
for i in range(4):
    x = -.075 + i * .05
    q, yaw, pit, n = front(HC, HR, x, -.065, .012)
    cone((q.x, q.y, q.z - .025), .022, .0, .05, 'head', 'white', rot=(math.radians(180), 0, yaw), sub=0, verts=8)

# ================= preview render =================
def light(name, loc, energy, size=2):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.size = size
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, .4)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
light('key', (2, -4, 4), 700, 4); light('fill', (-3, -3, 1.5), 250, 4); light('rim', (0, 3, 3), 400, 3)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Strength'].default_value = .3
sc.render.engine = 'BLENDER_EEVEE'; sc.render.film_transparent = True
sc.render.resolution_x = 1800; sc.render.resolution_y = 560; sc.view_settings.view_transform = 'Standard'
if '--norender' not in sys.argv:
    # preview line-up: boss shown at its in-game size relative to the others
    bossObjs = [o for o, ch, g, m in PARTS if ch == 'boss']
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = 40; cam.location = (0, -8.5, 1.5)
    cam.rotation_euler = (Vector((0, 0, .45)) - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
    for o in PARTS:
        if o[1] == 'bat': o[0].location.z += .55
    sc.render.filepath = os.path.join(OUT, 'enemies.png'); bpy.ops.render.render(write_still=True)
    for o in PARTS:
        if o[1] == 'bat': o[0].location.z -= .55

# ================= export =================
dg = bpy.context.evaluated_depsgraph_get()
def to3(v): return (v[0], v[2], -v[1])
OXS = {'slime': -2.6, 'boss': 2.6, 'hedge': -1.3, 'bat': 0.0, 'plant': 1.3}
acc = {}
for o, ch, g, mat in PARTS:
    if o.hide_render: continue
    ev = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev); me.transform(o.matrix_world)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    piv = Vector(PIV[ch][g][0]) + Vector((OXS[ch], 0, 0))
    par = PIV[ch][g][1]
    while par:  # pivots are absolute; nothing to accumulate, kept for clarity
        par = None
    a = acc.setdefault((ch, g, mat), {'p': [], 'n': []})
    smooth = len(o.data.polygons) and o.data.polygons[0].use_smooth
    for poly in me.polygons:
        for li in poly.loop_indices:
            lp = me.loops[li]; v = me.vertices[lp.vertex_index]
            n = lp.normal if smooth else poly.normal
            a['p'].append(to3(v.co - piv)); a['n'].append(to3(n))
    bpy.data.meshes.remove(me)
chars = {}; tot = 0
for (ch, g, mat), a in acc.items():
    key = {}; P = []; N = []; I = []
    for p, n in zip(a['p'], a['n']):
        qp = tuple(int(round(c * 8000)) for c in p); qn = tuple(int(round(c * 127)) for c in n)
        k = qp + qn
        if k not in key: key[k] = len(P); P.append(qp); N.append(qn)
        I.append(key[k])
    tot += len(P)
    chars.setdefault(ch, {}).setdefault(g, []).append({'mat': mat,
        'v': base64.b64encode(struct.pack('<%dh' % (3 * len(P)), *[c for p in P for c in p])).decode(),
        'n': base64.b64encode(struct.pack('<%db' % (3 * len(N)), *[c for n in N for c in n])).decode(),
        'i': base64.b64encode(struct.pack('<%dH' % len(I), *I)).decode()})
out = {'q': 8000, 'mats': {k: '#' + v for k, v in PAL.items()}, 'rough': ROUGH, 'chars': {}}
for ch, piv in PIV.items():
    gl = []
    for g, (pv, par) in piv.items():
        pp = Vector(piv[par][0]) if par else Vector((0, 0, 0))
        gl.append({'name': g, 'parent': par, 'pivot': [round(c, 4) for c in to3(Vector(pv) - pp)], 'meshes': chars.get(ch, {}).get(g, [])})
    out['chars'][ch] = gl
s = json.dumps(out, separators=(',', ':'))
open(os.path.join(OUT, 'enemies3d.json'), 'w').write(s)
print('EXPORT verts', tot, 'json KB', len(s) // 1024)
