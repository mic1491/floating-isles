# Blender script: clean an AI-generated GLB for the web game.
#  - join meshes, weld duplicate vertices, drop loose bits and tiny floating islands
#  - recalculate normals, decimate to a triangle budget (UVs kept)
#  - shrink the base-colour texture, normalise size (height 1.2, feet at 0, facing -Y), export GLB
# run: Blender --background --python clean_mesh.py -- in.glb out.glb [tri_budget] [tex_px]
import bpy, bmesh, sys, os
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
src, dst = a[0], a[1]
BUDGET = int(a[2]) if len(a) > 2 else 12000
TEX = int(a[3]) if len(a) > 3 else 1024
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in bpy.context.scene.objects: o.select_set(o in objs)
bpy.context.view_layer.objects.active = objs[0]
if len(objs) > 1: bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
def tri_count(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)
before = (len(ob.data.vertices), tri_count(ob))

bm = bmesh.new(); bm.from_mesh(ob.data)
dims = max(ob.dimensions)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dims * 1e-5)
loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
# drop small floating islands (< 0.5% of the faces)
bm.faces.ensure_lookup_table(); seen = set(); islands = []
for f in bm.faces:
    if f.index in seen: continue
    st = [f]; isl = []
    while st:
        x = st.pop()
        if x.index in seen: continue
        seen.add(x.index); isl.append(x)
        for e in x.edges:
            st.extend(g for g in e.link_faces if g.index not in seen)
    islands.append(isl)
small = [f for isl in islands if len(isl) < len(bm.faces) * .005 for f in isl]
bmesh.ops.delete(bm, geom=small, context='FACES')
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(ob.data); bm.free()
welded = (len(ob.data.vertices), tri_count(ob), len(islands), len(small))

# decimate to the budget
ratio = min(1.0, BUDGET / max(1, tri_count(ob)))
md = ob.modifiers.new('dec', 'DECIMATE'); md.decimate_type = 'COLLAPSE'; md.ratio = ratio; md.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier='dec')
for p in ob.data.polygons: p.use_smooth = True

# shrink textures
for img in bpy.data.images:
    if img.size[0] > TEX:
        img.scale(TEX, TEX * img.size[1] // img.size[0])

# normalise size / placement
bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
lo = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
hi = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
s = 1.2 / (hi.z - lo.z)
ob.location = (-(lo.x + hi.x) / 2 * s, -(lo.y + hi.y) / 2 * s, -lo.z * s); ob.scale = (s, s, s)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

after = (len(ob.data.vertices), tri_count(ob))
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', use_selection=False, export_image_format='WEBP', export_image_quality=85)
print('CLEAN', {'before_verts_tris': before, 'welded_verts_tris': welded[:2], 'islands': welded[2], 'removed_small_faces': welded[3],
               'after_verts_tris': after, 'bytes': os.path.getsize(dst)})
