import bpy, os, math, sys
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
    return mat

def box(name, sx, sy, sz, loc=(0,0,0), mat=None, bevel=0.0, subdiv=0, rot=(0,0,0), seg=4):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.active_object; obj.name = name
    obj.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if rot != (0,0,0):
        obj.rotation_euler = rot; bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    if bevel > 0:
        mod = obj.modifiers.new('bevel','BEVEL'); mod.width = bevel; mod.segments = seg
        bpy.ops.object.modifier_apply(modifier='bevel')
    if subdiv > 0:
        mod = obj.modifiers.new('subsurf','SUBSURF'); mod.levels = subdiv
        bpy.ops.object.modifier_apply(modifier='subsurf')
    if mat: obj.data.materials.append(mat)
    return obj

def cyl(name, r, h, loc=(0,0,0), rot=(0,0,0), mat=None, seg=32, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, vertices=seg)
    obj = bpy.context.active_object; obj.name = name
    if rot != (0,0,0): obj.rotation_euler = rot
    if bevel > 0:
        mod = obj.modifiers.new('bevel','BEVEL'); mod.width = bevel; mod.segments = 4
        bpy.ops.object.modifier_apply(modifier='bevel')
    if mat: obj.data.materials.append(mat)
    return obj

def tube(name, a, b, r=0.024, mat=None, seg=24):
    va = Vector(a); vb = Vector(b)
    mid = (va+vb)/2
    v = vb-va
    length = v.length
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=length, location=mid, vertices=seg)
    obj = bpy.context.active_object; obj.name = name
    obj.rotation_euler = v.to_track_quat('Z','Y').to_euler()
    if mat: obj.data.materials.append(mat)
    return obj

def sph(name, r, loc=(0,0,0), mat=None, seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg//2)
    obj = bpy.context.active_object; obj.name = name
    if mat: obj.data.materials.append(mat)
    return obj

def tor(name, major, minor, loc=(0,0,0), rot=(0,0,0), mat=None, seg=48):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, location=loc, rotation=rot, major_segments=seg, minor_segments=16)
    obj = bpy.context.active_object; obj.name = name
    if mat: obj.data.materials.append(mat)
    return obj

def join_objects(objs, name):
    if not objs: return None
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    joined = bpy.context.active_object
    joined.name = name
    for o in objs:
        try: o.select_set(False)
        except Exception: pass
    return joined

# ---------------------------------------------------------------- setup
clear_scene()
bpy.context.scene.render.engine = 'CYCLES'
bpy.context.scene.view_settings.view_transform = 'Standard'
bpy.context.scene.cycles.samples = 160
bpy.context.scene.cycles.use_denoising = False
bpy.context.scene.render.resolution_x = 1600
bpy.context.scene.render.resolution_y = 1000

clay = make_clay('clay')

# ---------------------------------------------------------------- geometry
NLEGS = 5
LEGR = 0.33
for i in range(NLEGS):
    ang = i * (2*math.pi/NLEGS)
    x = LEGR*math.cos(ang); y = LEGR*math.sin(ang)
    tube(f'leg_{i}', (0,0,0.115), (x,y,0.115), r=0.019, mat=clay, seg=32)
    sph(f'leg_tip_{i}', 0.016, loc=(x,y,0.115), mat=clay, seg=24)
    sph(f'swivel_dome_{i}', 0.018, loc=(x,y,0.095), mat=clay, seg=24)
    cyl(f'swivel_stem_{i}', 0.010, 0.015, loc=(x,y,0.102), mat=clay, seg=24)
    cyl(f'swivel_collar_{i}', 0.012, 0.008, loc=(x,y,0.110), mat=clay, seg=24)
    axdir = (math.cos(ang+math.pi/2), math.sin(ang+math.pi/2), 0)
    for sgn in (-1, 1):
        off = sgn*0.028
        px = x + off*axdir[0]; py = y + off*axdir[1]
        tube(f'castor_{i}_fork_{sgn}', (px, py, 0.095), (px, py, 0.0375), r=0.008, mat=clay, seg=24)
    cyl(f'castor_{i}_tyre', 0.0375, 0.024, loc=(x,y,0.0375), rot=(math.pi/2,0,ang+math.pi/2), mat=clay, seg=56, bevel=0.003)
    cyl(f'castor_{i}_hub', 0.0300, 0.020, loc=(x,y,0.0375), rot=(math.pi/2,0,ang+math.pi/2), mat=clay, seg=40)
    sph(f'castor_{i}_cap_l', 0.0080, loc=(x-0.012*axdir[0], y-0.012*axdir[1], 0.0375), mat=clay, seg=20)
    sph(f'castor_{i}_cap_r', 0.0080, loc=(x+0.012*axdir[0], y+0.012*axdir[1], 0.0375), mat=clay, seg=20)
    tube(f'castor_{i}_axle', (x-0.017*axdir[0], y-0.017*axdir[1], 0.0375), (x+0.017*axdir[0], y+0.017*axdir[1], 0.0375), r=0.003, mat=clay, seg=16)

