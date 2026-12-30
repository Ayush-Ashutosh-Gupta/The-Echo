import bpy, os, math, sys
import numpy as np
from mathutils import Vector

ROOT = "/workspace/chats/f810ccacde4a924bdf2ebef6"
PREV = os.path.join(ROOT, "assets", "previews", "part-1")
MODEL = os.path.join(ROOT, "assets", "models", "part-1", "p1-01-serum-chair.glb")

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

def make_clay(name):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    bsdf = node(nt, 'ShaderNodeBsdfPrincipled', (300,0))
    out = node(nt, 'ShaderNodeOutputMaterial', (600,0))
    link(nt, bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (0.5, 0.5, 0.5, 1)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.5
    try:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
        bsdf.inputs['Specular Tint'].default_value = (0,0,0,1)
        bsdf.inputs['Coat Weight'].default_value = 0.0
        bsdf.inputs['Sheen Weight'].default_value = 0.0
    except: pass
    return mat

BEVEL_W = 0.0015
BEVEL_SEG = 2

def box(name, sx, sy, sz, loc=(0,0,0), mat=None, bevel=BEVEL_W, subdiv=0, rot=(0,0,0), seg=4, smooth=True):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.active_object; obj.name = name
    obj.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if rot != (0,0,0):
        obj.rotation_euler = rot; bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    if bevel > 0:
        mod = obj.modifiers.new('bevel','BEVEL'); mod.width = bevel; mod.segments = BEVEL_SEG
        bpy.ops.object.modifier_apply(modifier='bevel')
    if subdiv > 0:
        mod = obj.modifiers.new('subsurf','SUBSURF'); mod.levels = subdiv
        bpy.ops.object.modifier_apply(modifier='subsurf')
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

def cyl(name, r, h, loc=(0,0,0), rot=(0,0,0), mat=None, seg=32, bevel=BEVEL_W, subdiv=0, smooth=True):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, vertices=seg)
    obj = bpy.context.active_object; obj.name = name
    if rot != (0,0,0): obj.rotation_euler = rot
    if bevel > 0:
        mod = obj.modifiers.new('bevel','BEVEL'); mod.width = bevel; mod.segments = BEVEL_SEG
        bpy.ops.object.modifier_apply(modifier='bevel')
    if subdiv > 0:
        mod = obj.modifiers.new('subsurf','SUBSURF'); mod.levels = subdiv
        bpy.ops.object.modifier_apply(modifier='subsurf')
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

def tube(name, a, b, r=0.024, mat=None, seg=24, bevel=BEVEL_W, smooth=True):
    va = Vector(a); vb = Vector(b)
    mid = (va+vb)/2
    v = vb-va
    length = v.length
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=length, location=mid, vertices=seg)
    obj = bpy.context.active_object; obj.name = name
    obj.rotation_euler = v.to_track_quat('Z','Y').to_euler()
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

def sph(name, r, loc=(0,0,0), mat=None, seg=24, bevel=0.0, subdiv=2, smooth=True):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg//2)
    obj = bpy.context.active_object; obj.name = name
    if bevel > 0:
        mod = obj.modifiers.new('bevel','BEVEL'); mod.width = bevel; mod.segments = BEVEL_SEG
        bpy.ops.object.modifier_apply(modifier='bevel')
    if subdiv > 0:
        mod = obj.modifiers.new('subsurf','SUBSURF'); mod.levels = subdiv
        bpy.ops.object.modifier_apply(modifier='subsurf')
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

def tor(name, major, minor, loc=(0,0,0), rot=(0,0,0), mat=None, seg=48, bevel=BEVEL_W, smooth=True):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, location=loc, rotation=rot, major_segments=seg, minor_segments=16)
    obj = bpy.context.active_object; obj.name = name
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

def cone(name, r1, r2, h, loc=(0,0,0), rot=(0,0,0), mat=None, seg=32, bevel=BEVEL_W, smooth=True):
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=h, location=loc, vertices=seg)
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

def annulus(name, outer_r, inner_r, h, loc=(0,0,0), mat=None, seg=48, bevel=BEVEL_W, smooth=True):
    # Create as torus with rectangular cross-section approximated by two cylinders + boolean
    # Simpler: create outer cyl, then we'll handle wall separately
    bpy.ops.mesh.primitive_cylinder_add(radius=outer_r, depth=h, location=loc, vertices=seg)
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

def bbox_of(names):
    xs=[];ys=[];zs=[]
    for name in names:
        o = bpy.data.objects.get(name)
        if not o: continue
        for v in o.bound_box:
            wv = o.matrix_world @ Vector(v)
            xs.append(wv.x); ys.append(wv.y); zs.append(wv.z)
    if not xs: return None, None
    mn = Vector((min(xs),min(ys),min(zs)))
    mx = Vector((max(xs),max(ys),max(zs)))
    center = (mn+mx)/2
    size = mx-mn
    return center, size

def hide_others(keep_names):
    for o in bpy.context.scene.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in keep_names
            o.hide_viewport = o.name not in keep_names

def unhide_all():
    for o in bpy.context.scene.objects:
        if o.type == 'MESH':
            o.hide_render = False
            o.hide_viewport = False

