import bpy, os, math, sys, random, bmesh
import numpy as np
from mathutils import Vector

ROOT = "/workspace/chats/f810ccacde4a924bdf2ebef6"
PREV = os.path.join(ROOT, "assets", "previews", "part-1")
MODEL = os.path.join(ROOT, "assets", "models", "part-1", "p1-03-birth-rift.glb")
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

def make_mesh(name, verts, faces, mat, smooth=True):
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

def subdivide_mesh(obj, cuts=2, smooth=0.0):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.subdivide(number_cuts=cuts)
    bpy.ops.object.mode_set(mode='OBJECT')
    obj.select_set(False)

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

def make_mat(name, base, rough, metallic=0.0, emission=None, estrength=0.0):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    bsdf = node(nt, 'ShaderNodeBsdfPrincipled', (300,0))
    out = node(nt, 'ShaderNodeOutputMaterial', (600,0))
    link(nt, bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (base, base, base, 1)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = rough
    try:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
        bsdf.inputs['Specular Tint'].default_value = (0,0,0,1)
        bsdf.inputs['Coat Weight'].default_value = 0.0
        bsdf.inputs['Sheen Weight'].default_value = 0.0
    except: pass
    if emission is not None:
        try:
            bsdf.inputs['Emission Color'].default_value = (emission[0], emission[1], emission[2], 1)
            # make emission visible to camera only, so it does not light the edges
            lp = node(nt, 'ShaderNodeLightPath', (100, -100))
            mul = node(nt, 'ShaderNodeMath', (200, -100))
            mul.operation = 'MULTIPLY'
            nt.links.new(lp.outputs['Is Camera Ray'], mul.inputs[0])
            mul.inputs[1].default_value = estrength
            nt.links.new(mul.outputs['Value'], bsdf.inputs['Emission Strength'])
        except Exception:
            try:
                bsdf.inputs['Emission Strength'].default_value = estrength
            except Exception:
                pass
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

random.seed(1)

# materials
concrete = make_mat('concrete', 0.30, 0.85)
fresh_concrete = make_mat('fresh_concrete', 0.55, 0.90)
rusted_rebar = make_mat('rusted_rebar', 0.12, 0.60, metallic=1.0)
rift_glow = make_mat('rift_glow', 0.0, 1.0, emission=(0.62,0.66,1.00), estrength=6.0)

print('MATERIAL_LIST:', [m.name for m in bpy.data.materials])
print('MATERIAL concrete: base=0.30 roughness=0.85')
print('MATERIAL fresh_concrete: base=0.55 roughness=0.90')
print('MATERIAL rusted_rebar: base=0.12 roughness=0.60 metallic=1.0')
print('MATERIAL rift_glow: emission=(0.62,0.66,1.00) strength=6.0')

# ---------------------------------------------------------------- lighting
_lights = []
def add_light(name, typ, loc, energy, color=(1,1,1), size=1.0):
    bpy.ops.object.light_add(type=typ, location=loc)
    l = bpy.context.active_object; l.name = name
    l.data.energy = energy; l.data.color = color
    if typ == 'AREA': l.data.size = size
    try: l.data.specular_factor = 0.0
    except Exception: pass
    _lights.append(l)
    return l

add_light('key', 'AREA', (2.6, -1.8, 2.6), 260, (1,1,1), size=5.0)
add_light('fill', 'AREA', (0.0, 2.0, 0.0), 110, (1,1,1), size=4.0)
add_light('rim', 'AREA', (0.0, -2.0, 0.0), 170, (1,1,1), size=4.0)

world = bpy.context.scene.world; world.use_nodes = True
wn = world.node_tree
for n in list(wn.nodes): wn.nodes.remove(n)
bg = wn.nodes.new('ShaderNodeBackground')
outw = wn.nodes.new('ShaderNodeOutputWorld')
bg.inputs['Color'].default_value = (0.28, 0.28, 0.28, 1)
bg.inputs['Strength'].default_value = 0.28
wn.links.new(bg.outputs['Background'], outw.inputs['Surface'])

def set_lights(enabled):
    for l in _lights:
        l.data.energy = l.data.energy if enabled else 0.0
    # restore energies if re-enabled handled by caller; use stored base
    # simpler: set energy based on name
    base = {'key':260,'fill':110,'rim':170}
    for l in _lights:
        if enabled:
            l.data.energy = base.get(l.name, 100)
        else:
            l.data.energy = 0.0
    bg.inputs['Strength'].default_value = 0.28 if enabled else 0.0

# ---------------------------------------------------------------- rift centerline (jagged)
cl_pts = [(-1.0, 0.05), (-0.8, -0.04), (-0.6, 0.10), (-0.4, -0.12), (-0.2, 0.08),
          (0.0, -0.06), (0.2, 0.11), (0.4, -0.09), (0.6, 0.07), (0.8, -0.10), (1.0, 0.04)]
cl_w = [0.06, 0.07, 0.08, 0.09, 0.10, 0.105, 0.11, 0.12, 0.125, 0.13, 0.14]

def interp_cl(xq):
    if xq <= cl_pts[0][0]:
        return cl_pts[0][1], cl_w[0]
    if xq >= cl_pts[-1][0]:
        return cl_pts[-1][1], cl_w[-1]
    for i in range(len(cl_pts)-1):
        x0,y0 = cl_pts[i]; x1,y1 = cl_pts[i+1]
        if x0 <= xq <= x1:
            t = (xq-x0)/(x1-x0)
            y = y0 + t*(y1-y0)
            w = cl_w[i] + t*(cl_w[i+1]-cl_w[i])
            return y, w
    return cl_pts[-1][1], cl_w[-1]

# print gap width at 5 points
print('GAP_WIDTH_MM:')
for xq in [-1.0, -0.5, 0.0, 0.5, 1.0]:
    y, w = interp_cl(xq)
    print(f'  x={xq:.2f}: width={w*1000:.1f} mm')

# ---------------------------------------------------------------- floor plates
THICK = 0.20
def extrude_poly(name, poly2d, mat, skip_edges=None, inner_idx=None, bevel_rift=False):
    n = len(poly2d)
    verts = []
    for (x,y) in poly2d:
        verts.append((x, y, 0.0))
    for (x,y) in poly2d:
        verts.append((x, y, -THICK))
    faces = []
    # top face
    faces.append(list(range(n)))
    # bottom face (reversed)
    faces.append(list(range(n, 2*n))[::-1])
    # side faces
    for i in range(n):
        j = (i+1) % n
        if skip_edges and (i,j) in skip_edges:
            continue
        if skip_edges and (j,i) in skip_edges:
            continue
        faces.append([i, j, n+j, n+i])
    obj = make_mesh(name, verts, faces, mat)
    subdivide_mesh(obj, cuts=18, smooth=0.0)
    if bevel_rift and inner_idx:
        vg = obj.vertex_groups.new(name='rift_edge')
        for idx in inner_idx:
            try:
                vg.add([idx], 1.0, 'ADD')
            except Exception:
                pass
        mod = obj.modifiers.new('bevel','BEVEL')
        mod.width = 0.003
        mod.segments = 2
        mod.limit_method = 'VGROUP'
        mod.vertex_group = 'rift_edge'
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.modifier_apply(modifier='bevel')
        obj.select_set(False)
    return obj

# top-left plate
inner_xs_tl = [round(0.0 - 0.1*k, 1) for k in range(0, 11)]  # 0.0..-1.0
poly_tl = [(-1.2, 1.2), (0.0, 1.2)]
inner_idx_tl = []
for x in inner_xs_tl:
    y, w = interp_cl(x)
    inner_idx_tl.append(len(poly_tl))
    poly_tl.append((x, y + w/2))
poly_tl.append((-1.2, 0.0))
# inner edges: between consecutive inner_idx vertices
skip_tl = set()
for a,b in zip(inner_idx_tl, inner_idx_tl[1:]):
    skip_tl.add((a,b)); skip_tl.add((b,a))
plate_tl = extrude_poly('slab_tl', poly_tl, concrete, skip_edges=skip_tl, inner_idx=inner_idx_tl, bevel_rift=True)

# broken face for tl inner edge
bf_pts_tl = []
for x in inner_xs_tl:
    y,w = interp_cl(x)
    bf_pts_tl.append((x, y + w/2))
# create broken face mesh
def make_broken_face(name, pts, mat):
    n = len(pts)
    verts = []
    for (x,y) in pts:
        verts.append((x, y, 0.0))
    for (x,y) in pts:
        verts.append((x, y, -THICK))
    faces = []
    for i in range(n-1):
        faces.append([i, i+1, n+i+1, n+i])
    # roughen
    random.seed(11)
    for vi in range(len(verts)):
        x,y,z = verts[vi]
        verts[vi] = (x + random.uniform(-0.004,0.004), y + random.uniform(-0.004,0.004), z + random.uniform(-0.003,0.003))
    obj = make_mesh(name, verts, faces, mat, smooth=False)
    subdivide_mesh(obj, cuts=14, smooth=0.0)
    return obj

bf_tl = make_broken_face('broken_face_tl', bf_pts_tl, fresh_concrete)

# top-right plate
inner_xs_tr = [round(1.0 - 0.1*k, 1) for k in range(0, 11)]  # 1.0..0.0
poly_tr = [(0.0, 1.2), (1.2, 1.2), (1.2, 0.0)]
inner_idx_tr = []
for x in inner_xs_tr:
    y, w = interp_cl(x)
    inner_idx_tr.append(len(poly_tr))
    poly_tr.append((x, y + w/2))
skip_tr = set()
for a,b in zip(inner_idx_tr, inner_idx_tr[1:]):
    skip_tr.add((a,b)); skip_tr.add((b,a))
plate_tr = extrude_poly('slab_tr', poly_tr, concrete, skip_edges=skip_tr, inner_idx=inner_idx_tr, bevel_rift=True)
bf_pts_tr = []
for x in inner_xs_tr:
    y,w = interp_cl(x)
    bf_pts_tr.append((x, y + w/2))
bf_tr = make_broken_face('broken_face_tr', bf_pts_tr, fresh_concrete)

# bottom-left plate
inner_xs_bl = [round(0.0 - 0.1*k, 1) for k in range(0, 11)]
poly_bl = [(-1.2, -1.2), (0.0, -1.2), (0.0, None)]
# fix: lower at x=0
y0,w0 = interp_cl(0.0)
poly_bl[2] = (0.0, y0 - w0/2)
inner_idx_bl = []
for x in inner_xs_bl:
    y, w = interp_cl(x)
    inner_idx_bl.append(len(poly_bl))
    poly_bl.append((x, y - w/2))
poly_bl.append((-1.2, 0.0))
skip_bl = set()
for a,b in zip(inner_idx_bl, inner_idx_bl[1:]):
    skip_bl.add((a,b)); skip_bl.add((b,a))
plate_bl = extrude_poly('slab_bl', poly_bl, concrete, skip_edges=skip_bl, inner_idx=inner_idx_bl, bevel_rift=True)
bf_pts_bl = []
for x in inner_xs_bl:
    y,w = interp_cl(x)
    bf_pts_bl.append((x, y - w/2))
bf_bl = make_broken_face('broken_face_bl', bf_pts_bl, fresh_concrete)

# bottom-right plate
inner_xs_br = [round(1.0 - 0.1*k, 1) for k in range(0, 11)]
poly_br = [(0.0, -1.2), (1.2, -1.2), (1.2, 0.0)]
inner_idx_br = []
for x in inner_xs_br:
    y, w = interp_cl(x)
    inner_idx_br.append(len(poly_br))
    poly_br.append((x, y - w/2))
skip_br = set()
for a,b in zip(inner_idx_br, inner_idx_br[1:]):
    skip_br.add((a,b)); skip_br.add((b,a))
plate_br = extrude_poly('slab_br', poly_br, concrete, skip_edges=skip_br, inner_idx=inner_idx_br, bevel_rift=True)
bf_pts_br = []
for x in inner_xs_br:
    y,w = interp_cl(x)
    bf_pts_br.append((x, y - w/2))
bf_br = make_broken_face('broken_face_br', bf_pts_br, fresh_concrete)

# ---------------------------------------------------------------- branch grooves (shallow)
# branch 1: from middle going up
branch1_pts = [(0.0, -0.06), (0.15, 0.20), (0.35, 0.40)]
branch2_pts = [(0.4, -0.09), (0.25, -0.30), (0.05, -0.50)]
def groove(name, pts, mat):
    # shallow box along polyline
    n = len(pts)
    # build a thin mesh strip (top at 0, bottom at -0.02)
    # use a simple series of boxes
    for i in range(n-1):
        a = pts[i]; b = pts[i+1]
        dx = b[0]-a[0]; dy = b[1]-a[1]
        L = (dx*dx+dy*dy)**0.5
        ang = math.atan2(dy, dx)
        mx = (a[0]+b[0])/2; my = (a[1]+b[1])/2
        box(f'{name}_{i}', L, 0.06, 0.02, loc=(mx, my, -0.01), rot=(0,0,ang), mat=mat, bevel=0.002)
groove('branch1', branch1_pts, fresh_concrete)
groove('branch2', branch2_pts, fresh_concrete)

# ---------------------------------------------------------------- rebar
def rebar_seg(name, a, b, mat):
    dx = b[0]-a[0]; dy=b[1]-a[1]; dz=b[2]-a[2]
    L = (dx*dx+dy*dy+dz*dz)**0.5
    if L < 1e-6: return None
    mid = ((a[0]+b[0])/2, (a[1]+b[1])/2, (a[2]+b[2])/2)
    rot = Vector((dx,dy,dz)).to_track_quat('Z','Y').to_euler()
    return cyl(name, 0.004, L, loc=mid, rot=rot, mat=mat, seg=16, bevel=0.0)

random.seed(2)
rebar_count = 0
rebar_specs = [
    (-0.7, 'upper'), (-0.3, 'upper'), (0.1, 'upper'), (0.5, 'upper'),
    (-0.5, 'lower'), (0.3, 'lower'),
]
for (xi, side) in rebar_specs:
    yb, w = interp_cl(xi)
    if side == 'upper':
        yb = yb + w/2
        out = (0.0, 1.0, 0.4)
    else:
        yb = yb - w/2
        out = (0.0, -1.0, 0.4)
    start = (xi, yb, -0.10)
    pts = [start]
    cur = list(start)
    for s in range(4):
        seglen = 0.05 + random.uniform(-0.015, 0.015)
        d = (out[0] + random.uniform(-0.3,0.3),
             out[1] + random.uniform(-0.3,0.3),
             out[2] + random.uniform(-0.15,0.15))
        L = (d[0]**2+d[1]**2+d[2]**2)**0.5
        d = (d[0]/L*seglen, d[1]/L*seglen, d[2]/L*seglen)
        cur = (cur[0]+d[0], cur[1]+d[1], cur[2]+d[2])
        pts.append(cur)
    for i in range(len(pts)-1):
        rebar_seg(f'rebar_{rebar_count}', pts[i], pts[i+1], rusted_rebar)
        rebar_count += 1

# ---------------------------------------------------------------- debris
random.seed(3)
chunks = []
attempts = 0
while len(chunks) < 18 and attempts < 3000:
    attempts += 1
    seg = random.randrange(len(cl_pts)-1)
    t = random.random()
    x = cl_pts[seg][0] + t*(cl_pts[seg+1][0]-cl_pts[seg][0])
    y = cl_pts[seg][1] + t*(cl_pts[seg+1][1]-cl_pts[seg][1])
    dx = cl_pts[seg+1][0]-cl_pts[seg][0]
    dy = cl_pts[seg+1][1]-cl_pts[seg][1]
    L = (dx*dx+dy*dy)**0.5
    nx, ny = -dy/L, dx/L
    off = random.uniform(-0.6, 0.6)
    cx = x + nx*off
    cy = y + ny*off
    if abs(cx) > 1.15 or abs(cy) > 1.15:
        continue
    # distance to centerline
    mind = 1e9
    for i in range(len(cl_pts)-1):
        ax,ay = cl_pts[i]; bx,by = cl_pts[i+1]
        vx,vy = bx-ax, by-ay
        wx,wy = cx-ax, cy-ay
        c1 = vx*wx + vy*wy
        c2 = vx*vx+vy*vy
        if c1 <= 0:
            d = (wx*wx+wy*wy)**0.5
        elif c1 >= c2:
            d = ((cx-bx)**2+(cy-by)**2)**0.5
        else:
            t2 = c1/c2
            projx = ax + t2*vx; projy = ay + t2*vy
            d = ((cx-projx)**2+(cy-projy)**2)**0.5
        mind = min(mind, d)
    if mind < 0.13:
        continue
    sz = random.uniform(0.03, 0.12)
    sy = sz * random.uniform(0.7, 1.3)
    h = random.uniform(0.02, 0.06)
    rot_z = random.uniform(0, 6.28)
    ok = True
    for (px,py,ps,_) in chunks:
        if (cx-px)**2 + (cy-py)**2 < (sz+ps)**2 * 0.55:
            ok = False; break
    if not ok:
        continue
    chunks.append((cx, cy, sz, h))
    # irregular chunk: subdivided cube with random vertex displacement
    bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, cy, h/2))
    ch = bpy.context.active_object; ch.name = f'debris_{len(chunks)-1}'
    ch.scale = (sz, sy, h)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ch.rotation_euler = (0, 0, rot_z)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    bpy.context.view_layer.objects.active = ch
    ch.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.subdivide(number_cuts=1)
    bpy.ops.object.mode_set(mode='OBJECT')
    # displace vertices
    random.seed(99 + len(chunks))
    for v in ch.data.vertices:
        v.co.x += random.uniform(-sz*0.12, sz*0.12)
        v.co.y += random.uniform(-sy*0.12, sy*0.12)
        v.co.z += random.uniform(0.0, h*0.15)
    # ensure rests on floor (min z = 0)
    minz = min(v.co.z for v in ch.data.vertices)
    for v in ch.data.vertices:
        v.co.z -= minz
    ch.data.update()
    if ch.data.materials:
        pass
    ch.data.materials.append(concrete)
    bpy.context.view_layer.objects.active = ch
    ch.select_set(True)
    bpy.ops.object.shade_smooth()
    ch.select_set(False)