cyl('hub', 0.055, 0.035, loc=(0,0,0.0975), mat=clay, seg=56)
cyl('hub_cap', 0.050, 0.010, loc=(0,0,0.115), mat=clay, seg=56)
cyl('gas_col', 0.048, 0.225, loc=(0,0,0.2275), mat=clay, seg=56)
cyl('gas_sleeve', 0.036, 0.12, loc=(0,0,0.345), mat=clay, seg=40)
tor('gas_collar', 0.054, 0.010, loc=(0,0,0.330), mat=clay, seg=56)
box('seat_plate', 0.140, 0.140, 0.010, loc=(0,0,0.410), mat=clay, bevel=0.003, seg=4)
box('seat_frame', 0.56, 0.54, 0.035, loc=(0,0,0.4525), mat=clay, bevel=0.01, seg=4)
box('seat_pad', 0.60, 0.58, 0.09, loc=(0,0,0.515), mat=clay, bevel=0.03, subdiv=1)
box('back_shell', 0.62, 0.10, 0.70, loc=(0,-0.28,0.85), mat=clay, bevel=0.03, subdiv=1)
for x in (-0.25, 0.25):
    tube(f'back_upright_{x}', (x, -0.27, 0.47), (x*1.05, -0.27-0.1, 0.47+0.66), r=0.02, mat=clay, seg=24)
box('headrest', 0.30, 0.10, 0.18, loc=(0, -0.28, 1.28), mat=clay, bevel=0.04, subdiv=1)
tube('hinge_pin', (-0.17, -0.28, 1.28), (0.17, -0.28, 1.28), r=0.005, mat=clay, seg=16)
for x in (-0.14, 0.14):
    tube(f'yoke_upright_{x}', (x, -0.34, 0.95), (x, -0.34, 1.265), r=0.010, mat=clay, seg=16)
tube('yoke_cross', (-0.14, -0.34, 1.265), (0.14, -0.34, 1.265), r=0.008, mat=clay, seg=16)
for side in (-1, 1):
    x = side*0.30
    tube(f'arm_{side}', (x, -0.2, 0.47), (x, 0.2, 0.78), r=0.02, mat=clay, seg=24)
    box(f'arm_pad_{side}', 0.05, 0.26, 0.09, loc=(x, 0, 0.78), mat=clay, bevel=0.02, seg=4)
    tube(f'arm_support_{side}', (x, 0, 0.47), (x, 0, 0.78), r=0.018, mat=clay, seg=24)

# ---------------------------------------------------------------- control panel
cp_cx, cp_cy, cp_cz = 0.30, 0.0, 0.83
box('panel_housing', 0.200, 0.150, 0.022, loc=(cp_cx, cp_cy, cp_cz), mat=clay, bevel=0.003, seg=4)
for sx in (-0.085, 0.085):
    for sy in (-0.06, 0.06):
        cyl(f'screw_{sx}_{sy}', 0.003, 0.006, loc=(cp_cx+sx, cp_cy+sy, cp_cz+0.014), mat=clay, seg=16)
