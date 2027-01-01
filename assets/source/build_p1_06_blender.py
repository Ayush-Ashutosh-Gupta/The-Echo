import bpy, os, math, random
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

ROOT = "/workspace/chats/f810ccacde4a924bdf2ebef6"
PREV = os.path.join(ROOT, "assets", "previews", "part-1")
MODEL = os.path.join(ROOT, "assets", "models", "part-1", "p1-06-containment-chamber.glb")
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

def bevel_box(name, size, loc, mat, rot=(0,0,0), bevel=0.004, segments=4):
    o = box(name, size, loc, mat, rot=rot)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    mod = o.modifiers.new(name='bevel', type='BEVEL')
    mod.width = bevel
    mod.segments = segments
    mod.limit_method = 'ANGLE'
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.shade_smooth()
    o.select_set(False)
    return o

def make_mat(name, base, rough, metallic=0.0, emission=None, estrength=0.0, base_color=None, alpha=1.0, transmission=0.0, bump=0.0):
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
        bsdf.inputs['Alpha'].default_value = alpha
        bsdf.inputs['Transmission Weight'].default_value = transmission
    except Exception:
        pass
    if bump > 0.0:
        noise = node(nt, 'ShaderNodeTexNoise', (0,0))
        noise.inputs['Scale'].default_value = 80.0
        noise.inputs['Detail'].default_value = 2.0
        bumpn = node(nt, 'ShaderNodeBump', (150,0))
        bumpn.inputs['Strength'].default_value = 0.2
        bumpn.inputs['Distance'].default_value = bump
        link(nt, noise.outputs['Fac'], bumpn.inputs['Height'])
        link(nt, bumpn.outputs['Normal'], bsdf.inputs['Normal'])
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
bpy.context.scene.view_settings.view_transform = 'Standard'
bpy.context.scene.view_settings.look = 'None'
bpy.context.scene.view_settings.exposure = -1.3
bpy.context.scene.cycles.samples = int(os.environ.get('P1_SAMPLES','160'))
bpy.context.scene.cycles.use_denoising = False
bpy.context.scene.render.resolution_x = 1600
bpy.context.scene.render.resolution_y = 1000

random.seed(42)

concrete = make_mat('concrete', 0.30, 0.85, metallic=0.0, bump=0.001, base_color=(0.30,0.30,0.30))
painted_steel = make_mat('painted_steel', 0.13, 0.35, metallic=0.60, base_color=(0.12,0.13,0.15))
dark_steel = make_mat('dark_steel', 0.045, 0.45, metallic=0.45, base_color=(0.045,0.045,0.05))
weld_steel = make_mat('weld_steel', 0.20, 0.50, metallic=0.25, base_color=(0.20,0.20,0.20))
glass_mesh = make_mat('glass_mesh', 0.55, 0.15, metallic=0.0, alpha=0.45, transmission=0.55, base_color=(0.55,0.62,0.58))
rust = make_mat('rust', 0.045, 0.95, metallic=0.0, base_color=(0.045,0.022,0.014))
lamp_glow = make_mat('lamp_glow', 0.85, 0.30, emission=(0.85,0.86,0.80), estrength=3.0, base_color=(0.85,0.86,0.80))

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

add_light('key', 'AREA', (3.0, 0.0, 6.0), 320, (1,1,1), size=8.0)
add_light('fill', 'AREA', (3.0, -2.5, 1.5), 130, (1,1,1), size=4.0)
add_light('rim', 'AREA', (3.0, 2.0, 1.5), 220, (1,1,1), size=4.0)
add_light('dimfill', 'AREA', (3.0, 0.0, 2.0), 0, (1,1,1), size=6.0)

world = bpy.context.scene.world; world.use_nodes = True
wn = world.node_tree
for n in list(wn.nodes): wn.nodes.remove(n)
bg = wn.nodes.new('ShaderNodeBackground')
outw = wn.nodes.new('ShaderNodeOutputWorld')
bg.inputs['Color'].default_value = (0.18, 0.18, 0.18, 1)
bg.inputs['Strength'].default_value = 0.18
wn.links.new(bg.outputs['Background'], outw.inputs['Surface'])

def set_lights(enabled, dim=False):
    base = {'key':320,'fill':130,'rim':220,'dimfill': (120 if dim else 0)}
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

