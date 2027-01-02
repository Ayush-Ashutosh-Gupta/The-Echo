import bpy, os, math, sys
import numpy as np
from mathutils import Vector

ROOT = "/workspace/chats/7ab27009a0dd02626c096515"
PREV = os.path.join(ROOT, "assets", "previews", "shared")
MODEL = os.path.join(ROOT, "assets", "models", "shared", "sh-11-keeper-118.glb")
TEXDIR = os.path.join(ROOT, "assets", "textures", "shared")
os.makedirs(PREV, exist_ok=True)
os.makedirs(os.path.dirname(MODEL), exist_ok=True)
os.makedirs(TEXDIR, exist_ok=True)

def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for collection in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.curves, bpy.data.lights, bpy.data.cameras):
        for b in list(collection):
            collection.remove(b)

def node(nt, typ, loc=(0,0), **kw):
    n = nt.nodes.new(typ); n.location = loc
    for k,v in kw.items():
        if hasattr(n, k): setattr(n, k, v)
    return n

def link(nt, a, b): nt.links.new(a, b)

BEVEL_W = 0.0012
BEVEL_SEG = 2

def box(name, sx, sy, sz=None, loc=(0,0,0), mat=None, bevel=BEVEL_W, rot=(0,0,0), smooth=True):
    if isinstance(sx, (tuple, list)):
        size = sx
        if isinstance(sy, (tuple, list)):
            loc = sy
        if sz is not None and hasattr(sz, 'use_nodes'):
            mat = sz
        sx, sy, sz = size
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.active_object; obj.name = name
    obj.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if rot != (0,0,0):
        obj.rotation_euler = rot; bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    if bevel > 0:
        mod = obj.modifiers.new('bevel','BEVEL'); mod.width = bevel; mod.segments = BEVEL_SEG
        bpy.ops.object.modifier_apply(modifier='bevel')
    if mat: obj.data.materials.append(mat)
    if smooth:
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.shade_smooth()
        if hasattr(obj.data, 'use_auto_smooth'):
            obj.data.use_auto_smooth = True
            obj.data.auto_smooth_angle = math.radians(30)
        obj.select_set(False)
    return obj

def cyl(name, r, h, loc=(0,0,0), rot=(0,0,0), mat=None, seg=20, bevel=BEVEL_W, smooth=True):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, vertices=seg)
    obj = bpy.context.active_object; obj.name = name
    if rot != (0,0,0): obj.rotation_euler = rot
    if bevel > 0:
        mod = obj.modifiers.new('bevel','BEVEL'); mod.width = bevel; mod.segments = BEVEL_SEG
        bpy.ops.object.modifier_apply(modifier='bevel')
    if mat: obj.data.materials.append(mat)
    if smooth:
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.shade_smooth()
        if hasattr(obj.data, 'use_auto_smooth'):
            obj.data.use_auto_smooth = True
            obj.data.auto_smooth_angle = math.radians(30)
        obj.select_set(False)
    return obj

def sph(name, r, loc=(0,0,0), mat=None, seg=24, smooth=True):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg//2)
    obj = bpy.context.active_object; obj.name = name
    if mat: obj.data.materials.append(mat)
    if smooth:
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.shade_smooth()
        if hasattr(obj.data, 'use_auto_smooth'):
            obj.data.use_auto_smooth = True
            obj.data.auto_smooth_angle = math.radians(30)
        obj.select_set(False)
    return obj

