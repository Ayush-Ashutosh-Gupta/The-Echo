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
    bsdf.inputs['Base Color'].default_value = (0.80, 0.80, 0.80, 1)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.90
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

def make_dark_grey(name):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    bsdf = node(nt, 'ShaderNodeBsdfPrincipled', (300,0))
    out = node(nt, 'ShaderNodeOutputMaterial', (600,0))
    link(nt, bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (0.30, 0.30, 0.30, 1)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.70
    try:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
        bsdf.inputs['Specular Tint'].default_value = (0,0,0,1)
        bsdf.inputs['Coat Weight'].default_value = 0.0
        bsdf.inputs['Sheen Weight'].default_value = 0.0
    except: pass
    return mat

matte_black = make_matte_black('matte_black')
dark_steel = make_dark_steel('dark_steel')
steel = make_steel('steel')
paper = make_paper('paper')
manila = make_manila('manila')
dark_grey = make_dark_grey('dark_grey')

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

add_light('key', 'AREA', (2.6, -1.8, 2.6), 260, (1,1,1), size=5.0)
add_light('fill', 'AREA', (0.0, 2.0, 0.0), 110, (1,1,1), size=4.0)
add_light('rim', 'AREA', (0.0, -2.0, 0.0), 170, (1,1,1), size=4.0)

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
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.002))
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
clip = box('clip', 0.090, 0.030, 0.012, loc=(0, 0.100, 0.006), mat=dark_steel, bevel=0.002)
lever = box('clip_lever', 0.060, 0.008, 0.004, loc=(0, 0.112, 0.004), mat=dark_steel, bevel=0.001)
pin = cyl('clip_pin', 0.002, 0.090, loc=(0, 0.088, 0.006), rot=(0, math.pi/2, 0), mat=dark_steel, seg=24, bevel=0.0)

# ---------------------------------------------------------------- paper sheet (landscape on board)
paper_obj = box('paper_sheet', 0.297, 0.210, 0.0003, loc=(0, 0.085-0.105, 0.00415), mat=paper, bevel=0.0)
# centre horizontally, top at 0.085
paper_obj.location = (0, 0.085 - 0.105, 0.00415)

# form header lines: 120mm long, 2mm thick, 1mm apart, first 25mm below top edge, centred
for k in range(3):
    hl = box(f'header_line_{k}', 0.120, 0.002, 0.0005, loc=(0, 0.060 - k*0.003, 0.0044), mat=dark_steel, bevel=0.0)
# signature rule
sig = box('signature_rule', 0.060, 0.0005, 0.0003, loc=(0.06, 0.015, 0.00445), mat=dark_grey, bevel=0.0)

# ---------------------------------------------------------------- pen
pen_body = cyl('pen_body', 0.0045, 0.132, loc=(0.13, 0.0, 0.0085), rot=(0, math.pi/2, 0), mat=matte_black, seg=32, bevel=0.0)
pen_tip = bpy.ops.mesh.primitive_cone_add(radius1=0.004, radius2=0.0, depth=0.008, location=(0.13+0.070, 0.0, 0.0085))
pen_tip_obj = bpy.context.active_object; pen_tip_obj.name = 'pen_tip'
pen_tip_obj.rotation_euler = (0, math.pi/2, 0)
bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
pen_tip_obj.data.materials.append(dark_steel)
pen_grip = cyl('pen_grip', 0.0045, 0.030, loc=(0.13-0.051, 0.0, 0.0085), rot=(0, math.pi/2, 0), mat=matte_black, seg=32, bevel=0.0)
pen_clip = box('pen_clip', 0.030, 0.004, 0.002, loc=(0.13-0.02, 0.0045, 0.0095), mat=steel, bevel=0.0005)

# ---------------------------------------------------------------- folder
folder = box('folder', 0.240, 0.320, 0.0015, loc=(-0.30, -0.05, 0.00075), mat=manila, bevel=0.002)
tab = box('folder_tab', 0.018, 0.004, 0.0015, loc=(-0.30, 0.112, 0.00075), mat=manila, bevel=0.001)
for k in range(4):
    sh = box(f'folder_sheet_{k}', 0.230, 0.310, 0.0003, loc=(-0.30, -0.05, 0.00075 + 0.0004*(k+1)), mat=paper, bevel=0.0)