box('panel_face', 0.188, 0.138, 0.001, loc=(cp_cx, cp_cy, cp_cz+0.010), mat=clay, bevel=0.001, seg=4)

gx = cp_cx + 0.050
gy = cp_cy + 0.020
gz = cp_cz + 0.011
tor('gauge_bezel', 0.02825, 0.00175, loc=(gx, gy, gz+0.002), mat=clay, seg=64)
cyl('gauge_dial', 0.0265, 0.001, loc=(gx, gy, gz), mat=clay, seg=48)
tick_objs = []
for k in range(20):
    a = k * (2*math.pi/20)
    tx = gx + 0.0215*math.cos(a)
    ty = gy + 0.0215*math.sin(a)
    tz = gz + 0.001
    o = box(f'_tick_{k}', 0.0060, 0.0015, 0.0012, loc=(tx, ty, tz), mat=clay, rot=(0,0,math.degrees(a)))
    tick_objs.append(o)
join_objects(tick_objs, 'gauge_ticks')
needle = box('gauge_needle', 0.0200, 0.0026, 0.0012, loc=(gx+0.01, gy, gz+0.001), mat=clay)
needle.rotation_euler = (0, 0, math.radians(40))
bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
sph('gauge_hub', 0.0030, loc=(gx, gy, gz+0.001), mat=clay, seg=20)
cyl('gauge_glass', 0.0300, 0.0015, loc=(gx, gy, gz+0.006), mat=clay, seg=48)
tor('gauge_rim', 0.0300, 0.0010, loc=(gx, gy, gz+0.006), mat=clay, seg=48)

for i in range(3):
    bx = cp_cx - 0.070 + i*0.025
    by = cp_cy - 0.045
    bz = cp_cz + 0.011
    tor(f'ring_{i}', 0.0115, 0.0010, loc=(bx, by, bz), mat=clay, seg=32)
    cyl(f'button_{i}', 0.0090, 0.0050, loc=(bx, by, bz+0.003), mat=clay, seg=24, bevel=0.001)

for i in range(2):
    tx = cp_cx - 0.005 + i*0.010
    ty = cp_cy - 0.045
    tz = cp_cz + 0.011
    box(f'toggle_base_{i}', 0.010, 0.008, 0.002, loc=(tx, ty, tz), mat=clay, bevel=0.001, seg=4)
    lever = tube(f'toggle_lever_{i}', (tx, ty, tz+0.002), (tx, ty+0.003, tz+0.016), r=0.0022, mat=clay, seg=16)
    lever.rotation_euler = (math.radians(20), 0, 0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)

rx = cp_cx + 0.050
ry = cp_cy - 0.048
rz = cp_cz + 0.011
box('readout_bezel', 0.042, 0.022, 0.004, loc=(rx, ry, rz), mat=clay, bevel=0.002, seg=4)
box('readout_pocket', 0.040, 0.020, 0.003, loc=(rx, ry, rz+0.001), mat=clay, bevel=0.001, seg=4)
readout_objs = []
def seg_boxes(cx, cy, cz, digit):
    segs = []
    w, h = 0.004, 0.012
    t = 0.0010
    if digit in ('1','8'):
        segs.append(box('_s', t, t, h/2, loc=(cx + w/2, cy, cz + h/4), mat=clay))
        segs.append(box('_s', t, t, h/2, loc=(cx + w/2, cy, cz - h/4), mat=clay))
    if digit in ('8',):
        segs.append(box('_s', w, t, t, loc=(cx, cy, cz + h/2), mat=clay))
        segs.append(box('_s', w, t, t, loc=(cx, cy, cz), mat=clay))
        segs.append(box('_s', w, t, t, loc=(cx, cy, cz - h/2), mat=clay))
        segs.append(box('_s', t, t, h/2, loc=(cx - w/2, cy, cz + h/4), mat=clay))
        segs.append(box('_s', t, t, h/2, loc=(cx - w/2, cy, cz - h/4), mat=clay))
    return segs
for j, d in enumerate('118'):
    dx = rx - 0.012 + j*0.014
    segs = seg_boxes(dx, ry, rz+0.002, d)
    readout_objs.extend(segs)