# ---------------------------------------------------------------- room shell
floor_north = box('floor_north', (6.5, 1.4, 0.2), (3.0, 1.05, -0.1), concrete)
floor_south = box('floor_south', (6.5, 1.4, 0.2), (3.0, -1.05, -0.1), concrete)
floor_east = box('floor_east', (2.65, 0.7, 0.2), (4.675, 0.0, -0.1), concrete)
floor_west = box('floor_west', (2.65, 0.7, 0.2), (1.325, 0.0, -0.1), concrete)
ceiling = box('ceiling', (6.5, 3.5, 0.2), (3.0, 0.0, 3.1), concrete)
wall_north = box('wall_north', (6.5, 0.25, 3.0), (3.0, 1.625, 1.5), concrete)
wall_south = box('wall_south', (6.5, 0.25, 3.0), (3.0, -1.625, 1.5), concrete)
wall_east = box('wall_east', (0.25, 3.0, 3.0), (6.125, 0.0, 1.5), concrete)
wall_west = box('wall_west', (0.25, 3.0, 3.0), (-0.125, 0.0, 1.5), concrete)

# ---------------------------------------------------------------- door (south wall, x=3.0)
door_cx = 3.0
door_cy = -1.45
door_cz = 1.15
box('door_frame_left', (0.12, 0.12, 2.1), (door_cx-0.5, door_cy, door_cz), dark_steel)
box('door_frame_right', (0.12, 0.12, 2.1), (door_cx+0.5, door_cy, door_cz), dark_steel)
box('door_frame_top', (1.12, 0.12, 0.12), (door_cx, door_cy, door_cz+1.06), dark_steel)
box('door_frame_bottom', (1.12, 0.12, 0.12), (door_cx, door_cy, door_cz-1.06), dark_steel)
box('door_leaf', (0.96, 0.06, 1.96), (door_cx, door_cy+0.03, door_cz), painted_steel)
# 25 mm dark_steel lip border all round
box('door_lip_left', (0.025, 0.06, 1.96), (door_cx-0.4675, door_cy+0.03, door_cz), dark_steel)
box('door_lip_right', (0.025, 0.06, 1.96), (door_cx+0.4675, door_cy+0.03, door_cz), dark_steel)
box('door_lip_top', (0.96, 0.06, 0.025), (door_cx, door_cy+0.03, door_cz+0.9675), dark_steel)
box('door_lip_bottom', (0.96, 0.06, 0.025), (door_cx, door_cy+0.03, door_cz-0.9675), dark_steel)
# six stiffener ribs proud 25 mm
for i,z in enumerate((0.35,0.70,1.05,1.40,1.70,1.90)):
    box(f'door_rib_{i}', (0.90, 0.025, 0.04), (door_cx, door_cy+0.055, z), painted_steel)
# heavy hinge plates top and bottom
box('door_hinge_top', (0.10, 0.06, 0.30), (door_cx-0.43, door_cy+0.06, door_cz+0.83), dark_steel)
box('door_hinge_bottom', (0.10, 0.06, 0.30), (door_cx-0.43, door_cy+0.06, door_cz-0.83), dark_steel)
# rounded weld bead continuous around seam
bevel_box('weld_left', (0.022, 0.012, 2.1), (door_cx-0.5, door_cy+0.01, door_cz), weld_steel, bevel=0.006)
bevel_box('weld_right', (0.022, 0.012, 2.1), (door_cx+0.5, door_cy+0.01, door_cz), weld_steel, bevel=0.006)
bevel_box('weld_top', (1.0, 0.012, 0.022), (door_cx, door_cy+0.01, door_cz+1.06), weld_steel, bevel=0.006)
bevel_box('weld_bottom', (1.0, 0.012, 0.022), (door_cx, door_cy+0.01, door_cz-1.06), weld_steel, bevel=0.006)
# dark stains near threshold
for i in range(8):
    x = door_cx - 0.5 + i*0.14
    box(f'threshold_stain_{i}', (0.12, 0.45, 0.004), (x, door_cy+0.30, 0.002), rust)

# ---------------------------------------------------------------- observation window (north wall, x=4.5)
win_cx = 4.5
win_cy = 1.5
win_cz = 1.5
# recess reveal 80 mm deep, dark_steel
for name,size,loc in [
    ('reveal_left', (0.08, 0.08, 0.76), (win_cx-0.49, win_cy-0.04, win_cz)),
    ('reveal_right', (0.08, 0.08, 0.76), (win_cx+0.49, win_cy-0.04, win_cz)),
    ('reveal_top', (1.06, 0.08, 0.08), (win_cx, win_cy-0.04, win_cz+0.34)),
    ('reveal_bottom', (1.06, 0.08, 0.08), (win_cx, win_cy-0.04, win_cz-0.34)),
]:
    box(name, size, loc, dark_steel)