# ---------------------------------------------------------------- light plane in rift
# build quad strip along centerline at z=-0.04
verts = []
for (x,y) in cl_pts:
    yy, w = interp_cl(x)
    # recompute y from cl (use actual centerline y)
    # find centerline y for this x
    yc = None
    for i in range(len(cl_pts)-1):
        x0,y0 = cl_pts[i]; x1,y1 = cl_pts[i+1]
        if x0 <= x <= x1:
            t = (x-x0)/(x1-x0)
            yc = y0 + t*(y1-y0)
            ww = cl_w[i] + t*(cl_w[i+1]-cl_w[i])
            break
    if yc is None:
        yc = cl_pts[-1][1]; ww = cl_w[-1]
    verts.append((x, yc - ww/2, -0.04))
    verts.append((x, yc + ww/2, -0.04))
# faces
faces = []
for i in range(len(cl_pts)-1):
    a = i*2; b = i*2+1
    c = (i+1)*2; d = (i+1)*2+1
    faces.append([a, c, d, b])
make_mesh('rift_light', verts, faces, rift_glow, smooth=True)

# branch light strips
for branch in (branch1_pts, branch2_pts):
    verts = []
    for i in range(len(branch)-1):
        a = branch[i]; b = branch[i+1]
        mx = (a[0]+b[0])/2; my=(a[1]+b[1])/2
        dx=b[0]-a[0]; dy=b[1]-a[1]
        L=(dx*dx+dy*dy)**0.5
        nx,ny = -dy/L, dx/L
        hw = 0.04
        verts.append((a[0]+nx*hw, a[1]+ny*hw, -0.01))
        verts.append((a[0]-nx*hw, a[1]-ny*hw, -0.01))
    # simpler: just add a box per segment
    for i in range(len(branch)-1):
        a = branch[i]; b = branch[i+1]
        dx=b[0]-a[0]; dy=b[1]-a[1]
        L=(dx*dx+dy*dy)**0.5
        ang=math.atan2(dy,dx)
        mx=(a[0]+b[0])/2; my=(a[1]+b[1])/2
        box(f'branch_light_{i}', L, 0.08, 0.01, loc=(mx,my,-0.005), rot=(0,0,ang), mat=rift_glow, bevel=0.0)