# ---------------------------------------------------------------- lanyard + badge (laid flat on desk)
# lanyard: single continuous ribbon (Bezier curve swept with 20x1mm rect profile)
# bevel object: 20mm x 1mm rectangle cross-section
bevel_data = bpy.data.curves.new('bevel_rect', type='CURVE')
bevel_data.dimensions = '2D'
bs = bevel_data.splines.new('POLY')
rect_pts = [(-0.010, -0.0005), (0.010, -0.0005), (0.010, 0.0005), (-0.010, 0.0005)]
for i, (rx, ry) in enumerate(rect_pts):
    if i > 0:
        bs.points.add(1)
    bs.points[i].co = (rx, ry, 0, 1)
bs.use_cyclic_u = True
bevel_obj = bpy.data.objects.new('bevel_rect', bevel_data)
bpy.context.scene.collection.objects.link(bevel_obj)

# path: gentle S curve on desk, clear of board and pen, from badge clip up and over
path_pts = [(0.22, -0.09), (0.28, 0.00), (0.20, 0.10), (0.28, 0.20)]
path_data = bpy.data.curves.new('lanyard_path', type='CURVE')
path_data.dimensions = '3D'
path_data.bevel_mode = 'OBJECT'
sp = path_data.splines.new('BEZIER')
sp.bezier_points.add(len(path_pts) - 1)
for i, (px, py) in enumerate(path_pts):
    bp = sp.bezier_points[i]
    bp.co = (px, py, 0.0005)
    bp.handle_left_type = 'AUTO'
    bp.handle_right_type = 'AUTO'
path_obj = bpy.data.objects.new('lanyard_strap', path_data)
bpy.context.scene.collection.objects.link(path_obj)
path_obj.data.bevel_object = bevel_obj
path_obj.data.use_fill_caps = True
# convert to mesh
bpy.context.view_layer.objects.active = path_obj
path_obj.select_set(True)
bpy.ops.object.convert(target='MESH')
path_obj.name = 'lanyard_strap'
path_obj.data.materials.append(dark_steel)
# remove bevel helper (not a mesh)
bpy.data.objects.remove(bevel_obj, do_unlink=True)
try:
    bpy.data.curves.remove(bevel_data)
except Exception:
    pass

# bulldog clip at badge
bulldog = box('bulldog_clip', 0.012, 0.006, 0.004, loc=(0.22, -0.09, 0.002), mat=steel, bevel=0.001)
# badge card flat
badge = box('badge_card', 0.086, 0.054, 0.001, loc=(0.24, -0.13, 0.0005), mat=paper, bevel=0.001)
# header band: 10mm strip along top edge, inset 3mm from each side edge
header_band = box('badge_header', 0.080, 0.010, 0.0002, loc=(0.24, -0.108, 0.0007), mat=matte_black, bevel=0.0)

# ---------------------------------------------------------------- tie clip + cufflinks
tieclip = box('tie_clip', 0.055, 0.006, 0.002, loc=(0.10, -0.15, 0.001), mat=steel, bevel=0.001)
cuff1 = cyl('cufflink_flat', 0.0075, 0.004, loc=(0.10, -0.22, 0.002), rot=(0,0,0), mat=steel, seg=32, bevel=0.0)
cuff2 = cyl('cufflink_side', 0.0075, 0.004, loc=(0.14, -0.20, 0.0075), rot=(math.pi/2,0,0), mat=steel, seg=32, bevel=0.0)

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
    mask = (lum > 0.30) & (lum < 0.99)
    if mask.sum() > 0:
        print(f'PAPER_AREA_MEAN {v}: {lum[mask].mean():.4f} (n={mask.sum()})')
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

_views = [('p1_02_hero', (0.5, -0.6, 0.5), (0.05,-0.04,0.02)),
          ('p1_02_clipboard', (0, -0.02, 0.4), (0,-0.02,0.0)),
          ('p1_02_badge', (0.24, -0.13, 0.15), (0.24,-0.13,0.0)),
          ('p1_02_flatlay', (0.05, -0.04, 0.6), (0.05,-0.04,0.0))]