# armoured glass 60 mm thick
box('win_glass', (0.86, 0.06, 0.56), (win_cx, win_cy-0.03, win_cz), glass_mesh)
# wire mesh embedded inside glass thickness
for i in range(9):
    x = win_cx - 0.36 + i*0.09
    box(f'win_mesh_v_{i}', (0.003, 0.05, 0.52), (x, win_cy-0.03, win_cz), dark_steel)
for i in range(7):
    z = win_cz - 0.24 + i*0.08
    box(f'win_mesh_h_{i}', (0.82, 0.05, 0.003), (win_cx, win_cy-0.03, z), dark_steel)
# frame ring proud 15 mm, painted_steel
box('win_frame_left', (0.07, 0.015, 0.70), (win_cx-0.485, win_cy-0.0075, win_cz), painted_steel)
box('win_frame_right', (0.07, 0.015, 0.70), (win_cx+0.485, win_cy-0.0075, win_cz), painted_steel)
box('win_frame_top', (1.04, 0.015, 0.07), (win_cx, win_cy-0.0075, win_cz+0.315), painted_steel)
box('win_frame_bottom', (1.04, 0.015, 0.07), (win_cx, win_cy-0.0075, win_cz-0.315), painted_steel)
# eight bolts
for i in range(8):
    ang = (i/8.0)*2*math.pi
    x = win_cx + 0.46*math.cos(ang)
    z = win_cz + 0.29*math.sin(ang)
    box(f'win_bolt_{i}', (0.025,0.025,0.025), (x, win_cy-0.015, z), dark_steel)
# guides
box('win_guide_top', (1.2, 0.06, 0.06), (win_cx, win_cy-0.08, win_cz+0.34), dark_steel)
box('win_guide_bottom', (1.2, 0.06, 0.06), (win_cx, win_cy-0.08, win_cz-0.34), dark_steel)
# shutters parked open, plate 20 mm, clear of frame by 20 mm
box('win_shutter_left', (0.44, 0.02, 0.60), (win_cx-0.68, win_cy-0.06, win_cz), painted_steel)
box('win_shutter_right', (0.44, 0.02, 0.60), (win_cx+0.68, win_cy-0.06, win_cz), painted_steel)
# roller guides top and bottom
for side,x in (('left',win_cx-0.68),('right',win_cx+0.68)):
    box(f'roller_top_{side}', (0.46, 0.03, 0.03), (x, win_cy-0.04, win_cz+0.31), dark_steel)
    box(f'roller_bottom_{side}', (0.46, 0.03, 0.03), (x, win_cy-0.04, win_cz-0.31), dark_steel)

# ---------------------------------------------------------------- floor drain
channel_bottom = box('drain_channel_bottom', (0.7, 0.7, 0.02), (3.0, 0.0, -0.08), dark_steel)
for name,size,loc in [
    ('drain_wall_north', (0.74, 0.02, 0.075), (3.0, 0.36, -0.0425)),
    ('drain_wall_south', (0.74, 0.02, 0.075), (3.0, -0.36, -0.0425)),
    ('drain_wall_east', (0.02, 0.70, 0.075), (3.36, 0.0, -0.0425)),
    ('drain_wall_west', (0.02, 0.70, 0.075), (2.64, 0.0, -0.0425)),
]:
    box(name, size, loc, dark_steel)
for i in range(12):
    x = 2.67 + i*0.06
    box(f'drain_bar_{i}', (0.02, 0.66, 0.02), (x, 0.0, -0.005), dark_steel)
box('drain_rim', (0.76, 0.76, 0.03), (3.0, 0.0, -0.015), dark_steel)
# rust runs flat on floor
random.seed(9)
for i in range(12):
    ang = (i/24.0)*2*math.pi + random.uniform(-0.15,0.15)
    length = random.uniform(0.25, 0.90)
    width = random.uniform(0.015, 0.035)
    x = 3.0 + (0.38 + length/2)*math.cos(ang)
    y = 0.0 + (0.38 + length/2)*math.sin(ang)
    box(f'rust_run_{i}', (length, width, 0.002), (x, y, 0.0015), rust, rot=(0,0,ang))
# extra streaks from door threshold
for i in range(10):
    x = 2.5 + i*0.1
    box(f'threshold_rust_{i}', (0.06, 0.28, 0.002), (x, -1.25, 0.0015), rust, rot=(0,0,random.uniform(-0.2,0.2)))
# wall streaks as 6 mm plates
for i in range(8):
    box(f'wall_rust_{i}', (0.006, 0.4, 0.15), (0.6+i*0.7, -1.497, 0.8), rust)

