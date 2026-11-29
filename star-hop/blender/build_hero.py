# Blender script: builds the toy-style Star Hop hero, renders previews, exports a compact JSON for three.js
# run: Blender --background --python build_hero.py -- OUTDIR
import bpy, bmesh, math, sys, json, base64, struct, os
from mathutils import Vector, Matrix, Euler

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp'
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

PAL = {  # sRGB hex (also used by three.js)
    'skin': 'ffdcc4', 'hair': 'ff7a1e', 'hood': 'ffc22a', 'shirt': 'f7f4ee', 'scarf': 'e8302c',
    'shorts': '2f7ff0', 'shoe': 'fafafa', 'sole': '2a62d8', 'eye': '1c1420', 'hl': 'ffffff',
    'blush': 'ff9a98', 'mouth': '8a2b2b', 'star': 'fff0a0',
}
ROUGH = {'eye': .15, 'hood': .35, 'hair': .45, 'skin': .55, 'scarf': .5, 'shorts': .45, 'shirt': .6, 'shoe': .5, 'sole': .5}
def lin(c):
    c = c / 255
    return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
MATS = {}
for k, h in PAL.items():
    m = bpy.data.materials.new(k); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (lin(int(h[0:2], 16)), lin(int(h[2:4], 16)), lin(int(h[4:6], 16)), 1)
    b.inputs['Roughness'].default_value = ROUGH.get(k, .4)
    if k == 'hl':
        b.inputs['Emission Color'].default_value = (1, 1, 1, 1); b.inputs['Emission Strength'].default_value = 2
    MATS[k] = m

PARTS = []  # (obj, group, mat)
def fin(o, group, mat, smooth=True, sub=0):
    o.data.materials.clear(); o.data.materials.append(MATS[mat])
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    if sub:
        md = o.modifiers.new('sub', 'SUBSURF'); md.levels = sub; md.render_levels = sub
    PARTS.append((o, group, mat)); return o

def sph(loc, r, group, mat, rot=(0, 0, 0), seg=30, ring=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=1, location=loc, rotation=rot)
    o = bpy.context.object; o.scale = r; return fin(o, group, mat)

def drop(loc, r, group, mat, rot=(0, 0, 0), taper=.75):
    """teardrop: sphere whose lower half narrows to a soft point (local -Z)"""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1)
    o = bpy.context.object
    for v in o.data.vertices:
        if v.co.z < 0:
            k = 1 + v.co.z * taper; v.co.x *= k; v.co.y *= k; v.co.z *= 1.35
    o.scale = r; o.location = loc; o.rotation_euler = rot
    return fin(o, group, mat)

def cone(loc, r1, r2, depth, group, mat, rot=(0, 0, 0), sub=1):
    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    return fin(bpy.context.object, group, mat, sub=sub)

def cyl(loc, r, depth, group, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=depth, location=loc, rotation=rot)
    return fin(bpy.context.object, group, mat, sub=1)

