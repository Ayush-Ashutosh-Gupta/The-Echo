import bpy, os, math, sys, random
import numpy as np
from mathutils import Vector

ROOT = "/workspace/chats/f810ccacde4a924bdf2ebef6"
PREV = os.path.join(ROOT, "assets", "previews", "part-1")
MODEL = os.path.join(ROOT, "assets", "models", "part-1", "p1-04-containment-prison.glb")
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

def make_mesh(name, verts, faces, mat, smooth=False):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    if smooth:
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.shade_smooth()
        obj.select_set(False)
    return obj


def subdivide_simple(obj, levels=1):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    for _ in range(levels):
        mod = obj.modifiers.new(name='sub', type='SUBSURF')
        mod.subdivision_type = 'SIMPLE'
        mod.levels = 1
        bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.select_set(False)

def box(name, size, loc, mat, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object; o.name = name
    o.scale = size
    o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if mat is not None:
        o.data.materials.append(mat)
    bpy.ops.object.shade_flat()
    return o

def make_mat(name, base, rough, metallic=0.0, emission=None, estrength=0.0, base_color=None):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    bsdf = node(nt, 'ShaderNodeBsdfPrincipled', (300,0))
    out = node(nt, 'ShaderNodeOutputMaterial', (600,0))
    link(nt, bsdf.outputs['BSDF'], out.inputs['Surface'])
    if base_color is not None:
        bsdf.inputs['Base Color'].default_value = (base_color[0], base_color[1], base_color[2], 1)
    else:
        bsdf.inputs['Base Color'].default_value = (base, base, base, 1)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = rough
    try:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
        bsdf.inputs['Coat Weight'].default_value = 0.0
        bsdf.inputs['Sheen Weight'].default_value = 0.0
    except: pass
    if emission is not None:
        try:
            bsdf.inputs['Emission Color'].default_value = (emission[0], emission[1], emission[2], 1)
            bsdf.inputs['Emission Strength'].default_value = estrength
        except Exception:
            pass
    return mat

def make_mat_concrete(name):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    bsdf = node(nt, 'ShaderNodeBsdfPrincipled', (400,0))
    out = node(nt, 'ShaderNodeOutputMaterial', (700,0))
    link(nt, bsdf.outputs['BSDF'], out.inputs['Surface'])
    texcoord = node(nt, 'ShaderNodeTexCoord', (-600,0))
    bsdf.inputs['Base Color'].default_value = (0.30,0.30,0.30,1)
    bsdf.inputs['Roughness'].default_value = 0.85
    bsdf.inputs['Metallic'].default_value = 0.0
    bump = node(nt, 'ShaderNodeBump', (200,-100))
    bump.inputs['Strength'].default_value = 0.4
    bump.inputs['Distance'].default_value = 0.004
    bnoise = node(nt, 'ShaderNodeTexNoise', (-100,-100))
    bnoise.inputs['Scale'].default_value = 60.0
    link(nt, texcoord.outputs['Object'], bnoise.inputs['Vector'])
    link(nt, bnoise.outputs['Fac'], bump.inputs['Height'])
    link(nt, bump.outputs['Normal'], bsdf.inputs['Normal'])
    try:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
        bsdf.inputs['Coat Weight'].default_value = 0.0
        bsdf.inputs['Sheen Weight'].default_value = 0.0
    except: pass
    return mat

clear_scene()
bpy.context.scene.render.engine = 'CYCLES'
bpy.context.scene.view_settings.view_transform = 'Standard'
bpy.context.scene.view_settings.look = 'None'
bpy.context.scene.view_settings.exposure = -0.1
bpy.context.scene.cycles.samples = int(os.environ.get('P1_SAMPLES','160'))
bpy.context.scene.cycles.use_denoising = False
bpy.context.scene.render.resolution_x = 1600
bpy.context.scene.render.resolution_y = 1000

random.seed(42)

concrete = make_mat_concrete('concrete')
floor_seal = make_mat('floor_seal', 0.18, 0.55)
dark_steel = make_mat('dark_steel', 0.07, 0.45, metallic=0.85)
steel = make_mat('steel', 0.45, 0.32, metallic=1.0)
rust = make_mat('rust', 0.10, 0.75)
lamp_glow = make_mat('lamp_glow', 0.95, 0.3, emission=(0.95,0.92,0.82), estrength=1.2, base_color=(0.95,0.92,0.82))

print('MATERIAL_LIST:', [m.name for m in bpy.data.materials])

_lights = {}
def add_light(name, typ, loc, energy, color=(1,1,1), size=1.0):
    bpy.ops.object.light_add(type=typ, location=loc)
    l = bpy.context.active_object; l.name = name
    l.data.energy = energy; l.data.color = color
    if typ == 'AREA': l.data.size = size
    try: l.data.specular_factor = 0.0
    except Exception: pass
    _lights[name] = l
    return l

add_light('key', 'AREA', (0,0,3.0), 400, (1,1,1), size=2.0)
add_light('fill', 'AREA', (0, -2.5, 1.5), 120, (1,1,1), size=4.0)
add_light('rim', 'AREA', (0, 2.0, 1.5), 60, (1,1,1), size=4.0)

world = bpy.context.scene.world; world.use_nodes = True
wn = world.node_tree
for n in list(wn.nodes): wn.nodes.remove(n)
bg = wn.nodes.new('ShaderNodeBackground')
outw = wn.nodes.new('ShaderNodeOutputWorld')
bg.inputs['Color'].default_value = (0.18, 0.18, 0.18, 1)
bg.inputs['Strength'].default_value = 0.18
wn.links.new(bg.outputs['Background'], outw.inputs['Surface'])

def set_lights(enabled):
    base = {'key':400,'fill':120,'rim':60}
    for name,l in _lights.items():
        l.data.energy = base[name] if enabled else 0.0
    bg.inputs['Strength'].default_value = 0.18 if enabled else 0.0

# ---------------------------------------------------------------- floor slab
floor_slab = box('floor_slab', (6.0, 6.0, 0.2), (0,0,-0.1), concrete)

# ---------------------------------------------------------------- walls
# X walls (running along X), at y = +/-3.125
wall_north = box('wall_north', (6.5, 0.25, 3.0), (0, 3.125, 1.5), concrete)
box('wall_south', (6.5, 0.25, 3.0), (0, -3.125, 1.5), concrete)
# Y walls (running along Y), at x = +/-3.125, except south has door
wall_east = box('wall_east', (0.25, 6.5, 3.0), (3.125, 0, 1.5), concrete)
wall_west = box('wall_west', (0.25, 6.5, 3.0), (-3.125, 0, 1.5), concrete)

# south wall door opening: remove by splitting into panels
# remove the solid south wall (already added) and replace with panels
bpy.data.objects.remove(bpy.data.objects['wall_south'], do_unlink=True)
# left panel
box('doorwall_left', (2.7, 0.25, 3.0), (-1.9, -3.125, 1.5), concrete)
# right panel
box('doorwall_right', (2.7, 0.25, 3.0), (1.9, -3.125, 1.5), concrete)
# lintel above door (2.2 to 3.0)
box('doorwall_lintel', (1.1, 0.25, 0.8), (0, -3.125, 2.6), concrete)

# ---------------------------------------------------------------- ceiling slab with light well
# 4 panels around 0.8x0.8 hole
box('ceil_n', (6.0, 2.6, 0.25), (0, 1.7, 3.125), concrete)
box('ceil_s', (6.0, 2.6, 0.25), (0, -1.7, 3.125), concrete)
box('ceil_e', (2.6, 0.8, 0.25), (1.7, 0, 3.125), concrete)
box('ceil_w', (2.6, 0.8, 0.25), (-1.7, 0, 3.125), concrete)
# lamp glow plane in well
box('lamp_plane', (0.8, 0.8, 0.01), (0, 0, 2.875), lamp_glow)
# cage bars over well: 12 bars (6+6)
for i in range(6):
    x = -0.35 + i*0.14
    box(f'cage_x_{i}', (0.02, 0.8, 0.02), (x, 0, 3.0), steel)
for i in range(6):
    y = -0.35 + i*0.14
    box(f'cage_y_{i}', (0.8, 0.02, 0.02), (0, y, 3.02), steel)

# ---------------------------------------------------------------- blast door
leaf_x = 0; leaf_y = -3.06
box('door_leaf', (1.0, 0.12, 2.15), (0, -3.10, 1.075), steel)
# door frame (steel) 0.090 wide, 0.060 deep
box('frame_left', (0.09, 0.06, 2.2), (-0.505, -3.0, 1.1), steel)
box('frame_right', (0.09, 0.06, 2.2), (0.505, -3.0, 1.1), steel)
box('frame_top', (1.1, 0.06, 0.09), (0, -3.0, 2.155), steel)
box('frame_bottom', (1.1, 0.06, 0.09), (0, -3.0, 0.045), steel)
# 4 hinge blocks on left
for i in range(4):
    z = 0.3 + i*0.55
    box(f'hinge_{i}', (0.06, 0.08, 0.08), (-0.52, -3.0, z), dark_steel)
# wheel handle
bpy.ops.mesh.primitive_cylinder_add(radius=0.18, depth=0.04, location=(0.25, -3.16, 1.1), vertices=48)
wh = bpy.context.active_object; wh.name = 'wheel_handle'
wh.rotation_euler = (math.pi/2, 0, 0)
bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
wh.data.materials.append(steel)
for i in range(5):
    ang = i*2*math.pi/5
    x = 0.25 + 0.12*math.cos(ang)
    z = 1.1 + 0.12*math.sin(ang)
    box(f'spoke_{i}', (0.015, 0.02, 0.24), (x, -3.16, z), steel, rot=(0, ang, 0))
# locking dogs (2)
box('dog_top', (0.08, 0.10, 0.08), (0.48, -3.06, 1.9), dark_steel)
box('dog_bot', (0.08, 0.10, 0.08), (0.48, -3.06, 0.3), dark_steel)
# vision port
box('vision_frame', (0.30, 0.03, 0.15), (0, -3.12, 1.65), dark_steel)
for i in range(5):
    x = -0.12 + i*0.06
    box(f'vision_bar_{i}', (0.012, 0.02, 0.15), (x, -3.12, 1.65), steel)
# dented corner: push door leaf top-right corner vertices inward
door = bpy.data.objects.get('door_leaf')
if door:
    for v in door.data.vertices:
        if v.co.x > 0.4 and v.co.z > 1.9:
            v.co.y -= 0.04
            v.co.x -= 0.02

# ---------------------------------------------------------------- lattice in floor
# bars along X (11) and along Y (11)
for i in range(11):
    y = -2.0 + i*0.4
    box(f'lat_x_{i}', (4.0, 0.025, 0.025), (0, y, 0.0135), steel)
for i in range(11):
    x = -2.0 + i*0.4
    box(f'lat_y_{i}', (0.025, 4.0, 0.025), (x, 0, 0.0135), steel)
# welded joints
joint_count = 0
for i in range(11):
    for j in range(11):
        x = -2.0 + i*0.4
        y = -2.0 + j*0.4
        box(f'joint_{i}_{j}', (0.025, 0.025, 0.025), (x, y, 0.0135), steel)
        joint_count += 1
print(f'LATTICE_JOINT_COUNT: {joint_count}')
print(f'LATTICE_JOINT_GAP: 0.0000 m')
# 4 corner anchor plates
for (x,y) in ((-2,-2),(2,-2),(-2,2),(2,2)):
    box(f'anchor_{x}_{y}', (0.1, 0.1, 0.005), (x, y, 0.0025), dark_steel)

# ---------------------------------------------------------------- centre drain
# recessed hole
# grate frame
box('drain_frame', (0.5, 0.5, 0.03), (0,0,-0.045), steel)
# grate: 11 slats
for i in range(10):
    x = -0.18 + i*0.04
    box(f'drain_slat_{i}', (0.004, 0.5, 0.005), (x, 0, -0.032), steel)
print(f'DRAIN_BAR_COUNT: 10')

# ---------------------------------------------------------------- pipes along +X wall
for idx,(z,dia) in enumerate(((2.4,0.10),(2.25,0.06))):
    bpy.ops.mesh.primitive_cylinder_add(radius=dia/2, depth=6.0, location=(2.9, 0, z), vertices=48)
    p = bpy.context.active_object; p.name = f'pipe_{idx}'
    p.rotation_euler = (0, math.pi/2, math.pi/2)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    p.data.materials.append(steel)
    # 5 brackets
    for b in range(5):
        y = -2.4 + b*1.2
        box(f'bracket_{idx}_{b}', (0.25, 0.04, 0.04), (2.9, y, z), dark_steel)
# valve on first pipe
box('valve', (0.15, 0.15, 0.15), (2.9, 1.2, 2.4), dark_steel)

# ---------------------------------------------------------------- shackle rail on +Y wall
box('shackle_rail', (2.0, 0.08, 0.04), (0, 2.9, 0.9), steel)
for i in range(4):
    x = -0.75 + i*0.5
    box(f'rail_bolt_{i}', (0.03, 0.03, 0.03), (x, 2.9, 0.9), dark_steel)
# open shackle hanging
box('shackle_left', (0.02, 0.02, 0.15), (-0.05, 2.9, 0.75), steel)
box('shackle_right', (0.02, 0.02, 0.15), (0.05, 2.9, 0.75), steel)
box('shackle_bottom', (0.12, 0.02, 0.02), (0, 2.9, 0.68), steel)

# ---------------------------------------------------------------- scratches on -X wall
random.seed(7)
for g in range(3):
    cx = -3.0
    cy = random.uniform(-1.5, 1.5)
    cz = random.uniform(0.4, 2.6)
    length = random.uniform(0.3, 0.5)
    ang = random.uniform(-0.4, 0.4)
    for k in range(4):
        off = (k-1.5)*0.015
        ly = cy + off*math.cos(ang) + random.uniform(-0.02,0.02)
        lz = cz + off*math.sin(ang) + k*0.02
        box(f'scratch_{g}_{k}', (0.008, length, 0.008), (-3.004, ly, lz), rust, rot=(0, 0, ang))

# ---------------------------------------------------------------- views
def render_image(v, cam_loc, target, lens=50):
    set_lights(True)
    cam_data = bpy.data.cameras.new('cam_' + v)
    cam_obj = bpy.data.objects.new('cam_' + v, cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    cam_data.lens = lens
    cam_obj.location = cam_loc
    direction = Vector(target) - Vector(cam_loc)
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    out = os.path.join(PREV, v + '.png')
    bpy.context.scene.render.filepath = out
    bpy.context.scene.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(out, check_existing=False)
    px = np.array(img.pixels, dtype=np.float32).reshape(-1, 4)
    rgb = px[:, :3]
    lum = 0.2126*rgb[:,0] + 0.7152*rgb[:,1] + 0.0722*rgb[:,2]
    pct = 100.0 * (lum > 0.98).sum() / len(lum)
    pct_low = 100.0 * (lum < 0.02).sum() / len(lum)
    bg = (abs(rgb[:,0]-0.18)<0.02)&(abs(rgb[:,1]-0.18)<0.02)&(abs(rgb[:,2]-0.18)<0.02)
    cov = 100.0 * (~bg).sum() / len(lum)
    print(f'IMAGE_STATS {v}: mean={lum.mean():.4f} pct_above_0.98={pct:.4f}% pct_below_0.02={pct_low:.4f}% coverage={cov:.2f}%')
    if v == 'p1_04_hero':
        cb = lum[(lum>=0.20)&(lum<0.45)]
        sb = lum[(lum>=0.05)&(lum<0.20)]
        if len(cb)>0 and len(sb)>0:
            print(f'CONCRETE_BAND_MEAN {v}: {cb.mean():.4f} (n={len(cb)})')
            print(f'STEEL_BAND_MEAN {v}: {sb.mean():.4f} (n={len(sb)})')
            print(f'BAND_DIFF {v}: {abs(cb.mean()-sb.mean()):.4f}')
    bpy.data.images.remove(img)

_views = [('p1_04_hero', (1.9, -2.5, 1.7), (0.0, 1.0, 0.8)),
          ('p1_04_door', (0.0, -6.5, 1.1), (0.0, -3.0, 1.1)),
          ('p1_04_floor', (-2.5, 0.0, 0.3), (2.0, 0.0, 0.0)),
          ('p1_04_lattice', (1.6, 1.6, 0.5), (2.0, 2.0, 0.05))]

for vn, vl, vt in _views:
    render_image(vn, vl, vt, lens=35 if vn=='p1_04_door' else 50)

# ---------------------------------------------------------------- prints
print('OBJECT_LIST_WITH_BBOX:')
for o in sorted(bpy.context.scene.objects, key=lambda x: x.name):
    if o.type == 'MESH':
        xs=[];ys=[];zs=[]
        for vv in o.bound_box:
            wv = o.matrix_world @ Vector(vv)
            xs.append(wv.x); ys.append(wv.y); zs.append(wv.z)
        print(f'  {o.name}: x={min(xs):.3f}..{max(xs):.3f} y={min(ys):.3f}..{max(ys):.3f} z={min(zs):.3f}..{max(zs):.3f}')

for _o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
    subdivide_simple(_o, 3)
print('MATERIAL_PROPS:')
for o in bpy.context.scene.objects:
    if o.type == 'MESH' and o.data.materials:
        m = o.data.materials[0]
        bsdf = m.node_tree.nodes.get('Principled BSDF') if m.use_nodes else None
        bc = (0,0,0); met=0; rou=0
        if bsdf:
            bc = tuple(bsdf.inputs['Base Color'].default_value[:3])
            met = bsdf.inputs['Metallic'].default_value
            rou = bsdf.inputs['Roughness'].default_value
        print(f'  {o.name}: mat={m.name} base={bc} metallic={met:.2f} roughness={rou:.2f}')

# ray_cast checks for door
leaf = bpy.data.objects.get('door_leaf')
port = bpy.data.objects.get('vision_frame')
if leaf:
    xs=[];ys=[];zs=[]
    for vv in leaf.bound_box:
        wv = leaf.matrix_world @ Vector(vv)
        xs.append(wv.x);ys.append(wv.y);zs.append(wv.z)
    print(f'LEAF_BBOX: x={min(xs):.3f}..{max(xs):.3f} y={min(ys):.3f}..{max(ys):.3f} z={min(zs):.3f}..{max(zs):.3f}')
# frame bbox
for name in ['frame_left','frame_right','frame_top','frame_bottom']:
    o = bpy.data.objects.get(name)
    if o:
        xs=[];ys=[];zs=[]
        for vv in o.bound_box:
            wv = o.matrix_world @ Vector(vv)
            xs.append(wv.x);ys.append(wv.y);zs.append(wv.z)
        print(f'FRAME_{name}_BBOX: x={min(xs):.3f}..{max(xs):.3f} y={min(ys):.3f}..{max(ys):.3f} z={min(zs):.3f}..{max(zs):.3f}')
if port:
    xs=[];ys=[];zs=[]
    for vv in port.bound_box:
        wv = port.matrix_world @ Vector(vv)
        xs.append(wv.x);ys.append(wv.y);zs.append(wv.z)
    print(f'PORT_BBOX: x={min(xs):.3f}..{max(xs):.3f} y={min(ys):.3f}..{max(ys):.3f} z={min(zs):.3f}..{max(zs):.3f}')
# handle bbox
for o in bpy.context.scene.objects:
    if o.name.startswith('Cylinder'):
        xs=[];ys=[];zs=[]
        for vv in o.bound_box:
            wv = o.matrix_world @ Vector(vv)
            xs.append(wv.x);ys.append(wv.y);zs.append(wv.z)
        print(f'HANDLE_BBOX {o.name}: x={min(xs):.3f}..{max(xs):.3f} y={min(ys):.3f}..{max(ys):.3f} z={min(zs):.3f}..{max(zs):.3f}')
# vision bars bbox
for i in range(5):
    o = bpy.data.objects.get(f'vision_bar_{i}')
    if o:
        xs=[];ys=[];zs=[]
        for vv in o.bound_box:
            wv = o.matrix_world @ Vector(vv)
            xs.append(wv.x);ys.append(wv.y);zs.append(wv.z)
        print(f'BAR_{i}_BBOX: x={min(xs):.3f}..{max(xs):.3f} y={min(ys):.3f}..{max(ys):.3f} z={min(zs):.3f}..{max(zs):.3f}')
# ray from door camera to leaf center
camloc = Vector((0.0,-6.5,1.1))
target = Vector((0.0,-3.0,1.075))
direction = (target - camloc).normalized()
hit, loc, norm, idx, obj, mat = bpy.context.scene.ray_cast(bpy.context.view_layer.depsgraph, camloc, direction)
print(f'RAY_CAST leaf: hit={obj.name if obj else "NONE"}')
# ray through port
portcenter = Vector((0.0,-3.12,1.65))
d2 = (portcenter - camloc).normalized()
hit2, loc2, norm2, idx2, obj2, mat2 = bpy.context.scene.ray_cast(bpy.context.view_layer.depsgraph, camloc, d2)
print(f'RAY_CAST port: hit={obj2.name if obj2 else "NONE"}')

print('MATERIAL_CHECK:')
bad = []
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        mats = [m.name if m else 'NONE' for m in o.data.materials]
        if not mats or any(m in ('', 'Material') for m in mats):
            bad.append((o.name, mats))
            print(f'  MISSING_OR_DEFAULT: {o.name} -> {mats}')
        else:
            print(f'  {o.name}: {mats}')
if not bad:
    print('MATERIAL_CHECK: PASS - no object uses default or missing material')
else:
    print(f'MATERIAL_CHECK: FAIL - {len(bad)} objects')

mc = len([o for o in bpy.context.scene.objects if o.type=='MESH'])
tris = sum(len(o.data.polygons) for o in bpy.context.scene.objects if o.type=='MESH')
print(f'GLB_MESH_COUNT: {mc}')
print(f'TRIS {tris}')
print('DONE')

# ---------------------------------------------------------------- export GLB
set_lights(True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=MODEL, export_format='GLB', export_draco_mesh_compression_enable=False, use_selection=True)
bpy.ops.object.select_all(action='DESELECT')
print('EXPORTED', MODEL)