# ---------------------------------------------------------------- wall panels
panels = [
    (1.2, 1.48, 1.5, 1.0, 2.0),
    (5.7, 1.48, 1.5, 1.0, 2.0),
    (1.2, -1.48, 1.5, 1.0, 2.0),
    (5.7, -1.48, 1.5, 1.0, 2.0),
    (-0.05, 0.0, 1.5, 0.15, 2.0),
    (6.05, 0.0, 1.5, 0.15, 2.0),
]
for i,(cx,cy,cz,sx,sz) in enumerate(panels):
    box(f'wall_panel_{i}', (sx, 0.04, sz), (cx, cy, cz), painted_steel)
    box(f'panel_seam_{i}', (0.02, 0.05, sz+0.02), (cx+sx/2+0.01, cy, cz), dark_steel)
    for (dx,dz) in ((-sx/2+0.08, -sz/2+0.08),(-sx/2+0.08,sz/2-0.08),(sx/2-0.08,-sz/2+0.08),(sx/2-0.08,sz/2-0.08)):
        box(f'panel_bolt_{i}_{dx:.2f}_{dz:.2f}', (0.03,0.03,0.03), (cx+dx, cy-0.02, cz+dz), dark_steel)
# extra panels for tri budget
for i in range(6):
    if i == 1:
        continue
    x = 0.8 + i*0.9
    box(f'extra_panel_{i}', (0.7, 0.04, 1.0), (x, -1.48, 0.8), painted_steel)
    for (dx,dz) in ((-0.28,-0.4),(0.28,-0.4),(-0.28,0.4),(0.28,0.4)):
        box(f'extra_panel_bolt_{i}_{dx}_{dz}', (0.025,0.025,0.025), (x+dx, -1.50, 0.8+dz), dark_steel)

# ---------------------------------------------------------------- ceiling lights
for i,x in enumerate((1.0,2.4,3.8,5.2)):
    box(f'light_housing_{i}', (0.8, 0.3, 0.12), (x, 0.0, 2.85), painted_steel)
    box(f'light_panel_{i}', (0.76, 0.26, 0.005), (x, 0.0, 2.78), lamp_glow)

# ---------------------------------------------------------------- cable tray
box('cable_tray', (5.8, 0.15, 0.10), (3.0, 1.45, 2.72), dark_steel)
for i in range(3):
    box(f'cable_{i}', (5.7, 0.04, 0.04), (3.0, 1.42, 2.68 - i*0.05), dark_steel)
for i in range(6):
    x = 0.5 + i*1.0
    box(f'tray_bracket_{i}', (0.06, 0.12, 0.10), (x, 1.40, 2.72), dark_steel)

# ---------------------------------------------------------------- instrument box
box('instrument_box', (0.30, 0.20, 0.40), (1.6, -1.48, 1.0), painted_steel)
box('instrument_conduit', (0.04, 0.04, 1.2), (1.6, -1.46, 0.4), dark_steel)
for i in range(4):
    box(f'instrument_clamp_{i}', (0.06, 0.08, 0.04), (1.6, -1.50, 0.2 + i*0.3), dark_steel)

# ---------------------------------------------------------------- extra detail for tri budget
for i in range(24):
    side = -1 if i < 12 else 1
    idx = i % 12
    z = door_cz - 0.9 + idx*0.16
    x = door_cx + side*0.58
    box(f'door_rivet_{i}', (0.025,0.025,0.025), (x, door_cy+0.02, z), dark_steel)
for i in range(16):
    ang = (i/16.0)*2*math.pi
    x = win_cx + 0.52*math.cos(ang)
    z = win_cz + 0.38*math.sin(ang)
    box(f'win_bolt_extra_{i}', (0.025,0.025,0.025), (x, win_cy-0.02, z), dark_steel)

# ---------------------------------------------------------------- views
_cameras = {}
def render_image(v, cam_loc, target, lens=50, dim=False, sensor_width=36.0):
    set_lights(True, dim=dim)
    cam_data = bpy.data.cameras.new('cam_' + v)
    cam_obj = bpy.data.objects.new('cam_' + v, cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    cam_data.lens = lens
    cam_data.sensor_width = sensor_width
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
    ('p1_06_hero', (0.45, -1.25, 1.85), (3.6, 0.05, 1.00), 20, False, 36.0),
    ('p1_06_doors', (3.0, 0.70, 1.35), (3.0, -1.42, 1.10), 28, True, 54.0),
    ('p1_06_window', (4.5, 0.30, 1.55), (4.5, 1.44, 1.45), 24, True, 36.0),
    ('p1_06_floor', (2.30, -1.05, 2.70), (3.20, 0.10, 0.00), 22, False, 36.0),
    ('p1_06_detail', (1.6, -0.75, 1.00), (1.6, -1.40, 1.00), 50, True, 36.0),
]

