# Blender script: import a GLB, report mesh stats, render front / 3-4 / side previews.
# run: Blender --background --python inspect_glb.py -- model.glb OUT_PREFIX [clay]
import bpy, bmesh, sys, math
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
src, out = args[0], args[1]
clay = 'clay' in args
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=src)
objs = [o for o in sc.objects if o.type == 'MESH']

# stats
dg = bpy.context.evaluated_depsgraph_get()
V = F = NM = 0; islands = 0
for o in objs:
    bm = bmesh.new(); bm.from_mesh(o.data)
    V += len(bm.verts); F += sum(len(f.verts) - 2 for f in bm.faces)
    NM += sum(1 for e in bm.edges if not e.is_manifold)
    seen = set()
    for v in bm.verts:
        if v.index in seen: continue
        islands += 1; stack = [v]
        while stack:
            x = stack.pop()
            if x.index in seen: continue
            seen.add(x.index); stack.extend(e.other_vert(x) for e in x.link_edges)
    bm.free()
has_tex = any(n.type == 'TEX_IMAGE' for o in objs for s in o.material_slots if s.material and s.material.use_nodes for n in s.material.node_tree.nodes)
print('STATS', {'objects': len(objs), 'verts': V, 'tris': F, 'non_manifold_edges': NM, 'islands': islands, 'textured': has_tex})

# normalise: height 1.2, feet on z=0, centred
lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
for o in objs:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
root = bpy.data.objects.new('root', None); sc.collection.objects.link(root)
for o in sc.objects:
    if o.parent is None and o is not root: o.parent = root
s = 1.2 / (hi.z - lo.z); root.scale = (s, s, s)
root.location = (-(lo.x + hi.x) / 2 * s, -(lo.y + hi.y) / 2 * s, -lo.z * s)
if clay or not has_tex:
    m = bpy.data.materials.new('clay'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.55, .53, .5, 1); b.inputs['Roughness'].default_value = .6
    for o in objs:
        o.data.materials.clear(); o.data.materials.append(m)

def light(name, loc, e):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = e; l.size = 2
    ob = bpy.data.objects.new(name, l); sc.collection.objects.link(ob); ob.location = loc
    ob.rotation_euler = (Vector((0, 0, .6)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
light('key', (1.5, -2.2, 2.4), 70); light('fill', (-2, -1.5, 1), 25); light('rim', (0, 2.2, 2), 40)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Strength'].default_value = .15
sc.render.engine = 'BLENDER_EEVEE'; sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x = 560; sc.render.resolution_y = 640
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 60
# glTF imports face +Y? try both conventions by checking which side the camera sees: render 4 views
for name, loc in (('front', (0, -3.2, .75)), ('34', (1.9, -2.6, 1.0)), ('side', (3.2, 0, .75)), ('back', (0, 3.2, .75))):
    cam.location = loc; cam.rotation_euler = (Vector((0, 0, .6)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{out}_{name}.png'; bpy.ops.render.render(write_still=True)