join_objects(readout_objs, 'readout')

# ---------------------------------------------------------------- serum rack
rack_y = -0.38
rack_z = 0.95
tube('rack_bracket_left', (-0.18, -0.32, rack_z), (-0.18, rack_y, rack_z), r=0.012, mat=clay, seg=24)
tube('rack_bracket_right', (0.18, -0.32, rack_z), (0.18, rack_y, rack_z), r=0.012, mat=clay, seg=24)
tube('rack_rail_left', (-0.18, rack_y, rack_z-0.23), (-0.18, rack_y, rack_z+0.23), r=0.006, mat=clay, seg=24)
tube('rack_rail_right', (0.18, rack_y, rack_z-0.23), (0.18, rack_y, rack_z+0.23), r=0.006, mat=clay, seg=24)
tube('rack_top', (-0.18, rack_y, rack_z+0.23), (0.18, rack_y, rack_z+0.23), r=0.006, mat=clay, seg=24)
tube('rack_bottom', (-0.18, rack_y, rack_z-0.23), (0.18, rack_y, rack_z-0.23), r=0.006, mat=clay, seg=24)

for i in range(3):
    x = -0.18 + i*0.18
    cyl(f'vial_{i+1}', 0.0190, 0.240, loc=(x, rack_y, rack_z), mat=clay, seg=56)
    cyl(f'vial_void_{i}', 0.0175, 0.240, loc=(x, rack_y, rack_z), mat=clay, seg=56)
    cyl(f'vial_liq_{i}', 0.0170, 0.144, loc=(x, rack_y, rack_z-0.048), mat=clay, seg=48)
    cyl(f'vial_cap_{i}', 0.0200, 0.0180, loc=(x, rack_y, rack_z+0.13), mat=clay, seg=32)
    tor(f'vial_cap_rib_{i}', 0.0200, 0.002, loc=(x, rack_y, rack_z+0.125), mat=clay, seg=32)
    cyl(f'vial_septum_{i}', 0.0120, 0.004, loc=(x, rack_y, rack_z+0.122), mat=clay, seg=24)
    tube(f'needle_{i}', (x, rack_y, rack_z+0.12), (x, rack_y, rack_z-0.02), r=0.0008, mat=clay, seg=12)
    for rz in (rack_z+0.075, rack_z-0.075):
        tor(f'ring_holder_{i}_{rz}', 0.0240, 0.0025, loc=(x, rack_y, rz), rot=(0, math.radians(90), 0), mat=clay, seg=32)

cyl('drip_chamber', 0.0120, 0.050, loc=(0, rack_y, rack_z-0.25), mat=clay, seg=24)
tube('drip_hose', (0, rack_y, rack_z-0.27), (0, -0.30, 0.70), r=0.003, mat=clay, seg=16)

# ---------------------------------------------------------------- straps
def buckle(name_prefix, loc, rot=(0,0,0)):
    x,y,z = loc
    # Frame: 4 bars
    box(f'{name_prefix}_top', 0.055, 0.005, 0.005, loc=(x, y, z+0.0175), mat=clay, rot=rot)
    box(f'{name_prefix}_bottom', 0.055, 0.005, 0.005, loc=(x, y, z-0.0175), mat=clay, rot=rot)
    box(f'{name_prefix}_left', 0.005, 0.005, 0.030, loc=(x-0.025, y, z), mat=clay, rot=rot)
    box(f'{name_prefix}_right', 0.005, 0.005, 0.030, loc=(x+0.025, y, z), mat=clay, rot=rot)
    # Center bar
    box(f'{name_prefix}_bar', 0.055, 0.005, 0.005, loc=(x, y, z), mat=clay, rot=rot)
    # Tongue
    box(f'{name_prefix}_tongue', 0.035, 0.004, 0.010, loc=(x+0.01, y, z-0.005), mat=clay, rot=rot)
    # Keeper loop
    box(f'{name_prefix}_keeper', 0.050, 0.012, 0.005, loc=(x+0.03, y, z), mat=clay, bevel=0.001, rot=rot, seg=4)

