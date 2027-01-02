import bpy, os, math, sys, hashlib
import numpy as np
from mathutils import Vector

ROOT = "/workspace/chats/7ab27009a0dd02626c096515"
PREV = os.path.join(ROOT, "assets", "previews", "shared")
MODEL = os.path.join(ROOT, "assets", "models", "shared", "sh-11-keeper-118.glb")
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

BEVEL_W = 0.0015
BEVEL_SEG = 2

def box(name, sx, sy, sz, loc=(0,0,0), mat=None, bevel=BEVEL_W, rot=(0,0,0), segs=None, smooth=True):
    if isinstance(sx, (tuple, list)):
        size = sx
        if isinstance(sy, (tuple, list)): loc = sy
        if hasattr(sz, 'use_nodes'): mat = sz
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

def cyl(name, r, h, loc=(0,0,0), rot=(0,0,0), mat=None, seg=40, bevel=BEVEL_W, smooth=True):
    if isinstance(r, (tuple, list)):
        size = r
        if isinstance(h, (tuple, list)): loc = h
        if hasattr(loc, 'use_nodes'): mat = loc
        # fallback not used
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

def sph(name, r, loc=(0,0,0), mat=None, seg=40, smooth=True):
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
    bc = base_color if base_color else base
    bsdf.inputs['Base Color'].default_value = (bc[0], bc[1], bc[2], 1)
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
bpy.context.scene.view_settings.exposure = 2.5
bpy.context.scene.cycles.samples = 120
bpy.context.scene.cycles.use_denoising = False
bpy.context.scene.render.resolution_x = 1200
bpy.context.scene.render.resolution_y = 1200

# world black
world = bpy.data.worlds.new('World'); bpy.context.scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get('Background')
if bg: bg.inputs[0].default_value = (0.01,0.01,0.012,1); bg.inputs[1].default_value = 1.0

# materials
coat = make_mat('coat_fabric', (0.07,0.075,0.085), 0.82, base_color=(0.07,0.075,0.085))
shirt = make_mat('shirt_fabric', (0.22,0.22,0.24), 0.78, base_color=(0.22,0.22,0.24))
trousers = make_mat('trousers_fabric', (0.10,0.11,0.12), 0.80, base_color=(0.10,0.11,0.12))
shoes = make_mat('shoes_leather', (0.05,0.04,0.04), 0.62, base_color=(0.05,0.04,0.04))
skin = make_mat('skin_face', (0.70,0.56,0.46), 0.52, base_color=(0.70,0.56,0.46))
hair = make_mat('hair_dark', (0.05,0.04,0.03), 0.72, base_color=(0.05,0.04,0.03))
belt = make_mat('belt_leather', (0.10,0.07,0.05), 0.60, base_color=(0.10,0.07,0.05))
knife = make_mat('knife_steel', (0.35,0.35,0.36), 0.35, metallic=0.9, base_color=(0.35,0.35,0.36))
print('MATERIAL_LIST:', [m.name for m in bpy.data.materials])

# Anatomy: 1.78m, facing +Y
H = 1.78
head_r = H/7.5/2  # ~0.119
# Pelvis
box('pelvis', (0.30,0.20,0.18), (0,0,0.92), trousers)
# Torso
box('torso', (0.34,0.22,0.44), (0,0,1.28), shirt)
# Chest
box('chest', (0.40,0.24,0.24), (0,0,1.60), shirt)
# Neck
cyl('neck', 0.065, 0.14, (0,0,1.76), mat=skin, seg=40)
# Head
sph('head', head_r, (0,0,1.88), skin, seg=40)
# Face features
box('brow', (0.18,0.05,0.04), (0,0.09,1.93), skin)
box('nose', (0.035,0.08,0.05), (0,0.12,1.86), skin)
box('jaw', (0.13,0.06,0.05), (0,0.08,1.79), skin)
box('mouth', (0.08,0.015,0.01), (0,0.11,1.83), skin)
sph('cheek_l', 0.035, (-0.07,0.08,1.84), skin, seg=40)
sph('cheek_r', 0.035, (0.07,0.08,1.84), skin, seg=40)
sph('eye_socket_l', 0.022, (-0.045,0.10,1.90), skin, seg=40)
sph('eye_socket_r', 0.022, (0.045,0.10,1.90), skin, seg=40)
sph('eye_l', 0.012, (-0.045,0.11,1.90), hair, seg=16)
sph('eye_r', 0.012, (0.045,0.11,1.90), hair, seg=16)
sph('ear_l', 0.025, (-0.11,0.0,1.88), skin, seg=40)
sph('ear_r', 0.025, (0.11,0.0,1.88), skin, seg=40)
# Hair
box('hair', (0.16,0.14,0.06), (0,-0.02,1.97), hair)
# Arms
cyl('upper_arm_l', 0.07, 0.30, (-0.30,0,1.62), mat=shirt, seg=40, rot=(0,0,math.radians(8)))
cyl('upper_arm_r', 0.07, 0.30, (0.30,0,1.62), mat=shirt, seg=40, rot=(0,0,math.radians(-8)))
cyl('forearm_l', 0.06, 0.30, (-0.32,0,1.30), mat=skin, seg=40)
cyl('forearm_r', 0.06, 0.30, (0.32,0,1.30), mat=skin, seg=40)
sph('hand_l', 0.065, (-0.33,0,1.12), skin, seg=40)
sph('hand_r', 0.065, (0.33,0,1.12), skin, seg=40)
# Legs
cyl('thigh_l', 0.09, 0.42, (-0.12,0,0.70), mat=trousers, seg=40)
cyl('thigh_r', 0.09, 0.42, (0.12,0,0.70), mat=trousers, seg=40)
cyl('shin_l', 0.08, 0.42, (-0.12,0,0.28), mat=trousers, seg=40)
cyl('shin_r', 0.08, 0.42, (0.12,0,0.28), mat=trousers, seg=40)
# Knees
sph('knee_l', 0.065, (-0.10,0,0.50), trousers, seg=40)
sph('knee_r', 0.065, (0.10,0,0.50), trousers, seg=40)
# Shoes
box('shoe_l', (0.09,0.26,0.05), (-0.10,0.06,0.025), shoes)
box('shoe_r', (0.09,0.26,0.05), (0.10,0.06,0.025), shoes)

