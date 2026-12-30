import bpy, os, math, sys
import numpy as np
from mathutils import Vector

ROOT = "/workspace/chats/f810ccacde4a924bdf2ebef6"
PREV = os.path.join(ROOT, "assets", "previews", "part-1")
MODEL = os.path.join(ROOT, "assets", "models", "part-1", "p1-02-operative-kit.glb")
os.makedirs(PREV, exist_ok=True)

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
BEVEL_SEG = 4

def box(name, sx, sy, sz, loc=(0,0,0), mat=None, bevel=BEVEL_W, rot=(0,0,0), smooth=True):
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
        obj.select_set(False)
    return obj

def cyl(name, r, h, loc=(0,0,0), rot=(0,0,0), mat=None, seg=32, bevel=BEVEL_W):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, vertices=seg)
    obj = bpy.context.active_object; obj.name = name
    if rot != (0,0,0): obj.rotation_euler = rot
    if bevel > 0:
        mod = obj.modifiers.new('bevel','BEVEL'); mod.width = bevel; mod.segments = BEVEL_SEG
        bpy.ops.object.modifier_apply(modifier='bevel')
    if mat: obj.data.materials.append(mat)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.shade_smooth()
    obj.select_set(False)
    return obj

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

def make_dark_steel(name):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    bsdf = node(nt, 'ShaderNodeBsdfPrincipled', (300,0))
    out = node(nt, 'ShaderNodeOutputMaterial', (600,0))
    link(nt, bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (0.10, 0.10, 0.10, 1)
    bsdf.inputs['Metallic'].default_value = 1.0
    bsdf.inputs['Roughness'].default_value = 0.45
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

def make_paper(name):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    bsdf = node(nt, 'ShaderNodeBsdfPrincipled', (300,0))
    out = node(nt, 'ShaderNodeOutputMaterial', (600,0))
    link(nt, bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (0.86, 0.86, 0.86, 1)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.80
    try:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
        bsdf.inputs['Specular Tint'].default_value = (0,0,0,1)
        bsdf.inputs['Coat Weight'].default_value = 0.0
        bsdf.inputs['Sheen Weight'].default_value = 0.0
    except: pass
    return mat

def make_manila(name):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    bsdf = node(nt, 'ShaderNodeBsdfPrincipled', (300,0))
    out = node(nt, 'ShaderNodeOutputMaterial', (600,0))
    link(nt, bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (0.72, 0.62, 0.42, 1)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.85
    try:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
        bsdf.inputs['Specular Tint'].default_value = (0,0,0,1)
        bsdf.inputs['Coat Weight'].default_value = 0.0
        bsdf.inputs['Sheen Weight'].default_value = 0.0
    except: pass
    return mat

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

matte_black = make_matte_black('matte_black')
dark_steel = make_dark_steel('dark_steel')
steel = make_steel('steel')
paper = make_paper('paper')
manila = make_manila('manila')

print('MATERIAL_LIST:', [m.name for m in bpy.data.materials])

# ---------------------------------------------------------------- lighting
def add_light(name, typ, loc, energy, color=(1,1,1), size=1.0):
    bpy.ops.object.light_add(type=typ, location=loc)
    l = bpy.context.active_object; l.name = name
    l.data.energy = energy; l.data.color = color
    if typ == 'AREA': l.data.size = size
    try: l.data.specular_factor = 0.0
    except Exception: pass
    return l

add_light('key', 'AREA', (1.2, -0.3, 1.0), 400, (1,1,1), size=1.5)
add_light('fill', 'AREA', (-1.0, 1.0, 1.2), 150, (1,1,1), size=1.5)
add_light('rim', 'AREA', (0.0, 1.5, 1.0), 250, (1,1,1), size=1.5)

world = bpy.context.scene.world; world.use_nodes = True
wn = world.node_tree
for n in list(wn.nodes): wn.nodes.remove(n)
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

# ---------------------------------------------------------------- desk plane
desk = box('desk', 0.6, 0.5, 0.01, loc=(0, 0, -0.005), mat=matte_black, bevel=0.0)

# ---------------------------------------------------------------- clipboard board
# corners rounded 8mm, edge bevel 1mm: apply 8mm bevel (segments 4) then 1mm
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -0.002))
board = bpy.context.active_object; board.name = 'clipboard_board'
board.scale = (0.320, 0.230, 0.004)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
mod = board.modifiers.new('bevel','BEVEL'); mod.width = 0.008; mod.segments = 4; mod.limit_method = 'ANGLE'; mod.angle_limit = math.radians(80)
bpy.ops.object.modifier_apply(modifier='bevel')
mod2 = board.modifiers.new('bevel','BEVEL'); mod2.width = 0.001; mod2.segments = 2
bpy.ops.object.modifier_apply(modifier='bevel')
board.data.materials.append(matte_black)
bpy.context.view_layer.objects.active = board
board.select_set(True); bpy.ops.object.shade_smooth(); board.select_set(False)

# ---------------------------------------------------------------- clip
clip = box('clip', 0.090, 0.030, 0.012, loc=(0, 0.100, 0.010), mat=dark_steel, bevel=0.002)
lever = box('clip_lever', 0.060, 0.008, 0.004, loc=(0, 0.112, 0.008), mat=dark_steel, bevel=0.001)
pin = cyl('clip_pin', 0.002, 0.090, loc=(0, 0.088, 0.010), rot=(0, math.pi/2, 0), mat=dark_steel, seg=24, bevel=0.0)

# ---------------------------------------------------------------- paper sheet (landscape on board)
paper_obj = box('paper_sheet', 0.297, 0.210, 0.0003, loc=(0, 0.085-0.105, 0.00015), mat=paper, bevel=0.0)
# centre horizontally, top at 0.085
paper_obj.location = (0, 0.085 - 0.105, 0.00015)

# form header lines
for k in range(3):
    hl = box(f'header_line_{k}', 0.200, 0.002, 0.0005, loc=(0, 0.085 - 0.010 - k*0.006, 0.0004), mat=matte_black, bevel=0.0)
# signature rule
sig = box('signature_rule', 0.060, 0.012, 0.0005, loc=(0.06, 0.085 - 0.18, 0.0004), mat=matte_black, bevel=0.0)

# ---------------------------------------------------------------- pen
pen_body = cyl('pen_body', 0.0045, 0.132, loc=(0.13, 0.0, 0.008), rot=(0, math.pi/2, 0), mat=matte_black, seg=32, bevel=0.0)
pen_tip = bpy.ops.mesh.primitive_cone_add(radius1=0.004, radius2=0.0, depth=0.008, location=(0.13+0.070, 0.0, 0.008))
pen_tip_obj = bpy.context.active_object; pen_tip_obj.name = 'pen_tip'
pen_tip_obj.rotation_euler = (0, math.pi/2, 0)
bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
pen_tip_obj.data.materials.append(dark_steel)
pen_grip = cyl('pen_grip', 0.0045, 0.030, loc=(0.13-0.051, 0.0, 0.008), rot=(0, math.pi/2, 0), mat=matte_black, seg=32, bevel=0.0)
pen_clip = box('pen_clip', 0.030, 0.004, 0.002, loc=(0.13-0.02, 0.0045, 0.008), mat=steel, bevel=0.0005)

# ---------------------------------------------------------------- folder
folder = box('folder', 0.240, 0.320, 0.0015, loc=(0.030, 0, -0.007), mat=manila, bevel=0.002)
tab = box('folder_tab', 0.018, 0.004, 0.0015, loc=(0.030, 0.162, -0.007), mat=manila, bevel=0.001)
for k in range(4):
    sh = box(f'folder_sheet_{k}', 0.230, 0.310, 0.0003, loc=(0.030, 0, -0.007 - 0.0004*(k+1)), mat=paper, bevel=0.0)

# ---------------------------------------------------------------- lanyard + badge
# strap as curved segments from clip area hanging down
import math as _m
clip_anchor = Vector((0, 0.100, 0.010))
for k in range(10):
    t = k / 9.0
    # parabola hanging down and slightly sideways
    sx = 0.01 * _m.sin(t * _m.pi)
    sy = 0.100 + 0.05 * t
    sz = 0.010 - 0.38 * t * t
    seg = box(f'strap_seg_{k}', 0.020, 0.001, 0.040, loc=(sx, sy, sz), mat=dark_steel, bevel=0.0)
    seg.rotation_euler = (0, 0, _m.radians(10*t))
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
bulldog = box('bulldog_clip', 0.012, 0.006, 0.004, loc=(0.01, 0.15, -0.30), mat=steel, bevel=0.001)
badge = box('badge_card', 0.086, 0.054, 0.001, loc=(0.01, 0.15, -0.33), mat=paper, bevel=0.001)
header_band = box('badge_header', 0.086, 0.010, 0.0002, loc=(0.01, 0.15, -0.329), mat=matte_black, bevel=0.0)

# ---------------------------------------------------------------- tie clip + cufflinks
tieclip = box('tie_clip', 0.055, 0.006, 0.002, loc=(-0.05, -0.10, -0.006), mat=steel, bevel=0.001)
cuff1 = cyl('cufflink_flat', 0.0075, 0.004, loc=(-0.10, -0.05, -0.006), rot=(0,0,0), mat=steel, seg=32, bevel=0.0)
cuff2 = cyl('cufflink_side', 0.0075, 0.004, loc=(-0.07, -0.05, -0.002), rot=(math.pi/2,0,0), mat=steel, seg=32, bevel=0.0)

# ---------------------------------------------------------------- camera helper
def render_image(v, cam_loc, target):
    cam_data = bpy.data.cameras.new('cam_' + v)
    cam_obj = bpy.data.objects.new('cam_' + v, cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    cam_data.lens = 50
    cam_obj.location = cam_loc
    cam_obj.rotation_euler = (Vector(target) - Vector(cam_loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    out = os.path.join(PREV, v + '.png')
    bpy.context.scene.render.filepath = out
    bpy.context.scene.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
    # stats
    img = bpy.data.images.load(out, check_existing=False)
    px = np.array(img.pixels, dtype=np.float32).reshape(-1, 4)
    rgb = px[:, :3]
    lum = 0.2126*rgb[:,0] + 0.7152*rgb[:,1] + 0.0722*rgb[:,2]
    pct = 100.0 * (lum > 0.98).sum() / len(lum)
    print(f'IMAGE_STATS {v}: mean={lum.mean():.4f} std={lum.std():.4f} min={lum.min():.4f} max={lum.max():.4f} pct_above_0.98={pct:.4f}%')
    bpy.data.images.remove(img)

view = None
if '--view' in sys.argv:
    view = sys.argv[sys.argv.index('--view')+1]
# ---------------------------------------------------------------- views
all_meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
def bbox_center(names):
    xs=[];ys=[];zs=[]
    for n in names:
        o = bpy.data.objects.get(n)
        if not o: continue
        for vv in o.bound_box:
            wv = o.matrix_world @ Vector(vv)
            xs.append(wv.x); ys.append(wv.y); zs.append(wv.z)
    if not xs: return (0,0,0)
    return ( (min(xs)+max(xs))/2, (min(ys)+max(ys))/2, (min(zs)+max(zs))/2 )

_views = [('p1_02_hero', (0.5, -0.5, 0.4), (0,0,0.05)),
          ('p1_02_clipboard', (0.05, -0.05, 0.5), (0,0,0.0)),
          ('p1_02_pen', (0.13, -0.15, 0.12), (0.13,0.0,0.008)),
          ('p1_02_badge', (0.05, 0.12, -0.28), (0.01,0.15,-0.32))]
if view:
    for vn, vl, vt in _views:
        if vn == view:
            render_image(vn, vl, vt)
else:
    for vn, vl, vt in _views:
        render_image(vn, vl, vt)

# ---------------------------------------------------------------- print object list + bboxes
print('OBJECT_LIST:')
for o in sorted(bpy.context.scene.objects, key=lambda x: x.name):
    if o.type == 'MESH':
        print(f'  {o.name}')
print('OBJECT_COUNT:', len([o for o in bpy.context.scene.objects if o.type=='MESH']))

def bb(name):
    o = bpy.data.objects.get(name)
    if not o: return None
    xs=[];ys=[];zs=[]
    for vv in o.bound_box:
        wv = o.matrix_world @ Vector(vv)
        xs.append(wv.x); ys.append(wv.y); zs.append(wv.z)
    return (min(xs),max(xs),min(ys),max(ys),min(zs),max(zs))

for nm in ['clipboard_board','paper_sheet','pen_body','folder','badge_card']:
    b = bb(nm)
    if b:
        print(f'BBOX_{nm}: x={b[0]:.4f}..{b[1]:.4f} y={b[2]:.4f}..{b[3]:.4f} z={b[4]:.4f}..{b[5]:.4f}')

# ---------------------------------------------------------------- export GLB
floor_obj = bpy.data.objects.get('desk')
# keep desk in GLB? It's part of scene; keep it.
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=MODEL, export_format='GLB', export_draco_mesh_compression_enable=False, use_selection=True)
bpy.ops.object.select_all(action='DESELECT')
tris = 0
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        tris += len(o.data.polygons)
mc = len([o for o in bpy.context.scene.objects if o.type=='MESH'])
print(f'GLB_MESH_COUNT: {mc}')
print(f'TRIS {tris}')
print('DONE')