def cut(o, cutter):
    md = o.modifiers.new('cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cutter; md.solver = 'EXACT'
    cutter.hide_render = True; cutter.hide_viewport = True

# ---------------- body ----------------
HC = Vector((0, 0, .79)); HR = Vector((.315, .3, .3))   # head centre / radii
def surf(x, z, push=0.0):
    """front (-Y) surface point of the head ellipsoid at x,z, plus yaw angle of its normal"""
    u = (x / HR.x) ** 2 + ((z - HC.z) / HR.z) ** 2
    y = -HR.y * math.sqrt(max(0, 1 - u))
    n = Vector((x / HR.x ** 2, y / HR.y ** 2, (z - HC.z) / HR.z ** 2)).normalized()
    p = Vector((x, y, z)) + n * push
    return p, math.atan2(n.x, -n.y), math.asin(max(-1, min(1, n.z)))

for s in (-1, 1):
    g = 'legL' if s < 0 else 'legR'
    cyl((s * .075, 0, .155), .042, .13, g, 'skin')
    sph((s * .08, -.025, .065), (.075, .108, .062), g, 'shoe')
    sph((s * .08, -.025, .022), (.08, .113, .024), g, 'sole')
sph((0, 0, .265), (.15, .13, .095), 'body', 'shorts')
sph((0, 0, .385), (.135, .118, .14), 'body', 'shirt')
sc_t = None
bpy.ops.mesh.primitive_torus_add(major_radius=.11, minor_radius=.045, major_segments=40, minor_segments=14, location=(0, 0, .49))
o = bpy.context.object; o.scale = (1.05, .95, 1); fin(o, 'body', 'scarf')
sph((-.06, -.115, .465), (.045, .035, .04), 'body', 'scarf')
# scarf tail (hangs behind, animated in three.js)
bpy.ops.mesh.primitive_cube_add(size=1, location=(.04, .135, .4))
o = bpy.context.object; o.scale = (.075, .022, .2)
bv = o.modifiers.new('bv', 'BEVEL'); bv.width = .012; bv.segments = 3
fin(o, 'tail', 'scarf', sub=1)
for s in (-1, 1):
    g = 'armL' if s < 0 else 'armR'
    sph((s * .145, 0, .445), (.062, .06, .065), g, 'shirt')
    cyl((s * .178, 0, .37), .033, .12, g, 'skin', rot=(0, s * math.radians(-14), 0))
    sph((s * .195, 0, .305), (.05, .05, .05), g, 'skin')

# ---------------- head ----------------
sph(tuple(HC), tuple(HR), 'head', 'skin', seg=40, ring=20)
for s in (-1, 1):
    p, yaw, pit = surf(s * .108, .745, -.012)
    sph(tuple(p), (.062, .03, .085), 'head', 'eye', rot=(-pit, 0, yaw))
    p2, _, _ = surf(s * .108 - .02, .772, .012)
    sph(tuple(p2), (.02, .012, .024), 'head', 'hl', rot=(-pit, 0, yaw), seg=16, ring=8)
    p3, _, _ = surf(s * .108 + .022, .718, .012)
    sph(tuple(p3), (.009, .006, .009), 'head', 'hl', seg=12, ring=6)
    p, yaw, pit = surf(s * .19, .68, -.012)
    sph(tuple(p), (.05, .02, .03), 'head', 'blush', rot=(-pit, 0, yaw))
# smile: lower half of a thin torus on the face
p, yaw, pit = surf(0, .675, -.004)
bpy.ops.mesh.primitive_torus_add(major_radius=.045, minor_radius=.011, major_segments=32, minor_segments=10, location=tuple(p), rotation=(math.radians(90) - pit, 0, 0))
mo = bpy.context.object; fin(mo, 'head', 'mouth')
bpy.ops.mesh.primitive_cube_add(size=1, location=(p.x, p.y, p.z + .03)); cb = bpy.context.object; cb.scale = (.2, .2, .06); cut(mo, cb)

# hair cap with the face carved out, plus soft bangs and side locks
hair = sph((0, .03, .82), (.33, .32, .31), 'head', 'hair', seg=48, ring=24)
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=(0, -.31, .6))
fc = bpy.context.object; fc.scale = (.3, .25, .245); cut(hair, fc)
for x, ln, tw in [(-.2, .085, .35), (-.11, .1, .15), (-.02, .105, -.05), (.07, .1, -.15), (.16, .09, -.3), (.235, .07, -.45)]:
    z = .9 - (x / .22) ** 2 * .05
    p, yaw, pit = surf(x, z, .0)
    drop((p.x, p.y + .005, p.z), (.085, .045, ln), 'head', 'hair', rot=(-pit * .5, tw, yaw))
for s_ in (-1, 1):
    drop((s_ * .275, -.1, .68), (.07, .05, .12), 'head', 'hair', rot=(0, s_ * math.radians(-12), s_ * math.radians(25)))

# star hood: open-faced shell + rounded star-point lobes
hood = sph((0, .06, .815), (.365, .345, .35), 'head', 'hood', seg=48, ring=24)
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=(0, -.38, .78))
hc = bpy.context.object; hc.scale = (.39, .34, .39); cut(hood, hc)
def lobe(ang, dist, length, w):
    a = math.radians(ang)
    d = Vector((math.sin(a), 0, math.cos(a)))
    c = Vector((0, .1, .815)) + d * (dist + length * .5)
    sph(tuple(c), (w, w * .85, length * .5 + w * .3), 'head', 'hood', rot=(0, a, 0), seg=32, ring=16)
lobe(-38, .26, .22, .1); lobe(38, .26, .22, .1); lobe(-95, .27, .16, .085); lobe(95, .27, .16, .085)
# star badge on the chest
bm = bmesh.new()
pts = []
for i in range(10):
    a = math.pi / 2 + i * math.pi / 5; r = .06 if i % 2 == 0 else .026
    pts.append(bm.verts.new((math.cos(a) * r, 0, math.sin(a) * r)))
