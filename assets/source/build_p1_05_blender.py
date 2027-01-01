import bpy, os, math, sys, random
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

ROOT = "/workspace/chats/f810ccacde4a924bdf2ebef6"
PREV = os.path.join(ROOT, "assets", "previews", "part-1")
MODEL = os.path.join(ROOT, "assets", "models", "part-1", "p1-05-corridor-lockers.glb")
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

def subdivide_simple(obj, levels=2):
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

clear_scene()
bpy.context.scene.render.engine = 'CYCLES'
bpy.context.scene.view_settings.view_transform = 'Standard'
bpy.context.scene.view_settings.look = 'None'
bpy.context.scene.view_settings.exposure = -1.3
bpy.context.scene.cycles.samples = int(os.environ.get('P1_SAMPLES','160'))
bpy.context.scene.cycles.use_denoising = False
bpy.context.scene.render.resolution_x = 1600
bpy.context.scene.render.resolution_y = 1000

random.seed(42)

concrete = make_mat('concrete', 0.30, 0.30, metallic=0.85)
painted_steel = make_mat('painted_steel', 0.28, 0.28, metallic=0.60)
dark_steel = make_mat('dark_steel', 0.10, 0.10, metallic=0.45)
steel = make_mat('steel', 0.42, 0.42, metallic=0.38)
rust = make_mat('rust', 0.12, 0.12, metallic=0.75, base_color=(0.32,0.14,0.06))
lamp_glow = make_mat('lamp_glow', 0.95, 0.30, emission=(0.95,0.92,0.82), estrength=1.2, base_color=(0.95,0.92,0.82))
concrete_dark = make_mat('concrete_dark', 0.12, 0.90, metallic=0.0)
concrete_chip = make_mat('concrete_chip', 0.45, 0.80, metallic=0.0)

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

add_light('key', 'AREA', (6.0, 0.0, 6.0), 400, (1,1,1), size=8.0)
add_light('fill', 'AREA', (6.0, -2.5, 1.5), 150, (1,1,1), size=4.0)
add_light('rim', 'AREA', (6.0, 2.0, 1.5), 250, (1,1,1), size=4.0)
add_light('dimfill', 'AREA', (6.0, 0.0, 2.0), 0, (1,1,1), size=6.0)
rake_light = add_light('rake', 'AREA', (12.0, -1.5, 1.3), 0, (1,1,1), size=1.0)
rake_light.rotation_euler = (math.pi/2, 0, 0)

world = bpy.context.scene.world; world.use_nodes = True
wn = world.node_tree
for n in list(wn.nodes): wn.nodes.remove(n)
bg = wn.nodes.new('ShaderNodeBackground')
outw = wn.nodes.new('ShaderNodeOutputWorld')
bg.inputs['Color'].default_value = (0.18, 0.18, 0.18, 1)
bg.inputs['Strength'].default_value = 0.18
wn.links.new(bg.outputs['Background'], outw.inputs['Surface'])

def set_lights(enabled, dim=False, rake=False):
    dimfill_e = 800 if (dim and rake) else (40 if dim else 0)
    base = {'key':400,'fill':150,'rim':250,'dimfill': dimfill_e, 'rake': (1200 if rake else 0)}
    for name,l in _lights.items():
        try:
            l.data.energy = base[name] if enabled else 0.0
        except Exception:
            pass
    try:
        wn = bpy.context.scene.world.node_tree
        _bg = wn.nodes.get('Background')
        if _bg is not None:
            _bg.inputs['Strength'].default_value = 0.18 if enabled else 0.0
    except Exception:
        pass

# ---------------------------------------------------------------- floor with centre channel
floor_left = box('floor_left', (12.0, 1.125, 0.2), (6.0, -0.6375, -0.1), concrete)
floor_right = box('floor_right', (12.0, 1.125, 0.2), (6.0, 0.6375, -0.1), concrete)
channel_floor = box('channel_floor', (12.0, 0.15, 0.17), (6.0, 0.0, -0.115), concrete)