for i, y in enumerate((-0.1, 0.1)):
    box(f'lap_strap_{i}', 0.52, 0.045, 0.004, loc=(0, y, 0.566), mat=clay, bevel=0.001, rot=(math.radians(2),0,0))
    buckle(f'lap_buckle_{i}', (0.22, y, 0.566), (math.radians(2),0,0))
    box(f'lap_tail_{i}', 0.06, 0.03, 0.004, loc=(0.28, y, 0.564), mat=clay, bevel=0.001, rot=(math.radians(2),0,0))
box('chest_strap', 0.48, 0.004, 0.045, loc=(0, -0.26, 0.95), mat=clay, bevel=0.001, rot=(math.radians(8),0,0))
buckle('chest_buckle', (0.20, -0.26, 0.95), (math.radians(8),0,0))
box('chest_tail', 0.06, 0.004, 0.03, loc=(0.23, -0.26, 0.948), mat=clay, bevel=0.001, rot=(math.radians(8),0,0))
box('shin_strap', 0.52, 0.045, 0.004, loc=(0, 0.0, 0.53), mat=clay, bevel=0.001, rot=(math.radians(-2),0,0))
buckle('shin_buckle', (0.22, 0.0, 0.53), (math.radians(-2),0,0))
box('shin_tail', 0.06, 0.03, 0.004, loc=(0.28, 0.0, 0.528), mat=clay, bevel=0.001, rot=(math.radians(-2),0,0))

# floor
bpy.ops.mesh.primitive_plane_add(size=20, location=(0,0,-0.001))
floor = bpy.context.active_object; floor.name='floor'
fmat = make_clay('floor_mat')
floor.data.materials.append(fmat)

# ---------------------------------------------------------------- lighting
def add_light(name, typ, loc, energy, color=(1,1,1)):
    bpy.ops.object.light_add(type=typ, location=loc)
    l = bpy.context.active_object; l.name = name
    l.data.energy = energy; l.data.color = color
    if typ == 'AREA': l.data.size = 1.0
    return l

key = add_light('key', 'SUN', (2.5,2.0,2.0), 3.0, (1,1,1))
fill = add_light('fill', 'AREA', (-2.0,1.0,1.5), 50, (1,1,1)); fill.data.size = 1.5

world = bpy.context.scene.world; world.use_nodes = True
wn = world.node_tree
for n in list(wn.nodes): wn.nodes.remove(n)
bg = wn.nodes.new('ShaderNodeBackground'); outw = wn.nodes.new('ShaderNodeOutputWorld')
bg.inputs['Color'].default_value = (0.5,0.5,0.5,1)
bg.inputs['Strength'].default_value = 0.3
wn.links.new(bg.outputs['Background'], outw.inputs['Surface'])

# ---------------------------------------------------------------- camera
cam_data = bpy.data.cameras.new('cam')
cam_obj = bpy.data.objects.new('cam', cam_data)
bpy.context.scene.collection.objects.link(cam_obj)
bpy.context.scene.camera = cam_obj
cam = cam_obj
cam.data.lens = 50

def panel_names():
    names = set()
    for o in bpy.context.scene.objects:
        if o.type != 'MESH': continue
        n = o.name
        if (n.startswith('panel_') or n.startswith('gauge_') or n.startswith('button_') or n.startswith('toggle_') or n.startswith('readout') or n.startswith('screw_')):
            names.add(n)
        if n.startswith('ring_') and not n.startswith('ring_holder'):
            names.add(n)
    return names

def base_mesh_names():
    return set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and (o.name.startswith('leg_') or o.name.startswith('castor_') or o.name.startswith('swivel_') or o.name.startswith('gas_') or o.name.startswith('leg_tip') or o.name=='hub' or o.name=='hub_cap'))

def serum_target_names():
    return set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and (o.name.startswith('vial_') or o.name.startswith('rack_') or o.name.startswith('needle_') or o.name=='drip_chamber' or o.name=='drip_hose' or o.name.startswith('ring_holder')))

def head_target_names():
    return set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and (o.name.startswith('head_') or o.name=='headrest' or o.name.startswith('hinge_') or o.name.startswith('yoke_') or o.name.startswith('arm_') or o.name.startswith('arm_pad')))