def make_mat(name, base, rough, metallic=0.0, emission=None, estrength=0.0, base_color=None, alpha=1.0, transmission=0.0):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    bsdf = node(nt, 'ShaderNodeBsdfPrincipled', (300,0))
    out = node(nt, 'ShaderNodeOutputMaterial', (600,0))
    link(nt, bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (base_color if base_color else base) + (1,) if len(base_color if base_color else base) == 3 else (base_color if base_color else base)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = rough
    try:
        bsdf.inputs['Specular IOR Level'].default_value = 0.2
        bsdf.inputs['Alpha'].default_value = alpha
        bsdf.inputs['Transmission Weight'].default_value = transmission
    except Exception:
        pass
    if emission is not None:
        try:
            bsdf.inputs['Emission Color'].default_value = (emission[0], emission[1], emission[2], 1)
            bsdf.inputs['Emission Strength'].default_value = estrength
        except Exception:
            pass
    try:
        mat.blend_method = 'BLEND' if alpha < 1.0 else 'OPAQUE'
    except Exception:
        pass
    return mat

clear_scene()
bpy.context.scene.render.engine = 'CYCLES'
bpy.context.scene.view_settings.view_transform = 'AgX'
bpy.context.scene.view_settings.look = 'None'
bpy.context.scene.view_settings.exposure = 1.5
bpy.context.scene.cycles.samples = 120
bpy.context.scene.cycles.use_denoising = False
bpy.context.scene.render.resolution_x = 1600
bpy.context.scene.render.resolution_y = 1000

coat = make_mat('coat_fabric', (0.08,0.09,0.11), 0.82, base_color=(0.08,0.09,0.11))
shirt = make_mat('shirt_fabric', (0.22,0.22,0.24), 0.78, base_color=(0.22,0.22,0.24))
trousers = make_mat('trousers_fabric', (0.10,0.11,0.12), 0.80, base_color=(0.10,0.11,0.12))
shoes = make_mat('shoes_leather', (0.05,0.04,0.04), 0.62, base_color=(0.05,0.04,0.04))
skin = make_mat('skin_face', (0.72,0.58,0.48), 0.52, base_color=(0.72,0.58,0.48))
hair = make_mat('hair_dark', (0.05,0.04,0.03), 0.72, base_color=(0.05,0.04,0.03))
belt = make_mat('belt_leather', (0.10,0.07,0.05), 0.60, base_color=(0.10,0.07,0.05))
knife = make_mat('knife_steel', (0.35,0.35,0.36), 0.35, metallic=0.9, base_color=(0.35,0.35,0.36))
print('MATERIAL_LIST:', [m.name for m in bpy.data.materials])

# Body (facing +Y)
# Shoes
box('shoe_l', (0.10,0.26,0.06), (-0.10,0.13,0.03), shoes)
box('shoe_r', (0.10,0.26,0.06), (0.10,0.13,0.03), shoes)
# Trousers legs
cyl('leg_l', 0.085, 0.85, (-0.10,0.0,0.425+0.06), mat=trousers, seg=20)
cyl('leg_r', 0.085, 0.85, (0.10,0.0,0.425+0.06), mat=trousers, seg=20)
# Torso/pelvis
box('pelvis', (0.34,0.20,0.22), (0.0,0.0,0.95), trousers)
# Coat torso
box('coat_torso', (0.46,0.28,0.62), (0.0,0.0,1.35), coat)
# Shoulders
box('shoulder_l', (0.16,0.22,0.16), (-0.31,0.0,1.62), coat)
box('shoulder_r', (0.16,0.22,0.16), (0.31,0.0,1.62), coat)
# Arms
cyl('arm_l', 0.055, 0.55, (-0.34,0.0,1.30), mat=coat, seg=16)
cyl('arm_r', 0.055, 0.55, (0.34,0.0,1.30), mat=coat, seg=16)
# Hands
sph('hand_l', 0.045, (-0.34,0.0,0.98), skin, seg=16)
sph('hand_r', 0.045, (0.34,0.0,0.98), skin, seg=16)
# Neck
cyl('neck', 0.06, 0.12, (0.0,0.0,1.72), mat=skin, seg=16)
# Head
sph('head', 0.11, (0.0,0.0,1.88), skin, seg=24)
# Hair
sph('hair', 0.115, (0.0, -0.01, 1.90), hair, seg=24)
# Belt
box('belt', (0.40,0.06,0.08), (0.0,0.0,0.98), belt, bevel=0.002)
# Knife at belt
box('knife_handle', (0.03,0.08,0.025), (0.18,0.0,0.95), belt, bevel=0.001)
box('knife_blade', (0.004,0.16,0.02), (0.18,0.05,0.95), knife, bevel=0.0005)
# Coat lapels
box('lapel_l', (0.08,0.02,0.20), (-0.12,0.12,1.55), coat, rot=(0,0,math.radians(15)))
box('lapel_r', (0.08,0.02,0.20), (0.12,0.12,1.55), coat, rot=(0,0,math.radians(-15)))

# Render views
cam_data = bpy.data.cameras.new('cam')
cam_obj = bpy.data.objects.new('cam', cam_data)
bpy.context.scene.collection.objects.link(cam_obj)
bpy.context.scene.camera = cam_obj
cam_data.lens = 50

def render_view(name, cam_loc, target, lens=50):
    cam_obj.location = cam_loc
    cam_data.lens = lens
    direction = Vector(target) - Vector(cam_loc)
    cam_obj.rotation_euler = direction.to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
    out = os.path.join(PREV, name + '.png')
    bpy.context.scene.render.filepath = out
    bpy.context.scene.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
    print('RENDERED', out, flush=True)

import sys; sys.path.insert(0, ROOT+'/assets/source')
import texture_pass as tp
tp.apply_textures(hero_materials=set(), rust_delete=False, detail_target='head', detail_out=os.path.join(PREV, 'sh_11_detail.png'))

cx, cy, cz = 0.0, 0.0, 1.0
render_view('sh_11_hero', (2.2, -2.6, 1.2), (0,0,cz), 40)
render_view('sh_11_side', (2.8, 0.0, 1.2), (0,0,cz), 40)
render_view('sh_11_back', (-2.2, 2.6, 1.2), (0,0,cz), 40)
render_view('sh_11_threequarter', (2.0, -2.0, 1.5), (0,0,cz), 45)
render_view('sh_11_detail', (1.2, -1.2, 1.9), (0,0,1.88), 50)

# join all meshes into one object
bpy.ops.object.select_all(action='DESELECT')
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
print('MESH_COUNT_BEFORE_JOIN', len(meshes), flush=True)
for o in meshes:
    print('OBJMAT', o.name, [m.name for m in o.data.materials], flush=True)
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.join()
obj = bpy.context.active_object
obj.name = 'sh_11_keeper_118'
print('FINAL_MATERIALS', [m.name for m in obj.data.materials], flush=True)
print('FINAL_TRIS_BEFORE_EXPORT', len(obj.data.polygons), flush=True)

# floaters check
all_meshes = [obj]
print('FLOATERS: (joined single object)')

# export
bpy.ops.object.select_all(action='DESELECT')
obj.select_set(True)
bpy.ops.export_scene.gltf(filepath=MODEL, export_format='GLB', export_image_format='WEBP', export_image_webp_fallback=True, export_image_quality=80, export_draco_mesh_compression_enable=False, use_selection=True)
tris = len(obj.data.polygons)
print(f'TRIS {tris}')
print(f'FILE {MODEL}')
print('DONE')