# ---------------------------------------------------------------- camera helper
def render_image(v, cam_loc, target, glow=False):
    if glow:
        set_lights(False)
    else:
        set_lights(True)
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
    img = bpy.data.images.load(out, check_existing=False)
    px = np.array(img.pixels, dtype=np.float32).reshape(-1, 4)
    rgb = px[:, :3]
    lum = 0.2126*rgb[:,0] + 0.7152*rgb[:,1] + 0.0722*rgb[:,2]
    pct = 100.0 * (lum > 0.98).sum() / len(lum)
    print(f'IMAGE_STATS {v}: mean={lum.mean():.4f} std={lum.std():.4f} min={lum.min():.4f} max={lum.max():.4f} pct_above_0.98={pct:.4f}%')
    # crack area: pixels brighter than 0.15
    mask = lum > 0.15
    if mask.sum() > 0:
        print(f'CRACK_AREA {v}: mean={lum[mask].mean():.4f} pct_above_0.98={100.0*(lum[mask]>0.98).sum()/mask.sum():.4f}% (n={mask.sum()})')
    # blue-ish glow pixels (rift light is 0.62,0.66,1.00)
    bmask = (rgb[:,2] > rgb[:,0] + 0.08) & (rgb[:,2] > 0.15)
    if bmask.sum() > 0:
        print(f'GLOW_PIXELS {v}: count={bmask.sum()} ({100.0*bmask.sum()/len(lum):.4f}% of frame)')
        above = ((lum > 0.98) & bmask).sum()
        outside = ((lum > 0.98) & (~bmask)).sum()
        print(f'  above0.98 inside glow={100.0*above/len(lum):.4f}% outside glow={100.0*outside/len(lum):.4f}%')
    bpy.data.images.remove(img)