f = bm.faces.new(pts)
ext = bmesh.ops.extrude_face_region(bm, geom=[f])
for v in [e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)]: v.co.y += .025
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new('star'); bm.to_mesh(me)
so = bpy.data.objects.new('star', me); sc.collection.objects.link(so)
so.location = (.0, -.125, .385)
fin(so, 'body', 'hood', smooth=False)

# ---------------- pivots (Blender coords) ----------------
PIV = {'root': ((0, 0, 0), None), 'legL': ((-.075, 0, .22), 'root'), 'legR': ((.075, 0, .22), 'root'),
       'body': ((0, 0, .2), 'root'), 'armL': ((-.14, 0, .45), 'body'), 'armR': ((.14, 0, .45), 'body'),
       'head': ((0, 0, .5), 'body'), 'tail': ((.04, .13, .49), 'body')}

# ---------------- preview renders ----------------
def render(name, cam_loc, target=(0, 0, .6), lens=60):
    cam = bpy.data.objects.get('cam')
    if not cam:
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = lens; cam.location = cam_loc
    d = Vector(target) - Vector(cam_loc); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, name); bpy.ops.render.render(write_still=True)
def light(name, typ, loc, energy, size=1):
    l = bpy.data.lights.new(name, typ); l.energy = energy
    if typ == 'AREA': l.size = size
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, .6)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
light('key', 'AREA', (1.5, -2.2, 2.4), 200, 2); light('fill', 'AREA', (-2, -1.5, 1), 90, 2); light('rim', 'AREA', (0, 2.2, 2), 160, 1.5)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = .3
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x = 640; sc.render.resolution_y = 720; sc.render.film_transparent = True
sc.view_settings.view_transform = 'Standard'
if '--norender' not in sys.argv:
    render('hero_front.png', (0, -3.2, .75))
    render('hero_34.png', (1.9, -2.6, 1.0))
    render('hero_side.png', (3.2, 0, .75))

# ---------------- export for three.js ----------------
dg = bpy.context.evaluated_depsgraph_get()
def to3(v): return (v[0], v[2], -v[1])   # Blender Z-up -> three Y-up, front -Y -> +Z
acc = {}
for o, g, mat in PARTS:
    if o.hide_render: continue
    ev = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev)
    me.transform(o.matrix_world)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.calc_normals_split() if hasattr(me, 'calc_normals_split') else None
    piv = Vector(PIV[g][0])
    a = acc.setdefault((g, mat), {'p': [], 'n': [], 'i': []})
    smooth = o.data.polygons[0].use_smooth if len(o.data.polygons) else True
    for poly in me.polygons:
        for li in poly.loop_indices:
            lp = me.loops[li]; v = me.vertices[lp.vertex_index]
            n = lp.normal if hasattr(lp, 'normal') else (v.normal if smooth else poly.normal)
            if not smooth: n = poly.normal
            a['p'].append(to3(v.co - piv)); a['n'].append(to3(n))
            a['i'].append(len(a['p']) - 1)
    bpy.data.meshes.remove(me)
# weld identical (pos,normal) to shrink
groups = {}
tot = 0
for (g, mat), a in acc.items():
    key = {}; P = []; N = []; I = []
    for p, n in zip(a['p'], a['n']):
        qp = tuple(int(round(c * 8000)) for c in p); qn = tuple(int(round(c * 127)) for c in n)
        k = qp + qn
        if k not in key: key[k] = len(P); P.append(qp); N.append(qn)
        I.append(key[k])
    tot += len(P)
    groups.setdefault(g, []).append({'mat': mat,
        'v': base64.b64encode(struct.pack('<%dh' % (3 * len(P)), *[c for p in P for c in p])).decode(),
        'n': base64.b64encode(struct.pack('<%db' % (3 * len(N)), *[c for n in N for c in n])).decode(),
        'i': base64.b64encode(struct.pack('<%dH' % len(I), *I)).decode()})
out = {'q': 8000, 'mats': {k: '#' + v for k, v in PAL.items()}, 'rough': ROUGH, 'groups': []}
for g, (pv, par) in PIV.items():
    pp = Vector(PIV[par][0]) if par else Vector((0, 0, 0))
    out['groups'].append({'name': g, 'parent': par, 'pivot': [round(c, 4) for c in to3(Vector(pv) - pp)], 'meshes': groups.get(g, [])})
s = json.dumps(out, separators=(',', ':'))
open(os.path.join(OUT, 'hero3d.json'), 'w').write(s)
print('EXPORT verts', tot, 'json KB', len(s) // 1024)