def bbox_of(names):
    xs=[];ys=[];zs=[]
    for name in names:
        o = bpy.data.objects.get(name)
        if not o: continue
        for v in o.bound_box:
            wv = o.matrix_world @ Vector(v)
            xs.append(wv.x); ys.append(wv.y); zs.append(wv.z)
    mn = Vector((min(xs),min(ys),min(zs)))
    mx = Vector((max(xs),max(ys),max(zs)))
    center = (mn+mx)/2
    size = mx-mn
    return center, size

def hide_others(keep_names):
    for o in bpy.context.scene.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in keep_names

def unhide_all():
    for o in bpy.context.scene.objects:
        if o.type == 'MESH':
            o.hide_render = False

os.makedirs(PREV, exist_ok=True)

name_map = {'hero_front':'hero_front.png','seat_straps':'seat_straps.png','head_clamp':'head_clamp.png','serum_rig':'serum_rig.png','control_panel':'control_panel.png','base_wheels':'base_wheels.png','hero_dark':'hero_dark.png','panel_close':'panel_close.png','gauge_close':'gauge_close.png','castor_close':'castor_close.png','vial_close':'vial_close.png','buckle_close':'buckle_close.png'}

view = None
if '--view' in sys.argv:
    view = sys.argv[sys.argv.index('--view')+1]

TARGETS = {
 'seat_straps': {'seat_pad','lap_strap_0','lap_strap_1','chest_strap','shin_strap','lap_buckle_0','lap_buckle_1','chest_buckle','shin_buckle','lap_tail_0','lap_tail_1','chest_tail','shin_tail'},
 'panel_close': panel_names(),
 'gauge_close': {'gauge_bezel','gauge_dial','gauge_ticks','gauge_needle','gauge_glass','gauge_rim','gauge_hub'},
 'castor_close': {'castor_0_tyre','castor_0_hub','castor_0_cap_l','castor_0_cap_r','castor_0_fork_-1','castor_0_fork_1','swivel_dome_0','swivel_stem_0','swivel_collar_0','castor_0_axle'},
 'vial_close': {'vial_1','vial_void_0','vial_liq_0','vial_cap_0','vial_septum_0','needle_0','ring_holder_0_1.025','ring_holder_0_0.875'},
 'buckle_close': {'lap_buckle_0_top','lap_buckle_0_bottom','lap_buckle_0_left','lap_buckle_0_right','lap_buckle_0_bar','lap_buckle_0_tongue','lap_buckle_0_keeper','lap_tail_0'},
}