# grating bars as one mesh (300 bars, transverse, pitch 0.040)
verts = []
faces = []
for i in range(300):
    x0 = i*0.04
    x1 = x0 + 0.01
    y0 = -0.075
    y1 = 0.075
    z0 = -0.030
    z1 = 0.010
    base = len(verts)
    verts += [
        (x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
        (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1),
    ]
    faces += [
        (base+0,base+1,base+2,base+3),
        (base+4,base+5,base+6,base+7),
        (base+0,base+1,base+5,base+4),
        (base+2,base+3,base+7,base+6),
        (base+1,base+2,base+6,base+5),
        (base+0,base+3,base+7,base+4),
    ]
grating = make_mesh('drain_grating', verts, faces, steel)

# expansion joints every 2.0 m
for i in range(6):
    x = 2.0 + i*2.0
    box(f'joint_{i}', (0.004, 2.4, 0.003), (x, 0.0, -0.0015), concrete)

# ---------------------------------------------------------------- walls
wall_north = box('wall_north', (12.5, 0.25, 2.8), (6.0, 1.325, 1.4), concrete)
wall_south = box('wall_south', (12.5, 0.25, 2.8), (6.0, -1.325, 1.4), concrete)
wall_west = box('wall_west', (0.25, 2.9, 2.8), (-0.125, 0.0, 1.4), concrete)
wall_east = box('wall_east', (0.25, 2.9, 2.8), (12.125, 0.0, 1.4), concrete)

# ---------------------------------------------------------------- locker row along +Y wall
plinth = box('locker_plinth', (3.2, 0.5, 0.1), (6.0, 0.95, 0.05), concrete)
rust_lockers = {2, 5}
for i in range(8):
    x = 4.4 + i*0.4
    box(f'locker_body_{i}', (0.4, 0.5, 1.8), (x, 0.95, 1.0), painted_steel)
    # door
    hinge_x = x - 0.2
    hinge_y = 0.70
    if i == 3:
        ang = math.radians(35)
        cx = hinge_x + 0.2*math.cos(ang)
        cy = hinge_y - 0.2*math.sin(ang)
        box(f'locker_door_{i}', (0.4, 0.02, 1.8), (cx, cy, 1.0), painted_steel, rot=(0,0,-ang))
        # number plate on door
        px = hinge_x + 0.2*math.cos(ang)
        py = hinge_y - 0.2*math.sin(ang) - 0.011
        box(f'locker_plate_{i}', (0.06, 0.001, 0.03), (px, py, 1.2), steel, rot=(0,0,-ang))
    else:
        box(f'locker_door_{i}', (0.4, 0.02, 1.8), (x, 0.70, 1.0), painted_steel)
        box(f'locker_plate_{i}', (0.06, 0.001, 0.03), (x, 0.689, 1.2), steel)
    # louvre slats near top
    for s in range(6):
        z = 1.55 + s*0.04
        box(f'locker_louvre_{i}_{s}', (0.36, 0.02, 0.02), (x, 0.69, z), painted_steel)
    # handle + hasp
    box(f'locker_handle_{i}', (0.04, 0.04, 0.12), (x, 0.68, 1.0), dark_steel)
    box(f'locker_hasp_{i}', (0.03, 0.02, 0.06), (x, 0.66, 1.0), dark_steel)
    # shelf inside open locker
    if i == 3:
        box(f'locker_shelf_{i}', (0.36, 0.45, 0.02), (x, 0.95, 1.35), painted_steel)
    # rust streaks
    if i in rust_lockers:
        for r in range(3):
            box(f'rust_streak_{i}_{r}', (0.005, 0.005, random.uniform(0.15,0.35)), (x - 0.1 + r*0.1, 0.69, 1.35), rust)

# dark inside for open locker
box('locker_interior_3', (0.36, 0.46, 1.7), (4.4+3*0.4, 0.95, 1.0), dark_steel)

# ---------------------------------------------------------------- maintenance hatch on -Y wall
# hatch proud of inner face (y between -1.20 and -1.10)
box('hatch_frame', (0.68, 0.04, 0.98), (6.0, -1.18, 1.10), steel)
box('hatch_leaf', (0.60, 0.01, 0.90), (6.0, -1.153, 1.10), painted_steel)
for h in range(2):
    z = 0.75 + h*0.7
    box(f'hatch_hinge_{h}', (0.04, 0.04, 0.12), (5.72, -1.15, z), dark_steel)
for b in range(4):
    if b < 2:
        x = 5.78
    else:
        x = 6.22
    z = 0.75 + (b%2)*0.7
    box(f'hatch_bolt_{b}', (0.03, 0.03, 0.03), (x, -1.14, z), dark_steel)
box('hatch_rib', (0.5, 0.02, 0.04), (6.0, -1.14, 1.10), dark_steel)

# ---------------------------------------------------------------- conduits on -Y wall
for dia, z in ((0.06, 2.3), (0.036, 2.2)):
    bpy.ops.mesh.primitive_cylinder_add(radius=dia/2, depth=12.0, location=(6.0, -1.22, z), vertices=16)
    c = bpy.context.active_object
    c.name = 'conduit_large' if dia==0.06 else 'conduit_small'
    c.rotation_euler = (0, math.pi/2, 0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    c.data.materials.append(steel)
    for b in range(8):
        x = 0.75 + b*1.5
        lbl = 'large' if dia==0.06 else 'small'
    box(f'bracket_{lbl}_{b}', (0.04, 0.12, 0.04), (x, -1.20, z), dark_steel)

# ---------------------------------------------------------------- strip lights
for x in (1.5, 6.0, 10.5):
    box(f'strip_housing_{x}', (1.2, 0.12, 0.06), (x, 0.0, 2.77), painted_steel)
    box(f'strip_panel_{x}', (1.16, 0.10, 0.005), (x, 0.0, 2.74), lamp_glow)

# ---------------------------------------------------------------- scratches on +X end wall (real grooves)
random.seed(7)
sets = [
    (0.0, 1.15, math.radians(-30), 3, 0.7, 0.010, 0.008),
    (-0.7, 1.35, math.radians(-25), 4, 0.8, 0.012, 0.010),
    (0.6, 1.05, math.radians(-35), 3, 0.6, 0.009, 0.007),
    (-0.2, 1.55, math.radians(-28), 4, 0.75, 0.011, 0.009),
]
si = 0
for (yc, zc, ang, n, L, w, d) in sets:
    for k in range(n):
        off = (k - (n-1)/2)*0.016
        gy = yc + off*(-math.sin(ang))
        gz = zc + off*math.cos(ang)
        gx = 12.0 + d/2.0
        box(f'groove_{si}', (d, L, w), (gx, gy, gz), concrete_dark, rot=(ang, 0, 0))
        # chipped rim (4 edges)
        box(f'rimt_{si}', (0.002, L, 0.004), (11.999, gy, gz + w/2 + 0.002), concrete_chip, rot=(ang, 0, 0))
        box(f'rimb_{si}', (0.002, L, 0.004), (11.999, gy, gz - w/2 - 0.002), concrete_chip, rot=(ang, 0, 0))
        box(f'riml_{si}', (0.002, 0.004, w), (11.999, gy - (L/2)*math.cos(ang), gz - (L/2)*math.sin(ang)), concrete_chip, rot=(ang, 0, 0))
        box(f'rimr_{si}', (0.002, 0.004, w), (11.999, gy + (L/2)*math.cos(ang), gz + (L/2)*math.sin(ang)), concrete_chip, rot=(ang, 0, 0))
        si += 1

# ---------------------------------------------------------------- views
_cameras = {}
def render_image(v, cam_loc, target, lens=50, dim=False):
    set_lights(True, dim=(v in ('p1_05_lockers','p1_05_scratches')), rake=(v=='p1_05_scratches'))
    cam_data = bpy.data.cameras.new('cam_' + v)
    cam_obj = bpy.data.objects.new('cam_' + v, cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    cam_data.lens = lens
    cam_obj.location = cam_loc
    direction = Vector(target) - Vector(cam_loc)
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    _cameras[v] = cam_obj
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
    bpy.data.images.remove(img)
    return cam_obj

_views = [
    ('p1_05_hero', (0.5, 0.0, 1.65), (6.0, 0.0, 1.4), 24, False),
    ('p1_05_lockers', (4.5, -0.5, 1.6), (6.0, 0.95, 1.0), 35, True),
    ('p1_05_hatch', (5.35, 0.20, 1.35), (6.0, -1.17, 1.10), 45, False),
    ('p1_05_floor', (6.0, 0.0, 2.5), (6.0, 0.0, 0.0), 24, False),
    ('p1_05_scratches', (11.0, -0.5, 1.3), (12.0, 0.0, 1.3), 50, False),
]

import sys; sys.path.insert(0, ROOT+'/assets/source')
import texture_pass as tp
tp.apply_textures(hero_materials={'concrete'}, rust_delete=False, detail_target='hatch_frame', detail_out=os.path.join(PREV, 'p1_05_detail.png'))

for vn, vl, vt, lens, dim in _views:
    render_image(vn, vl, vt, lens=lens, dim=dim)

# ---------------------------------------------------------------- prints
print('OBJECT_LIST_WITH_BBOX:')
for o in sorted(bpy.context.scene.objects, key=lambda x: x.name):
    if o.type == 'MESH':
        xs=[];ys=[];zs=[]
        for vv in o.bound_box:
            wv = o.matrix_world @ Vector(vv)
            xs.append(wv.x); ys.append(wv.y); zs.append(wv.z)
        print(f'  {o.name}: x={min(xs):.3f}..{max(xs):.3f} y={min(ys):.3f}..{max(ys):.3f} z={min(zs):.3f}..{max(zs):.3f}')

# ---------------------------------------------------------------- subdivision
for _o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
    if _o.name == 'drain_grating':
        subdivide_simple(_o, 2)
    else:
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

sampled = False
for mat in bpy.data.materials:
    objs = [o for o in bpy.context.scene.objects if o.type=='MESH' and o.data.materials and o.data.materials[0].name==mat.name]
    if not objs:
        continue
    if mat.name == 'lamp_glow':
        o = bpy.data.objects.get('strip_panel_6.0') or objs[0]
        view_order = ['p1_05_hero']
    elif mat.name == 'dark_steel':
        o = bpy.data.objects.get('hatch_hinge_0') or objs[0]
        view_order = ['p1_05_hatch']
    elif mat.name == 'concrete_dark':
        o = bpy.data.objects.get('groove_0') or objs[0]
        view_order = ['p1_05_scratches']
    elif mat.name == 'concrete_chip':
        o = bpy.data.objects.get('rimt_0') or objs[0]
        view_order = ['p1_05_scratches']
    elif mat.name == 'rust':
        o = None
        for cand in objs:
            if 'rust_streak' in cand.name:
                o = cand; break
        if o is None: o = objs[0]
        view_order = ['p1_05_lockers']
    elif mat.name == 'steel':
        o = bpy.data.objects.get('drain_grating') or objs[0]
        view_order = ['p1_05_floor']
    else:
        best = None; best_area = -1
        for cand in objs:
            for vn in ['p1_05_hero','p1_05_lockers','p1_05_hatch','p1_05_floor','p1_05_scratches']:
                cam = _cameras[vn]
                sxs=[];sys_=[]
                for vv in cand.bound_box:
                    wv = cand.matrix_world @ Vector(vv)
                    ndc = world_to_camera_view(bpy.context.scene, cam, wv)
                    sxs.append(ndc.x); sys_.append(ndc.y)
                area = (max(sxs)-min(sxs))*(max(sys_)-min(sys_))
                if area > best_area:
                    best_area = area; best = (cand, vn)
        if best is None:
            print(f'MATERIAL_SAMPLE {mat.name}: count={len(objs)} NO_SCREEN_COVERAGE_ANY_VIEW')
            continue
        o, vn = best
        view_order = [vn]
    done = False
    for vn in view_order:
        cam = _cameras[vn]
        img_path = os.path.join(PREV, vn + '.png')
        img = bpy.data.images.load(img_path, check_existing=False)
        W = img.size[0]; H = img.size[1]
        pxarr = np.array(img.pixels, dtype=np.float32).reshape(H, W, 4)
        sxs=[];sys_=[]
        for vv in o.bound_box:
            wv = o.matrix_world @ Vector(vv)
            ndc = world_to_camera_view(bpy.context.scene, cam, wv)
            sxs.append(ndc.x); sys_.append(ndc.y)
        xmin = max(0, min(sxs)); xmax = min(1, max(sxs))
        ymin = max(0, min(sys_)); ymax = min(1, max(sys_))
        if xmax-xmin < 1e-3 or ymax-ymin < 1e-3:
            bpy.data.images.remove(img)
            continue
        cx = int(((xmin+xmax)/2)*W)
        cy = int((1 - (ymin+ymax)/2)*H)
        cx = max(0, min(W-1, cx)); cy = max(0, min(H-1, cy))
        sample = pxarr[cy, cx, :3]
        print(f'MATERIAL_SAMPLE {mat.name}: count={len(objs)} view={vn} pixel=({sample[0]:.3f},{sample[1]:.3f},{sample[2]:.3f}) at screen=({cx},{cy})')
        bpy.data.images.remove(img)
        done = True
        break
    if not done:
        print(f'MATERIAL_SAMPLE {mat.name}: count={len(objs)} NO_SCREEN_COVERAGE_ANY_VIEW')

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
bpy.ops.export_scene.gltf(filepath=MODEL, export_format='GLB', export_image_format='WEBP', export_image_webp_fallback=True, export_image_quality=80, export_draco_mesh_compression_enable=False, use_selection=True)
bpy.ops.object.select_all(action='DESELECT')
print('EXPORTED', MODEL)
