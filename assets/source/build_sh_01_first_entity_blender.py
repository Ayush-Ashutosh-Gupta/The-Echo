import bpy, os, math, sys
import numpy as np
from mathutils import Vector

ROOT = "/workspace/chats/7ab27009a0dd02626c096515"
PREV = os.path.join(ROOT, "assets", "previews", "shared")
MODEL = os.path.join(ROOT, "assets", "models", "shared", "sh-01-first-entity.glb")
os.makedirs(PREV, exist_ok=True)
os.makedirs(os.path.dirname(MODEL), exist_ok=True)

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

BEVEL_W = 0.001
BEVEL_SEG = 1

def box(name, sx, sy, sz, loc=(0,0,0), mat=None, bevel=BEVEL_W, rot=(0,0,0), smooth=True):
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

def cyl(name, r, h, loc=(0,0,0), rot=(0,0,0), mat=None, seg=16, bevel=BEVEL_W, smooth=True):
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

def sph(name, r, loc=(0,0,0), mat=None, seg=16, smooth=True):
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
    bsdf.inputs['Base Color'].default_value = (base_color if base_color else base) + ((1,) if len(base_color if base_color else base)==3 else ())
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = rough
    try:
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

dark_matter = make_mat('dark_matter', (0.02,0.02,0.03), 0.85, base_color=(0.02,0.02,0.03))
inner_light = make_mat('inner_light', (0.05,0.15,0.12), 0.6, emission=(0.05,0.25,0.20), estrength=0.8, base_color=(0.05,0.15,0.12))
eye_glow = make_mat('eye_glow', (1.0,0.08,0.05), 0.2, emission=(1.0,0.08,0.05), estrength=3.0, base_color=(1.0,0.08,0.05))
print('MATERIAL_LIST:', [m.name for m in bpy.data.materials])

# Distorted humanoid, facing +Y
# Legs (long, thin)
cyl('leg_l', 0.05, 1.0, (-0.12,0.0,0.5), mat=dark_matter, seg=12)
cyl('leg_r', 0.05, 1.0, (0.12,0.0,0.5), mat=dark_matter, seg=12)
# Feet
box('foot_l', (0.08,0.22,0.04), (-0.12,0.08,0.02), dark_matter)
box('foot_r', (0.08,0.22,0.04), (0.12,0.08,0.02), dark_matter)
# Torso (stretched, uneven)
box('torso_lower', (0.34,0.20,0.30), (0.0,0.0,1.15), dark_matter)
box('torso_upper', (0.28,0.18,0.34), (0.02,0.0,-0.05+1.55), dark_matter, rot=(0,0,math.radians(8)))
# Inner light core
sph('core', 0.09, (0.0,0.0,1.35), inner_light, seg=12)
# Arms (long, thin)
cyl('arm_l', 0.04, 1.1, (-0.28,0.0,1.5), mat=dark_matter, seg=12, rot=(0,0,math.radians(15)))
cyl('arm_r', 0.04, 1.1, (0.28,0.0,1.5), mat=dark_matter, seg=12, rot=(0,0,math.radians(-15)))
# Hands (clawed)
sph('hand_l', 0.06, (-0.42,0.0,0.95), dark_matter, seg=10)
sph('hand_r', 0.06, (0.42,0.0,0.95), dark_matter, seg=10)
# Head (small, elongated)
sph('head', 0.09, (0.0,0.0,1.85), dark_matter, seg=16)
# Eyes (red glow)
sph('eye_l', 0.018, (-0.04,0.08,1.88), eye_glow, seg=8)
sph('eye_r', 0.018, (0.04,0.08,1.88), eye_glow, seg=8)
# Torn tendrils
for i in range(5):
    x = (i-2)*0.08
    box(f'tendril_{i}', (0.015,0.015,0.25+ (i%2)*0.1), (x, -0.12, 1.0+i*0.05), dark_matter, rot=(math.radians(20+i*5),0,0))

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
tp.apply_textures(hero_materials={'eye_glow'}, rust_delete=False, detail_target='head', detail_out=os.path.join(PREV, 'sh_01_detail.png'))

render_view('sh_01_hero', (2.0, -2.4, 1.3), (0,0,1.2), 40)
render_view('sh_01_side', (2.6, 0.0, 1.3), (0,0,1.2), 40)
render_view('sh_01_back', (-2.0, 2.4, 1.3), (0,0,1.2), 40)
render_view('sh_01_threequarter', (1.8, -1.8, 1.5), (0,0,1.2), 45)
render_view('sh_01_detail', (1.0, -1.0, 1.9), (0,0,1.85), 50)

# join
bpy.ops.object.select_all(action='DESELECT')
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.join()
obj = bpy.context.active_object
obj.name = 'sh_01_first_entity'

bpy.ops.object.select_all(action='DESELECT')
obj.select_set(True)
bpy.ops.export_scene.gltf(filepath=MODEL, export_format='GLB', export_image_format='WEBP', export_image_webp_fallback=True, export_image_quality=80, export_draco_mesh_compression_enable=False, use_selection=True)
tris = len(obj.data.polygons)
print(f'TRIS {tris}')
print(f'FILE {MODEL}')
print('DONE')
