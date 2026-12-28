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

def make_material(name, base=(0.1,0.1,0.1), metallic=0.0, roughness=0.5, aniso=0.0, normal_scale=0.0, normal_tex_scale=100.0, sheen=0.0, emission=0.0, transmission=0.0, ior=1.45):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    bsdf = node(nt, 'ShaderNodeBsdfPrincipled', (300,0))
    out = node(nt, 'ShaderNodeOutputMaterial', (600,0))
    link(nt, bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (*base, 1)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    try:
        bsdf.inputs['Anisotropic'].default_value = aniso
        bsdf.inputs['Anisotropic Rotation'].default_value = 0.25
    except KeyError: pass
    try: bsdf.inputs['Sheen Weight'].default_value = sheen
    except KeyError: pass
    try:
        bsdf.inputs['Transmission Weight'].default_value = transmission
        bsdf.inputs['IOR'].default_value = ior
    except KeyError: pass
    if emission > 0:
        bsdf.inputs['Emission Color'].default_value = (*base, 1)
        bsdf.inputs['Emission Strength'].default_value = emission
    tex = node(nt, 'ShaderNodeTexNoise', (-500, 100)); tex.inputs['Scale'].default_value = normal_tex_scale * 0.5
    ramp = node(nt, 'ShaderNodeValToRGB', (-250, 100))
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (max(0.1, roughness*0.85),)*3 + (1,)
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = (min(0.7, roughness*1.15),)*3 + (1,)
    link(nt, tex.outputs['Fac'], ramp.inputs['Fac'])
    link(nt, ramp.outputs['Color'], bsdf.inputs['Roughness'])
    if normal_scale > 0:
        ntex = node(nt, 'ShaderNodeTexNoise', (-500, -150)); ntex.inputs['Scale'].default_value = normal_tex_scale
        bump = node(nt, 'ShaderNodeBump', (-250, -150)); bump.inputs['Strength'].default_value = normal_scale
        link(nt, ntex.outputs['Fac'], bump.inputs['Height'])
        link(nt, bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat

def box(name, sx, sy, sz, loc=(0,0,0), mat=None, bevel=0.0, subdiv=0, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.active_object; obj.name = name
    obj.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if rot != (0,0,0):
        obj.rotation_euler = rot; bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    if bevel > 0:
        mod = obj.modifiers.new('bevel','BEVEL'); mod.width = bevel; mod.segments = 4
        bpy.ops.object.modifier_apply(modifier='bevel')
    if subdiv > 0:
        mod = obj.modifiers.new('subsurf','SUBSURF'); mod.levels = subdiv
        bpy.ops.object.modifier_apply(modifier='subsurf')
    if mat: obj.data.materials.append(mat)
    return obj

def cyl(name, r, h, loc=(0,0,0), rot=(0,0,0), mat=None, seg=16, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, vertices=seg)
    obj = bpy.context.active_object; obj.name = name
    if rot != (0,0,0): obj.rotation_euler = rot
    if bevel > 0:
        mod = obj.modifiers.new('bevel','BEVEL'); mod.width = bevel; mod.segments = 3
        bpy.ops.object.modifier_apply(modifier='bevel')
    if mat: obj.data.materials.append(mat)
    return obj

def tube(name, a, b, r=0.024, mat=None, seg=12):
    va = Vector(a); vb = Vector(b)
    mid = (va+vb)/2
    v = vb-va
    length = v.length
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=length, location=mid, vertices=seg)
    obj = bpy.context.active_object; obj.name = name
    obj.rotation_euler = v.to_track_quat('Z','Y').to_euler()
    if mat: obj.data.materials.append(mat)
    return obj

def sph(name, r, loc=(0,0,0), mat=None, seg=16):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg//2)
    obj = bpy.context.active_object; obj.name = name
    if mat: obj.data.materials.append(mat)
    return obj

def tor(name, major, minor, loc=(0,0,0), rot=(0,0,0), mat=None, seg=24):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, location=loc, rotation=rot, major_segments=seg, minor_segments=12)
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
bpy.context.scene.cycles.samples = 160
bpy.context.scene.cycles.use_denoising = False
bpy.context.scene.render.resolution_x = 1600
bpy.context.scene.render.resolution_y = 1000
bpy.context.scene.render.image_settings.file_format = 'PNG'

# materials
leather = make_material('leather', base=(0.28,0.055,0.045), metallic=0.0, roughness=0.55, normal_scale=0.2, normal_tex_scale=1400, sheen=0.02)
frame_mat = make_material('frame_mat', base=(0.02,0.02,0.02), metallic=0.4, roughness=0.55, normal_scale=0.04, normal_tex_scale=900)
brushed = make_material('brushed', base=(0.55,0.57,0.60), metallic=1.0, roughness=0.3, aniso=0.6, normal_scale=0.03, normal_tex_scale=1200)
panel_mat = make_material('panel_mat', base=(0.05,0.05,0.06), metallic=0.7, roughness=0.45, normal_scale=0.06, normal_tex_scale=900)
panel_face_mat = make_material('panel_face_mat', base=(0.08,0.08,0.09), metallic=0.7, roughness=0.4, normal_scale=0.05, normal_tex_scale=900)
leg_mat = make_material('leg_mat', base=(0.02,0.02,0.02), metallic=0.4, roughness=0.55)
rubber = make_material('rubber', base=(0.03,0.03,0.03), metallic=0.0, roughness=0.6)
glass = make_material('glass', base=(0.15,0.2,0.25), metallic=0.0, roughness=0.05, transmission=0.9, ior=1.5)
serum = make_material('serum', base=(0.3,0.15,0.05), metallic=0.0, roughness=0.15, transmission=0.2, ior=1.33, emission=2.0)
plastic = make_material('plastic', base=(0.12,0.12,0.13), metallic=0.0, roughness=0.5)
cap_mat = make_material('cap_mat', base=(0.5,0.1,0.08), metallic=0.8, roughness=0.35)
glow_amber = make_material('glow_amber', base=(0.9,0.6,0.1), metallic=0.0, roughness=0.2, emission=10.0)
webbing = make_material('webbing', base=(0.05,0.04,0.03), metallic=0.0, roughness=0.6, normal_scale=0.15, normal_tex_scale=600, sheen=0.1)
floor_mat = make_material('floor_mat', base=(0.01,0.01,0.01), metallic=0.0, roughness=0.8, normal_scale=0.05, normal_tex_scale=200)
dial_white = make_material('dial_white', base=(0.92,0.92,0.90), metallic=0.0, roughness=0.3)
tick_black = make_material('tick_black', base=(0.05,0.05,0.05), metallic=0.0, roughness=0.4)
button_red = make_material('button_red', base=(0.6,0.1,0.1), metallic=0.3, roughness=0.35, emission=1.5)
button_amber = make_material('button_amber', base=(0.7,0.5,0.1), metallic=0.3, roughness=0.35, emission=1.5)
button_green = make_material('button_green', base=(0.1,0.5,0.15), metallic=0.3, roughness=0.35, emission=1.5)
button_black = make_material('button_black', base=(0.05,0.05,0.05), metallic=0.4, roughness=0.35, emission=0.5)
lumbar_mat = make_material('lumbar_mat', base=(0.1,0.08,0.07), metallic=0.0, roughness=0.55, normal_scale=0.1, normal_tex_scale=800)

# ---------------------------------------------------------------- geometry
NLEGS = 5
LEGR = 0.33
for i in range(NLEGS):
    ang = i * (2*math.pi/NLEGS)
    x = LEGR*math.cos(ang); y = LEGR*math.sin(ang)
    tube(f'leg_{i}', (0,0,0.115), (x,y,0.115), r=0.024, mat=leg_mat, seg=24)
    # swivel housing with pin
    cyl(f'swivel_{i}', 0.012, 0.015, loc=(x,y,0.105), mat=frame_mat, seg=16)
    cyl(f'swivel_pin_{i}', 0.004, 0.018, loc=(x,y,0.098), mat=brushed, seg=12)
    # domed swivel head above wheel
    sph(f'swivel_dome_{i}', 0.016, loc=(x,y,0.095), mat=brushed, seg=16)
    # two curved fork plates (hug the wheel)
    for sgn in (-1, 1):
        off = sgn*0.025
        ox = x + off*math.cos(ang+math.pi/2); oy = y + off*math.sin(ang+math.pi/2)
        # fork plate: curved, 4mm thick, arcs over wheel
        box(f'castor_{i}_fork_{sgn}', 0.004, 0.015, 0.06, loc=(ox, oy, 0.065), mat=brushed, bevel=0.003, rot=(math.radians(15),0,ang+math.pi/2))
        box(f'castor_{i}_fork_top_{sgn}', 0.004, 0.015, 0.02, loc=(ox, oy, 0.09), mat=brushed, bevel=0.002, rot=(0,0,ang+math.pi/2))
    # through axle with caps
    axdir = (math.cos(ang+math.pi/2), math.sin(ang+math.pi/2), 0)
    tube(f'castor_{i}_axle', (x-0.04*axdir[0], y-0.04*axdir[1], 0.0375), (x+0.04*axdir[0], y+0.04*axdir[1], 0.0375), r=0.005, mat=brushed, seg=12)
    for sgn in (-1, 1):
        cx = x + sgn*0.042*axdir[0]; cy = y + sgn*0.042*axdir[1]
        cyl(f'castor_{i}_cap_{sgn}', 0.007, 0.006, loc=(cx, cy, 0.0375), mat=brushed, seg=12)
    # wheel: rubber tyre + hub face + hub cap
    cyl(f'castor_{i}_tyre', 0.0375, 0.032, loc=(x,y,0.0375), rot=(math.pi/2,0,ang+math.pi/2), mat=rubber, seg=40, bevel=0.002)
    cyl(f'castor_{i}_hub', 0.025, 0.01, loc=(x,y,0.0375), rot=(math.pi/2,0,ang+math.pi/2), mat=brushed, seg=24)
    cyl(f'castor_{i}_hubcap', 0.012, 0.005, loc=(x,y,0.0375), rot=(math.pi/2,0,ang+math.pi/2), mat=brushed, seg=16)
    # 8 grooves
    for k in range(8):
        tor(f'castor_{i}_groove_{k}', 0.0375, 0.0015, loc=(x,y,0.0375), rot=(math.pi/2,0,ang+math.pi/2), mat=rubber, seg=32)
    # leg tip: tapered, rounded
    cyl(f'leg_tip_{i}', 0.018, 0.015, loc=(x,y,0.105), mat=leg_mat, seg=16, bevel=0.003)

# gas column
cyl('gas_col', 0.048, 0.305, loc=(0,0,0.2675), mat=frame_mat, seg=32)
cyl('gas_sleeve', 0.052, 0.12, loc=(0,0,0.175), mat=frame_mat, seg=32)
tor('gas_collar', 0.055, 0.008, loc=(0,0,0.115), mat=frame_mat, seg=32)

# seat frame plate
box('seat_frame', 0.56, 0.54, 0.035, loc=(0,0,0.4525), mat=frame_mat, bevel=0.01)
# seat pad: overhangs frame slightly
box('seat_pad', 0.60, 0.58, 0.09, loc=(0,0,0.515), mat=leather, bevel=0.03, subdiv=1)

# back: back_pad curved, back_shell behind
# back_pad: 0.50 wide, 0.56 tall, 0.09 thick, curved to 0.6m radius, oxblood, top at 1.10m, reclined 8 deg
box('back_pad', 0.50, 0.09, 0.56, loc=(0, -0.26, 0.82), mat=leather, bevel=0.03, subdiv=1, rot=(math.radians(8),0,0))
# back_shell: 0.53 x 0.62 x 0.03 curved steel behind pad, matte black, rounded corners, 6mm inset bolts
box('back_shell', 0.53, 0.03, 0.62, loc=(0, -0.32, 0.80), mat=frame_mat, bevel=0.02, subdiv=1, rot=(math.radians(8),0,0))
# lumbar panel
box('lumbar_panel', 0.46, 0.02, 0.08, loc=(0, -0.24, 0.62), mat=lumbar_mat, bevel=0.01, rot=(math.radians(8),0,0))
# back uprights
for x in (-0.25, 0.25):
    tube(f'back_upright_{x}', (x, -0.27, 0.47), (x*1.05, -0.27-0.1, 0.47+0.66), r=0.02, mat=frame_mat, seg=16)

# headrest: 0.30 x 0.18 x 0.10 leather on two 0.025 steel posts rising from shell top, top at 1.32m
for x in (-0.12, 0.12):
    tube(f'head_post_{x}', (x, -0.32, 1.10), (x, -0.30, 1.30), r=0.0125, mat=frame_mat, seg=12)
box('headrest', 0.30, 0.10, 0.18, loc=(0, -0.28, 1.28), mat=leather, bevel=0.04, subdiv=1)

# head clamp: steel arms with hinge pins and padded jaw pods
for side, x in (('left', -0.14), ('right', 0.14)):
    cyl(f'pivot_pin_{side}', 0.006, 0.06, loc=(x, -0.34, 1.27), rot=(0, math.radians(90), 0), mat=brushed, seg=12)
    tube(f'clamp_arm_{side}', (x, -0.34, 1.27), (x, -0.20, 1.27), r=0.01, mat=frame_mat, seg=10)
    box(f'jaw_pod_{side}', 0.05, 0.02, 0.06, loc=(x, -0.18, 1.27), mat=frame_mat, bevel=0.005)
    box(f'jaw_pad_{side}', 0.04, 0.012, 0.05, loc=(x, -0.16, 1.27), mat=leather, bevel=0.003)

# armrests: both capped with same leather pad
for side in (-1, 1):
    x = side*0.30
    tube(f'arm_{side}', (x, -0.2, 0.47), (x, 0.2, 0.78), r=0.02, mat=frame_mat, seg=16)
    box(f'arm_pad_{side}', 0.05, 0.26, 0.09, loc=(x, 0, 0.78), mat=leather, bevel=0.02)
    tube(f'arm_support_{side}', (x, 0, 0.47), (x, 0, 0.78), r=0.018, mat=frame_mat, seg=16)

# ---------------------------------------------------------------- control panel (named objects) on right armrest top
cp_cx, cp_cy, cp_cz = 0.30, 0.0, 0.83
# panel_housing: 0.20 x 0.15 x 0.02, dark steel, bevelled, sitting on armrest top
box('panel_housing', 0.20, 0.02, 0.15, loc=(cp_cx, cp_cy, cp_cz), mat=panel_mat, bevel=0.004, rot=(0,0,0))
# panel_face: recessed 5mm, slightly lighter
box('panel_face', 0.18, 0.002, 0.13, loc=(cp_cx, cp_cy+0.005, cp_cz-0.005), mat=panel_face_mat, bevel=0.002, rot=(0,0,0))

# gauge position (center of face)
gx, gy, gz = cp_cx, cp_cy, cp_cz+0.005
# gauge_bezel: bevel ring
tor('gauge_bezel', 0.028, 0.002, loc=(gx, gy, gz), rot=(0,0,0), mat=brushed, seg=64)
# gauge_dial: flat white face
cyl('gauge_dial', 0.026, 0.002, loc=(gx, gy, gz-0.001), rot=(0,0,0), mat=dial_white, seg=48)
# gauge_ticks: 20 black tick bars around rim
tick_objs = []
for k in range(20):
    a = k * (2*math.pi/20)
    tx = gx + 0.024*math.cos(a)
    ty = gy + 0.024*math.sin(a)
    tz = gz
    o = box(f'_tick_{k}', 0.0015, 0.001, 0.005, loc=(tx, ty, tz), mat=tick_black, rot=(math.radians(30),0,math.degrees(a)))
    tick_objs.append(o)
join_objects(tick_objs, 'gauge_ticks')
# gauge_needle: black needle at 30 degrees
needle = box('gauge_needle', 0.006, 0.002, 0.025, loc=(gx, gy-0.002, gz-0.002), mat=tick_black, bevel=0)
needle.rotation_euler = (0, 0, math.radians(35))
bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
# gauge_glass: clear glass disc
cyl('gauge_glass', 0.028, 0.001, loc=(gx, gy, gz+0.002), rot=(0,0,0), mat=glass, seg=48)

# buttons: 18mm, 4mm chamfer, 2x2 grid in front of gauge, raised 6mm, inside housing
button_colors = [button_red, button_amber, button_green, button_black]
button_names = ['button_red','button_amber','button_green','button_black']
for i in range(4):
    bx = cp_cx - 0.04 + (i%2)*0.08
    by = cp_cy - 0.03 + (i//2)*0.04
    bz = cp_cz + 0.008
    b = cyl(button_names[i], 0.009, 0.005, loc=(bx, by, bz), rot=(0,0,0), mat=button_colors[i], seg=24, bevel=0.003)

# toggles on left edge of face
for i in range(2):
    tx = cp_cx - 0.08
    ty = cp_cy + 0.01 + i*0.04
    tz = cp_cz + 0.02 - i*0.03
    objs = []
    collar = tor(f'_toggle_collar_{i}', 0.006, 0.002, loc=(tx, ty, tz), rot=(0,0,0), mat=brushed, seg=24)
    objs.append(collar)
    lever = tube(f'_toggle_lever_{i}', (tx, ty, tz), (tx-0.01, ty+0.015, tz+0.025), r=0.003, mat=brushed, seg=12)
    lever.rotation_euler = (math.radians(20),0,0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    objs.append(lever)
    ball = sph(f'_toggle_ball_{i}', 0.004, loc=(tx-0.01, ty+0.018, tz+0.03), mat=brushed, seg=12)
    objs.append(ball)
    join_objects(objs, f'toggle_{i+1}')

# readout: glass box + "118" segments, INSIDE face under gauge
readout_objs = []
rg = box('_readout_glass', 0.06, 0.008, 0.03, loc=(cp_cx, cp_cy+0.04, cp_cz+0.002), mat=glass, bevel=0.002, rot=(0,0,0))
readout_objs.append(rg)
def seg_boxes(cx, cy, cz, rot, digit):
    segs = []
    w, h = 0.010, 0.022
    t = 0.002
    if digit in ('8',):
        segs.append(box('_s', w, t, t, loc=(cx, cy, cz + h/2), mat=glow_amber, bevel=0.0005, rot=rot))
    if digit in ('8',):
        segs.append(box('_s', w, t, t, loc=(cx, cy, cz), mat=glow_amber, bevel=0.0005, rot=rot))
    if digit in ('8',):
        segs.append(box('_s', w, t, t, loc=(cx, cy, cz - h/2), mat=glow_amber, bevel=0.0005, rot=rot))
    if digit in ('8',):
        segs.append(box('_s', t, t, h/2, loc=(cx - w/2, cy, cz + h/4), mat=glow_amber, bevel=0.0005, rot=rot))
    if digit in ('1','8'):
        segs.append(box('_s', t, t, h/2, loc=(cx + w/2, cy, cz + h/4), mat=glow_amber, bevel=0.0005, rot=rot))
    if digit in ('8',):
        segs.append(box('_s', t, t, h/2, loc=(cx - w/2, cy, cz - h/4), mat=glow_amber, bevel=0.0005, rot=rot))
    if digit in ('1','8'):
        segs.append(box('_s', t, t, h/2, loc=(cx + w/2, cy, cz - h/4), mat=glow_amber, bevel=0.0005, rot=rot))
    return segs
rot = (math.radians(30),0,0)
for j, d in enumerate('118'):
    dx = cp_cx + 0.02 - j*0.02
    segs = seg_boxes(dx, cp_cy+0.04, cp_cz+0.002, rot, d)
    readout_objs.extend(segs)
join_objects(readout_objs, 'readout')

# ---------------------------------------------------------------- serum rack on rear face of back shell
rack_y = -0.38
rack_z = 0.95
# brackets
tube('rack_bracket_left', (-0.18, -0.32, rack_z), (-0.18, rack_y, rack_z), r=0.012, mat=frame_mat, seg=12)
tube('rack_bracket_right', (0.18, -0.32, rack_z), (0.18, rack_y, rack_z), r=0.012, mat=frame_mat, seg=12)
# rails
tube('rack_rail_left', (-0.18, rack_y, rack_z-0.23), (-0.18, rack_y, rack_z+0.23), r=0.01, mat=brushed, seg=16)
tube('rack_rail_right', (0.18, rack_y, rack_z-0.23), (0.18, rack_y, rack_z+0.23), r=0.01, mat=brushed, seg=16)
# cross bars
tube('rack_top', (-0.18, rack_y, rack_z+0.23), (0.18, rack_y, rack_z+0.23), r=0.01, mat=frame_mat, seg=12)
tube('rack_bottom', (-0.18, rack_y, rack_z-0.23), (0.18, rack_y, rack_z-0.23), r=0.01, mat=frame_mat, seg=12)
# vial rods
for i in range(3):
    x = -0.18 + i*0.18
    tube(f'vial_rod_{i}', (x, rack_y, rack_z-0.23), (x, rack_y, rack_z+0.15), r=0.006, mat=brushed, seg=8)
# vials
for i in range(3):
    x = -0.18 + i*0.18
    cyl(f'vial_{i+1}', 0.019, 0.24, loc=(x, rack_y, rack_z), mat=glass, seg=32)
    # serum fill 60%
    cyl(f'vial_liq_{i}', 0.017, 0.144, loc=(x, rack_y, rack_z-0.048), mat=serum, seg=32)
    # cap
    cyl(f'vial_cap_{i}', 0.020, 0.020, loc=(x, rack_y, rack_z+0.13), mat=cap_mat, seg=24)
    # septum
    cyl(f'vial_septum_{i}', 0.017, 0.004, loc=(x, rack_y, rack_z+0.122), mat=rubber, seg=16)
    # needle
    tube(f'needle_{i}', (x, rack_y, rack_z+0.14), (x, rack_y, rack_z+0.02), r=0.008, mat=brushed, seg=12)
# drip chamber
cyl('drip_chamber', 0.015, 0.04, loc=(0, rack_y, rack_z-0.25), mat=glass, seg=16)
tube('drip_hose', (0, rack_y, rack_z-0.27), (0, -0.30, 0.70), r=0.003, mat=rubber, seg=8)

# ---------------------------------------------------------------- straps (4)
def buckle(name_prefix, loc, rot=(0,0,0)):
    x,y,z = loc
    box(f'{name_prefix}_frame', 0.05, 0.012, 0.04, loc=(x,y,z), mat=brushed, bevel=0.002, rot=rot)
    box(f'{name_prefix}_bar', 0.05, 0.004, 0.004, loc=(x,y,z), mat=brushed, rot=rot)
    box(f'{name_prefix}_tongue', 0.02, 0.002, 0.01, loc=(x+0.02, y, z-0.005), mat=brushed, rot=rot)
    box(f'{name_prefix}_keeper', 0.012, 0.004, 0.012, loc=(x+0.03, y, z), mat=brushed, bevel=0.001, rot=rot)

# 2 lap straps
for i, y in enumerate((-0.1, 0.1)):
    box(f'lap_strap_{i}', 0.52, 0.045, 0.004, loc=(0, y, 0.566), mat=webbing, bevel=0.001, rot=(math.radians(2),0,0))
    buckle(f'lap_buckle_{i}', (0.22, y, 0.566), (math.radians(2),0,0))
    box(f'lap_tail_{i}', 0.12, 0.03, 0.004, loc=(0.28, y, 0.564), mat=webbing, bevel=0.001, rot=(math.radians(2),0,0))
# 1 chest strap
box('chest_strap', 0.48, 0.004, 0.045, loc=(0, -0.26, 0.95), mat=webbing, bevel=0.001, rot=(math.radians(8),0,0))
buckle('chest_buckle', (0.20, -0.26, 0.95), (math.radians(8),0,0))
box('chest_tail', 0.12, 0.004, 0.03, loc=(0.23, -0.26, 0.948), mat=webbing, bevel=0.001, rot=(math.radians(8),0,0))
# 1 shin strap
box('shin_strap', 0.52, 0.045, 0.004, loc=(0, 0.0, 0.53), mat=webbing, bevel=0.001, rot=(math.radians(-2),0,0))
buckle('shin_buckle', (0.22, 0.0, 0.53), (math.radians(-2),0,0))
box('shin_tail', 0.12, 0.03, 0.004, loc=(0.28, 0.0, 0.528), mat=webbing, bevel=0.001, rot=(math.radians(-2),0,0))

# floor: large seamless plane
bpy.ops.mesh.primitive_plane_add(size=20, location=(0,0,-0.001))
floor = bpy.context.active_object; floor.name='floor'
floor.data.materials.append(floor_mat)

# ---------------------------------------------------------------- lighting
def add_light(name, typ, loc, energy, color=(1,1,1)):
    data = bpy.data.lights.new(name, type=typ)
    data.energy = energy; data.color = color
    obj = bpy.data.objects.new(name, data); bpy.context.collection.objects.link(obj)
    obj.location = loc; return obj
key = add_light('key', 'AREA', (2.5,2.0,2.0), 450, (1,0.97,0.92)); key.data.size = 1.2
fill = add_light('fill', 'AREA', (-2.0,1.0,1.5), 120, (0.9,0.95,1.0)); fill.data.size = 1.5
rim = add_light('rim', 'AREA', (0,2.5,-2.0), 350, (1,1,1)); rim.data.size = 0.8
rim2 = add_light('rim2', 'AREA', (0,-2.5,1.5), 600, (1,1,1)); rim2.data.size = 1.0

world = bpy.context.scene.world; world.use_nodes = True
wn = world.node_tree
for n in list(wn.nodes): wn.nodes.remove(n)
bg = wn.nodes.new('ShaderNodeBackground'); outw = wn.nodes.new('ShaderNodeOutputWorld')
bg.inputs['Color'].default_value = (0.005,0.005,0.008,1)
bg.inputs['Strength'].default_value = 0.15
wn.links.new(bg.outputs['Background'], outw.inputs['Surface'])

cam_data = bpy.data.cameras.new('camera'); cam_data.type = 'PERSP'; cam_data.angle = math.radians(32)
cam = bpy.data.objects.new('camera', cam_data); bpy.context.collection.objects.link(cam)
bpy.context.scene.camera = cam

# ---------------------------------------------------------------- framing
def chair_meshes():
    return [o for o in bpy.context.scene.objects if o.type=='MESH' and o.name!='floor']

def bbox_of(names):
    pts=[]
    for o in bpy.context.scene.objects:
        if o.type=='MESH' and (names is None or o.name in names):
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    if not pts: return None,None
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return (mn+mx)/2, mx-mn

def cp_target_names():
    names = set()
    for o in bpy.context.scene.objects:
        if o.type=='MESH' and (o.name.startswith('panel_') or o.name.startswith('gauge') or o.name.startswith('button_') or o.name.startswith('toggle_') or o.name=='readout'):
            names.add(o.name)
    return names

def serum_target_names():
    return set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and (o.name.startswith('vial_') or o.name=='serum_rack' or o.name.startswith('rack_bracket') or o.name.startswith('needle_') or o.name.startswith('rack_rail') or o.name.startswith('rack_top') or o.name.startswith('rack_bottom') or o.name.startswith('vial_rod') or o.name=='drip_chamber' or o.name=='drip_hose'))

def head_target_names():
    return set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and (o.name.startswith('jaw') or o.name.startswith('clamp_') or o.name.startswith('head_') or o.name=='headrest' or o.name.startswith('hinge_') or o.name.startswith('pivot_')))

TARGETS = {
 'seat_straps': {'seat_pad','lap_strap_0','lap_strap_1','chest_strap','shin_strap','lap_buckle_0','lap_buckle_1','chest_buckle','shin_buckle','lap_tail_0','lap_tail_1','chest_tail','shin_tail'},
}

VIEW_DIR = {
 'hero_front': Vector((0.85, 1.0, 0.45)),
 'seat_straps': Vector((0.4, 0.8, 0.6)),
 'head_clamp': Vector((0.1, 0.9, 0.05)),
 'serum_rig': Vector((0.0, -0.906, 0.423)),
 'control_panel': Vector((0.15, 0.45, 1.3)),
 'base_wheels': Vector((0.85, 0.9, 0.25)),
 'hero_dark': Vector((-0.8, 1.0, 0.35)),
}

DIST_OVERRIDE = {'serum_rig': 1.2}

def base_mesh_names():
    return set(o.name for o in bpy.context.scene.objects if o.type=='MESH' and (o.name.startswith('leg_') or o.name.startswith('castor_') or o.name.startswith('swivel_') or o.name.startswith('gas_') or o.name.startswith('leg_tip')))

def project_corners(center, size):
    from bpy_extras.object_utils import world_to_camera_view
    mn = center - size/2; mx = center + size/2
    corners = [Vector((x,y,z)) for x in (mn.x,mx.x) for y in (mn.y,mx.y) for z in (mn.z,mx.z)]
    xs=[]; ys=[]
    for c in corners:
        co = world_to_camera_view(bpy.context.scene, cam, c)
        xs.append(co.x); ys.append(co.y)
    return min(xs),max(xs),min(ys),max(ys)

def frame_target(target_names, v):
    center, size = bbox_of(target_names)
    r = size.length/2
    d = VIEW_DIR[v].normalized()
    cam.location = center + d*1.0
    cam.rotation_euler = (center - cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
    if v != 'serum_rig':
        for _ in range(30):
            x0,x1,y0,y1 = project_corners(center,size)
            cov = max(x1-x0, y1-y0)
            if cov <= 0: break
            factor = cov/0.75
            cam.location = center + (cam.location-center)*factor
            cam.rotation_euler = (center - cam.location).to_track_quat('-Z','Y').to_euler()
            bpy.context.view_layer.update()
            if abs(cov-0.75) < 0.002:
                break
    if v != 'serum_rig':
        x0,x1,y0,y1 = project_corners(center,size)
        cx = (x0+x1)/2; cy = (y0+y1)/2
        dist = (cam.location-center).length
        half_w = dist*math.tan(math.radians(16))
        half_h = half_w/1.6
        right = cam.matrix_world.to_3x3() @ Vector((1,0,0))
        up = cam.matrix_world.to_3x3() @ Vector((0,0,1))
        cam.location = cam.location + right*(cx-0.5)*2*half_w*0.5 + up*(cy-0.5)*2*half_h*0.5
        cam.rotation_euler = (center - cam.location).to_track_quat('-Z','Y').to_euler()
        bpy.context.view_layer.update()
    if v in DIST_OVERRIDE:
        d = (cam.location - center).normalized()
        cam.location = center + d * DIST_OVERRIDE[v]
        cam.rotation_euler = (center - cam.location).to_track_quat('-Z','Y').to_euler()
        bpy.context.view_layer.update()
    return center, r, size

def render_to(path, center, r):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED {path}")

os.makedirs(PREV, exist_ok=True)

name_map = {'hero_front':'hero_front.png','seat_straps':'seat_straps.png','head_clamp':'head_clamp.png','serum_rig':'serum_rig.png','control_panel':'control_panel.png','base_wheels':'base_wheels.png','hero_dark':'hero_dark.png'}

view = None
if '--view' in sys.argv:
    view = sys.argv[sys.argv.index('--view')+1]

def render_view(v):
    global cam
    if v == 'base_wheels':
        tn = base_mesh_names()
    elif v == 'head_clamp':
        tn = head_target_names()
    elif v == 'serum_rig':
        tn = serum_target_names()
    elif v == 'control_panel':
        tn = cp_target_names()
    elif v in ('hero_front','hero_dark'):
        tn = None
    else:
        tn = TARGETS[v]
    if tn is None:
        tn = set(o.name for o in chair_meshes())
    center,r,size = frame_target(tn, v)
    if v == 'hero_dark':
        world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.005,0.005,0.008,1)
        world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.15
        key.data.energy = 550; fill.data.energy = 150; rim.data.energy = 400
        try: rim2.data.energy = 0
        except: pass
    elif v == 'serum_rig':
        world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.005,0.005,0.008,1)
        world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.15
        key.data.energy = 350; fill.data.energy = 100; rim.data.energy = 250
        try: rim2.data.energy = 900
        except: pass
    else:
        world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.005,0.005,0.008,1)
        world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.15
        key.data.energy = 550; fill.data.energy = 150; rim.data.energy = 400
        try: rim2.data.energy = 0
        except: pass
    x0,x1,y0,y1 = project_corners(center, size)
    cov_x = x1-x0; cov_y = y1-y0
    print('VIEW', v, 'cov_x', round(cov_x,3), 'cov_y', round(cov_y,3), 'longest', round(max(cov_x,cov_y),3), 'center_ndc', (round((x0+x1)/2,3),round((y0+y1)/2,3)))
    out = os.path.join(PREV, name_map[v])
    panel_names = ['panel_housing','panel_face','gauge_bezel','gauge_dial','gauge_ticks','gauge_needle','gauge_glass','button_red','button_amber','button_green','button_black','toggle_1','toggle_2','readout']
    if '--norender' in sys.argv:
        # Panel bbox verification
        if view == 'control_panel' or view == 'hero_front':
            housing = bpy.data.objects.get('panel_housing')
            if housing:
                import mathutils
                def world_bbox(obj):
                    bb = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
                    xs = [v.x for v in bb]; ys = [v.y for v in bb]; zs = [v.z for v in bb]
                    return (min(xs),min(ys),min(zs)), (max(xs),max(ys),max(zs))
                hmin, hmax = world_bbox(housing)
                print("PANEL_BBOX (housing):", [round(v,4) for v in hmin], [round(v,4) for v in hmax])
                # housing local dims: 0.20 x 0.09 x 0.137 (w x d x h), center at origin
                hx, hy, hz = 0.10, 0.045, 0.0685  # half dims
                for n in panel_names:
                    o = bpy.data.objects.get(n)
                    if o and o.type=='MESH':
                        omin, omax = world_bbox(o)
                        # transform center to housing local space
                        center = (omin[0]+omax[0])/2, (omin[1]+omax[1])/2, (omin[2]+omax[2])/2
                        local = housing.matrix_world.inverted() @ mathutils.Vector(center)
                        margin_ok = (abs(local.x) <= hx-0.008 and abs(local.z) <= hz-0.008)
                        print(f"  {n}: min={[round(v,4) for v in omin]} max={[round(v,4) for v in omax]} local_center=({round(local.x,4)},{round(local.y,4)},{round(local.z,4)}) margin_ok={margin_ok}")
        return
    render_to(out, center, r)

if view:
    render_view(view)
else:
    for v in ['hero_front','seat_straps','head_clamp','serum_rig','control_panel','base_wheels','hero_dark']:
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

# ---------------------------------------------------------------- export
for obj in list(bpy.data.objects):
    if obj.type == 'MESH':
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        try: bpy.ops.object.convert(target='MESH')
        except Exception as e: print('convert skip', obj.name, e)
        obj.select_set(False)

bpy.ops.export_scene.gltf(
    filepath=MODEL, export_format='GLB', use_selection=False, export_apply=True,
    export_materials='EXPORT', export_image_format='AUTO',
    export_draco_mesh_compression_enable=False,
)
print("EXPORTED", MODEL)
print("TRIS", sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'))

panel_names = ['panel_housing','panel_face','gauge_bezel','gauge_dial','gauge_ticks','gauge_needle','gauge_glass','button_red','button_amber','button_green','button_black','toggle_1','toggle_2','readout']
print("PANEL_OBJECTS:")
for n in panel_names:
    o = bpy.data.objects.get(n)
    if o and o.type=='MESH':
        print(f"  {n}: verts={len(o.data.vertices)} tris={len(o.data.polygons)}")
    else:
        print(f"  {n}: MISSING")
print("DONE")