import sys; sys.path.insert(0, ROOT+'/assets/source')
import texture_pass as tp
tp.apply_textures(hero_materials=set(), rust_delete=False, detail_target='clipboard_board', detail_out=os.path.join(PREV, 'p1_02_detail.png'))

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

for nm in ['clipboard_board','paper_sheet','pen_body','folder','badge_card','clip']:
    b = bb(nm)
    if b:
        print(f'BBOX_{nm}: x={b[0]:.4f}..{b[1]:.4f} y={b[2]:.4f}..{b[3]:.4f} z={b[4]:.4f}..{b[5]:.4f}')

# objects whose highest point sits above the paper sheet
paper_obj = bpy.data.objects.get('paper_sheet')
paper_top_z = 0.00415 + 0.00015
print('OBJECTS_ABOVE_PAPER:')
for o in sorted(bpy.context.scene.objects, key=lambda x: x.name):
    if o.type != 'MESH': continue
    zs = [(o.matrix_world @ Vector(vv)).z for vv in o.bound_box]
    if max(zs) > paper_top_z:
        print(f'  {o.name} (max_z={max(zs):.4f})')

# lowest point of every object in mm
print('OBJECT_LOWEST_MM:')
for o in sorted(bpy.context.scene.objects, key=lambda x: x.name):
    if o.type != 'MESH': continue
    zs = [(o.matrix_world @ Vector(vv)).z for vv in o.bound_box]
    print(f'  {o.name}: {min(zs)*1000:.1f} mm')

# ---------------------------------------------------------------- overlap test
main_parts = ['clipboard_board','paper_sheet','clip','pen_body','folder','badge_card','tie_clip','cufflink_flat','cufflink_side','lanyard_strap','header_line_0','header_line_1','header_line_2','signature_rule']
# lanyard mesh count must be 1
lanyard_objs = [o for o in bpy.context.scene.objects if o.name == 'lanyard_strap' and o.type == 'MESH']
print('LANYARD_MESH_COUNT:', len(lanyard_objs))
print('LANYARD_BBOX vs BADGE/BOARD:')
for nm in ['lanyard_strap','badge_card','clipboard_board']:
    b = bb(nm)
    if b:
        print(f'  {nm}: x={b[0]:.4f}..{b[1]:.4f} y={b[2]:.4f}..{b[3]:.4f} z={b[4]:.4f}..{b[5]:.4f}')
def get_bb(name):
    o = bpy.data.objects.get(name)
    if not o: return None
    xs=[];ys=[];zs=[]
    for vv in o.bound_box:
        wv = o.matrix_world @ Vector(vv)
        xs.append(wv.x); ys.append(wv.y); zs.append(wv.z)
    return (min(xs),max(xs),min(ys),max(ys),min(zs),max(zs))
print('OVERLAP_TEST:')
for i in range(len(main_parts)):
    for j in range(i+1, len(main_parts)):
        a = main_parts[i]; b = main_parts[j]
        ba = get_bb(a); bb_ = get_bb(b)
        if not ba or not bb_: continue
        eps = 1e-6
        ix = not (ba[1] < bb_[0] - eps or bb_[1] < ba[0] - eps)
        iy = not (ba[3] < bb_[2] - eps or bb_[3] < ba[2] - eps)
        iz = not (ba[5] < bb_[4] - eps or bb_[5] < ba[4] - eps)
        hit = ix and iy and iz
        print(f'  {a} <-> {b}: {"INTERSECT" if hit else "no"}')

# ---------------------------------------------------------------- export GLB
floor_obj = bpy.data.objects.get('desk')
# keep desk in GLB? It's part of scene; keep it.
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=MODEL, export_format='GLB', export_image_format='WEBP', export_image_webp_fallback=True, export_image_quality=80, export_draco_mesh_compression_enable=False, use_selection=True)
bpy.ops.object.select_all(action='DESELECT')
tris = 0
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        tris += len(o.data.polygons)
mc = len([o for o in bpy.context.scene.objects if o.type=='MESH'])
print(f'GLB_MESH_COUNT: {mc}')
print(f'TRIS {tris}')
print('DONE')