def frame_closeup(v, center, size):
    if v == 'panel_close':
        cam.location = (center.x, center.y, center.z + 0.30)
        cam.rotation_euler = (0, 0, 0)
        cam.data.lens = 35
    elif v == 'gauge_close':
        cam.location = (center.x, center.y, center.z + 0.12)
        cam.rotation_euler = (0, 0, 0)
        cam.data.lens = 50
    elif v == 'castor_close':
        d = Vector((0.5, 0.5, 0.3)).normalized()
        cam.location = center + d * 0.35
        cam.rotation_euler = (center - cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.lens = 50
    elif v == 'vial_close':
        d = Vector((0, -1, 0.3)).normalized()
        cam.location = center + d * 0.45
        cam.rotation_euler = (center - cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.lens = 50
    elif v == 'buckle_close':
        d = Vector((0.5, 0.5, 0.3)).normalized()
        cam.location = center + d * 0.15
        cam.rotation_euler = (center - cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.lens = 50
    bpy.context.view_layer.update()

def frame_view(v, target_names):
    center, size = bbox_of(target_names)
    if v in ('panel_close','gauge_close','castor_close','vial_close','buckle_close'):
        frame_closeup(v, center, size)
        return center, size
    d = None
    dist = 1.2
    if v == 'hero_front':
        d = Vector((0.85, 1.0, 0.45)).normalized()
    elif v == 'seat_straps':
        d = Vector((0.4, 0.8, 0.6)).normalized()
    elif v == 'head_clamp':
        d = Vector((0.1, 0.9, 0.05)).normalized()
    elif v == 'serum_rig':
        d = Vector((0.0, -0.906, 0.423)).normalized(); dist = 1.2
    elif v == 'control_panel':
        d = Vector((0, 0, 1.5)).normalized()
    elif v == 'base_wheels':
        d = Vector((0.85, 0.9, 0.25)).normalized()
    elif v == 'hero_dark':
        d = Vector((-0.8, 1.0, 0.35)).normalized()
    if d is None:
        d = Vector((0.5,0.5,0.5)).normalized()
    cam.location = center + d * dist
    cam.rotation_euler = (center - cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens = 50
    bpy.context.view_layer.update()
    for _ in range(20):
        mn = center - size/2; mx = center + size/2
        corners = [Vector((x,y,z)) for x in (mn.x,mx.x) for y in (mn.y,mx.y) for z in (mn.z,mx.z)]
        xs=[]; ys=[]
        for c in corners:
            from bpy_extras.object_utils import world_to_camera_view
            co = world_to_camera_view(bpy.context.scene, cam, c)
            xs.append(co.x); ys.append(co.y)
        cov = max(max(xs)-min(xs), max(ys)-min(ys))
        if cov <= 0: break
        factor = cov/0.75
        cam.location = center + (cam.location-center)*factor
        cam.rotation_euler = (center - cam.location).to_track_quat('-Z','Y').to_euler()
        bpy.context.view_layer.update()
        if abs(cov-0.75) < 0.002: break
    return center, size

def render_view(v):
    if v in TARGETS:
        hide_others(TARGETS[v])
    else:
        unhide_all()
    if v == 'hero_front':
        target_names = set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and o.name != 'floor')
    elif v == 'hero_dark':
        target_names = set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and o.name != 'floor')
    elif v == 'seat_straps':
        target_names = TARGETS['seat_straps']
    elif v == 'head_clamp':
        target_names = head_target_names()
    elif v == 'serum_rig':
        target_names = serum_target_names()
    elif v == 'control_panel':
        target_names = panel_names()
    elif v == 'base_wheels':
        target_names = base_mesh_names()
    elif v in TARGETS:
        target_names = TARGETS[v]
    else:
        target_names = set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and o.name != 'floor')
    center, size = frame_view(v, target_names)
    out = os.path.join(PREV, name_map[v])
    bpy.context.scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("RENDERED " + out)
    unhide_all()
    if v == 'control_panel':
        gc = bpy.data.objects.get('gauge_glass')
        if gc:
            gcenter = gc.matrix_world.translation
            cam_loc = cam.location
            direction = (gcenter - cam_loc).normalized()
            hit, loc, norm, idx, obj, matrix = bpy.context.scene.ray_cast(bpy.context.view_layer.depsgraph, cam_loc, direction)
            if hit:
                print("RAYCAST_HIT: " + (obj.name if obj else 'None'))
            else:
                print("RAYCAST_HIT: None (no hit)")
    return

if view:
    render_view(view)
else:
    for v in ['hero_front','seat_straps','head_clamp','serum_rig','control_panel','base_wheels','hero_dark','panel_close','gauge_close','castor_close','vial_close','buckle_close']:
        render_view(v)

# shade smooth
for obj in bpy.context.scene.objects:
    if obj.type == 'MESH':
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        try:
            bpy.ops.object.shade_smooth()
            if hasattr(obj.data, 'use_auto_smooth'):
                obj.data.use_auto_smooth = True
                obj.data.auto_smooth_angle = math.radians(30)
        except Exception as e:
            print('smooth skip', obj.name, e)
        obj.select_set(False)

# export GLB
bpy.ops.export_scene.gltf(filepath=MODEL, export_format='GLB', export_draco_mesh_compression_enable=False, use_selection=False)
tris = 0
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        tris += len(o.data.polygons)
print("TRIS " + str(tris))
pn = panel_names()
print("PANEL_OBJECTS " + str(len(pn)))
for n in sorted(pn):
    print("  " + n)
print("DONE")