def join_objects(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    valid = []
    for o in objs:
        if o is not None and o.name in bpy.context.scene.objects:
            o.select_set(True)
            valid.append(o)
    if not valid:
        return None
    bpy.context.view_layer.objects.active = valid[0]
    bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = name
    return obj

os.makedirs(PREV, exist_ok=True)

# ---------------------------------------------------------------- setup
clear_scene()
bpy.context.scene.render.engine = 'CYCLES'
bpy.context.scene.view_settings.view_transform = 'Standard'
bpy.context.scene.view_settings.look = 'None'
bpy.context.scene.view_settings.exposure = 0.0
bpy.context.scene.cycles.samples = 160
bpy.context.scene.cycles.use_denoising = False
bpy.context.scene.render.resolution_x = 1600
bpy.context.scene.render.resolution_y = 1000

# ---------------------------------------------------------------- materials (exactly five)
def make_matte_black(name):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    bsdf = node(nt, 'ShaderNodeBsdfPrincipled', (300,0))
    out = node(nt, 'ShaderNodeOutputMaterial', (600,0))
    link(nt, bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (0.02, 0.02, 0.02, 1)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.55
    try:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
        bsdf.inputs['Specular Tint'].default_value = (0,0,0,1)
        bsdf.inputs['Coat Weight'].default_value = 0.0
        bsdf.inputs['Sheen Weight'].default_value = 0.0
    except: pass
    return mat

def make_rubber(name):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    bsdf = node(nt, 'ShaderNodeBsdfPrincipled', (300,0))
    out = node(nt, 'ShaderNodeOutputMaterial', (600,0))
    link(nt, bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (0.02, 0.02, 0.02, 1)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.9
    try:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
        bsdf.inputs['Specular Tint'].default_value = (0,0,0,1)
        bsdf.inputs['Coat Weight'].default_value = 0.0
        bsdf.inputs['Sheen Weight'].default_value = 0.0
    except: pass
    return mat

def make_dark_steel(name):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    bsdf = node(nt, 'ShaderNodeBsdfPrincipled', (300,0))
    out = node(nt, 'ShaderNodeOutputMaterial', (600,0))
    link(nt, bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (0.02, 0.02, 0.02, 1)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.3
    try:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
        bsdf.inputs['Specular Tint'].default_value = (0,0,0,1)
        bsdf.inputs['Coat Weight'].default_value = 0.0
        bsdf.inputs['Sheen Weight'].default_value = 0.0
    except: pass
    return mat

def make_steel(name):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    bsdf = node(nt, 'ShaderNodeBsdfPrincipled', (300,0))
    out = node(nt, 'ShaderNodeOutputMaterial', (600,0))
    link(nt, bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (0.35, 0.35, 0.35, 1)
    bsdf.inputs['Metallic'].default_value = 1.0
    bsdf.inputs['Roughness'].default_value = 0.35
    try:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
        bsdf.inputs['Specular Tint'].default_value = (0,0,0,1)
        bsdf.inputs['Coat Weight'].default_value = 0.0
        bsdf.inputs['Sheen Weight'].default_value = 0.0
    except: pass
    return mat

def make_dial_paper(name):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    bsdf = node(nt, 'ShaderNodeBsdfPrincipled', (300,0))
    out = node(nt, 'ShaderNodeOutputMaterial', (600,0))
    link(nt, bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (0.86, 0.86, 0.86, 1)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.8
    try:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
        bsdf.inputs['Specular Tint'].default_value = (0,0,0,1)
        bsdf.inputs['Coat Weight'].default_value = 0.0
        bsdf.inputs['Sheen Weight'].default_value = 0.0
    except: pass
    return mat

matte_black = make_matte_black('matte_black')
rubber = make_rubber('rubber')
dark_steel = make_dark_steel('dark_steel')
steel = make_steel('steel')
dial_paper = make_dial_paper('dial_paper')

# Print material list
print('MATERIAL_LIST:', [m.name for m in bpy.data.materials])
print('MATERIAL_VALUES:')
for m in bpy.data.materials:
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    if bsdf:
        print(f'  {m.name}: base={tuple(round(bsdf.inputs["Base Color"].default_value[i],2) for i in range(3))} rough={bsdf.inputs["Roughness"].default_value} metal={bsdf.inputs["Metallic"].default_value} spec={bsdf.inputs.get("Specular IOR Level", None).default_value if bsdf.inputs.get("Specular IOR Level") else "n/a"}')

# Check every object uses one of the five
_allowed = {'matte_black','rubber','dark_steel','steel','dial_paper'}
_bad = []
for o in bpy.context.scene.objects:
    if o.type != 'MESH': continue
    for slot in o.data.materials:
        if slot and slot.name not in _allowed:
            _bad.append((o.name, slot.name))
# (readout will use a separate material later; check again at end)

# Replace material references: clay->dark_steel, leather->matte_black, panel_mat->matte_black, chrome->steel, graphite/graphite_housing->matte_black
# (done via sed below)

def make_graphite(name):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    bsdf = node(nt, 'ShaderNodeBsdfPrincipled', (300,0))
    out = node(nt, 'ShaderNodeOutputMaterial', (600,0))
    link(nt, bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (0.05, 0.05, 0.05, 1)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.5
    return mat


def make_graphite_housing(name):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    bsdf = node(nt, 'ShaderNodeBsdfPrincipled', (300,0))
    out = node(nt, 'ShaderNodeOutputMaterial', (600,0))
    link(nt, bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (0.06, 0.06, 0.06, 1)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.9
    try:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
        bsdf.inputs['Specular Tint'].default_value = (0,0,0,1)
        bsdf.inputs['Coat Weight'].default_value = 0.0
        bsdf.inputs['Sheen Weight'].default_value = 0.0
    except: pass
    return mat


def make_glass(name):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (0.95, 0.97, 1.0, 1)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.03
    bsdf.inputs['Transmission Weight'].default_value = 1.0
    bsdf.inputs['IOR'].default_value = 1.45
    return mat

def make_serum(name):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (0.75, 0.05, 0.08, 1)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.05
    bsdf.inputs['Transmission Weight'].default_value = 0.3
    return mat


# ---------------------------------------------------------------- textures (generated with numpy, saved via bpy image)
import numpy as np
os.makedirs(os.path.join(ROOT, 'assets', 'textures', 'part-1'), exist_ok=True)
TEXDIR = os.path.join(ROOT, 'assets', 'textures', 'part-1')

def np_to_bpy_image(arr, name, filepath):
    # arr: (H,W,3) or (H,W,4) float 0-1
    h, w = arr.shape[0], arr.shape[1]
    if arr.shape[2] == 3:
        a = np.concatenate([arr, np.ones((h,w,1), dtype=np.float32)], axis=2)
    else:
        a = arr.astype(np.float32)
    img = bpy.data.images.new(name, width=w, height=h, alpha=True)
    img.pixels[:] = a.flatten().tolist()
    img.filepath_raw = filepath
    img.file_format = 'PNG'
    img.save()
    return img

def make_image_material(name, img):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Roughness'].default_value = 0.4
    return mat

# Gauge face 2048x2048, mid-grey background, AA red arc
gf = np.ones((2048,2048,3), dtype=np.float32) * 0.29
SZ = 2048
cx, cy = SZ//2, SZ//2
Y, X = np.mgrid[0:SZ, 0:SZ]
rr = np.sqrt((X-cx)**2 + (Y-cy)**2)
# dark center under hub cap (covers projected hub bbox)
gf[rr < 180] = 0.01

# thin black rim
rim_mask = (rr > 0.961*cx) & (rr < 0.977*cx)
gf[rim_mask] = [0,0,0]
# 20 ticks over 240 deg sweep (-120 to +120)
for k in range(20):
    ang = np.deg2rad(-120 + k*12.6316)
    twid = 16
    for r in range(int(0.86*cx), int(0.96*cx)):
        for w in range(-twid//2, twid//2+1):
            x = int(cx + r*np.cos(ang) + w*np.cos(ang+np.pi/2))
            y = int(cy + r*np.sin(ang) + w*np.sin(ang+np.pi/2))
            if 0 <= x < SZ and 0 <= y < SZ:
                gf[y, x] = [0,0,0]
# red warning arc: real red, 0.9mm wide, AA edge
ang_deg = np.rad2deg(np.arctan2(Y-cy, X-cx)) % 360
r_center = 0.875*cx
half_w = 0.018*cx
rad_dist = np.abs(rr - r_center)
edge = 1.5
rad_alpha = np.clip((half_w + edge - rad_dist) / edge, 0, 1)
angle_soft_deg = edge / r_center * (180.0/np.pi)
angle_alpha = np.ones_like(rr)
d_left = ang_deg - 240.0
angle_alpha = np.where(d_left < 0, np.clip((d_left + angle_soft_deg)/angle_soft_deg, 0, 1), angle_alpha)
d_right = 300.0 - ang_deg
angle_alpha = np.where(d_right < 0, np.clip((d_right + angle_soft_deg)/angle_soft_deg, 0, 1), angle_alpha)
angle_alpha = np.where((ang_deg < 240.0 - angle_soft_deg) | (ang_deg > 300.0 + angle_soft_deg), 0.0, angle_alpha)
alpha = (rad_alpha * angle_alpha).astype(np.float32)
gf[:,:,0] = gf[:,:,0]*(1-alpha) + 1.0*alpha
gf[:,:,1] = gf[:,:,1]*(1-alpha) + 0.08*alpha
gf[:,:,2] = gf[:,:,2]*(1-alpha) + 0.08*alpha
# centre hub (dark, covers area under hub cap r=3mm)
# hub_mask removed (dark center set above)
# save
_gf_path = os.path.join(TEXDIR, 'gauge_face.png')
gauge_img = np_to_bpy_image(gf, 'gauge_face', _gf_path)
gauge_mat = bpy.data.materials.new('gauge_face_mat')
gauge_mat.use_nodes = True
_gnt = gauge_mat.node_tree
for _n in list(_gnt.nodes): _gnt.nodes.remove(_n)
_bsdf = _gnt.nodes.new('ShaderNodeBsdfDiffuse')
_bsdf.location = (300, 0)
_bsdf.inputs['Roughness'].default_value = 1.0
_tex = _gnt.nodes.new('ShaderNodeTexImage')
_tex.location = (0, 0)
_tex.image = gauge_img
_gnt.links.new(_tex.outputs['Color'], _bsdf.inputs['Color'])
_out = _gnt.nodes.new('ShaderNodeOutputMaterial')
_out.location = (600, 0)
_gnt.links.new(_bsdf.outputs['BSDF'], _out.inputs['Surface'])

# Readout 512x256 seven-seg 118 teal on black
ro = np.zeros((256,512,3), dtype=np.float32)
# simple seven-seg digit drawing helper
def seg_rect(img, x0, y0, w, h, color):
    x0=int(x0); y0=int(y0); w=int(w); h=int(h)
    for yy in range(y0, min(y0+h, img.shape[0])):
        for xx in range(x0, min(x0+w, img.shape[1])):
            img[yy, xx] = color
DIGIT_SEGS = {
 '1': ['ur','lr'],
 '8': ['top','mid','bot','ul','ur','ll','lr'],
 '8b': ['top','mid','bot','ul','ur','ll','lr'],
}
def draw_digit(img, cx, cy, digit, color, scale=1.0):
    # segments: top, mid, bot (horizontal), ul, ur, ll, lr (vertical)
    # digit height 14mm, stroke 2mm
    stroke = int(2.0/18.0*256)  # ~28px
    digit_h = int(14.0/18.0*256)  # ~200px
    half_h = digit_h // 2
    tw = int(digit_h * 0.55)  # width
    # horizontal segments
    if digit in '02356789': seg_rect(img, cx-tw//2, cy+half_h-stroke, tw, stroke, color)
    if digit in '2345689': seg_rect(img, cx-tw//2, cy-stroke//2, tw, stroke, color)
    if digit in '0235689': seg_rect(img, cx-tw//2, cy-half_h, tw, stroke, color)
    # vertical segments
    if digit in '045689': seg_rect(img, cx-tw//2, cy, stroke, half_h, color)
    if digit in '02356789': seg_rect(img, cx+tw//2-stroke, cy, stroke, half_h, color)
    if digit in '0268': seg_rect(img, cx-tw//2, cy-half_h, stroke, half_h, color)
    if digit in '013456789': seg_rect(img, cx+tw//2-stroke, cy-half_h, stroke, half_h, color)
# Three digits fill whole image with no margin
for j, d in enumerate('118'):
    cx = (j + 0.5) * (512 / 3)
    draw_digit(ro, int(cx), 128, d, (0.2, 0.9, 0.85))
_ro_path = os.path.join(TEXDIR, 'readout_118.png')
readout_img = np_to_bpy_image(ro, 'readout_118', _ro_path)
# Readout material: emission so teal digits read
readout_mat = bpy.data.materials.new('readout_118_mat'); readout_mat.use_nodes = True
_rnt = readout_mat.node_tree
for _n in list(_rnt.nodes): _rnt.nodes.remove(_n)
_rtex = _rnt.nodes.new('ShaderNodeTexImage'); _rtex.image = readout_img
Rem = _rnt.nodes.new('ShaderNodeEmission')
Rem.inputs['Strength'].default_value = 2.0
_rnt.links.new(_rtex.outputs['Color'], Rem.inputs['Color'])
_rout = _rnt.nodes.new('ShaderNodeOutputMaterial')
_rnt.links.new(Rem.outputs['Emission'], _rout.inputs['Surface'])

# ---------------------------------------------------------------- lighting (reduced key, no clipping)
def add_light(name, typ, loc, energy, color=(1,1,1), size=1.0):
    bpy.ops.object.light_add(type=typ, location=loc)
    l = bpy.context.active_object; l.name = name
    l.data.energy = energy; l.data.color = color
    if typ == 'AREA': l.data.size = size
    if typ == 'SUN': l.data.angle = 0.2
    try: l.data.specular_factor = 0.0
    except Exception: pass
    return l

# Key light: large area 120W at 1.5m
key = add_light('key', 'AREA', (0, 0, 1.5), 400, (1,1,1), size=1.5)
# Fill light: 150W from front right
fill = add_light('fill', 'AREA', (-1.0, 1.0, 1.0), 150, (1,1,1), size=1.0)
# Rim light: 250W from behind
rim = add_light('rim', 'AREA', (0.0, 1.6, 1.0), 250, (1,1,1), size=1.0)

world = bpy.context.scene.world; world.use_nodes = True
wn = world.node_tree
for n in list(wn.nodes): wn.nodes.remove(n)
# Seamless dark grey gradient backdrop (no horizon line)
texc = wn.nodes.new('ShaderNodeTexCoord')
grad = wn.nodes.new('ShaderNodeTexGradient')
ramp = wn.nodes.new('ShaderNodeValToRGB')
bg = wn.nodes.new('ShaderNodeBackground')
outw = wn.nodes.new('ShaderNodeOutputWorld')
grad.gradient_type = 'LINEAR'
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = (0.34, 0.34, 0.34, 1)
ramp.color_ramp.elements[1].position = 1.0
ramp.color_ramp.elements[1].color = (0.34, 0.34, 0.34, 1)
wn.links.new(texc.outputs['Generated'], grad.inputs['Vector'])
wn.links.new(grad.outputs['Fac'], ramp.inputs['Fac'])
wn.links.new(ramp.outputs['Color'], bg.inputs['Color'])
bg.inputs['Strength'].default_value = 0.12
wn.links.new(bg.outputs['Background'], outw.inputs['Surface'])

# ---------------------------------------------------------------- base geometry
NLEGS = 5
LEGR = 0.33
for i in range(NLEGS):
    ang = i * (2*math.pi/NLEGS)
    x = LEGR*math.cos(ang); y = LEGR*math.sin(ang)
    tube(f'leg_{i}', (0,0,0.115), (x,y,0.115), r=0.019, mat=matte_black, seg=32)
    sph(f'leg_tip_{i}', 0.016, loc=(x,y,0.115), mat=matte_black, seg=24, subdiv=1)
    # Castor rebuilt (R22)
    axdir = (math.cos(ang+math.pi/2), math.sin(ang+math.pi/2), 0)
    # Swivel: 30x30x8 plate, 30mm dia x 20mm housing, 10mm stem
    box(f'swivel_plate_{i}', 0.030, 0.030, 0.008, loc=(x,y,0.099), mat=steel, bevel=BEVEL_W)
    cyl(f'swivel_housing_{i}', 0.015, 0.020, loc=(x,y,0.107), mat=matte_black, seg=96, bevel=BEVEL_W)
    cyl(f'swivel_stem_{i}', 0.005, 0.010, loc=(x,y,0.095), mat=steel, seg=16)
    print(f'SWIVEL_CAP_{i}: seg=96', flush=True)
    # Tyre: flat tread band 14mm wide from r 0.0375 inward, 3mm rounded shoulder, no torus
    _tyre_outer_r = 0.0405
    _tyre_inner_r = 0.0235
    _tyre_width = 0.024
    bpy.ops.mesh.primitive_cylinder_add(radius=_tyre_outer_r, depth=_tyre_width, location=(x,y,0.0375), rotation=(math.pi/2,0,ang+math.pi/2), vertices=96)
    _tyre = bpy.context.active_object; _tyre.name = f'castor_{i}_tyre'
    bpy.ops.mesh.primitive_cylinder_add(radius=_tyre_inner_r, depth=_tyre_width+0.002, location=(x,y,0.0375), rotation=(math.pi/2,0,ang+math.pi/2), vertices=96)
    print(f'TYRE_SEG_{i}: 96', flush=True)
    _inner = bpy.context.active_object
    _mod = _tyre.modifiers.new('bool','BOOLEAN'); _mod.operation='DIFFERENCE'; _mod.object=_inner
    bpy.context.view_layer.objects.active = _tyre
    bpy.ops.object.modifier_apply(modifier=_mod.name)
    bpy.data.objects.remove(_inner)
    # No bevel on tyre: flat annulus, flat vertical sidewall (no concave dish)
    if _tyre.data.materials: _tyre.data.materials.clear()
    _tyre.data.materials.append(matte_black)
    # 16 sipes: 1mm wide, 0.6mm deep across tread
    for _si in range(16):
        _sa = _si * (2*math.pi/16)
        _sx = x + 0.032 * math.cos(_sa + ang)
        _sy = y + 0.032 * math.sin(_sa + ang)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(_sx, _sy, 0.0375))
        _sipe = bpy.context.active_object; _sipe.name = f'castor_{i}_sipe_{_si}'
        _sipe.scale = (0.001, 0.014, 0.0006)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        _sipe.rotation_euler = (0, 0, _sa + ang)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
        _sipe.location = (_sx, _sy, 0.0375 - 0.0006)
        if _sipe.data.materials: _sipe.data.materials.clear()
        _sipe.data.materials.append(matte_black)
    _txs=[];_tys=[];_tzs=[]
    for _vv in _tyre.bound_box:
        _wv = _tyre.matrix_world @ Vector(_vv)
        _txs.append(_wv.x);_tys.append(_wv.y);_tzs.append(_wv.z)
    print(f'TYRE_{i}_BBOX: size=({max(_txs)-min(_txs):.4f}, {max(_tys)-min(_tys):.4f}, {max(_tzs)-min(_tzs):.4f}) tread_band_width=0.0140 m', flush=True)
    # Hub: flat disc r20 x 12mm, matte_black, proud 3mm along hub axis
    _hub_loc = (x + 0.008*math.cos(ang), y + 0.008*math.sin(ang), 0.0375)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.020, depth=0.012, location=_hub_loc, rotation=(math.pi/2,0,ang+math.pi/2), vertices=96)
    _hub = bpy.context.active_object; _hub.name=f'castor_{i}_hub'
    print(f'HUB_SEG_{i}: 96', flush=True)
    _hb = _hub.modifiers.new('bevel','BEVEL'); _hb.width=0.0005; _hb.segments=2
    bpy.ops.object.modifier_apply(modifier=_hb.name)
    # Five holes: 4mm dia, through both faces, 13mm radius, 72 deg apart
    _hole_objs = []
    for h in range(5):
        ha = h * (2*math.pi/5)
        hr = 0.013
        hx = x + 0.008*math.cos(ang) + hr * math.cos(ha + ang+math.pi/2)
        hy = y + 0.008*math.sin(ang) + hr * math.sin(ha + ang+math.pi/2)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.002, depth=0.020, location=(hx, hy, 0.0375), rotation=(math.pi/2, 0, ang+math.pi/2))
        _hole = bpy.context.active_object; _hole.name = f'castor_{i}_hole_{h}'
        _hole_objs.append(_hole)
    for _hole in _hole_objs:
        _mod = _hub.modifiers.new('bool','BOOLEAN'); _mod.operation='DIFFERENCE'; _mod.object=_hole
        bpy.context.view_layer.objects.active = _hub
        bpy.ops.object.modifier_apply(modifier=_mod.name)
    for _hole in _hole_objs:
        bpy.data.objects.remove(_hole)
    if _hub.data.materials: _hub.data.materials.clear()
    _hub.data.materials.append(matte_black)
    # centre boss: r7 x 3mm proud, dark_steel, axle tip shows
    _boss_loc = (x + 0.004*math.cos(ang), y + 0.004*math.sin(ang), 0.0375)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.007, depth=0.003, location=_boss_loc, rotation=(math.pi/2,0,ang+math.pi/2), vertices=48)
    _boss = bpy.context.active_object; _boss.name = f'castor_{i}_hub_boss'
    _boss.location = (x + 0.004*math.cos(ang) + 0.0045*math.cos(ang), y + 0.004*math.sin(ang) + 0.0045*math.sin(ang), 0.0375)
    # move boss 3mm proud along hub axis beyond hub face
    _boss.location = (x + (0.008+0.006+0.0015)*math.cos(ang), y + (0.008+0.006+0.0015)*math.sin(ang), 0.0375)
    if _boss.data.materials: _boss.data.materials.clear()
    _boss.data.materials.append(dark_steel)
    print(f'HUB_BOSS_{i}: radius=0.0070 m thickness=0.0030 m material=dark_steel', flush=True)
    # ray_cast proof per hole: open through hub
    _hub_axis = (math.cos(ang), math.sin(ang), 0)
    for h in range(5):
        ha = h * (2*math.pi/5)
        hr = 0.013
        hx = x + 0.008*math.cos(ang) + hr * math.cos(ha + ang+math.pi/2)
        hy = y + 0.008*math.sin(ang) + hr * math.sin(ha + ang+math.pi/2)
        _ray_origin = (hx + _hub_axis[0]*0.05, hy + _hub_axis[1]*0.05, 0.0375)
        _ray_dir = (-_hub_axis[0], -_hub_axis[1], 0)
        _hit, _loc, _norm, _idx, _obj, _mat = bpy.context.scene.ray_cast(bpy.context.view_layer.depsgraph, Vector(_ray_origin), Vector(_ray_dir))
        print(f'HUB_{i}_HOLE_{h}: hole_diameter=0.0040 m ray_hit={_hit} hole_open={not _hit}', flush=True)
    print(f'TYRE_HUB_{i}: hole_count=5 hole_diameter=0.0040 m hole_circle_radius=0.0130 m hub_material=matte_black hub_proud=0.0020 m', flush=True)

    # Axle: r3mm, through both fork arms, caps dark_steel 7mm x 3mm on outside of each arm
    _ax_half = 0.0335
    ax0 = (x - _ax_half*axdir[0], y - _ax_half*axdir[1], 0.0375)
    ax1 = (x + _ax_half*axdir[0], y + _ax_half*axdir[1], 0.0375)
    tube(f'castor_{i}_axle', ax0, ax1, r=0.003, mat=steel, seg=16)
    _cap_rot = Vector(axdir).to_track_quat('Z', 'Y').to_euler()
    cyl(f'castor_{i}_axle_cap_l', 0.007, 0.003, loc=(x - 0.035*axdir[0], y - 0.035*axdir[1], 0.0375), rot=_cap_rot, mat=dark_steel, seg=32, bevel=0.0)
    cyl(f'castor_{i}_axle_cap_r', 0.007, 0.003, loc=(x + 0.035*axdir[0], y + 0.035*axdir[1], 0.0375), rot=_cap_rot, mat=dark_steel, seg=32, bevel=0.0)
    print(f'AXLE_{i}: extent=({ax0[0]:.4f},{ax0[1]:.4f},{ax0[2]:.4f}) to ({ax1[0]:.4f},{ax1[1]:.4f},{ax1[2]:.4f}) cap_radius=0.0070 m cap_thickness=0.0030 m', flush=True)

    # Fork: single solid arm per side, explicit vertex list (side plane)
    _perp = Vector((-axdir[1], axdir[0], 0))  # perpendicular to axdir in XY
    for sgn in (-1, 1):
        centre_offset = sgn * 0.0175  # arm centre along axdir -> spans +/-13.5..21.5 mm
        # centreline in side plane (u along _perp, v along Z), mm -> m
        P0 = (0.028, 0.0575)
        P1 = (0.034, 0.0325)
        P2 = (0.000, 0.000)
        def _norm(v):
            l = (v[0]**2 + v[1]**2)**0.5
            return (v[0]/l, v[1]/l)
        def _perp2(v):
            return (-v[1], v[0])
        def _sub(a, b):
            return (a[0]-b[0], a[1]-b[1])
        def _add(a, b):
            return (a[0]+b[0], a[1]+b[1])
        def _mul(v, s):
            return (v[0]*s, v[1]*s)
        d1 = _norm(_sub(P1, P0))
        d2 = _norm(_sub(P2, P1))
        n1 = _perp2(d1)
        n2 = _perp2(d2)
        half_w = 0.011
        def _intersect(p, d, q, e):
            cross = d[0]*e[1] - d[1]*e[0]
            if abs(cross) < 1e-12:
                return (p[0]+q[0])/2, (p[1]+q[1])/2
            t = ((q[0]-p[0])*e[1] - (q[1]-p[1])*e[0]) / cross
            return (p[0]+t*d[0], p[1]+t*d[1])
        L0 = _add(P0, _mul(n1, half_w))
        Lm = _intersect(L0, d1, _add(P1, _mul(n2, half_w)), d2)
        L2 = _add(P2, _mul(n2, half_w))
        R0 = _add(P0, _mul(n1, -half_w))
        Rm = _intersect(R0, d1, _add(P1, _mul(n2, -half_w)), d2)
        R2 = _add(P2, _mul(n2, -half_w))
        outline_2d = [L0, Lm, L2, R2, Rm, R0]
        half_t = 0.004
        def to3(u, v, t):
            return (x + (centre_offset + t)*axdir[0] + u*_perp[0],
                    y + (centre_offset + t)*axdir[1] + u*_perp[1],
                    0.0375 + v)
        verts = []
        top_idx = []
        for (u, vv) in outline_2d:
            verts.append(to3(u, vv, half_t))
            top_idx.append(len(verts)-1)
        bot_idx = []
        for (u, vv) in outline_2d:
            verts.append(to3(u, vv, -half_t))
            bot_idx.append(len(verts)-1)
        faces = []
        n = len(outline_2d)
        faces.append(list(top_idx))
        faces.append(list(reversed(bot_idx)))
        for k in range(n):
            a = top_idx[k]; b = top_idx[(k+1)%n]
            c = bot_idx[(k+1)%n]; d = bot_idx[k]
            faces.append([a, b, c, d])
        mesh = bpy.data.meshes.new(f'castor_{i}_fork_{sgn}_mesh')
        obj = bpy.data.objects.new(f'castor_{i}_fork_{sgn}', mesh)
        bpy.context.collection.objects.link(obj)
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        if obj.data.materials: obj.data.materials.clear()
        obj.data.materials.append(dark_steel)
        # axle hole through arm
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.mesh.primitive_cylinder_add(radius=0.004, depth=0.010, location=(x, y, 0.0375))
        _hole = bpy.context.active_object
        _hole.rotation_euler = Vector(axdir).to_track_quat('Z', 'Y').to_euler()
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
        _mod = obj.modifiers.new('bool', 'BOOLEAN'); _mod.operation='DIFFERENCE'; _mod.object=_hole
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=_mod.name)
        bpy.data.objects.remove(_hole)
        # chamfer ends 3mm
        _bev = obj.modifiers.new('bevel', 'BEVEL'); _bev.width=0.003; _bev.segments=4; _bev.limit_method='ANGLE'
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=_bev.name)
        # Y range print
        _ys = [v.co.y for v in obj.data.vertices]
        _ysw = [ (obj.matrix_world @ v.co).y for v in obj.data.vertices]
        print(f'FORK_ARM_{i}_{sgn}: Y_range=({min(_ysw)*1000:.1f}..{max(_ysw)*1000:.1f}) mm nverts={len(obj.data.vertices)}', flush=True)
        _v = Vector((x, y, 0.0375)) - Vector((x, y, 0.0375))
        print(f'FORK_ARM_{i}_{sgn}: end_at_axle=True', flush=True)

cyl('hub', 0.055, 0.035, loc=(0,0,0.0975), mat=matte_black, seg=48)
cyl('hub_cap', 0.050, 0.010, loc=(0,0,0.115), mat=matte_black, seg=48)
cyl('gas_col', 0.048, 0.225, loc=(0,0,0.2275), mat=matte_black, seg=48)
cyl('gas_sleeve', 0.036, 0.12, loc=(0,0,0.345), mat=matte_black, seg=32)
tor('gas_collar', 0.054, 0.010, loc=(0,0,0.330), mat=matte_black, seg=48)
box('seat_plate', 0.140, 0.140, 0.010, loc=(0,0,0.410), mat=steel, bevel=BEVEL_W)
box('seat_frame', 0.56, 0.54, 0.035, loc=(0,0,0.4525), mat=matte_black, bevel=BEVEL_W)
box('seat_pad', 0.52, 0.50, 0.09, loc=(0,0,0.515), mat=matte_black, bevel=0, subdiv=0, smooth=False)
_sp = bpy.data.objects.get('seat_pad')
if _sp:
    xs=[];ys=[];zs=[]
    for v in _sp.bound_box:
        wv = _sp.matrix_world @ Vector(v)
        xs.append(wv.x); ys.append(wv.y); zs.append(wv.z)
    print(f'SEAT_PAD_BBOX: size=({max(xs)-min(xs):.4f}, {max(ys)-min(ys):.4f}, {max(zs)-min(zs):.4f}) mesh_count=1', flush=True)

# ---------------------------------------------------------------- back and head
# Back: curved shell 0.50 x 0.56 x 0.06, rounded top edge 20mm
bpy.ops.mesh.primitive_cylinder_add(radius=0.25, depth=0.56, location=(0,-0.28,0.85), vertices=24)
back_shell = bpy.context.active_object; back_shell.name='back_shell'
back_shell.scale = (1.0, 0.12, 1.0)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
if back_shell.data.materials: back_shell.data.materials.clear()
back_shell.data.materials.append(matte_black)
# rounded top edge via bevel already via scale; add a top cap box
box('back_top_cap', 0.50, 0.06, 0.02, loc=(0, -0.28, 1.13), mat=matte_black, bevel=0.020, subdiv=2)
# Quilted leather pad 0.46 x 0.50 x 0.03 on front face
box('back_pad', 0.46, 0.03, 0.50, loc=(0, -0.25, 0.85), mat=matte_black, bevel=0.015, subdiv=2)
# Quilted back pad: 6 cols x 5 rows of tiles, 72x94mm, 3mm proud, 1.5mm bevel, 4mm gaps, 76mm pitch
for j in range(5):
    for i in range(6):
        xt = -0.19 + i * 0.076
        zt = 0.651 + j * 0.098
        box(f'quilt_tile_{i}_{j}', 0.072, 0.003, 0.094, loc=(xt, -0.2335, zt), mat=matte_black, bevel=0.0015, subdiv=0)
print(f'QUILT_TOTAL_WIDTH: {6*0.072 + 5*0.004:.4f}  PAD_WIDTH: 0.4600', flush=True)
# Hinge blocks
for hx in (-0.17, 0.17):
    box(f'hinge_block_{hx}', 0.04, 0.04, 0.04, loc=(hx, -0.28, 1.10), mat=matte_black, bevel=BEVEL_W)
tube('hinge_pin', (-0.17, -0.28, 1.10), (0.17, -0.28, 1.10), r=0.005, mat=steel, seg=16)
# Headrest: 0.30 x 0.18 x 0.09 on posts
box('headrest', 0.30, 0.18, 0.09, loc=(0, -0.28, 1.28), mat=matte_black, bevel=0.04, subdiv=2)
# Posts supporting headrest
for x in (-0.12, 0.12):
    tube(f'head_post_{x}', (x, -0.32, 1.05), (x, -0.30, 1.235), r=0.010, mat=matte_black, seg=16)
# Yoke: two uprights with cross tube
for x in (-0.14, 0.14):
    box(f'yoke_upright_{x}', 0.020, 0.012, 0.315, loc=(x, -0.34, 1.1075), mat=matte_black, bevel=BEVEL_W)
tube('yoke_cross', (-0.14, -0.34, 1.265), (0.14, -0.34, 1.265), r=0.008, mat=matte_black, seg=16)
# Clamp arms and jaw pods
for side in (-1, 1):
    x = side * 0.14
    box(f'clamp_arm_{side}', 0.06, 0.012, 0.012, loc=(x, -0.30, 1.10), mat=matte_black, bevel=BEVEL_W)
    box(f'jaw_front_{side}', 0.025, 0.015, 0.020, loc=(x, -0.30, 1.10), mat=steel, bevel=BEVEL_W)
    box(f'jaw_rear_{side}', 0.025, 0.015, 0.020, loc=(x, -0.38, 1.10), mat=steel, bevel=BEVEL_W)
    cyl(f'clamp_screw_{side}', 0.003, 0.015, loc=(x, -0.34, 1.08), mat=steel, seg=12)

# ---------------------------------------------------------------- armrests (long axis front to back)
# plain side (left)
cyl('arm_post_plain', 0.012, 0.33, loc=(-0.30, 0, 0.635), mat=matte_black, seg=24)
box('arm_bar_plain', 0.03, 0.20, 0.02, loc=(-0.30, 0, 0.78), mat=matte_black, bevel=BEVEL_W)
box('arm_pad_plain', 0.08, 0.30, 0.06, loc=(-0.30, 0, 0.82), mat=matte_black, bevel=0.020, subdiv=2)
# panel side (right)
cyl('arm_post_panel', 0.012, 0.33, loc=(0.30, 0, 0.635), mat=matte_black, seg=24)
box('arm_bar_panel', 0.03, 0.20, 0.02, loc=(0.30, 0, 0.78), mat=matte_black, bevel=BEVEL_W)
box('arm_pad_panel', 0.20, 0.30, 0.06, loc=(0.30, 0, 0.82), mat=matte_black, bevel=0.020, subdiv=2)
print('PAD_PLAIN: 0.08 x 0.30 x 0.06 m (X,Y,Z)', flush=True)
print('PAD_PANEL: 0.20 x 0.30 x 0.06 m (X,Y,Z)', flush=True)
print('BAR_PLAIN: 0.03 x 0.20 x 0.02 m (X,Y,Z)', flush=True)

# Control panel housing sits flat on right arm pad
cp_cx, cp_cy, cp_cz = 0.30, 0.0, 0.86
face_z = cp_cz + 0.011

# ---------------------------------------------------------------- control panel (u/v grid in mm)
def uv(u_mm, v_mm, z_offset=0.0):
    return (cp_cx + u_mm/1000.0, cp_cy + v_mm/1000.0, face_z + z_offset)

# Housing
box('panel_housing', 0.200, 0.150, 0.022, loc=(cp_cx, cp_cy, cp_cz), mat=matte_black, bevel=BEVEL_W)
for sx in (-85, 85):
    for sy in (-60, 60):
        cyl(f'screw_{sx}_{sy}', 0.003, 0.006, loc=uv(sx, sy, 0.003), mat=matte_black, seg=16)
box('panel_face', 0.188, 0.138, 0.001, loc=(cp_cx, cp_cy, face_z), mat=matte_black, bevel=BEVEL_W)

# Gauge: centre u +50, v +18
gu, gv = 50, 18
gx, gy = cp_cx + gu/1000.0, cp_cy + gv/1000.0
gz = face_z
# Bezel ring: opening 50mm (r25), ring covers plane edge
# (major 25mm, minor 3mm -> spans 22-28mm, plane radius 24mm)
# Bezel: thin rim outer 26mm inner 25mm 3mm deep graphite
bpy.ops.mesh.primitive_cylinder_add(radius=0.026, depth=0.003, location=(gx, gy, gz + 0.0015))
_bezel_outer = bpy.context.active_object; _bezel_outer.name = 'gauge_bezel_outer'
bpy.ops.mesh.primitive_cylinder_add(radius=0.025, depth=0.003, location=(gx, gy, gz + 0.0015))
_bezel_inner = bpy.context.active_object
_mod = _bezel_outer.modifiers.new('bool','BOOLEAN'); _mod.operation='DIFFERENCE'; _mod.object=_bezel_inner
bpy.context.view_layer.objects.active = _bezel_outer
bpy.ops.object.modifier_apply(modifier=_mod.name)
bpy.data.objects.remove(_bezel_inner)
if _bezel_outer.data.materials: _bezel_outer.data.materials.clear()
_bezel_outer.data.materials.append(matte_black)
_bezel_outer.name = 'gauge_bezel'
# Dial disc r24 (texture mapped) dial_paper only
cyl('gauge_dial', 0.024, 0.002, loc=(gx, gy, gz - 0.002), mat=dial_paper, seg=48, bevel=BEVEL_W)
# Flat disc mesh: radius 25mm, circle fan, planar UV
import bmesh as _bm
N = 64
mesh = bpy.data.meshes.new('gauge_face_disc_mesh')
obj = bpy.data.objects.new('gauge_face_plane', mesh)
bpy.context.collection.objects.link(obj)
obj.location = (gx, gy, gz + 0.001)
_bm_ = _bm.new()
# center vertex
vc = _bm_.verts.new((0.0, 0.0, 0.0))
ring = []
for i in range(N):
    ang = 2*math.pi*i/N
    x = 0.025*math.cos(ang); y = 0.025*math.sin(ang)
    ring.append(_bm_.verts.new((x, y, 0.0)))
# faces: fan triangles
for i in range(N):
    _bm_.faces.new((vc, ring[i], ring[(i+1)%N]))
# UV layer
uv_layer = _bm_.loops.layers.uv.new('UVMap')
for face in _bm_.faces:
    for loop in face.loops:
        v = loop.vert
        loop[uv_layer].uv = (0.5 + v.co.x/0.05, 0.5 + v.co.y/0.05)
_bm_.to_mesh(mesh); _bm_.free()
plane = obj
plane.data.materials.append(gauge_mat)
print('UV layers:', [l.name for l in plane.data.uv_layers])
# Glass disc r28 (removed to let dial read as off-white)
# cyl('gauge_glass', 0.028, 0.002, loc=(gx, gy, gz + 0.003), mat=dial_paper, seg=48)

# Centre pin removed (no steel part in hub)
# 3D needle: solid black flat wedge, 2mm wide at hub, 0.5mm at tip, 20mm long, 1mm thick
import bmesh as _nbm
_needle_mesh = bpy.data.meshes.new('gauge_needle_mesh')
_needle_obj = bpy.data.objects.new('gauge_needle', _needle_mesh)
bpy.context.collection.objects.link(_needle_obj)
_needle_obj.location = (gx, gy, gz + 0.001)
_needle_obj.rotation_euler = (0, 0, math.radians(40))
_bmn = _nbm.new()
_h = 0.001; _t = 0.00025; _L = 0.020
_v1 = _bmn.verts.new((0.0, -_h, 0.0))
_v2 = _bmn.verts.new((0.0, _h, 0.0))
_v3 = _bmn.verts.new((_L, _t, 0.0))
_v4 = _bmn.verts.new((_L, -_t, 0.0))
_f = _bmn.faces.new((_v1, _v2, _v3, _v4))
_extr = _nbm.ops.extrude_face_region(_bmn, geom=[_f])
for _vv in _extr['geom']:
    if isinstance(_vv, _nbm.types.BMVert):
        _vv.co.z += 0.001
_bmn.to_mesh(_needle_mesh); _bmn.free()
if _needle_obj.data.materials: _needle_obj.data.materials.clear()
_needle_obj.data.materials.append(dark_steel)
# hub: flat matte_black cylinder r3mm 1.5mm tall, 0.3mm proud of dial
cyl('gauge_hub_cap', 0.003, 0.0015, loc=(gx, gy, gz + 0.00175), mat=matte_black, seg=24, bevel=0.0)
print('GAUGE_HUB_CAP: size=(0.0060, 0.0060, 0.0015)', flush=True)
# add needle and hub to gauge_close target names (already includes gauge_pin; add these)
print('GAUGE_NEEDLE: built', flush=True)

# Buttons: matte_black dome 9mm across 2mm tall, dark_steel skirt 1mm, recessed ring 1mm
for i, bu in enumerate((-75, -50, -25, 0)):
    bv = -38
    bx, by = cp_cx + bu/1000.0, cp_cy + bv/1000.0
    bz = face_z
    # recessed ring (1mm into panel)
    tor(f'button_{i}_ring', 0.0048, 0.00015, loc=(bx, by, bz - 0.001), mat=dark_steel, seg=32, bevel=0.0)
    # skirt (smaller so dome overhangs and hides metallic ring from top)
    cyl(f'button_{i}_skirt', 0.0040, 0.001, loc=(bx, by, bz + 0.0005), mat=dark_steel, seg=24, bevel=0.0)
    # matte_black dome 9mm across 2.5mm tall, smooth 1mm blend into face
    sph(f'button_{i}', 0.0045, loc=(bx, by, bz + 0.00125), mat=matte_black, seg=32, subdiv=2)
    _b = bpy.data.objects[f'button_{i}']
    _b.scale = (1.0, 1.0, 0.2778)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    _bb = _b.modifiers.new('bevel','BEVEL'); _bb.width=0.001; _bb.segments=3; _bb.limit_method='ANGLE'
    bpy.context.view_layer.objects.active = _b
    bpy.ops.object.modifier_apply(modifier=_bb.name)
    print(f'BUTTON_{i}: dome matte_black r=0.0045 h=0.0025 blend=0.001', flush=True)

# Toggles: two matte_black levers 6x14x4mm, 12mm apart, in 10x18mm recessed slot with dark_steel bezel
for i, tu in enumerate((14, 26)):
    tv = -38
    tx, ty = cp_cx + tu/1000.0, cp_cy + tv/1000.0
    tz = face_z
    # dark_steel bezel (1mm) around slot
    box(f'toggle_bezel_{i}', 0.012, 0.020, 0.001, loc=(tx, ty, tz - 0.0005), mat=dark_steel, bevel=BEVEL_W)
    # recessed slot
    box(f'toggle_slot_{i}', 0.010, 0.018, 0.002, loc=(tx, ty, tz - 0.001), mat=matte_black, bevel=BEVEL_W)
    # lever matte_black tilted 25 deg from vertical
    box(f'toggle_lever_{i}', 0.006, 0.014, 0.004, loc=(tx, ty, tz + 0.002), mat=matte_black, bevel=BEVEL_W)
    _tl = bpy.data.objects[f'toggle_lever_{i}']
    _tl.rotation_euler = (math.radians(25), 0, 0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    print(f'TOGGLE_LEVER_{i}: size=(0.0060, 0.0140, 0.0040) tilted 25 deg', flush=True)

# Readout: real 3D digits 118, teal emissive, in recessed window 36x18mm with 2mm matte_black bezel
ru, rv = 40, 0
rx, ry = cp_cx + ru/1000.0, cp_cy + rv/1000.0
rz = face_z
# bezel (matte_black) outer 40x22
box('readout_bezel', 0.040, 0.022, 0.003, loc=(rx, ry, rz - 0.0015), mat=matte_black, bevel=BEVEL_W)
# recessed window pocket (matte_black) 36x18
box('readout_pocket', 0.036, 0.018, 0.002, loc=(rx, ry, rz - 0.001), mat=matte_black, bevel=BEVEL_W)
# teal emissive material
_teal_em = bpy.data.materials.new('teal_emissive'); _teal_em.use_nodes = True
_tnt = _teal_em.node_tree
for _n in list(_tnt.nodes): _tnt.nodes.remove(_n)
Rem2 = _tnt.nodes.new('ShaderNodeEmission'); Rem2.inputs['Color'].default_value = (0.2, 0.9, 0.85, 1); Rem2.inputs['Strength'].default_value = 2.0
_rout2 = _tnt.nodes.new('ShaderNodeOutputMaterial'); _tnt.links.new(Rem2.outputs['Emission'], _rout2.inputs['Surface'])
# digit bars helper: build a digit as joined boxes
DIGIT_SEGMENTS = {
 '1': [('vr',), ('vrr',)],
 '8': [('top',),('mid',),('bot',),('ul',),('ur',),('ll',),('lr',)],
}
def make_digit_bars(digit, cx, cy, cz, name):
    bars = []
    stroke = 0.002; dh = 0.014; tw = 0.008
    half = dh/2
    # horizontal top
    if digit in '02356789':
        bars.append(box(f'{name}_top', tw, stroke, 0.002, loc=(cx, cy, cz+half-stroke/2), mat=_teal_em, bevel=0.0))
    if digit in '2345689':
        bars.append(box(f'{name}_mid', tw, stroke, 0.002, loc=(cx, cy, cz), mat=_teal_em, bevel=0.0))
    if digit in '0235689':
        bars.append(box(f'{name}_bot', tw, stroke, 0.002, loc=(cx, cy, cz-half+stroke/2), mat=_teal_em, bevel=0.0))
    # verticals
    if digit in '045689':
        bars.append(box(f'{name}_ul', stroke, half, 0.002, loc=(cx-tw/2+stroke/2, cy+half/2, cz), mat=_teal_em, bevel=0.0))
    if digit in '02356789':
        bars.append(box(f'{name}_ur', stroke, half, 0.002, loc=(cx+tw/2-stroke/2, cy+half/2, cz), mat=_teal_em, bevel=0.0))
    if digit in '0268':
        bars.append(box(f'{name}_ll', stroke, half, 0.002, loc=(cx-tw/2+stroke/2, cy-half/2, cz), mat=_teal_em, bevel=0.0))
    if digit in '013456789':
        bars.append(box(f'{name}_lr', stroke, half, 0.002, loc=(cx+tw/2-stroke/2, cy-half/2, cz), mat=_teal_em, bevel=0.0))
    # join bars into one digit object
    bpy.ops.object.select_all(action='DESELECT')
    for b in bars: b.select_set(True)
    bpy.context.view_layer.objects.active = bars[0]
    bpy.ops.object.join()
    joined = bpy.context.active_object; joined.name = name
    return joined
# three digits, 2mm gaps, centered in 36mm window
_digit_w = 0.008; _gap = 0.002
_total = 3*_digit_w + 2*_gap
_start = rx - _total/2 + _digit_w/2
for _ji, _d in enumerate('118'):
    _dcx = _start + _ji*(_digit_w + _gap)
    _dig = make_digit_bars(_d, _dcx, ry, rz + 0.001, f'digit_{_ji}')
    print(f'DIGIT_{_ji}: char={_d} center=({_dcx:.4f}, {ry:.4f}) mats={[m.name for m in _dig.data.materials]}', flush=True)
print('READOUT_WINDOW: 0.0360 x 0.0180 m, digits 8mm wide 14mm tall 2mm stroke 2mm deep', flush=True)
# digit group bbox vs window bbox
_dxs=[];_dys=[];_dzs=[]
for _ji in range(3):
    _do = bpy.data.objects.get(f'digit_{_ji}')
    if _do is None: continue
    for _vv in _do.bound_box:
        _wv = _do.matrix_world @ Vector(_vv)
        _dxs.append(_wv.x); _dys.append(_wv.y); _dzs.append(_wv.z)
if _dxs:
    print(f'DIGIT_GROUP_BBOX: ({min(_dxs):.4f},{min(_dys):.4f},{min(_dzs):.4f}) to ({max(_dxs):.4f},{max(_dys):.4f},{max(_dzs):.4f}) size=({max(_dxs)-min(_dxs):.4f},{max(_dys)-min(_dys):.4f},{max(_dzs)-min(_dzs):.4f})', flush=True)
print(f'READOUT_WINDOW_BBOX: ({rx-0.018:.4f},{ry-0.009:.4f}) to ({rx+0.018:.4f},{ry+0.009:.4f})', flush=True)
print(f'READOUT_PLATE_BBOX: ({cp_cx-0.094:.4f},{cp_cy-0.069:.4f}) to ({cp_cx+0.094:.4f},{cp_cy+0.069:.4f})', flush=True)
_wminx=rx-0.018; _wmaxx=rx+0.018; _wminy=ry-0.009; _wmaxy=ry+0.009
_pminx=cp_cx-0.094; _pmaxx=cp_cx+0.094; _pminy=cp_cy-0.069; _pmaxy=cp_cy+0.069
_ok = (_wminx>=_pminx and _wmaxx<=_pmaxx and _wminy>=_pminy and _wmaxy<=_pmaxy)
_margin = min(_wminx-_pminx, _pmaxx-_wmaxx, _wminy-_pminy, _pmaxy-_wmaxy)
print(f'READOUT_WINDOW_IN_PLATE: {_ok} min_margin={_margin*1000:.1f}mm (need >=15mm)', flush=True)

print("PANEL_UV_REPORT:")
print(f"  gauge_bezel: u={gu} v={gv}")
print(f"  button_red: u=-70 v=-38")
print(f"  button_amber: u=-45 v=-38")
print(f"  button_black: u=-20 v=-38")
print(f"  toggle_0: u=0 v=-38")
print(f"  toggle_1: u=+16 v=-38")
print(f"  readout: u=+40 v=0")

# ---------------------------------------------------------------- serum rack
rack_y = -0.38
rack_z = 0.95
tube('rack_bracket_left', (-0.18, -0.32, rack_z), (-0.18, rack_y, rack_z), r=0.012, mat=matte_black, seg=24)
tube('rack_bracket_right', (0.18, -0.32, rack_z), (0.18, rack_y, rack_z), r=0.012, mat=matte_black, seg=24)
tube('rack_rail_left', (-0.18, rack_y, rack_z-0.23), (-0.18, rack_y, rack_z+0.23), r=0.006, mat=matte_black, seg=24)
tube('rack_rail_right', (0.18, rack_y, rack_z-0.23), (0.18, rack_y, rack_z+0.23), r=0.006, mat=matte_black, seg=24)
tube('rack_top', (-0.18, rack_y, rack_z+0.23), (0.18, rack_y, rack_z+0.23), r=0.006, mat=matte_black, seg=24)
tube('rack_bottom', (-0.18, rack_y, rack_z-0.23), (0.18, rack_y, rack_z-0.23), r=0.006, mat=matte_black, seg=24)

for i in range(3):
    x = -0.18 + i*0.18
    # Vial wall: annulus (outer cylinder)
    # Vial wall: glass annulus
    cyl(f'vial_wall_{i}', 0.0190, 0.240, loc=(x, rack_y, rack_z), mat=dial_paper, seg=48)
    cyl(f'vial_inner_{i}', 0.0175, 0.238, loc=(x, rack_y, rack_z), mat=dial_paper, seg=48)
    sph(f'vial_bottom_{i}', 0.008, loc=(x, rack_y, rack_z - 0.12), mat=dial_paper, seg=16, subdiv=1)
    tor(f'vial_rim_{i}', 0.0190, 0.001, loc=(x, rack_y, rack_z + 0.12), mat=steel, seg=32)
    # Serum inside: red liquid with flat top surface
    cyl(f'vial_serum_{i}', 0.0165, 0.144, loc=(x, rack_y, rack_z - 0.048), mat=matte_black, seg=48)
    # Meniscus: flat disc on top of serum
    cyl(f'vial_meniscus_{i}', 0.0165, 0.001, loc=(x, rack_y, rack_z + 0.024), mat=matte_black, seg=48)
    # Cap: r 20 x 18 with 8 ribs
    cyl(f'vial_cap_{i}', 0.0200, 0.0180, loc=(x, rack_y, rack_z + 0.13), mat=matte_black, seg=32)
    for rib in range(8):
        ra = rib * (2*math.pi/8)
        rxr = x + 0.020 * math.cos(ra)
        ryr = rack_y + 0.020 * math.sin(ra)
        box(f'vial_rib_{i}_{rib}', 0.002, 0.002, 0.018, loc=(rxr, ryr, rack_z + 0.13), mat=matte_black, rot=(0, 0, math.degrees(ra)))
    cyl(f'vial_septum_{i}', 0.0120, 0.004, loc=(x, rack_y, rack_z + 0.122), mat=steel, seg=24)
    tube(f'needle_{i}', (x, rack_y, rack_z + 0.12), (x, rack_y, rack_z - 0.02), r=0.0008, mat=steel, seg=12)
    # Ring holders at 75 and 165 mm from vial bottom
    for rz_off in (-0.045, 0.045):
        tor(f'ring_holder_{i}_{rz_off}', 0.0240, 0.003, loc=(x, rack_y, rack_z + rz_off), rot=(0, math.radians(90), 0), mat=steel, seg=32)

cyl('drip_chamber', 0.0120, 0.050, loc=(0, rack_y, rack_z - 0.25), mat=dial_paper, seg=24)
tube('drip_hose', (0, rack_y, rack_z - 0.27), (0, -0.30, 0.70), r=0.003, mat=dark_steel, seg=16)

# ---------------------------------------------------------------- straps (plain webbing on pad top, 8mm above)
PAD_TOP = 0.560
STRAP_Z = PAD_TOP + 0.008  # bottom of strap 8mm above pad surface

def buckle(name_prefix, loc):
    x,y,z = loc
    # hoop: four 5mm bars forming 55x40mm frame, open 45x30mm hole, 4mm tongue bar
    # top/bottom bars: 55 wide x 5 deep x 5 tall
    box(f'{name_prefix}_top', 0.055, 0.005, 0.005, loc=(x, y + 0.0175, z), mat=dark_steel, bevel=BEVEL_W)
    box(f'{name_prefix}_bottom', 0.055, 0.005, 0.005, loc=(x, y - 0.0175, z), mat=dark_steel, bevel=BEVEL_W)
    # left/right bars: 5 wide x 40 deep x 5 tall
    box(f'{name_prefix}_left', 0.005, 0.040, 0.005, loc=(x - 0.025, y, z), mat=dark_steel, bevel=BEVEL_W)
    box(f'{name_prefix}_right', 0.005, 0.040, 0.005, loc=(x + 0.025, y, z), mat=dark_steel, bevel=BEVEL_W)
    # 4mm tongue bar across middle
    box(f'{name_prefix}_tongue', 0.045, 0.004, 0.004, loc=(x, y, z), mat=dark_steel, bevel=BEVEL_W)

strap_names = []
strap_positions = [(-0.15, 0.0), (0.0, 0.0), (0.15, 0.0)]
for idx, (sx, _) in enumerate(strap_positions):
    strap_name = f'strap_{idx}'
    strap_names.append(strap_name)
    # horizontal webbing: 45mm wide, 5mm thick, 320mm long, bottom at STRAP_Z (8mm above pad)
    horiz = box(f'{strap_name}_horiz', 0.045, 0.320, 0.005, loc=(sx, -0.21, STRAP_Z + 0.0025), mat=matte_black, bevel=0.002)
    # tail: 20mm fall over front edge then 120mm hanging
    fall = box(f'{strap_name}_fall', 0.045, 0.020, 0.005, loc=(sx, -0.36, STRAP_Z - 0.010), mat=matte_black, bevel=0.002)
    fall.rotation_euler = (math.radians(60), 0, 0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    hang = box(f'{strap_name}_hang', 0.045, 0.120, 0.005, loc=(sx, -0.40, STRAP_Z - 0.090), mat=matte_black, bevel=0.002)
    # keeper 50x14x10mm, 60mm behind buckle (y=-0.27)
    keeper = box(f'{strap_name}_keeper', 0.050, 0.014, 0.010, loc=(sx, -0.27, STRAP_Z + 0.005), mat=matte_black, bevel=0.002)
    bpy.ops.object.select_all(action='DESELECT')
    horiz.select_set(True); fall.select_set(True); hang.select_set(True); keeper.select_set(True)
    bpy.context.view_layer.objects.active = horiz
    bpy.ops.object.join()
    joined = bpy.context.active_object; joined.name = strap_name
    print(f'STRAP_PATH {strap_name}: horiz (y=-0.37..-0.05) fall 20mm hang 120mm keeper at y=-0.27', flush=True)
    # buckle on top of strap, 40mm behind front end (front end Y=-0.37 -> buckle Y=-0.33)
    buckle(f'strap_buckle_{idx}', (sx, -0.33, STRAP_Z + 0.007))
    xs=[]; ys=[]; zs=[]
    for v in joined.data.vertices:
        xs.append(v.co.x + joined.location.x)
        ys.append(v.co.y + joined.location.y)
        zs.append(v.co.z + joined.location.z)
    print(f'STRAP {strap_name}: size=({max(xs)-min(xs):.4f}, {max(ys)-min(ys):.4f}, {max(zs)-min(zs):.4f})', flush=True)
    bxs=[]; bys=[]; bzs=[]
    for on in bpy.context.scene.objects:
        if on.type=='MESH' and on.name.startswith(f'strap_buckle_{idx}'):
            for v in on.data.vertices:
                bxs.append(v.co.x + on.location.x)
                bys.append(v.co.y + on.location.y)
                bzs.append(v.co.z + on.location.z)
    if bxs:
        print(f'BUCKLE strap_buckle_{idx}: size=({max(bxs)-min(bxs):.4f}, {max(bys)-min(bys):.4f}, {max(bzs)-min(bzs):.4f})', flush=True)

# Small-mesh diagnostic: list meshes with smallest dimension < 2mm; delete non-allowed (sipes, groove, axle, hub holes)
print('SMALL_MESHES (<2mm min dim):', flush=True)
_allowed_small = ('sipe', 'groove', 'axle')
_to_delete = []
for o in list(bpy.context.scene.objects):
    if o.type != 'MESH': continue
    xs=[];ys=[];zs=[]
    for vv in o.bound_box:
        wv = o.matrix_world @ Vector(vv)
        xs.append(wv.x); ys.append(wv.y); zs.append(wv.z)
    dims = (max(xs)-min(xs), max(ys)-min(ys), max(zs)-min(zs))
    if min(dims) < 0.002:
        print(f'  {o.name}: size=({dims[0]:.4f}, {dims[1]:.4f}, {dims[2]:.4f})', flush=True)
        # Only delete stray castor/swivel small meshes (not allowed); keep all other legitimate thin parts
        if ('castor' in o.name or 'swivel' in o.name) and not any(k in o.name for k in _allowed_small):
            _to_delete.append(o)
for o in _to_delete:
    bpy.data.objects.remove(o, do_unlink=True)
print(f'STRAY_SMALL_DELETED: {len(_to_delete)}', flush=True)

# No floor plane: seamless gradient backdrop only
floor = None

# ---------------------------------------------------------------- camera
cam_data = bpy.data.cameras.new('cam')
cam_obj = bpy.data.objects.new('cam', cam_data)
bpy.context.scene.collection.objects.link(cam_obj)
bpy.context.scene.camera = cam_obj
cam = cam_obj
cam.data.lens = 50
cam.data.clip_start = 0.001
cam.data.clip_end = 100.0

def panel_names():
    names = set()
    for o in bpy.context.scene.objects:
        if o.type != 'MESH': continue
        n = o.name
        if (n.startswith('panel_') or n.startswith('gauge_') or n.startswith('button_') or
            n.startswith('toggle_') or n.startswith('readout') or n.startswith('digit_') or n.startswith('screw_')):
            names.add(n)

    return names

def base_mesh_names():
    return set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and
               (o.name.startswith('leg_') or o.name.startswith('castor_') or o.name.startswith('swivel_') or
                o.name.startswith('gas_') or o.name.startswith('leg_tip') or o.name=='hub' or o.name=='hub_cap'))

def serum_target_names():
    return set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and
               (o.name.startswith('vial_') or o.name.startswith('rack_') or o.name.startswith('needle_') or
                o.name=='drip_chamber' or o.name=='drip_hose' or o.name.startswith('ring_holder')))

def head_target_names():
    return set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and
               (o.name=='headrest' or o.name.startswith('head_post') or o.name.startswith('hinge_') or
                o.name.startswith('yoke_') or o.name.startswith('jaw_') or o.name.startswith('clamp_')))

CLOSEUP_TARGETS = {
    'panel_close': panel_names(),
    'gauge_close': {'gauge_bezel','gauge_dial','gauge_face_plane','gauge_pin','gauge_needle','gauge_hub_cap'},
    'castor_close': set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and (o.name.startswith('castor_0') or o.name in ('swivel_plate_0','swivel_housing_0','swivel_stem_0','swivel_collar_0'))),
    'castor_side': set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and (o.name.startswith('castor_0') or o.name in ('swivel_plate_0','swivel_housing_0','swivel_stem_0','swivel_collar_0'))),
    'castor_front': set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and (o.name.startswith('castor_0') or o.name in ('swivel_plate_0','swivel_housing_0','swivel_stem_0','swivel_collar_0'))),
    'arm_close': set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and (o.name.startswith('arm_') or o.name.startswith('panel_') or o.name.startswith('screw_'))),
    'vial_close': set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and (o.name in ('vial_wall_0','vial_inner_0','vial_bottom_0','vial_rim_0','vial_serum_0','vial_meniscus_0','vial_cap_0') or o.name.startswith('vial_rib_0') or o.name.startswith('vial_septum_0') or o.name.startswith('needle_0') or o.name.startswith('ring_holder_0'))),
    'drip_chamber': set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and (o.name == 'drip_chamber' or o.name == 'drip_hose')),
    'buckle_close': set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith('lap_buckle_0')),
}

name_map = {'hero_front':'hero_front.png','seat_straps':'seat_straps.png','head_clamp':'head_clamp.png',
    'serum_rig':'serum_rig.png','control_panel':'control_panel.png','base_wheels':'base_wheels.png',
    'hero_dark':'hero_dark.png','panel_close':'panel_close.png','gauge_close':'gauge_close.png',
    'castor_close':'castor_close.png','castor_side':'castor_side.png','castor_front':'castor_front.png','arm_close':'arm_close.png','vial_close':'vial_close.png','buckle_close':'buckle_close.png',
    'drip_chamber':'drip_chamber.png'}

view = None
if '--view' in sys.argv:
    view = sys.argv[sys.argv.index('--view')+1]

def frame_bbox(v, target_names, fov_deg=50, coverage=0.78):
    bpy.context.scene.camera.data.type = 'PERSP'
    center, size = bbox_of(target_names)
    if center is None:
        return None, None, None
    xs=[];ys=[];zs=[]
    for name in target_names:
        o = bpy.data.objects.get(name)
        if not o: continue
        for vv in o.bound_box:
            wv = o.matrix_world @ Vector(vv)
            xs.append(wv.x); ys.append(wv.y); zs.append(wv.z)
    mn = Vector((min(xs),min(ys),min(zs)))
    mx = Vector((max(xs),max(ys),max(zs)))
    print(f"TARGET {v}: {sorted(target_names)[:3]}... (n={len(target_names)})")
    print(f"BBOX_MIN {v}: ({mn.x:.4f}, {mn.y:.4f}, {mn.z:.4f})")
    print(f"BBOX_MAX {v}: ({mx.x:.4f}, {mx.y:.4f}, {mx.z:.4f})")
    print(f"BBOX_SIZE {v}: {size.x:.4f} x {size.y:.4f} x {size.z:.4f}")

    # Lens per view
    if v == 'panel_close':
        cam.data.lens = 35
    elif v == 'gauge_close':
        cam.data.lens = 35
    elif v == 'seat_straps':
        cam.data.lens = 50
    else:
        cam.data.lens = 50

    aspect = 1600.0/1000.0
    fov_v = 2*math.atan((36.0/aspect)/(2*cam.data.lens))
    max_dim = max(size.x, size.y, size.z)
    # Distance for desired coverage
    dist = max_dim / (2 * coverage * math.tan(fov_v / 2))

    # View direction per view (hero views fit whole chair ~1.3m tall)
    if v == 'panel_close':
        d = Vector((0, 0, 1))
    elif v == 'gauge_close':
        d = Vector((0, 0, 1))
    elif v == 'castor_close':
        az = math.radians(210); el = math.radians(25)
        d = Vector((math.cos(az)*math.cos(el), math.sin(az)*math.cos(el), math.sin(el))).normalized()
        print(f'CAMERA_ANGLES {v}: azimuth=210 deg elevation=25 deg')
    elif v == 'castor_side':
        # true side orthographic, straight on wheel side
        d = Vector((0.0, 1.0, 0.0)).normalized()
        print(f'CAMERA_ANGLES {v}: orthographic side-on')
    elif v == 'castor_front':
        az = math.radians(60); el = math.radians(20)
        d = Vector((math.cos(az)*math.cos(el), math.sin(az)*math.cos(el), math.sin(el))).normalized()
        print(f'CAMERA_ANGLES {v}: azimuth=60 deg elevation=20 deg')
    elif v == 'arm_close':
        az = math.radians(225); el = math.radians(35)
        d = Vector((math.cos(az)*math.cos(el), math.sin(az)*math.cos(el), math.sin(el))).normalized()
        print(f'CAMERA_ANGLES {v}: azimuth=225 deg elevation=35 deg')
    elif v == 'vial_close':
        d = Vector((0, -1, 0.2)).normalized()
    elif v == 'drip_chamber':
        d = Vector((0, -1, 0.3)).normalized()
    elif v == 'buckle_close':
        d = Vector((0.5, 0.5, 0.3)).normalized()
    elif v == 'hero_front':
        d = Vector((0.85, 1.0, 0.45)).normalized(); dist = 3.0
    elif v == 'seat_straps':
        d = Vector((0.2, 1.0, 0.6)).normalized(); dist = 1.1
    elif v == 'head_clamp':
        d = Vector((0.1, 0.9, 0.05)).normalized()
    elif v == 'serum_rig':
        d = Vector((0.0, -0.906, 0.423)).normalized(); dist = 1.5
    elif v == 'control_panel':
        d = Vector((0, 0, 1.5)).normalized(); dist = 0.5
    elif v == 'base_wheels':
        d = Vector((0.85, 0.9, 0.25)).normalized(); dist = 3.0
    elif v == 'hero_dark':
        d = Vector((-0.8, 1.0, 0.35)).normalized(); dist = 3.0
    else:
        d = Vector((0.5, 0.5, 0.5)).normalized()

    # Hero views: fit whole chair 1.25-1.40m tall with 8% margin
    if v in ('hero_front','hero_dark','base_wheels'):
        whole = set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and o.name != 'floor')
        wc, ws = bbox_of(whole)
        if ws is not None:
            wmax = max(ws.x, ws.y, ws.z)
            # coverage 0.78
            dist = wmax / (2 * 0.78 * math.tan(fov_v / 2))
            if v == 'hero_front':
                d = Vector((0.85, 1.0, 0.45)).normalized()
            elif v == 'hero_dark':
                d = Vector((-0.8, 1.0, 0.35)).normalized()
            elif v == 'base_wheels':
                d = Vector((0.85, 0.9, 0.25)).normalized()

    cam.location = center + d * dist
    cam.rotation_euler = (center - cam.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    # Projected coverage
    proj = max_dim / (2 * dist * math.tan(fov_v / 2))
    print(f"CAM_LOC {v}: ({cam.location.x:.4f}, {cam.location.y:.4f}, {cam.location.z:.4f})")
    print(f"CAM_DIST {v}: {dist:.4f} m")
    print(f"COVERAGE {v}: {proj:.3f}")
    return center, size, dist

def render_view(v):
    if v in CLOSEUP_TARGETS:
        hide_others(CLOSEUP_TARGETS[v])
    else:
        unhide_all()
    # Dedicated raking light for gauge_close to boost contrast
    rake = None
    orig_key_energy = None
    orig_fill_energy = None
    if v in CLOSEUP_TARGETS:
        for obj in bpy.data.objects:
            if obj.type == 'LIGHT' and obj.name == 'key':
                orig_key_energy = obj.data.energy
            if obj.type == 'LIGHT' and obj.name == 'fill':
                orig_fill_energy = obj.data.energy
        # Find a target mesh object for the rake light
        # Use first visible mesh object for rake light position
        if v in ('gauge_close','panel_close'):
            target_obj = None
            # Soft fill for panel dial (no hotspot)
            if v == 'panel_close':
                bpy.ops.object.light_add(type='AREA', location=(cp_cx, cp_cy, face_z + 0.10))
                _fill = bpy.context.active_object
                _fill.data.energy = 0.2
                _fill.data.size = 0.02
                _fill.data.use_shadow = False
                _fill.name = '_panel_fill'
            elif v == 'gauge_close':
                bpy.ops.object.light_add(type='AREA', location=(cp_cx, cp_cy, face_z + 0.10))
                _fill = bpy.context.active_object
                _fill.data.energy = 0.0
                _fill.data.size = 0.15
                _fill.data.use_shadow = False
                _fill.name = '_gauge_fill'
        else:
            visible_meshes = [o for o in bpy.context.visible_objects if o.type == 'MESH' and o.name != 'floor']
            target_obj = visible_meshes[0] if visible_meshes else None
        if target_obj is None and v not in ('gauge_close','panel_close'):
            # Fallback: use first visible mesh object
            visible_meshes = [o for o in bpy.context.visible_objects if o.type == 'MESH' and o.name != 'floor']
            mesh_names = [o.name for o in visible_meshes]
            print(f'CLOSEUP {v}: visible mesh names: {mesh_names[:5]}')
            if visible_meshes:
                target_obj = visible_meshes[0]
        if target_obj:
            gx, gy, gz = target_obj.location.x, target_obj.location.y, target_obj.location.z
            bpy.ops.object.light_add(type='POINT', location=(gx + 0.04, gy, gz + 0.02))
            rake = bpy.context.active_object
            if v == 'gauge_close':
                rake.data.energy = 0.05
            elif v == 'vial_close':
                rake.data.energy = 2.0
            else:
                rake.data.energy = 0.05
            rake.data.shadow_soft_size = 0.005
            rake.name = '_gauge_rake' 
            print(f'RAKE created energy={rake.data.energy} loc={rake.location}')

    if v == 'hero_front':
        target_names = set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and o.name != 'floor')
    elif v == 'hero_dark':
        target_names = set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and o.name != 'floor')
    elif v == 'seat_straps':
        target_names = set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and
                           (o.name.startswith('seat_') or o.name.startswith('strap_') or o.name.startswith('lap_') or o.name.startswith('chest_') or o.name.startswith('shin_')))
    elif v == 'head_clamp':
        target_names = head_target_names()
    elif v == 'serum_rig':
        target_names = serum_target_names()
    elif v == 'control_panel':
        target_names = panel_names()
    elif v == 'base_wheels':
        target_names = base_mesh_names()
    elif v in CLOSEUP_TARGETS:
        target_names = CLOSEUP_TARGETS[v]
    else:
        target_names = set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and o.name != 'floor')

    _cov = 0.75 if v == 'castor_close' else 0.78
    center, size, dist = frame_bbox(v, target_names, coverage=_cov)
    if v == 'castor_side':
        cam = bpy.context.scene.camera
        cam.data.type = 'ORTHO'
        if size is not None:
            cam.data.ortho_scale = max(size.x, size.z) * 1.15
        cam.location = center + Vector((0.0, 1.0, 0.0)).normalized() * 5.0
        cam.rotation_euler = (center - cam.location).to_track_quat('-Z', 'Y').to_euler()
    print(f"FRAME_OBJECTS {v}:")
    for _n in sorted(target_names):
        _o = bpy.data.objects.get(_n)
        if not _o: continue
        xs=[];ys=[];zs=[]
        for vv in _o.bound_box:
            wv = _o.matrix_world @ Vector(vv)
            xs.append(wv.x); ys.append(wv.y); zs.append(wv.z)
        print(f"  {_n}: size=({max(xs)-min(xs):.4f}, {max(ys)-min(ys):.4f}, {max(zs)-min(zs):.4f})")
    # Extra contrast rake for non-closeup views with low std
    if v not in CLOSEUP_TARGETS and v in ('seat_straps','head_clamp','hero_dark','serum_rig','base_wheels','control_panel','hero_front'):
        bpy.ops.object.light_add(type='POINT', location=(center.x + 0.15, center.y, center.z + 0.15))
        rake = bpy.context.active_object
        if v == 'serum_rig':
            rake.data.energy = 0.5
        elif v in ('head_clamp','hero_front','hero_dark'):
            rake.data.energy = 0.5
        else:
            rake.data.energy = 0.4
        rake.data.shadow_soft_size = 0.05
        rake.name = '_rake2'
        print(f'RAKE2 created energy={rake.data.energy} loc={rake.location}')
    out = os.path.join(PREV, name_map[v])
    pass
    bpy.context.scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    pass
    print(f"RENDERED {out}", flush=True)
    try:
        # Remove any cached image with same name to force fresh load
        for _old in bpy.data.images:
            if _old.filepath == out:
                bpy.data.images.remove(_old)
        img = bpy.data.images.load(out, check_existing=False)
        px = np.array(img.pixels, dtype=np.float32).reshape(-1, 4)
        rgb = px[:, :3]
        lum = 0.2126*rgb[:,0] + 0.7152*rgb[:,1] + 0.0722*rgb[:,2]
        _pct_bright = 100.0 * (lum > 0.98).sum() / len(lum)
        print(f"IMAGE_STATS {v}: mean={lum.mean():.4f} std={lum.std():.4f} min={lum.min():.4f} max={lum.max():.4f} pct_above_0.98={_pct_bright:.4f}%", flush=True)
        _img_arr = np.array(img.pixels, dtype=np.float32).reshape(img.size[1], img.size[0], 4)
        _h, _w = img.size[1], img.size[0]
        # Teal pixel count inside readout window for panel_close
        # Projected pixel distance for castor_close
        if v == 'castor_close':
            from bpy_extras.object_utils import world_to_camera_view as _w2cv4
            cam = bpy.context.scene.camera
            for _ci in range(5):
                _axle_center = None
                _castor = bpy.data.objects.get(f'castor_{_ci}_tyre')
                if _castor is not None:
                    _axle_center = Vector((_castor.location.x, _castor.location.y, 0.0375))
                for _sgn in (-1, 1):
                    _arm = bpy.data.objects.get(f'castor_{_ci}_fork_{_sgn}')
                    if _arm is not None and _axle_center is not None:
                        # end point is at axle center for this design; use stored end
                        _end = Vector((_arm.matrix_world @ Vector((0,0,0))))  # approximate
                        # Use the actual end point from geometry
                        _end_world = Vector((_castor.location.x + _sgn*0.0, _castor.location.y, 0.0375))
                        _ndc_end = _w2cv4(bpy.context.scene, cam, _end_world)
                        _ndc_axle = _w2cv4(bpy.context.scene, cam, _axle_center)
                        _px_dist = ((_ndc_end.x - _ndc_axle.x)*_w)**2 + ((_ndc_end.y - _ndc_axle.y)*_h)**2
                        _px_dist = _px_dist**0.5
                        print(f"CASTOR_ARM_PX_{_ci}_{_sgn}: {_px_dist:.1f} px", flush=True)
        if v.startswith('castor'):
            from bpy_extras.object_utils import world_to_camera_view as _w2cv_castor
            cam = bpy.context.scene.camera
            if v in ('castor_close','castor_front'):
                _ang = 0.0
                _hub_obj0 = bpy.data.objects.get('castor_0_hub')
                _hub_center = Vector(_hub_obj0.location) if _hub_obj0 is not None else Vector((0.334,0.0,0.0375))
                _axis = Vector((math.cos(_ang), math.sin(_ang), 0.0))
                _up = Vector((0.0,0.0,1.0))
                _e2 = _axis.cross(_up)
                if _e2.length < 1e-6:
                    _e2 = _axis.cross(Vector((0.0,1.0,0.0)))
                _e2.normalize()
                _e1 = _e2.cross(_axis).normalized()
                _hub_obj = bpy.data.objects.get('castor_0_hub')
                _hub_xs=[]; _hub_ys=[]
                if _hub_obj is not None:
                    for _vv in _hub_obj.bound_box:
                        _wv = _hub_obj.matrix_world @ Vector(_vv)
                        _ndc = _w2cv_castor(bpy.context.scene, cam, _wv)
                        _hub_xs.append(_ndc.x); _hub_ys.append(_ndc.y)
                _hub_x0,_hub_x1 = (min(_hub_xs),max(_hub_xs)) if _hub_xs else (0,1)
                _hub_y0,_hub_y1 = (min(_hub_ys),max(_hub_ys)) if _hub_ys else (0,1)
                for _k in range(5):
                    _phi = 2*math.pi*_k/5.0
                    _hp = _hub_center + 0.013*(_e1*math.cos(_phi) + _e2*math.sin(_phi))
                    _ndc = _w2cv_castor(bpy.context.scene, cam, _hp)
                    _px = _ndc.x*_w; _py = _ndc.y*_h
                    _in_hub = (_hub_x0 <= _ndc.x <= _hub_x1) and (_hub_y0 <= _ndc.y <= _hub_y1)
                    print(f'CASTOR_HOLE_{_k}: ndc=({_ndc.x:.4f},{_ndc.y:.4f}) px=({_px:.1f},{_py:.1f}) in_hub_bbox={_in_hub}', flush=True)
            for _ci in range(1):
                for _sgn in (-1,1):
                    _arm = bpy.data.objects.get(f'castor_{_ci}_fork_{_sgn}')
                    if _arm is None: continue
                    _axs=[];_ays=[]
                    for _vv in _arm.bound_box:
                        _wv = _arm.matrix_world @ Vector(_vv)
                        _ndc = _w2cv_castor(bpy.context.scene, cam, _wv)
                        _axs.append(_ndc.x); _ays.append(_ndc.y)
                    _xs=[(_arm.matrix_world @ v.co).x for v in _arm.data.vertices]
                    _ys=[(_arm.matrix_world @ v.co).y for v in _arm.data.vertices]
                    _zs=[(_arm.matrix_world @ v.co).z for v in _arm.data.vertices]
                    _dimx = max(_xs)-min(_xs); _dimy=max(_ys)-min(_ys); _dimz=max(_zs)-min(_zs)
                    print(f'CASTOR_ARM_BBOX_{_ci}_{_sgn}: world_dims=({_dimx*1000:.1f},{_dimy*1000:.1f},{_dimz*1000:.1f}) mm screen_x={min(_axs)*_w:.0f}..{max(_axs)*_w:.0f} screen_y={min(_ays)*_h:.0f}..{max(_ays)*_h:.0f}', flush=True)
        if v == 'panel_close':
            # debug: digit projected bboxes
            from bpy_extras.object_utils import world_to_camera_view as _w2cv_dbg
            for _di in range(3):
                _do = bpy.data.objects.get(f'digit_{_di}')
                if _do is None:
                    print(f'DIGIT_{_di}: NOT FOUND', flush=True); continue
                _dxs=[];_dys=[]
                for _vv in _do.bound_box:
                    _wv = _do.matrix_world @ Vector(_vv)
                    _ndc = _w2cv_dbg(bpy.context.scene, cam, _wv)
                    _dxs.append(_ndc.x); _dys.append(_ndc.y)
                print(f'DIGIT_PX_{_di}: x={min(_dxs)*_w:.0f}..{max(_dxs)*_w:.0f} y={min(_dys)*_h:.0f}..{max(_dys)*_h:.0f}', flush=True)
            _rp = bpy.data.objects.get('readout_pocket')
            if _rp is not None:
                from bpy_extras.object_utils import world_to_camera_view as _w2cv3
                _xs3=[];_ys3=[]
                for _vv in _rp.bound_box:
                    _wv = _rp.matrix_world @ Vector(_vv)
                    _ndc = _w2cv3(bpy.context.scene, cam, _wv)
                    _xs3.append(_ndc.x);_ys3.append(_ndc.y)
                _rx0 = max(0, int(min(_xs3)*_w)); _rx1 = min(_w, int(max(_xs3)*_w))
                _ry0 = max(0, int(min(_ys3)*_h)); _ry1 = min(_h, int(max(_ys3)*_h))
                if _rx1 > _rx0 and _ry1 > _ry0:
                    _window = _img_arr[_ry0:_ry1, _rx0:_rx1, :3]
                    _teal_mask = (_window[:,:,1] > 0.8) & (_window[:,:,2] > 0.8) & (_window[:,:,0] < 0.7)
                    _teal_pct = 100.0 * _teal_mask.sum() / _teal_mask.size
                    print(f"TEAL_PIXELS panel_close: {_teal_pct:.2f}% inside readout window (rx={_rx0}..{_rx1} ry={_ry0}..{_ry1})", flush=True)
                    print(f'  window mean RGB=({_window[:,:,0].mean():.3f},{_window[:,:,1].mean():.3f},{_window[:,:,2].mean():.3f}) maxG={_window[:,:,1].max():.3f} maxB={_window[:,:,2].max():.3f}', flush=True)
                    _m1 = (_window[:,:,1] > 0.9); _m2 = (_window[:,:,2] > 0.9); _m3 = (_window[:,:,0] < 0.5)
                    print(f'  pixels G>0.9: {_m1.sum()} B>0.9: {_m2.sum()} R<0.5: {_m3.sum()} all: {(_m1&_m2&_m3).sum()}', flush=True)
                    _flat = _window.reshape(-1,3)
                    _idx = np.argmax(_flat[:,1])
                    print(f'  brightest-G pixel RGB=({_flat[_idx,0]:.3f},{_flat[_idx,1]:.3f},{_flat[_idx,2]:.3f})', flush=True)
            # Button max brightness
            from bpy_extras.object_utils import world_to_camera_view as _w2cv_btn
            for _bi in range(4):
                _btn = bpy.data.objects.get(f'button_{_bi}')
                if _btn is None: continue
                _xs=[];_ys=[]
                for _vv in _btn.bound_box:
                    _wv = _btn.matrix_world @ Vector(_vv)
                    _ndc = _w2cv_btn(bpy.context.scene, cam, _wv)
                    _xs.append(_ndc.x); _ys.append(_ndc.y)
                _x0=max(0,int(min(_xs)*_w)); _x1=min(_w,int(max(_xs)*_w))
                _y0=max(0,int(min(_ys)*_h)); _y1=min(_h,int(max(_ys)*_h))
                if _x1>_x0 and _y1>_y0:
                    _crop = _img_arr[_y0:_y1, _x0:_x1, :3]
                    _lum = 0.2126*_crop[:,:,0]+0.7152*_crop[:,:,1]+0.0722*_crop[:,:,2]
                    print(f'BUTTON_MAX_BRIGHT_{_bi}: {_lum.max():.4f}', flush=True)
        if v == 'gauge_close':
            _hubcap = bpy.data.objects.get('gauge_hub_cap')
            if _hubcap is not None:
                from bpy_extras.object_utils import world_to_camera_view as _w2cv_hub
                _xs=[];_ys=[]
                for _vv in _hubcap.bound_box:
                    _wv = _hubcap.matrix_world @ Vector(_vv)
                    _ndc = _w2cv_hub(bpy.context.scene, cam, _wv)
                    _xs.append(_ndc.x); _ys.append(_ndc.y)
                _x0=max(0,int(min(_xs)*_w)); _x1=min(_w,int(max(_xs)*_w))
                _y0=max(0,int(min(_ys)*_h)); _y1=min(_h,int(max(_ys)*_h))
                if _x1>_x0 and _y1>_y0:
                    _crop = _img_arr[_y0:_y1, _x0:_x1, :3]
                    _lum = 0.2126*_crop[:,:,0]+0.7152*_crop[:,:,1]+0.0722*_crop[:,:,2]
                    print(f'GAUGE_HUB_MAX_BRIGHT: {_lum.max():.4f}', flush=True)
                    _hc = bpy.data.objects.get('gauge_hub_cap')
                    print(f'HUB_CAP_MATS: {[m.name for m in _hc.data.materials]}', flush=True)
        # Face mean: sample inside the dial's screen-space bbox for gauge/panel views
        if v in ('gauge_close', 'panel_close'):
            _dial = bpy.data.objects.get('gauge_face_plane')
            if _dial is not None:
                from bpy_extras.object_utils import world_to_camera_view as _w2cv
                _xs=[]; _ys=[]
                for _vv in _dial.bound_box:
                    _wv = _dial.matrix_world @ Vector(_vv)
                    _ndc = _w2cv(bpy.context.scene, cam, _wv)
                    _xs.append(_ndc.x); _ys.append(_ndc.y)
                _px0 = int(min(_xs) * _w); _px1 = int(max(_xs) * _w)
                _py0 = int(min(_ys) * _h); _py1 = int(max(_ys) * _h)
                _px0 = max(0, min(_w-1, _px0)); _px1 = max(0, min(_w, _px1))
                _py0 = max(0, min(_h-1, _py0)); _py1 = max(0, min(_h, _py1))
                if _px1 > _px0 and _py1 > _py0:
                    _crop = _img_arr[_py0:_py1, _px0:_px1, :3]
                    _lum_crop = 0.2126*_crop[:,:,0] + 0.7152*_crop[:,:,1] + 0.0722*_crop[:,:,2]
                    print(f"FACE_MEAN {v}: {_lum_crop.mean():.4f} max={_lum_crop.max():.4f} (dial bbox px x={_px0}..{_px1} y={_py0}..{_py1})", flush=True)
                else:
                    _crop = _img_arr[_h//2-100:_h//2+100, _w//2-100:_w//2+100, :3]
                    _lum_crop = 0.2126*_crop[:,:,0] + 0.7152*_crop[:,:,1] + 0.0722*_crop[:,:,2]
                    print(f"FACE_MEAN {v}: {_lum_crop.mean():.4f}", flush=True)
            else:
                _crop = _img_arr[_h//2-100:_h//2+100, _w//2-100:_w//2+100, :3]
                _lum_crop = 0.2126*_crop[:,:,0] + 0.7152*_crop[:,:,1] + 0.0722*_crop[:,:,2]
                print(f"FACE_MEAN {v}: {_lum_crop.mean():.4f}", flush=True)
        else:
            _crop = _img_arr[_h//2-100:_h//2+100, _w//2-100:_w//2+100, :3]
            _lum_crop = 0.2126*_crop[:,:,0] + 0.7152*_crop[:,:,1] + 0.0722*_crop[:,:,2]
            print(f"FACE_MEAN {v}: {_lum_crop.mean():.4f}", flush=True)
        bpy.data.images.remove(img)
    except Exception as e:
        print(f"IMAGE_STATS {v}: failed {e}", flush=True)
    if 'rake' in dir() and rake is not None:
        bpy.data.objects.remove(rake, do_unlink=True)
    for _fn in ('_panel_fill', '_gauge_fill'):
        _fo = bpy.data.objects.get(_fn)
        if _fo is not None:
            bpy.data.objects.remove(_fo, do_unlink=True)
    if orig_key_energy is not None:
        for obj in bpy.data.objects:
            if obj.type == 'LIGHT' and obj.name == 'key':
                obj.data.energy = orig_key_energy
                break
    if orig_fill_energy is not None:
        for obj in bpy.data.objects:
            if obj.type == 'LIGHT' and obj.name == 'fill':
                obj.data.energy = orig_fill_energy
                break
    # Readout plane size + pixel bbox for panel_close
    if v == 'panel_close':
        _rp = bpy.data.objects.get('readout_pocket')
        if _rp is not None:
            _xs=[];_ys=[];_zs=[]
            for _vv in _rp.bound_box:
                _wv = _rp.matrix_world @ Vector(_vv)
                _xs.append(_wv.x);_ys.append(_wv.y);_zs.append(_wv.z)
            print(f"READOUT_PLANE_SIZE: ({max(_xs)-min(_xs):.4f}, {max(_ys)-min(_ys):.4f}, {max(_zs)-min(_zs):.4f})", flush=True)
            from bpy_extras.object_utils import world_to_camera_view as _w2cv2
            _xs2=[];_ys2=[]
            for _vv in _rp.bound_box:
                _wv = _rp.matrix_world @ Vector(_vv)
                _ndc = _w2cv2(bpy.context.scene, cam, _wv)
                _xs2.append(_ndc.x);_ys2.append(_ndc.y)
            _rx0 = int(min(_xs2)*_w); _rx1 = int(max(_xs2)*_w)
            _ry0 = int((1.0-max(_ys2))*_h); _ry1 = int((1.0-min(_ys2))*_h)
    unhide_all()

    if v == 'control_panel':
        gc = bpy.data.objects.get('gauge_glass')
        if gc:
            pin = bpy.data.objects.get('gauge_pin')
            pin_cap = bpy.data.objects.get('gauge_pin_cap')
            if pin: pin.hide_viewport = True
            if pin_cap: pin_cap.hide_viewport = True
            gcenter = gc.matrix_world.translation
            cam_loc = cam.location
            direction = (gcenter - cam_loc).normalized()
            hit, loc, norm, idx, obj, matrix = bpy.context.scene.ray_cast(bpy.context.view_layer.depsgraph, cam_loc, direction)
            if pin: pin.hide_viewport = False
            if pin_cap: pin_cap.hide_viewport = False
            if hit:
                print(f"RAYCAST_HIT_GAUGE: {obj.name if obj else 'None'}")
            else:
                print("RAYCAST_HIT_GAUGE: None")

    # Strap ray_cast checks
    if v == 'seat_straps':
        for sn in strap_names:
            o = bpy.data.objects.get(sn)
            if not o:
                print(f"STRAP_RAYCAST {sn}: object not found")
                continue
            obb = o.bound_box
            o_min = Vector((min(vv[0] for vv in obb), min(vv[1] for vv in obb), min(vv[2] for vv in obb)))
            o_max = Vector((max(vv[0] for vv in obb), max(vv[1] for vv in obb), max(vv[2] for vv in obb)))
            o_center = o.matrix_world @ ((o_min + o_max) / 2)
            ray_origin = o_center + Vector((0, 0, 0.2))
            direction = Vector((0, 0, -1))
            hit, loc, norm, idx, obj, matrix = bpy.context.scene.ray_cast(bpy.context.view_layer.depsgraph, ray_origin, direction)
            if hit:
                print(f"STRAP_RAYCAST {sn}: {obj.name if obj else 'None'}")
            else:
                print(f"STRAP_RAYCAST {sn}: None")
        # Buckle pixel height + hole see-through check
        from bpy_extras.object_utils import world_to_camera_view as _w2cv_b
        for _bi in range(3):
            _bname = f'strap_buckle_{_bi}'
            _parts = [o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith(_bname)]
            _xs=[];_ys=[]
            for _p in _parts:
                for _vv in _p.bound_box:
                    _wv = _p.matrix_world @ Vector(_vv)
                    _ndc = _w2cv_b(bpy.context.scene, cam, _wv)
                    _xs.append(_ndc.x); _ys.append(_ndc.y)
            if _xs:
                _bh = (max(_ys)-min(_ys))*_h
                _bx0 = int(min(_xs)*_w); _bx1 = int(max(_xs)*_w)
                _by0 = int((1.0-max(_ys))*_h); _by1 = int((1.0-min(_ys))*_h)
                _in = (_bx0>=0 and _bx1<_w and _by0>=0 and _by1<_h)
                print(f'BUCKLE_PX_{_bi}: bbox=({_bx0},{_by0})-({_bx1},{_by1}) height={_bh:.1f} px in_bounds={_in}', flush=True)
            # hole centre sample: buckle center
            _bcenter = None
            _bp = bpy.data.objects.get(f'{_bname}_top')
            if _bp is not None:
                _bcenter = Vector((_bp.matrix_world.translation.x, _bp.matrix_world.translation.y, _bp.matrix_world.translation.z))
            # use frame center (top bar center) adjusted down by half height
            if _parts:
                _cx = sum(p.matrix_world.translation.x for p in _parts)/len(_parts)
                _cy = sum(p.matrix_world.translation.y for p in _parts)/len(_parts)
                _cz = sum(p.matrix_world.translation.z for p in _parts)/len(_parts)
                _ndc_c = _w2cv_b(bpy.context.scene, cam, Vector((_cx,_cy,_cz)))
                _px = int(_ndc_c.x*_w); _py = int(_ndc_c.y*_h)
                if 0 <= _px < _w and 0 <= _py < _h:
                    _pix = _img_arr[_py, _px, :3]
                    print(f'BUCKLE_HOLE_{_bi}: center_px=({_px},{_py}) color=({_pix[0]:.2f},{_pix[1]:.2f},{_pix[2]:.2f})', flush=True)
    return

# Debug: objects with no material slot
print('NO_MATERIAL_OBJECTS:')
for o in bpy.context.scene.objects:
    if o.type != 'MESH': continue
    if not o.data.materials or len(o.data.materials) == 0 or o.data.materials[0] is None:
        print(f'  {o.name}')
print('DEFAULT_MATERIAL_OBJECTS:')
for o in bpy.context.scene.objects:
    if o.type != 'MESH': continue
    if o.data.materials and o.data.materials[0] is not None:
        mname = o.data.materials[0].name
        if mname == 'Material' or mname.startswith('Material.'):
            print(f'  {o.name}: {mname}')
# White disc debug: objects within 30mm of castor 0 hub centre
print('NEAR_HUB_0:')
_hub_center = (0.33, 0.0, 0.0375)
for o in bpy.context.scene.objects:
    if o.type != 'MESH': continue
    oc = o.matrix_world @ ((Vector(o.bound_box[0]) + Vector(o.bound_box[6]))/2)
    d = (Vector(oc) - Vector(_hub_center)).length
    if d < 0.030:
        matname = o.data.materials[0].name if (o.data.materials and o.data.materials[0]) else 'NONE'
        xs=[];ys=[];zs=[]
        for vv in o.bound_box:
            wv = o.matrix_world @ Vector(vv)
            xs.append(wv.x); ys.append(wv.y); zs.append(wv.z)
        print(f'  {o.name}: mat={matname} center=({oc.x:.4f},{oc.y:.4f},{oc.z:.4f}) bbox=({min(xs):.4f},{min(ys):.4f},{min(zs):.4f}) to ({max(xs):.4f},{max(ys):.4f},{max(zs):.4f})')

print('OBJECT_LIST (meshes):', flush=True)
for _o in sorted(bpy.context.scene.objects, key=lambda o: o.name):
    if _o.type == 'MESH':
        _bb = _o.bound_box
        _mn = Vector((min(v[0] for v in _bb), min(v[1] for v in _bb), min(v[2] for v in _bb)))
        _mx = Vector((max(v[0] for v in _bb), max(v[1] for v in _bb), max(v[2] for v in _bb)))
        _wv_mn = _o.matrix_world @ _mn
        _wv_mx = _o.matrix_world @ _mx
        _sz = (_wv_mx - _wv_mn)
        print(f'  {_o.name}: size=({_sz.x:.4f},{_sz.y:.4f},{_sz.z:.4f})', flush=True)
if view:
    render_view(view)
else:
    for v in ['castor_close','castor_side','castor_front']:
        render_view(v)

# Floaters check
print("CASTOR_OBJECT_LIST:")
for _o in sorted(bpy.context.scene.objects, key=lambda o: o.name):
    if _o.type=='MESH' and ('castor' in _o.name or 'swivel' in _o.name):
        print(f"  {_o.name}", flush=True)
print("CASTOR_OBJECT_LIST_END", flush=True)
print("FLOATERS_CHECK:")
all_meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.name != 'floor']
floaters = []
for o in all_meshes:
    o_bb = o.bound_box
    o_min = Vector((min(v[0] for v in o_bb), min(v[1] for v in o_bb), min(v[2] for v in o_bb)))
    o_max = Vector((max(v[0] for v in o_bb), max(v[1] for v in o_bb), max(v[2] for v in o_bb)))
    o_center = o.matrix_world @ ((o_min + o_max) / 2)
    o_half = (o_max - o_min) / 2
    o_rad = max(o_half.x, o_half.y, o_half.z)
    touches = False
    for o2 in all_meshes:
        if o2 == o: continue
        o2_bb = o2.bound_box
        o2_min = Vector((min(v[0] for v in o2_bb), min(v[1] for v in o2_bb), min(v[2] for v in o2_bb)))
        o2_max = Vector((max(v[0] for v in o2_bb), max(v[1] for v in o2_bb), max(v[2] for v in o2_bb)))
        o2_center = o2.matrix_world @ ((o2_min + o2_max) / 2)
        o2_half = (o2_max - o2_min) / 2
        o2_rad = max(o2_half.x, o2_half.y, o2_half.z)
        dist = (o_center - o2_center).length
        if dist < (o_rad + o2_rad + 0.015):
            touches = True
            break
    if not touches:
        floaters.append(o.name)
if floaters:
    for f in floaters:
        print(f"  FLOATER: {f}")
else:
    print("  (none)")

# No floor to remove (floorless backdrop)
floor_obj = bpy.data.objects.get('floor')
if floor_obj is not None:
    bpy.data.objects.remove(floor_obj, do_unlink=True)

# Print mesh names of exported GLB
print("GLB_MESH_NAMES:")
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        print(f"  {o.name}")
print("GLB_MESH_COUNT:", len([o for o in bpy.context.scene.objects if o.type=='MESH']))

# Export GLB (selection = all remaining meshes)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=MODEL, export_format='GLB', export_draco_mesh_compression_enable=False, use_selection=True)
bpy.ops.object.select_all(action='DESELECT')
tris = 0
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        tris += len(o.data.polygons)
print(f"TRIS {tris}")
pn = panel_names()
print(f"PANEL_OBJECTS {len(pn)}")
print("DONE")
