import bpy, bmesh, os, math
from mathutils import Vector, Matrix

ROOT = "/workspace/chats/f810ccacde4a924bdf2ebef6"
TEX = os.path.join(ROOT, "assets", "textures", "part-1")
PREV = os.path.join(ROOT, "assets", "previews", "part-1")
MODEL = os.path.join(ROOT, "assets", "models", "part-1", "p1-01-serum-chair.glb")
DEPS = os.path.join(ROOT, "scratchpad", "deps", "usr", "lib", "x86_64-linux-gnu")

# ---------------------------------------------------------------- materials
def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for collection in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.curves, bpy.data.lights, bpy.data.cameras):
        for b in list(collection):
            collection.remove(b)

def node(nt, typ, loc=(0,0), **kw):
    n = nt.nodes.new(typ)
    n.location = loc
    for k,v in kw.items():
        if hasattr(n, k):
            setattr(n, k, v)
    return n

def link(nt, a, b):
    nt.links.new(a, b)

def make_material(name, base=(0.1,0.1,0.1), metallic=0.0, roughness=0.5, aniso=0.0,
                  normal_scale=0.0, normal_tex_scale=100.0, sheen=0.0, emission=0.0,
                  transmission=0.0, ior=1.45, alpha=1.0, image_color=None, image_normal=None,
                  image_rough=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    bsdf = node(nt, 'ShaderNodeBsdfPrincipled', (300,0))
    out = node(nt, 'ShaderNodeOutputMaterial', (600,0))
    link(nt, bsdf.outputs['BSDF'], out.inputs['Surface'])

    bsdf.inputs['Base Color'].default_value = (*base, 1)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    try:
        bsdf.inputs['Anisotropic'].default_value = aniso
        bsdf.inputs['Anisotropic Rotation'].default_value = 0.25
    except KeyError:
        pass
    try:
        bsdf.inputs['Sheen Weight'].default_value = sheen
    except KeyError:
        pass
    try:
        bsdf.inputs['Transmission Weight'].default_value = transmission
        bsdf.inputs['IOR'].default_value = ior
    except KeyError:
        pass
    if emission > 0:
        bsdf.inputs['Emission Color'].default_value = (*base, 1)
        bsdf.inputs['Emission Strength'].default_value = emission
    if alpha < 1.0:
        mat.blend_method = 'BLEND'

    # procedural roughness variation (low contrast)
    if image_rough is None:
        tex = node(nt, 'ShaderNodeTexNoise', (-500, 100))
        tex.inputs['Scale'].default_value = normal_tex_scale * 0.5
        ramp = node(nt, 'ShaderNodeValToRGB', (-250, 100))
        ramp.color_ramp.elements[0].position = 0.35
        ramp.color_ramp.elements[0].color = (roughness*0.85,)*3 + (1,)
        ramp.color_ramp.elements[1].position = 0.65
        ramp.color_ramp.elements[1].color = (min(0.6, roughness*1.15),)*3 + (1,)
        link(nt, tex.outputs['Fac'], ramp.inputs['Fac'])
        link(nt, ramp.outputs['Color'], bsdf.inputs['Roughness'])

    # procedural normal (pebbled for leather, scratches for steel)
    if normal_scale > 0 and image_normal is None:
        ntex = node(nt, 'ShaderNodeTexNoise', (-500, -150))
        ntex.inputs['Scale'].default_value = normal_tex_scale
        bump = node(nt, 'ShaderNodeBump', (-250, -150))
        bump.inputs['Strength'].default_value = normal_scale
        link(nt, ntex.outputs['Fac'], bump.inputs['Height'])
        link(nt, bump.outputs['Normal'], bsdf.inputs['Normal'])

    # no image textures: procedural only

    # edge wear: lighten base color at edges using pointiness
    geo = node(nt, 'ShaderNodeNewGeometry', (-900, 450))
    rampw = node(nt, 'ShaderNodeValToRGB', (-650, 450))
    rampw.color_ramp.elements[0].position = 0.45
    rampw.color_ramp.elements[0].color = (0.6,0.6,0.6,1)
    rampw.color_ramp.elements[1].position = 0.75
    rampw.color_ramp.elements[1].color = (0.05,0.05,0.05,1)
    link(nt, geo.outputs['Pointiness'], rampw.inputs['Fac'])
    mixc = node(nt, 'ShaderNodeMixRGB', (-400, 450))
    mixc.blend_type = 'MIX'
    mixc.inputs['Fac'].default_value = 0.35
    link(nt, rampw.outputs['Color'], mixc.inputs['Color1'])
    # base color input to mix2
    bc = node(nt, 'ShaderNodeRGB', (-550, 400))
    bc.outputs[0].default_value = (*base, 1)
    link(nt, bc.outputs[0], mixc.inputs['Color2'])
    # if no image color, use mixc as base color
    if not image_color:
        link(nt, mixc.outputs['Color'], bsdf.inputs['Base Color'])

    return mat

def add_obj(name, mesh, loc=(0,0,0), rot=(0,0,0), scale=(1,1,1), mat=None, parent=None):
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    obj.scale = scale
    if mat is not None:
        if obj.data.materials:
            obj.data.materials[0] = mat
        else:
            obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj

def primitive_mesh(name, kind, size, segments=24):
    if kind == 'cube':
        bpy.ops.mesh.primitive_cube_add(size=1)
    elif kind == 'cylinder':
        bpy.ops.mesh.primitive_cylinder_add(radius=size[0], depth=size[1], vertices=segments)
    elif kind == 'sphere':
        bpy.ops.mesh.primitive_uv_sphere_add(radius=size[0], segments=segments, ring_count=segments//2)
    elif kind == 'torus':
        bpy.ops.mesh.primitive_torus_add(major_radius=size[0], minor_radius=size[1], abso_major_rad=size[0], abso_minor_rad=size[1])
    elif kind == 'cone':
        bpy.ops.mesh.primitive_cone_add(radius1=size[0], radius2=size[2], depth=size[1], vertices=segments)
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.shade_smooth()
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    return mesh

def box(name, sx, sy, sz, loc=(0,0,0), mat=None, bevel=0.02, subdiv=0):
    mesh = primitive_mesh(name, 'cube', (1,1,1))
    obj = add_obj(name, mesh, loc, scale=(sx,sy,sz), mat=mat)
    if bevel > 0:
        mod = obj.modifiers.new('bevel', 'BEVEL')
        mod.width = bevel
        mod.segments = 3
    if subdiv > 0:
        mod = obj.modifiers.new('subsurf', 'SUBSURF')
        mod.levels = subdiv
        mod.render_levels = subdiv
    return obj

def cyl(name, r, depth, loc=(0,0,0), rot=(0,0,0), mat=None, seg=24):
    mesh = primitive_mesh(name, 'cylinder', (r, depth), segments=seg)
    return add_obj(name, mesh, loc, rot=rot, mat=mat)

def sph(name, r, loc=(0,0,0), mat=None, seg=16):
    mesh = primitive_mesh(name, 'sphere', (r,0), segments=seg)
    return add_obj(name, mesh, loc, mat=mat)

def tor(name, major, minor, loc=(0,0,0), rot=(0,0,0), mat=None, seg=24):
    mesh = primitive_mesh(name, 'torus', (major, minor), segments=seg)
    return add_obj(name, mesh, loc, rot=rot, mat=mat)

def make_curve_tube(name, points, radius, mat):
    curve = bpy.data.curves.new(name, type='CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = radius
    curve.bevel_resolution = 8
    spline = curve.splines.new('BEZIER')
    spline.bezier_points.add(len(points)-1)
    for i,p in enumerate(points):
        bp = spline.bezier_points[i]
        bp.co = Vector(p)
        bp.handle_left_type = 'AUTO'
        bp.handle_right_type = 'AUTO'
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.convert(target='MESH')
    obj = bpy.context.active_object
    obj.name = name
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return obj

# ---------------------------------------------------------------- setup
clear_scene()

bpy.context.scene.render.engine = 'CYCLES'
bpy.context.scene.cycles.samples = 24
bpy.context.scene.cycles.use_denoising = False
bpy.context.scene.render.resolution_x = 1600
bpy.context.scene.render.resolution_y = 1000
bpy.context.scene.render.image_settings.file_format = 'PNG'

# materials
steel = make_material('steel', base=(0.05,0.055,0.06), metallic=1.0, roughness=0.32, aniso=0.75,
                     normal_scale=0.05, normal_tex_scale=300)
leather = make_material('leather', base=(0.16,0.09,0.05), metallic=0.0, roughness=0.42, aniso=0.0,
                       normal_scale=0.08, normal_tex_scale=900, sheen=0.15)
glass = make_material('glass', base=(0.85,0.92,0.95), metallic=0.0, roughness=0.02, transmission=0.92, ior=1.45)
rubber = make_material('rubber', base=(0.03,0.03,0.03), metallic=0.0, roughness=0.6)
brass = make_material('brass', base=(0.7,0.55,0.2), metallic=1.0, roughness=0.28, aniso=0.4)
plastic = make_material('plastic', base=(0.08,0.08,0.09), metallic=0.0, roughness=0.5)
serum = make_material('serum', base=(0.2,0.8,0.75), metallic=0.0, roughness=0.15, transmission=0.6, ior=1.33, emission=0.15)
concrete = make_material('concrete', base=(0.12,0.12,0.13), metallic=0.0, roughness=0.6)
label_mat = make_material('label_mat', base=(0.95,0.95,0.95), metallic=0.0, roughness=0.4, normal_scale=0.05, normal_tex_scale=200)
plate_mat = make_material('plate_mat', base=(0.3,0.32,0.35), metallic=0.6, roughness=0.4, aniso=0.3, normal_scale=0.05, normal_tex_scale=300)
stencil_mat = make_material('stencil_mat', base=(0.92,0.92,0.9), metallic=0.0, roughness=0.5)
stamp_mat = make_material('stamp_mat', base=(0.7,0.2,0.2), metallic=0.0, roughness=0.5)
glow_mat = make_material('glow_mat', base=(0.3,0.9,0.85), metallic=0.0, roughness=0.2, emission=2.0)

# ---------------------------------------------------------------- geometry
# base plate (rounded)
base = box('base_plate', 1.25, 0.08, 0.95, loc=(0,0.04,0), mat=steel, bevel=0.06, subdiv=1)
base_detail = box('base_wheels', 1.0, 0.08, 0.40, loc=(0,0.04,-0.28), mat=steel, bevel=0.03)

# cross brace under column
for ang in (0, 90):
    b = box(f'brace_{ang}', 0.9, 0.04, 0.06, loc=(0,0.06,0), mat=steel, bevel=0.01)
    b.rotation_euler = (0, math.radians(ang), 0)

# hydraulic column
col = cyl('hydraulic_col', 0.07, 0.75, loc=(0,0.42,0), mat=steel, seg=32)
for i in range(4):
    tor(f'col_ring_{i}', 0.085, 0.012, loc=(0, 0.15+i*0.18, 0), mat=steel, seg=32)

# studio floor with slight reflection
floor = bpy.data.meshes.new('floor')
import bmesh as _bm
_bm_ = _bm.new()
_bm_.verts.new((-3,0,-3)); _bm_.verts.new((3,0,-3)); _bm_.verts.new((3,0,3)); _bm_.verts.new((-3,0,3))
_bm_.faces.new(_bm_.verts)
_bm_.to_mesh(floor); _bm_.free()
fo = bpy.data.objects.new('floor', floor)
bpy.context.collection.objects.link(fo)
fmat = make_material('floor_mat', base=(0.05,0.05,0.055), metallic=0.1, roughness=0.35)
fo.data.materials.append(fmat)
# castors with fork, axle, tyre tread
def castor(name, x, z, swivel):
    # bracket
    br = box(f'{name}_bracket', 0.12, 0.06, 0.10, loc=(x,0.05,z), mat=steel, bevel=0.01)
    # swivel plate
    if swivel:
        sp = cyl(f'{name}_swivel_plate', 0.04, 0.015, loc=(x,0.08,z), mat=steel, seg=16)
    # fork plates
    for dx in (-0.035, 0.035):
        pl = box(f'{name}_plate_{dx}', 0.012, 0.13, 0.06, loc=(x+dx,0.13,z), mat=steel, bevel=0.005)
    # axle
    ax = cyl(f'{name}_axle', 0.01, 0.10, loc=(x,0.13,z), rot=(0, math.pi/2, 0), mat=steel, seg=16)
    # wheel hub
    wh = cyl(f'{name}_wheel', 0.05, 0.04, loc=(x,0.13,z), rot=(math.pi/2,0,0), mat=steel, seg=24)
    # tyre
    ty = tor(f'{name}_tyre', 0.055, 0.012, loc=(x,0.13,z), rot=(math.pi/2,0,0), mat=rubber, seg=24)
    # tread marks
    for i in range(8):
        ang = i*math.pi/4
        tx = x + 0.055*math.cos(ang)
        tz = z + 0.055*math.sin(ang)
        td = box(f'{name}_tread_{i}', 0.004, 0.004, 0.015, loc=(tx,0.13,tz), mat=rubber, bevel=0)
        td.rotation_euler = (0, ang, 0)
    if swivel:
        lk = box(f'{name}_lock', 0.03, 0.02, 0.03, loc=(x+0.06,0.10,z), mat=steel, bevel=0.003)
    # bolt
    bt = sph(f'{name}_bolt', 0.012, loc=(x,0.18,z), mat=steel, seg=12)

for (x,z,sw) in [(-0.45,-0.35,True),(0.45,-0.35,True),(-0.45,0.35,False),(0.45,0.35,False)]:
    castor(f'castor_{"f" if z<0 else "r"}_{ "l" if x<0 else "r"}', x, z, sw)

# seat frame tubes
def tube(name, a, b, r=0.03, mat=steel):
    v = (Vector(b)-Vector(a))
    mid = ((Vector(a)+Vector(b))/2)
    length = v.length
    # cylinder along Z then rotate
    obj = cyl(name, r, length, loc=mid, mat=mat, seg=20)
    # align to v
    obj.rotation_mode = 'QUATERNION'
    z = Vector((0,0,1))
    q = z.rotation_difference(v)
    obj.rotation_quaternion = q
    return obj

# back frame
tube('frame_back_left', (-0.45,0.55,-0.35), (-0.45,1.25,-0.35))
tube('frame_back_right', (0.45,0.55,-0.35), (0.45,1.25,-0.35))
tube('frame_top', (-0.45,1.25,-0.35), (0.45,1.25,-0.35))
tube('frame_mid', (-0.45,0.95,-0.35), (0.45,0.95,-0.35))
# armrests
tube('armrest_left', (-0.45,0.85,-0.35), (-0.45,0.85,0.45))
tube('armrest_right', (0.45,0.85,-0.35), (0.45,0.85,0.45))
tube('front_rail', (-0.45,0.55,0.4), (0.45,0.55,0.4))
# welds and beaded weld lines
for loc in [(-0.45,1.25,-0.35),(0.45,1.25,-0.35),(-0.45,0.85,-0.35),(0.45,0.85,-0.35),(-0.45,0.55,0.4),(0.45,0.55,0.4)]:
    sph('weld_'+str(loc), 0.035, loc=loc, mat=steel, seg=12)
    tor('weldbead_'+str(loc), 0.04, 0.008, loc=loc, mat=steel, seg=16)
# hex screw caps on castor brackets
for (x,z) in [(-0.45,-0.35),(0.45,-0.35),(-0.45,0.35),(0.45,0.35)]:
    cyl(f'hexcap_{x}_{z}', 0.012, 0.015, loc=(x,0.06,z), mat=steel, seg=6)
# gussets at corners
for loc in [(-0.45,0.85,-0.35),(0.45,0.85,-0.35)]:
    g = box('gusset_'+str(loc), 0.08,0.08,0.08, loc=loc, mat=steel, bevel=0.01)
    g.rotation_euler = (0, math.pi/4, 0)

# seat pad
seat = box('seat_pad', 0.85, 0.12, 0.65, loc=(0,0.62,0.05), mat=leather, bevel=0.04, subdiv=2)
# backrest
back = box('backrest', 0.88, 0.62, 0.12, loc=(0,0.95,-0.32), mat=leather, bevel=0.04, subdiv=2)
# headrest
head = box('headrest', 0.55, 0.18, 0.14, loc=(0,1.32,-0.30), mat=leather, bevel=0.05, subdiv=2)
# head clamp arms
for x in (-0.28, 0.28):
    tube(f'clamp_arm_{x}', (x,1.32,-0.30), (x,1.32,-0.12), r=0.025, mat=steel)
    sph(f'clamp_pad_{x}', 0.03, loc=(x,1.32,-0.10), mat=rubber, seg=12)

# footrests
for x in (-0.25, 0.25):
    fr = box(f'footrest_{x}', 0.22, 0.06, 0.18, loc=(x,0.50,0.42), mat=leather, bevel=0.03, subdiv=1)
    # hinge
    h = cyl(f'footrest_hinge_{x}', 0.018, 0.24, loc=(x,0.47,0.34), rot=(0, math.pi/2,0), mat=steel, seg=16)

# wrist cuffs
def cuff(name, loc, rot_y=0):
    pad = box(f'{name}_pad', 0.16, 0.08, 0.10, loc=loc, mat=leather, bevel=0.02, subdiv=1)
    pad.rotation_euler = (0, rot_y, 0)
    # buckle
    bk = box(f'{name}_buckle', 0.06, 0.04, 0.08, loc=(loc[0]+0.05, loc[1], loc[2]), mat=steel, bevel=0.005)
    bk.rotation_euler = (0, rot_y, 0)
    # rivets
    for i in range(3):
        sph(f'{name}_rivet_{i}', 0.008, loc=(loc[0]-0.04+i*0.04, loc[1]+0.03, loc[2]+0.05), mat=steel, seg=8)
    # hinge
    hi = cyl(f'{name}_hinge', 0.012, 0.12, loc=(loc[0], loc[1]-0.02, loc[2]), rot=(math.pi/2,0,0), mat=steel, seg=12)
    # screw caps
    for i in range(2):
        cyl(f'{name}_screw_{i}', 0.006, 0.01, loc=(loc[0]-0.04+i*0.08, loc[1]-0.02, loc[2]+0.06), mat=steel, seg=6)
    # stitching line (thin cylinder)
    st = cyl(f'{name}_stitch', 0.003, 0.16, loc=(loc[0], loc[1]+0.045, loc[2]), rot=(0, math.pi/2,0), mat=leather, seg=8)
    # adjustment slots (dark planes)
    for i in range(2):
        sl = box(f'{name}_slot_{i}', 0.03, 0.002, 0.01, loc=(loc[0]-0.02+i*0.04, loc[1]+0.02, loc[2]+0.055), mat=plastic, bevel=0)
    return pad

cuff('wrist_left', (-0.55,0.78,0.25), rot_y=0.3)
cuff('wrist_right', (0.55,0.78,0.25), rot_y=-0.3)
cuff('ankle_left', (-0.30,0.42,0.42), rot_y=0.2)
cuff('ankle_right', (0.30,0.42,0.42), rot_y=-0.2)

# straps from frame to cuffs
tube('strap_wl', (-0.45,0.85,0.2), (-0.55,0.78,0.25), r=0.012, mat=rubber)
tube('strap_wr', (0.45,0.85,0.2), (0.55,0.78,0.25), r=0.012, mat=rubber)
tube('strap_al', (-0.35,0.55,0.35), (-0.30,0.42,0.42), r=0.012, mat=rubber)
tube('strap_ar', (0.35,0.55,0.35), (0.30,0.42,0.42), r=0.012, mat=rubber)

# serum manifold
tube('manifold', (-0.75,1.05,-0.15), (-0.35,1.05,-0.15), r=0.022, mat=brass)
for i in range(4):
    x = -0.68 + i*0.11
    # vial holder
    tube(f'holder_{i}', (x,1.05,-0.15), (x,0.95,-0.05), r=0.015, mat=brass)
    # screw fitting
    tor(f'fitting_{i}', 0.02, 0.006, loc=(x,1.0,-0.1), mat=brass, seg=16)
    # vial glass
    v = cyl(f'vial_glass_{i}', 0.016, 0.09, loc=(x,0.90,-0.02), mat=glass, seg=24)
    # liquid
    liq = cyl(f'vial_liquid_{i}', 0.014, 0.055, loc=(x,0.88,-0.02), mat=serum, seg=24)
    # label band (slightly larger cylinder)
    lb = cyl(f'vial_label_{i}', 0.0175, 0.03, loc=(x,0.90,-0.02), mat=label_mat, seg=24)
    # cap
    cap = cyl(f'vial_cap_{i}', 0.018, 0.012, loc=(x,0.95,-0.02), mat=brass, seg=24)
    # knurled ring
    kr = tor(f'vial_knurl_{i}', 0.019, 0.004, loc=(x,0.945,-0.02), mat=steel, seg=24)
    # rubber septum
    sep = cyl(f'vial_septum_{i}', 0.015, 0.004, loc=(x,0.948,-0.02), mat=rubber, seg=16)
    # clamp bolt
    bolt = cyl(f'vial_bolt_{i}', 0.004, 0.02, loc=(x,0.96,-0.02), rot=(math.pi/2,0,0), mat=steel, seg=8)
    sph(f'vial_bolt_head_{i}', 0.006, loc=(x,0.96,-0.01), mat=steel, seg=8)

# tubes from manifold to cuffs
make_curve_tube('serum_tube_0', [(-0.68,0.95,-0.05), (-0.62,0.85,0.1), (-0.55,0.78,0.2)], 0.006, rubber)
make_curve_tube('serum_tube_1', [(-0.57,0.95,-0.05), (-0.50,0.85,0.1), (-0.30,0.42,0.42)], 0.006, rubber)
# brass connectors at cuffs
for loc in [(-0.55,0.78,0.25), (0.55,0.78,0.25), (-0.30,0.42,0.42), (0.30,0.42,0.42)]:
    tor('connector_'+str(loc), 0.012, 0.004, loc=loc, mat=brass, seg=16)

# control panel
cp = box('control_panel', 0.22, 0.18, 0.02, loc=(0.35,0.82,-0.28), mat=plastic, bevel=0.01)
cp.data.materials[0] = make_material('panel_dark', base=(0.12,0.13,0.15), metallic=0.2, roughness=0.45)
# gauge
gauge = cyl('gauge_face', 0.07, 0.012, loc=(0.35,0.84,-0.266), rot=(0,0,0), mat=make_material('gauge_dark', base=(0.05,0.05,0.06), metallic=0.4, roughness=0.3), seg=32)
# needle
needle = box('gauge_needle', 0.003, 0.06, 0.003, loc=(0.35,0.84,-0.266), mat=steel, bevel=0)
needle.rotation_euler = (0,0,0.5)
# readout
ro = box('readout_glow', 0.16, 0.05, 0.003, loc=(0.35,0.76,-0.266), mat=glow_mat, bevel=0.002)
# gauge tick marks (numbered face)
for i in range(12):
    ang = i*math.pi/6
    tx = 0.35 + 0.06*math.cos(ang)
    ty = 0.84 + 0.06*math.sin(ang)
    tk = box(f'gauge_tick_{i}', 0.004, 0.012, 0.002, loc=(tx,ty,-0.264), mat=steel, bevel=0)
    tk.rotation_euler = (0,0,ang)
# buttons with caps
for i in range(3):
    b = cyl(f'button_{i}', 0.016, 0.012, loc=(0.28+i*0.07,0.76,-0.266), rot=(0,0,0), mat=rubber, seg=16)
    cap = sph(f'button_cap_{i}', 0.014, loc=(0.28+i*0.07,0.76,-0.260), mat=plastic, seg=12)
# switches
for i in range(2):
    s = box(f'switch_{i}', 0.02, 0.025, 0.01, loc=(0.30+i*0.07,0.82,-0.266), mat=plastic, bevel=0.002)
# label plate
lp = box('control_label', 0.20, 0.06, 0.003, loc=(0.35,0.70,-0.266), mat=plate_mat, bevel=0.002)

# stencilled 118 decal on base (text geometry, no image texture)
txt = bpy.data.curves.new('stencil_text','FONT')
txt.body = '118'
txtob = bpy.data.objects.new('base_stencil', txt)
bpy.context.collection.objects.link(txtob)
txtob.location = (-0.45, 0.085, 0.30)
txtob.rotation_euler = (math.pi/2, 0, 0)
txtob.scale = (0.12, 0.12, 0.12)
bpy.context.view_layer.objects.active = txtob
txtob.select_set(True)
bpy.ops.object.convert(target='MESH')
txtob.data.materials.append(stencil_mat)
# agency stamp decal
st2 = box('agency_stamp', 0.12, 0.003, 0.12, loc=(0.45,0.085,0.30), mat=stamp_mat, bevel=0)
# riveted plate
rp = box('riveted_plate', 0.2, 0.01, 0.1, loc=(0.45,0.09,0.15), mat=plate_mat, bevel=0.005)
for i in range(4):
    sph(f'plate_rivet_{i}', 0.006, loc=(0.38+i*0.047,0.095,0.12+i%2*0.06), mat=steel, seg=8)

# overhead arm holding serum
tube('serum_arm', (0.45,1.25,-0.35), (-0.7,1.05,-0.15), r=0.025, mat=steel)
sph('serum_arm_joint', 0.03, loc=(0.45,1.25,-0.35), mat=steel, seg=12)

# leather stitching lines on seat/back
for y in (0.68,):
    cyl('stitch_seat', 0.003, 0.7, loc=(0,y,0.05), rot=(0,0,0), mat=leather, seg=8)
# back stitching
for z in (-0.32,):
    cyl('stitch_back', 0.003, 0.6, loc=(0,0.95,z+0.07), rot=(math.pi/2,0,0), mat=leather, seg=8)

# ---------------------------------------------------------------- lighting
def add_light(name, typ, loc, energy, color=(1,1,1)):
    data = bpy.data.lights.new(name, type=typ)
    data.energy = energy
    data.color = color
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    return obj

key = add_light('key', 'AREA', (2.5,2.0,2.0), 800, (1,0.97,0.92))
key.data.size = 1.2
fill = add_light('fill', 'AREA', (-2.0,1.0,1.5), 350, (0.9,0.95,1.0))
fill.data.size = 1.5
rim = add_light('rim', 'AREA', (0,2.5,-2.0), 500, (1,1,1))
rim.data.size = 0.8

# world HDRI-ish (neutral)
world = bpy.context.scene.world
world.use_nodes = True
wn = world.node_tree
for n in list(wn.nodes):
    wn.nodes.remove(n)
bg = wn.nodes.new('ShaderNodeBackground')
outw = wn.nodes.new('ShaderNodeOutputWorld')
bg.inputs['Color'].default_value = (0.08,0.08,0.09,1)
bg.inputs['Strength'].default_value = 0.6
wn.links.new(bg.outputs['Background'], outw.inputs['Surface'])

# camera
cam_data = bpy.data.cameras.new('camera')
cam_data.type = 'PERSP'
cam_data.angle = math.radians(32)
cam = bpy.data.objects.new('camera', cam_data)
bpy.context.collection.objects.link(cam)
bpy.context.scene.camera = cam

VIEW_DIRS = {
    'seat_pad': (1,0.6,1),
    'headrest': (1,0.5,1),
    'vial_glass_0': (0.8,0.4,1),
    'control_panel': (0,0,1),
    'base_plate': (1,0.45,1),
    'base_wheels': (1,0.8,1),
}
def frame_object(obj_name):
    obj = bpy.data.objects[obj_name]
    bbox = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    center = sum(bbox, Vector()) / 8
    r = max((v - center).length for v in bbox)
    if r < 0.01:
        r = 0.1
    fov = math.radians(32)
    dist = 1.35 * r / math.sin(fov/2)
    vd = VIEW_DIRS.get(obj_name, (1,0.7,1))
    d = Vector(vd).normalized()
    cam.location = center + d * dist
    direction = center - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    return center, r

def frame_scene():
    # bounding box of all mesh objects
    pts = []
    for obj in bpy.data.objects:
        if obj.type == 'MESH':
            for c in obj.bound_box:
                pts.append(obj.matrix_world @ Vector(c))
    if not pts:
        return Vector((0,0,0)), 1.0
    center = sum(pts, Vector()) / len(pts)
    r = max((p - center).length for p in pts)
    fov = math.radians(32)
    dist = 1.35 * r / math.sin(fov/2)
    d = Vector((1,1,1)).normalized()
    cam.location = center + d * dist
    direction = center - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    return center, r

# ---------------------------------------------------------------- render previews
os.makedirs(PREV, exist_ok=True)

def render_to(path, frame_func, *args):
    center, r = frame_func(*args)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED {path} center={center} r={r}")
    return center, r

import sys
view = None
if '--view' in sys.argv:
    i = sys.argv.index('--view')
    view = sys.argv[i+1]

name_map = {'hero_front':'hero_front.png','seat_straps':'seat_straps.png','head_clamp':'head_clamp.png','serum_rig':'serum_rig.png','control_panel':'control_panel.png','base_wheels':'base_wheels.png','hero_dark':'hero_dark.png'}
view_map = {'hero_front':(frame_scene,()),'seat_straps':(frame_object,('seat_pad',)),'head_clamp':(frame_object,('headrest',)),'serum_rig':(frame_object,('vial_glass_0',)),'control_panel':(frame_object,('control_panel',)),'base_wheels':(frame_object,('base_wheels',)),'hero_dark':(frame_scene,())}

def render_view(v):
    if v == 'hero_dark':
        world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.02,0.02,0.025,1)
        world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.15
        key.data.energy = 300
        fill.data.energy = 120
        rim.data.energy = 400
    fmap, args = view_map[v]
    render_to(os.path.join(PREV, name_map[v]), fmap, *args)

if view:
    render_view(view)
else:
    for v in ['hero_front','seat_straps','head_clamp','serum_rig','control_panel','base_wheels','hero_dark']:
        render_view(v)

# restore lights for safety
key.data.energy = 800
fill.data.energy = 350
rim.data.energy = 500

# ---------------------------------------------------------------- bake textures for GLB
# We'll bake roughness/normal for steel and leather materials using a temp merged object.
def bake_material(mat_name, suffix_color=None):
    pass

# For now save blend
blend_path = os.path.join(ROOT, "assets", "source", "p1-01-serum-chair.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print("SAVED BLEND", blend_path)

# ---------------------------------------------------------------- export GLB
# Apply modifiers by converting objects to mesh
for obj in list(bpy.data.objects):
    if obj.type == 'MESH':
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        try:
            bpy.ops.object.convert(target='MESH')
        except Exception as e:
            print('convert skip', obj.name, e)
        obj.select_set(False)

# export
bpy.ops.export_scene.gltf(
    filepath=MODEL,
    export_format='GLB',
    use_selection=False,
    export_apply=True,
    export_materials='EXPORT',
    export_image_format='AUTO',
    export_draco_mesh_compression_enable=False,
    export_draco_mesh_compression_level=6,
)
print("EXPORTED", MODEL)