view = None
if '--view' in sys.argv:
    view = sys.argv[sys.argv.index('--view')+1]

_views = [('p1_03_hero', (2.6, -2.6, 2.0), (0.0, 0.0, -0.1), False),
          ('p1_03_top', (0.0, 0.0, 4.2), (0.0, 0.0, -0.1), False),
          ('p1_03_crack', (-0.5, -0.4, 0.25), (-0.7, 0.0, -0.1), False),
          ('p1_03_glow', (1.2, -1.2, 0.8), (0.0, 0.0, -0.1), True)]
if view:
    for vn, vl, vt, gl in _views:
        if vn == view:
            render_image(vn, vl, vt, glow=gl)
else:
    for vn, vl, vt, gl in _views:
        render_image(vn, vl, vt, glow=gl)

# ---------------------------------------------------------------- prints
print('OBJECT_LIST:')
for o in sorted(bpy.context.scene.objects, key=lambda x: x.name):
    if o.type == 'MESH':
        print(f'  {o.name}')
mc = len([o for o in bpy.context.scene.objects if o.type=='MESH'])
print('OBJECT_COUNT:', mc)

def bb(name):
    o = bpy.data.objects.get(name)
    if not o: return None
    xs=[];ys=[];zs=[]
    for vv in o.bound_box:
        wv = o.matrix_world @ Vector(vv)
        xs.append(wv.x); ys.append(wv.y); zs.append(wv.z)
    return (min(xs),max(xs),min(ys),max(ys),min(zs),max(zs))

print('DEBRIS_BBOX:')
for o in sorted(bpy.context.scene.objects, key=lambda x: x.name):
    if o.name.startswith('debris_'):
        b = bb(o.name)
        if b:
            print(f'  {o.name}: x={b[0]:.4f}..{b[1]:.4f} y={b[2]:.4f}..{b[3]:.4f} z={b[4]:.4f}..{b[5]:.4f}')

tris = 0
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        tris += len(o.data.polygons)
print(f'GLB_MESH_COUNT: {mc}')
print(f'TRIS {tris}')
print('DONE')

# restore lights before export
set_lights(True)
world.node_tree.nodes['ShaderNodeBackground'].inputs['Strength'].default_value = 0.28
# ---------------------------------------------------------------- export GLB
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=MODEL, export_format='GLB', export_draco_mesh_compression_enable=False, use_selection=True)
bpy.ops.object.select_all(action='DESELECT')
print('EXPORTED', MODEL)