# Clothing: coat over torso/arms
box('coat_torso', (0.36,0.22,0.64), (0,0.02,1.30), coat)
box('coat_chest', (0.42,0.24,0.24), (0,0.02,1.60), coat)
box('coat_shoulder_l', (0.18,0.24,0.18), (-0.32,0.0,1.60), coat)
box('coat_shoulder_r', (0.18,0.24,0.18), (0.32,0.0,1.60), coat)
cyl('coat_sleeve_l', 0.055, 0.30, (-0.30,0,1.30), mat=coat, seg=40)
cyl('coat_sleeve_r', 0.055, 0.30, (0.30,0,1.30), mat=coat, seg=40)
# Collar
box('collar_l', (0.08,0.04,0.10), (-0.06,0.10,1.72), coat, rot=(0,0,math.radians(15)))
box('collar_r', (0.08,0.04,0.10), (0.06,0.10,1.72), coat, rot=(0,0,math.radians(-15)))
# Belt
box('belt', (0.30,0.06,0.06), (0,0,0.92), belt)
# Knife sheath
box('sheath', (0.04,0.10,0.03), (0.14,0.0,0.92), belt)
box('knife_handle', (0.03,0.08,0.025), (0.14,0.05,0.92), knife)

# Lights
bpy.ops.object.light_add(type='AREA', location=(2.5,-2.5,2.5))
key = bpy.context.active_object; key.data.energy = 4000; key.data.size = 2
bpy.ops.object.light_add(type='AREA', location=(-2.0,2.0,2.0))
fill = bpy.context.active_object; fill.data.energy = 2000; fill.data.size = 2
bpy.ops.object.light_add(type='AREA', location=(0,0,4.0))
rim = bpy.context.active_object; rim.data.energy = 3000; rim.data.size = 1.5
bpy.ops.object.light_add(type='AREA', location=(0,2.5,2.0))
back = bpy.context.active_object; back.data.energy = 3000; back.data.size = 2

# Camera
cam_data = bpy.data.cameras.new('cam'); cam_data.lens = 35
cam_obj = bpy.data.objects.new('cam', cam_data)
bpy.context.scene.collection.objects.link(cam_obj)
bpy.context.scene.camera = cam_obj

meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']

def bbox_center(mesh_list):
    mn = Vector((1e9,1e9,1e9)); mx = Vector((-1e9,-1e9,-1e9))
    for o in mesh_list:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn.x = min(mn.x,w.x); mn.y=min(mn.y,w.y); mn.z=min(mn.z,w.z)
            mx.x = max(mx.x,w.x); mx.y=max(mx.y,w.y); mx.z=max(mx.z,w.z)
    return (mn+mx)/2, mx-mn, mn, mx

center, dims, mn, mx = bbox_center(meshes)
maxdim = max(dims.x,dims.y,dims.z)
print('BBOX', center, dims, 'maxdim', maxdim)

def set_cam(view, target):
    dist = 2.4*maxdim
    if view == 'front':
        loc = Vector((center.x, center.y - dist, center.z))
    elif view == 'side':
        loc = Vector((center.x + dist, center.y, center.z))
    elif view == 'back':
        loc = Vector((center.x, center.y + dist, center.z))
    elif view == 'threequarter':
        loc = Vector((center.x + dist*0.7, center.y - dist*0.7, center.z + dist*0.15))
    elif view == 'detail':
        dist = 1.2*maxdim
        t = Vector((center.x, center.y, mn.z + dims.z*0.78))
        loc = Vector((center.x + dist*0.6, center.y - dist*0.6, t.z + dist*0.2))
        target = t
    cam_obj.location = loc
    cam_data.lens = 35
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat('-Z','Z').to_euler()
    bpy.context.view_layer.update()

def render_view(name, view, target=None):
    if target is None: target = center
    set_cam(view, target)
    bpy.context.view_layer.update()
    out = os.path.join(PREV, name + '.png')
    bpy.context.scene.render.filepath = out
    bpy.context.scene.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
    print('RENDERED', out, flush=True)

import sys; sys.path.insert(0, ROOT+'/assets/source')
import texture_pass as tp
tp.apply_textures(rust_delete=False, detail_target='head', detail_out=os.path.join(PREV, 'sh_11_detail.png'))

render_view('sh_11_hero', 'front')
render_view('sh_11_side', 'side')
render_view('sh_11_back', 'back')
render_view('sh_11_threequarter', 'threequarter')
render_view('sh_11_detail', 'detail')

# join
bpy.ops.object.select_all(action='DESELECT')
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.join()
obj = bpy.context.active_object
obj.name = 'sh_11_keeper_118'

bpy.ops.object.select_all(action='DESELECT')
obj.select_set(True)
bpy.ops.export_scene.gltf(filepath=MODEL, export_format='GLB', export_image_format='WEBP', export_image_webp_fallback=True, export_image_quality=65, export_draco_mesh_compression_enable=False, use_selection=True)
tris = len(obj.data.polygons)
print(f'TRIS {tris}')
print(f'FILE {MODEL}')
print('DONE')
PY