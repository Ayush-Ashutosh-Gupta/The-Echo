import bpy, os, math, sys
import numpy as np
from mathutils import Vector

ROOT = "/workspace/chats/7ab27009a0dd02626c096515"
PREV = os.path.join(ROOT, "assets", "previews", "shared")
MODEL = os.path.join(ROOT, "assets", "models", "shared", "sh-02-blind-behemoth.glb")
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

BEVEL_W = 0.002
BEVEL_SEG = 1

def box(name, sx, sy, sz, loc=(0,0,0), mat=None, bevel=BEVEL_W, rot=(0,0,0), smooth=True):
    if isinstance(sx, (tuple, list)):
        size = sx; loc = sy if isinstance(sy, (tuple, list)) else loc; mat = sz if hasattr(sz, 'use_nodes') else mat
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
        bpy.context.view_layer.objects.active = obj; obj.select_set(True); bpy.ops.object.shade_smooth()
        if hasattr(obj.data, 'use_auto_smooth'):
            obj.data.use_auto_smooth = True; obj.data.auto_smooth_angle = math.radians(30)
        obj.select_set(False)
    return obj

def cyl(name, r, h, loc=(0,0,0), rot=(0,0,0), mat=None, seg=24, bevel=BEVEL_W, smooth=True):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, vertices=seg)
    obj = bpy.context.active_object; obj.name = name
    if rot != (0,0,0): obj.rotation_euler = rot
    if bevel > 0:
        mod = obj.modifiers.new('bevel','BEVEL'); mod.width = bevel; mod.segments = BEVEL_SEG
        bpy.ops.object.modifier_apply(modifier='bevel')
    if mat: obj.data.materials.append(mat)
    if smooth:
        bpy.context.view_layer.objects.active = obj; obj.select_set(True); bpy.ops.object.shade_smooth()
        if hasattr(obj.data, 'use_auto_smooth'):
            obj.data.use_auto_smooth = True; obj.data.auto_smooth_angle = math.radians(30)
        obj.select_set(False)
    return obj

def sph(name, r, loc=(0,0,0), mat=None, seg=20, smooth=True):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg//2)
    obj = bpy.context.active_object; obj.name = name
    if mat: obj.data.materials.append(mat)
    if smooth:
        bpy.context.view_layer.objects.active = obj; obj.select_set(True); bpy.ops.object.shade_smooth()
        if hasattr(obj.data, 'use_auto_smooth'):
            obj.data.use_auto_smooth = True; obj.data.auto_smooth_angle = math.radians(30)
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
bpy.context.scene.view_settings.exposure = 1.4
bpy.context.scene.cycles.samples = 120
bpy.context.scene.cycles.use_denoising = False
bpy.context.scene.render.resolution_x = 1600
bpy.context.scene.render.resolution_y = 1000

grey_hide = make_mat('grey_hide', (0.28,0.28,0.30), 0.82, base_color=(0.28,0.28,0.30))
veins = make_mat('bio_veins', (0.15,0.9,0.55), 0.35, emission=(0.15,0.9,0.55), estrength=2.0, base_color=(0.15,0.9,0.55))
teeth = make_mat('teeth_bone', (0.78,0.72,0.58), 0.55, base_color=(0.78,0.72,0.58))
print('MATERIAL_LIST:', [m.name for m in bpy.data.materials])

# Hulking body, height ~4.5m, facing +Y
# Legs
cyl('leg_l', 0.32, 1.6, (-0.55,0.0,0.8), mat=grey_hide, seg=24)
cyl('leg_r', 0.32, 1.6, (0.55,0.0,0.8), mat=grey_hide, seg=24)
# Feet
box('foot_l', (0.4,0.6,0.25), (-0.55,0.2,0.12), grey_hide)
box('foot_r', (0.4,0.6,0.25), (0.55,0.2,0.12), grey_hide)
# Torso (massive)
box('torso', (1.5,1.0,2.0), (0.0,0.0,2.6), grey_hide, bevel=0.02)
box('chest', (1.7,1.1,1.2), (0.0,0.0,3.8), grey_hide, bevel=0.02)
# Arms
cyl('arm_l', 0.28, 2.0, (-1.1,0.0,3.0), mat=grey_hide, seg=20, rot=(0,math.radians(20),0))
cyl('arm_r', 0.28, 2.0, (1.1,0.0,3.0), mat=grey_hide, seg=20, rot=(0,math.radians(-20),0))
# Hands
sph('hand_l', 0.3, (-1.5,0.0,2.0), grey_hide, seg=16)
sph('hand_r', 0.3, (1.5,0.0,2.0), grey_hide, seg=16)
# Head (no eyes; ring of teeth)
sph('head', 0.55, (0.0,0.0,5.0), grey_hide, seg=20)
# Teeth rings
for i in range(3):
    r = 0.22 + i*0.08
    # ring of small boxes
    for j in range(12):
        ang = j/12*math.pi*2
        x = math.cos(ang)*r
        y = math.sin(ang)*r + 0.45
        z = 4.95 + (i-1)*0.05
        box(f'tooth_{i}_{j}', (0.05,0.05,0.12), (x,y,z), teeth, rot=(math.radians(10),0,ang))
# Veins (bioluminescent) as thin boxes on body
for i in range(8):
    x = (i-3.5)*0.25
    box(f'vein_v{i}', (0.015,0.015,1.6), (x, -0.52, 2.8), veins, rot=(math.radians(5),0,0))
for i in range(6):
    z = 2.0 + i*0.4
    box(f'vein_h{i}', (1.2,0.015,0.015), (0.0,-0.52,z), veins)

# Render views
cam_data = bpy.data.cameras.new('cam')
cam_obj = bpy.data.objects.new('cam', cam_data)
bpy.context.scene.collection.objects.link(cam_obj)
bpy.context.scene.camera = cam_obj
cam_data.lens = 35

def render_view(name, cam_loc, target, lens=35):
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
tp.apply_textures(rust_delete=False, detail_target='head', detail_out=os.path.join(PREV, 'sh_02_detail.png'))

render_view('sh_02_hero', (6.0, -7.0, 3.0), (0,0,2.5), 30)
render_view('sh_02_side', (8.0, 0.0, 3.0), (0,0,2.5), 30)
render_view('sh_02_back', (-6.0, 7.0, 3.0), (0,0,2.5), 30)
render_view('sh_02_threequarter', (5.0, -5.0, 3.5), (0,0,2.5), 35)
render_view('sh_02_detail', (2.0, -2.0, 5.2), (0,0,5.0), 50)

# join
bpy.ops.object.select_all(action='DESELECT')
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.join()
obj = bpy.context.active_object
obj.name = 'sh_02_blind_behemoth'

bpy.ops.object.select_all(action='DESELECT')
obj.select_set(True)
bpy.ops.export_scene.gltf(filepath=MODEL, export_format='GLB', export_image_format='WEBP', export_image_webp_fallback=True, export_image_quality=80, export_draco_mesh_compression_enable=False, use_selection=True)
tris = len(obj.data.polygons)
print(f'TRIS {tris}')
print(f'FILE {MODEL}')
print('DONE')