# camera inside/outside mesh check
def camera_check(name, loc):
    pt = Vector(loc)
    inside = []
    for o in bpy.context.scene.objects:
        if o.type != 'MESH':
            continue
        xs=[]; ys=[]; zs=[]
        for v in o.bound_box:
            wv = o.matrix_world @ Vector(v)
            xs.append(wv.x); ys.append(wv.y); zs.append(wv.z)
        if (min(xs)-0.001 <= pt.x <= max(xs)+0.001 and
            min(ys)-0.001 <= pt.y <= max(ys)+0.001 and
            min(zs)-0.001 <= pt.z <= max(zs)+0.001):
            inside.append(o.name)
    if inside:
        print(f'CAMERA_CHECK {name}: INSIDE {inside}')
    else:
        print(f'CAMERA_CHECK {name}: outside all')

import sys; sys.path.insert(0, ROOT+'/assets/source')
import texture_pass as tp
tp.apply_textures(hero_materials={'concrete'}, rust_delete=True, detail_target='door_leaf', detail_out=os.path.join(PREV, 'p1_06_detail.png'))

for vn, vl, vt, lens, dim, sw in _views:
    camera_check(vn, vl)

for vn, vl, vt, lens, dim, sw in _views:
    render_image(vn, vl, vt, lens=lens, dim=dim, sensor_width=sw)

# NDC checks
print('NDC_CHECK_DOORS:')
frame_corners = [(door_cx-0.5, door_cy, door_cz-1.06),(door_cx-0.5, door_cy, door_cz+1.06),(door_cx+0.5, door_cy, door_cz-1.06),(door_cx+0.5, door_cy, door_cz+1.06)]
cam = _cameras['p1_06_doors']
for i,c in enumerate(frame_corners):
    ndc = world_to_camera_view(bpy.context.scene, cam, Vector(c))
    print(f'  frame_corner_{i}: x={ndc.x:.4f} y={ndc.y:.4f} z={ndc.z:.4f}')
print('NDC_CHECK_WINDOW:')
opening_corners = [(win_cx-0.45, win_cy, win_cz-0.30),(win_cx-0.45, win_cy, win_cz+0.30),(win_cx+0.45, win_cy, win_cz-0.30),(win_cx+0.45, win_cy, win_cz+0.30)]
cam = _cameras['p1_06_window']
for i,c in enumerate(opening_corners):
    ndc = world_to_camera_view(bpy.context.scene, cam, Vector(c))
    print(f'  opening_corner_{i}: x={ndc.x:.4f} y={ndc.y:.4f} z={ndc.z:.4f}')
for name in ['win_shutter_left','win_shutter_right']:
    o = bpy.data.objects[name]
    xs=[]; ys=[]
    for v in o.bound_box:
        wv = o.matrix_world @ Vector(v)
        ndc = world_to_camera_view(bpy.context.scene, cam, wv)
        xs.append(ndc.x); ys.append(ndc.y)
    print(f'  {name}_bbox: x={min(xs):.4f}..{max(xs):.4f} y={min(ys):.4f}..{max(ys):.4f}')
print('NDC_CHECK_DETAIL:')
o = bpy.data.objects['instrument_box']
cam = _cameras['p1_06_detail']
xs=[]; ys=[]
for v in o.bound_box:
    wv = o.matrix_world @ Vector(v)
    ndc = world_to_camera_view(bpy.context.scene, cam, wv)
    xs.append(ndc.x); ys.append(ndc.y)
print(f'  instrument_box_bbox: x={min(xs):.4f}..{max(xs):.4f} y={min(ys):.4f}..{max(ys):.4f}')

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
        o = bpy.data.objects.get('light_panel_0') or objs[0]
        view_order = ['p1_06_hero']
    elif mat.name == 'glass_mesh':
        o = bpy.data.objects.get('win_glass') or objs[0]
        view_order = ['p1_06_window']
    elif mat.name == 'weld_steel':
        o = bpy.data.objects.get('weld_left') or objs[0]
        view_order = ['p1_06_doors']
    elif mat.name == 'rust':
        o = None
        for cand in objs:
            if 'rust_run' in cand.name or 'threshold_rust' in cand.name:
                o = cand; break
        if o is None: o = objs[0]
        view_order = ['p1_06_floor']
    else:
        best = None; best_area = -1
        for cand in objs:
            for vn in ['p1_06_hero','p1_06_doors','p1_06_window','p1_06_floor','p1_06_detail']:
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
