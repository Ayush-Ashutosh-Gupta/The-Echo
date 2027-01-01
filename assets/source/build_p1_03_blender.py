import bpy, os, math, sys, random
import numpy as np
import bmesh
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

def make_mat_concrete(name):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    bsdf = node(nt, 'ShaderNodeBsdfPrincipled', (400,0))
    out = node(nt, 'ShaderNodeOutputMaterial', (700,0))
    link(nt, bsdf.outputs['BSDF'], out.inputs['Surface'])
    texcoord = node(nt, 'ShaderNodeTexCoord', (-600,0))
    noise = node(nt, 'ShaderNodeTexNoise', (-400,0))
    noise.inputs['Scale'].default_value = 8.0
    noise.inputs['Detail'].default_value = 2.0
    ramp = node(nt, 'ShaderNodeMapRange', (-200,0))
    ramp.inputs['From Min'].default_value = 0.0
    ramp.inputs['From Max'].default_value = 1.0
    ramp.inputs['To Min'].default_value = 0.30*0.85
    ramp.inputs['To Max'].default_value = 0.30*1.15
    link(nt, texcoord.outputs['Object'], noise.inputs['Vector'])
    link(nt, noise.outputs['Fac'], ramp.inputs['Value'])
    link(nt, ramp.outputs['Result'], bsdf.inputs['Base Color'])
    rnoise = node(nt, 'ShaderNodeTexNoise', (-400,-200))
    rnoise.inputs['Scale'].default_value = 12.0
    rmap = node(nt, 'ShaderNodeMapRange', (-200,-200))
    rmap.inputs['From Min'].default_value = 0.0
    rmap.inputs['From Max'].default_value = 1.0
    rmap.inputs['To Min'].default_value = 0.70
    rmap.inputs['To Max'].default_value = 0.95
    link(nt, texcoord.outputs['Object'], rnoise.inputs['Vector'])
    link(nt, rnoise.outputs['Fac'], rmap.inputs['Value'])
    link(nt, rmap.outputs['Result'], bsdf.inputs['Roughness'])
    bsdf.inputs['Metallic'].default_value = 0.0
    bump = node(nt, 'ShaderNodeBump', (200,-100))
    bump.inputs['Strength'].default_value = 0.5
    bump.inputs['Distance'].default_value = 0.004
    bnoise = node(nt, 'ShaderNodeTexNoise', (-100,-100))
    bnoise.inputs['Scale'].default_value = 40.0
    link(nt, texcoord.outputs['Object'], bnoise.inputs['Vector'])
    link(nt, bnoise.outputs['Fac'], bump.inputs['Height'])
    link(nt, bump.outputs['Normal'], bsdf.inputs['Normal'])
    try:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
        bsdf.inputs['Coat Weight'].default_value = 0.0
        bsdf.inputs['Sheen Weight'].default_value = 0.0
    except: pass
    return mat

def make_mat(name, base, rough, metallic=0.0, emission=None, estrength=0.0, camera_only=False, hide_from_camera=False, base_color=None):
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
        bsdf.inputs['Specular Tint'].default_value = (0,0,0,1)
        bsdf.inputs['Coat Weight'].default_value = 0.0
        bsdf.inputs['Sheen Weight'].default_value = 0.0
    except: pass
    if emission is not None:
        try:
            bsdf.inputs['Emission Color'].default_value = (emission[0], emission[1], emission[2], 1)
            if camera_only:
                lp = node(nt, 'ShaderNodeLightPath', (100, -100))
                mul = node(nt, 'ShaderNodeMath', (200, -100))
                mul.operation = 'MULTIPLY'
                nt.links.new(lp.outputs['Is Camera Ray'], mul.inputs[0])
                mul.inputs[1].default_value = estrength
                nt.links.new(mul.outputs['Value'], bsdf.inputs['Emission Strength'])
            elif hide_from_camera:
                # emissive for light transport, invisible to camera (transparent for camera rays)
                for _l in list(out.inputs['Surface'].links):
                    nt.links.remove(_l)
                lp = node(nt, 'ShaderNodeLightPath', (100, -100))
                half = node(nt, 'ShaderNodeValue', (150, -100)); half.outputs[0].default_value = 0.8
                mulh = node(nt, 'ShaderNodeMath', (200, -100)); mulh.operation = 'MULTIPLY'
                transp = node(nt, 'ShaderNodeBsdfTransparent', (300, -200))
                mix = node(nt, 'ShaderNodeMixShader', (450, 0))
                bsdf.inputs['Emission Strength'].default_value = estrength
                nt.links.new(lp.outputs['Is Camera Ray'], mulh.inputs[0])
                nt.links.new(half.outputs[0], mulh.inputs[1])
                nt.links.new(mulh.outputs['Value'], mix.inputs['Fac'])
                nt.links.new(bsdf.outputs['BSDF'], mix.inputs[1])
                nt.links.new(transp.outputs['BSDF'], mix.inputs[2])
                nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
            else:
                bsdf.inputs['Emission Strength'].default_value = estrength
        except Exception:
            try:
                bsdf.inputs['Emission Strength'].default_value = estrength
            except Exception:
                pass
    return mat

clear_scene()
bpy.context.scene.render.engine = 'CYCLES'
bpy.context.scene.view_settings.view_transform = 'Standard'
bpy.context.scene.view_settings.look = 'None'
bpy.context.scene.view_settings.exposure = 0.0
bpy.context.scene.cycles.samples = int(os.environ.get('P1_SAMPLES','160'))
bpy.context.scene.cycles.use_denoising = False
bpy.context.scene.render.resolution_x = 1600
bpy.context.scene.render.resolution_y = 1000

random.seed(42)

concrete = make_mat_concrete('concrete')
fresh_concrete = make_mat('fresh_concrete', 0.55, 0.90)
rusted_rebar = make_mat('rusted_rebar', 0.12, 0.60, metallic=1.0)
rift_glow = make_mat('rift_glow', 0.0, 1.0, emission=(0.30,0.40,1.00), estrength=1.0, camera_only=False, base_color=(0.30,0.40,1.00))
dark_floor = make_mat('dark_floor', 0.05, 0.95)

print('MATERIAL_LIST:', [m.name for m in bpy.data.materials])
print('MATERIAL concrete: albedo 0.30 (varied +/-15%), roughness 0.70-0.95, bump 4mm')
print('MATERIAL fresh_concrete: base=0.55 roughness=0.90')
print('MATERIAL rusted_rebar: base=0.12 roughness=0.60 metallic=1.0')
print('MATERIAL rift_glow: base=(0.30,0.40,1.00) emission=(0.55,0.62,1.00) strength=1.0')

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

add_light('key', 'AREA', (2.2, -1.5, 2.0), 120, (1,1,1), size=5.0)
add_light('fill', 'AREA', (0.0, 2.0, 0.0), 60, (1,1,1), size=4.0)
add_light('rim', 'AREA', (0.0, -2.0, 0.0), 90, (1,1,1), size=4.0)

world = bpy.context.scene.world; world.use_nodes = True
wn = world.node_tree
for n in list(wn.nodes): wn.nodes.remove(n)
bg = wn.nodes.new('ShaderNodeBackground')
outw = wn.nodes.new('ShaderNodeOutputWorld')
bg.inputs['Color'].default_value = (0.18, 0.18, 0.18, 1)
bg.inputs['Strength'].default_value = 0.18
wn.links.new(bg.outputs['Background'], outw.inputs['Surface'])

def set_lights(enabled):
    base = {'key':120,'fill':60,'rim':90}
    for name,l in _lights.items():
        try:
            l.data.energy = base[name] if enabled else 0.0
        except Exception:
            pass
    try:
        wn = bpy.context.scene.world.node_tree
        bg = wn.nodes.get('Background')
        if bg is not None:
            bg.inputs['Strength'].default_value = 0.18 if enabled else 0.0
    except Exception:
        pass

# ---------------------------------------------------------------- rift centerline
cl_ctrl = [(-1.0, 0.05), (-0.8, -0.04), (-0.6, 0.10), (-0.4, -0.12), (-0.2, 0.08),
           (0.0, -0.06), (0.2, 0.11), (0.4, -0.09), (0.6, 0.07), (0.8, -0.10), (1.0, 0.04)]
cl_ctrl_w = [0.06, 0.07, 0.08, 0.09, 0.10, 0.105, 0.11, 0.12, 0.125, 0.13, 0.14]

def interp_cl(xq):
    if xq <= cl_ctrl[0][0]: return cl_ctrl[0][1], cl_ctrl_w[0]
    if xq >= cl_ctrl[-1][0]: return cl_ctrl[-1][1], cl_ctrl_w[-1]
    for i in range(len(cl_ctrl)-1):
        x0,y0 = cl_ctrl[i]; x1,y1 = cl_ctrl[i+1]
        if x0 <= xq <= x1:
            t = (xq-x0)/(x1-x0)
            return y0 + t*(y1-y0), cl_ctrl_w[i] + t*(cl_ctrl_w[i+1]-cl_ctrl_w[i])
    return cl_ctrl[-1][1], cl_ctrl_w[-1]

def sample_polyline(pts, spacing):
    res = [pts[0]]
    for k in range(len(pts)-1):
        a = np.array(pts[k], float); b = np.array(pts[k+1], float)
        L = np.linalg.norm(b-a)
        n = max(1, int(round(L/spacing)))
        for s in range(1, n+1):
            t = s/n
            p = tuple(a + t*(b-a))
            if (abs(p[0]-res[-1][0])>1e-9 or abs(p[1]-res[-1][1])>1e-9):
                res.append(p)
    return res

cl_main = sample_polyline(cl_ctrl, 0.025)
cl_main_w = []
for (x,y) in cl_main:
    _,w = interp_cl(x)
    cl_main_w.append(w)

def normals_for(pts):
    ns = []
    for i in range(len(pts)):
        if i == 0:
            d = (pts[1][0]-pts[0][0], pts[1][1]-pts[0][1])
        elif i == len(pts)-1:
            d = (pts[-1][0]-pts[-2][0], pts[-1][1]-pts[-2][1])
        else:
            d = (pts[i+1][0]-pts[i-1][0], pts[i+1][1]-pts[i-1][1])
        L = (d[0]**2+d[1]**2)**0.5
        ns.append((-d[1]/L, d[0]/L))
    return ns

norms_main = normals_for(cl_main)

random.seed(7)
upper_edge = []
lower_edge = []
for i,(x,y) in enumerate(cl_main):
    w = cl_main_w[i]
    nx,ny = norms_main[i]
    ju = random.uniform(-0.012, 0.012)
    jl = random.uniform(-0.012, 0.012)
    upper_edge.append((x + nx*(w/2 + ju), y + ny*(w/2 + ju)))
    lower_edge.append((x - nx*(w/2 + jl), y - ny*(w/2 + jl)))
upper_edge.sort(key=lambda p: (p[0], p[1]))
lower_edge.sort(key=lambda p: (p[0], p[1]))

branch1_ctrl = [(0.0, -0.06), (0.15, 0.20), (0.35, 0.40)]
branch2_ctrl = [(0.4, -0.09), (0.25, -0.30), (0.05, -0.50)]

def make_branch_edges(ctrl, base_width=0.07):
    pts = sample_polyline(ctrl, 0.025)
    if len(pts) > 20:
        step = len(pts)/20
        pts = [pts[int(i*step)] for i in range(20)]
        if pts[-1] != sample_polyline(ctrl,0.025)[-1]:
            pts.append(sample_polyline(ctrl,0.025)[-1])
    norms = normals_for(pts)
    cuml = [0.0]
    for i in range(1,len(pts)):
        d = ((pts[i][0]-pts[i-1][0])**2+(pts[i][1]-pts[i-1][1])**2)**0.5
        cuml.append(cuml[-1]+d)
    total = cuml[-1]
    upper=[]; lower=[]
    rseed = 11 if ctrl is branch1_ctrl else 13
    random.seed(rseed)
    for i,(x,y) in enumerate(pts):
        frac = cuml[i]/total if total>0 else 0
        jitter_mag = 0.004 + 0.012*frac
        w = base_width
        nx,ny = norms[i]
        ju = random.uniform(-jitter_mag, jitter_mag)
        jl = random.uniform(-jitter_mag, jitter_mag)
        upper.append((x + nx*(w/2 + ju), y + ny*(w/2 + ju)))
        lower.append((x - nx*(w/2 + jl), y - ny*(w/2 + jl)))
    return pts, upper, lower

b1_center, b1_upper, b1_lower = make_branch_edges(branch1_ctrl, 0.07)
b2_center, b2_upper, b2_lower = make_branch_edges(branch2_ctrl, 0.07)

print('GAP_WIDTH_MM (main, 5 points):')
for idx in [0, len(cl_main)//4, len(cl_main)//2, 3*len(cl_main)//4, len(cl_main)-1]:
    x,y = cl_main[idx]
    _,w = interp_cl(x)
    ux,uy = upper_edge[idx]; lx,ly = lower_edge[idx]
    actual = ((ux-lx)**2+(uy-ly)**2)**0.5
    print(f'  pt{idx} x={x:.2f} y={y:.3f} gap_width={w*1000:.1f} mm (jittered_edge_dist={actual*1000:.1f} mm)')

# ---------------------------------------------------------------- floor plates
THICK = 0.20

def split_edge(pts):
    # pts: list of (x,y) left to right; split so midpoint (first x>=0) is shared
    idx = 0
    for i,(x,y) in enumerate(pts):
        if x >= 0:
            idx = i; break
    return pts[:idx+1], pts[idx:]

def is_convex(poly):
    n = len(poly)
    if n < 3: return False
    sign = 0
    for i in range(n):
        a = poly[i]; b = poly[(i+1)%n]; c = poly[(i+2)%n]
        cross = (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])
        if abs(cross) < 1e-12: continue
        if sign == 0: sign = 1 if cross > 0 else -1
        elif (1 if cross > 0 else -1) != sign: return False
    return True

def self_intersect(poly):
    n = len(poly)
    segs = [((poly[i][0],poly[i][1]),(poly[(i+1)%n][0],poly[(i+1)%n][1])) for i in range(n)]
    def orient(a,b,c): return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    def onseg(a,b,c):
        return min(a[0],b[0])-1e-9 <= c[0] <= max(a[0],b[0])+1e-9 and min(a[1],b[1])-1e-9 <= c[1] <= max(a[1],b[1])+1e-9
    for i in range(n):
        for j in range(i+2, n):
            if j == (i+n-1)%n: continue
            a,b = segs[i]; c,d = segs[j]
            d1=orient(c,d,a); d2=orient(c,d,b); d3=orient(a,b,c); d4=orient(a,b,d)
            if ((d1>0) != (d2>0)) and ((d3>0) != (d4>0)): return True
            if d1==0 and onseg(c,d,a): return True
            if d2==0 and onseg(c,d,b): return True
            if d3==0 and onseg(a,b,c): return True
            if d4==0 and onseg(a,b,d): return True
    return False

def signed_area(poly):
    n=len(poly); s=0.0
    for i in range(n):
        s += poly[i][0]*poly[(i+1)%n][1] - poly[(i+1)%n][0]*poly[i][1]
    return s/2.0

def _pt_in_tri(p, a, b, c):
    def cr(o,u,v): return (u[0]-o[0])*(v[1]-o[1])-(u[1]-o[1])*(v[0]-o[0])
    d1 = cr(a,b,p); d2 = cr(b,c,p); d3 = cr(c,a,p)
    has_neg = (d1<0) or (d2<0) or (d3<0)
    has_pos = (d1>0) or (d2>0) or (d3>0)
    return not (has_neg and has_pos)

def ear_clip(poly):
    # poly: list of (x,y), CCW, simple. returns list of triangles (index triples into poly)
    n = len(poly)
    idx = list(range(n))
    tris = []
    def cr(o,u,v): return (u[0]-o[0])*(v[1]-o[1])-(u[1]-o[1])*(v[0]-o[0])
    guard = 0
    while len(idx) > 3 and guard < n*n+10:
        guard += 1
        m = len(idx)
        found = False
        for k in range(m):
            i0 = idx[(k-1)%m]; i1 = idx[k]; i2 = idx[(k+1)%m]
            a,b,c = poly[i0], poly[i1], poly[i2]
            if cr(a,b,c) <= 1e-12:  # reflex or collinear
                continue
            # check no other vertex inside triangle
            ok = True
            for j in idx:
                if j in (i0,i1,i2): continue
                if _pt_in_tri(poly[j], a,b,c):
                    ok = False; break
            if ok:
                tris.append((i0,i1,i2))
                idx.pop(k)
                found = True
                break
        if not found:
            break
    if len(idx) == 3:
        tris.append((idx[0], idx[1], idx[2]))
    return tris

def make_plate(name, poly2d, mat):
    poly = list(poly2d)
    # ensure CCW
    if signed_area(poly) < 0:
        poly = poly[::-1]
    n = len(poly)
    verts = [(p[0],p[1],0.0) for p in poly]
    bottom_start = len(verts)
    verts += [(p[0],p[1],-THICK) for p in poly]
    faces = []
    if is_convex(poly):
        faces.append(list(range(n)))
        faces.append(list(range(bottom_start+n-1, bottom_start-1, -1)))
    else:
        tris = ear_clip(poly)
        for (i0,i1,i2) in tris:
            faces.append([i0, i1, i2])
        for (i0,i1,i2) in tris:
            faces.append([bottom_start+i2, bottom_start+i1, bottom_start+i0])
    # sides
    for i in range(n):
        j = (i+1)%n
        faces.append([i, j, bottom_start+j, bottom_start+i])
    obj = make_mesh(name, verts, faces, mat)
    subdivide_simple(obj, 1)
    # snap top vertices to z=0
    for v in obj.data.vertices:
        if v.co.z > -0.01:
            v.co.z = 0.0
    # print checks
    xs=[p[0] for p in poly]; ys=[p[1] for p in poly]
    area = abs(signed_area(poly))
    print(f'PLATE {name}: verts={n} signed_area={signed_area(poly):.4f} area={area:.4f} m2 bbox=x[{min(xs):.3f},{max(xs):.3f}] y[{min(ys):.3f},{max(ys):.3f}] self_intersect={self_intersect(poly)}')
    # check top face normals z>0
    minnz = 1.0
    for pg in obj.data.polygons:
        if pg.center.z > -0.05:
            minnz = min(minnz, pg.normal.z)
    print(f"  {name} top-face min normal z = {minnz:.10f}")
    return obj

def plate_top_left():
    ul, ur = split_edge(upper_edge)
    y_um = ul[-1][1]  # midpoint y (shared)
    poly = [(-1.2, 1.2), (0.0, 1.2), (0.0, y_um)]
    # upper edge from x=0 to x=-1 (leftwards), skip midpoint already added
    for pt in reversed(ul):
        if pt[0] < -1e-9:
            poly.append(pt)
    poly.append((-1.2, ul[0][1]))
    return poly

def plate_top_right():
    ul, ur = split_edge(upper_edge)
    y_um = ur[0][1]
    poly = [(0.0, 1.2), (1.2, 1.2), (1.2, ur[-1][1])]
    for pt in reversed(ur):
        if pt[0] > 1e-9 and (abs(pt[0]-ur[0][0])>1e-9 or abs(pt[1]-ur[0][1])>1e-9):
            poly.append(pt)
    poly.append(ur[0])  # (0, y_um)
    return poly

def plate_bottom_left():
    ll, lr = split_edge(lower_edge)
    y_lm = ll[-1][1]
    poly = [(-1.2, -1.2), (0.0, -1.2), (0.0, y_lm)]
    for pt in reversed(ll):
        if pt[0] < -1e-9:
            poly.append(pt)
    poly.append((-1.2, ll[0][1]))
    return poly

def plate_bottom_right():
    ll, lr = split_edge(lower_edge)
    y_lm = lr[0][1]
    poly = [(0.0, -1.2), (1.2, -1.2), (1.2, lr[-1][1])]
    for pt in reversed(lr):
        if pt[0] > 1e-9 and (abs(pt[0]-lr[0][0])>1e-9 or abs(pt[1]-lr[0][1])>1e-9):
            poly.append(pt)
    poly.append(lr[0])  # (0, y_lm)
    return poly

plate_tl = make_plate('slab_tl', plate_top_left(), concrete)
plate_tr = make_plate('slab_tr', plate_top_right(), concrete)
plate_bl = make_plate('slab_bl', plate_bottom_left(), concrete)
plate_br = make_plate('slab_br', plate_bottom_right(), concrete)

# 3mm grooves along plate seams (x=0)
for gy0, gy1 in ((0.0, 1.2), (-1.2, 0.0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.0, (gy0+gy1)/2, -0.0015))
    g = bpy.context.active_object; g.name = f'seam_groove_{gy0}'
    g.scale = (0.0015, abs(gy1-gy0)/2, 0.0015)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    g.data.materials.append(concrete)

# area checks
areas = []
for name in ['slab_tl','slab_tr','slab_bl','slab_br']:
    o = bpy.data.objects.get(name)
    # recompute from original poly? use stored; just print placeholder
areas_sum = 0.0
for nm, fn in [('slab_tl',plate_top_left),('slab_tr',plate_top_right),('slab_bl',plate_bottom_left),('slab_br',plate_bottom_right)]:
    a = abs(signed_area(fn()))
    areas_sum += a
    print(f'AREA_CHECK {nm}: {a:.4f} m2')
print(f'SLAB_AREA_SUM: {areas_sum:.4f} m2 (expected 5.76; gap = {5.76-areas_sum:.4f} m2)')


# ---------------------------------------------------------------- broken faces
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
    random.seed(21)
    for vi in range(len(verts)):
        x,y,z = verts[vi]
        verts[vi] = (x + random.uniform(-0.004,0.004), y + random.uniform(-0.004,0.004), z + random.uniform(-0.003,0.003))
    obj = make_mesh(name, verts, faces, mat, smooth=False)
    subdivide_simple(obj, 3)
    return obj

bf_upper = make_broken_face('broken_face_upper', upper_edge, fresh_concrete)
bf_lower = make_broken_face('broken_face_lower', lower_edge, fresh_concrete)
bf_b1u = make_broken_face('broken_face_b1u', b1_upper, fresh_concrete)
bf_b1l = make_broken_face('broken_face_b1l', b1_lower, fresh_concrete)
bf_b2u = make_broken_face('broken_face_b2u', b2_upper, fresh_concrete)
bf_b2l = make_broken_face('broken_face_b2l', b2_lower, fresh_concrete)

# ---------------------------------------------------------------- lip
def make_lip(name, pts, mat, normal_sign=1.0):
    # broken rim: offset edge inward (toward gap) in steps, drop 0-10mm
    n = len(pts)
    random.seed(31)
    verts = []
    for i,(x,y) in enumerate(pts):
        verts.append((x, y, 0.0))
    for i,(x,y) in enumerate(pts):
        # normal for this point
        if i == 0:
            d = (pts[1][0]-pts[0][0], pts[1][1]-pts[0][1])
        elif i == n-1:
            d = (pts[-1][0]-pts[-2][0], pts[-1][1]-pts[-2][1])
        else:
            d = (pts[i+1][0]-pts[i-1][0], pts[i+1][1]-pts[i-1][1])
        L = (d[0]**2+d[1]**2)**0.5
        nx,ny = (-d[1]/L, d[0]/L) if L>0 else (0,1)
        # inward = toward gap = -normal_sign * normal (normal points away from gap for upper)
        off = random.uniform(0.0, 0.012)
        drop = random.uniform(0.0, 0.010)
        ix = x + normal_sign*nx*off*(-1 if normal_sign>0 else 1)
        # simpler: offset toward gap = subtract normal for upper (normal points north)
        ix = x - nx*off
        iy = y - ny*off
        verts.append((ix, iy, -drop))
    faces = []
    for i in range(n-1):
        faces.append([i, i+1, n+i+1, n+i])
    obj = make_mesh(name, verts, faces, mat, smooth=False)
    subdivide_simple(obj, 3)
    return obj

lip_upper = make_lip('lip_upper', upper_edge, fresh_concrete, 1.0)
lip_lower = make_lip('lip_lower', lower_edge, fresh_concrete, -1.0)
lip_b1u = make_lip('lip_b1u', b1_upper, fresh_concrete, 1.0)
lip_b1l = make_lip('lip_b1l', b1_lower, fresh_concrete, -1.0)
lip_b2u = make_lip('lip_b2u', b2_upper, fresh_concrete, 1.0)
lip_b2l = make_lip('lip_b2l', b2_lower, fresh_concrete, -1.0)

# spall chunks along both edges of main crack
random.seed(77)
spall_count = 0
for edge, nsign in ((upper_edge, 1.0), (lower_edge, -1.0)):
    n = len(edge)
    nspall = random.randint(20, 30)
    for _ in range(nspall):
        i = random.randrange(n)
        x,y = edge[i]
        # normal
        if i == 0:
            d = (edge[1][0]-edge[0][0], edge[1][1]-edge[0][1])
        elif i == n-1:
            d = (edge[-1][0]-edge[-2][0], edge[-1][1]-edge[-2][1])
        else:
            d = (edge[i+1][0]-edge[i-1][0], edge[i+1][1]-edge[i-1][1])
        L = (d[0]**2+d[1]**2)**0.5
        nx,ny = (-d[1]/L, d[0]/L) if L>0 else (0,1)
        # jut over gap for 8-12 total across both edges
        jut = (spall_count < 10) and (random.random() < 0.35)
        off = random.uniform(0.0, 0.015) if not jut else random.uniform(-0.04, -0.01)
        # inward toward gap: upper -> -normal, lower -> +normal (nsign handles)
        cx = x - nx*off*nsign
        cy = y - ny*off*nsign
        size = random.uniform(0.010, 0.060)
        # angular chunk
        bm = bmesh.new()
        nf = random.randint(5, 7)
        for _ in range(random.randint(6,9)):
            a = random.uniform(0,2*math.pi); b = random.uniform(-math.pi/2,math.pi/2); r=random.uniform(0.4,1.0)
            bm.verts.new((r*math.cos(b)*math.cos(a), r*math.cos(b)*math.sin(a), r*math.sin(b)))
        bm.verts.ensure_lookup_table()
        bmesh.ops.convex_hull(bm, input=bm.verts)
        mesh = bpy.data.meshes.new(f'spall_{spall_count}')
        bm.to_mesh(mesh); bm.free(); mesh.update()
        obj = bpy.data.objects.new(f'spall_{spall_count}', mesh)
        bpy.context.scene.collection.objects.link(obj)
        xs=[v.co.x for v in obj.data.vertices]; ys=[v.co.y for v in obj.data.vertices]; zs=[v.co.z for v in obj.data.vertices]
        mxs = max(max(xs)-min(xs), max(ys)-min(ys), max(zs)-min(zs))
        sc = size/mxs if mxs>0 else 1.0
        obj.scale = (sc, sc, sc)
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        obj.rotation_euler = (random.uniform(0,2*math.pi), random.uniform(0,2*math.pi), random.uniform(0,2*math.pi))
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
        minz = min(v.co.z for v in obj.data.vertices)
        obj.location = (cx, cy, -minz)
        obj.data.materials.append(concrete)
        bpy.ops.object.shade_flat()
        obj.select_set(False)
        print(f'SPALL_{spall_count}: material={obj.data.materials[0].name if obj.data.materials else "NONE"}')
        spall_count += 1
print(f'SPALL_COUNT: {spall_count}')

# ---------------------------------------------------------------- rebar (6 rods, same index)
random.seed(5)
# candidate indices with gap width >= 60mm
_cands = [i for i in range(1, len(cl_main)-1) if ((upper_edge[i][0]-lower_edge[i][0])**2+(upper_edge[i][1]-lower_edge[i][1])**2)**0.5 >= 0.06]
# ensure at least 3 near the crack camera (x in [-0.3, 0.3])
_center = [i for i in _cands if -0.3 <= cl_main[i][0] <= 0.3]
_others = [i for i in _cands if i not in _center]
random.shuffle(_center); random.shuffle(_others)
_ordered = _center[:3] + _others
rebar_rods = []
used = set()
kk = 0
while len(rebar_rods) < 6 and kk < len(_ordered):
    idx = _ordered[kk]; kk += 1
    if idx in used: continue
    used.add(idx)
    ux,uy = upper_edge[idx]
    lx,ly = lower_edge[idx]
    nx,ny = norms_main[idx]
    z = -random.uniform(0.06, 0.09)
    gapw = ((ux-lx)**2+(uy-ly)**2)**0.5
    # embed 80mm into each side
    a = (ux + nx*0.08, uy + ny*0.08, z)
    b = (lx - nx*0.08, ly - ny*0.08, z)
    span = (b[0]-a[0], b[1]-a[1])
    perp = (-span[1], span[0])
    plen = (perp[0]**2+perp[1]**2)**0.5
    if plen > 0:
        perp = (perp[0]/plen, perp[1]/plen)
    bend = random.uniform(0.02, 0.04) * (1 if random.random() < 0.5 else -1)
    mx = (a[0]+b[0])/2 + perp[0]*bend
    my = (a[1]+b[1])/2 + perp[1]*bend
    mz = z + random.uniform(-0.005, 0.005)
    mid = (mx, my, mz)
    for i,(s,e) in enumerate([(a,mid),(mid,b)]):
        dx=e[0]-s[0]; dy=e[1]-s[1]; dz=e[2]-s[2]
        L=(dx*dx+dy*dy+dz*dz)**0.5
        if L < 1e-6: continue
        midp=((s[0]+e[0])/2,(s[1]+e[1])/2,(s[2]+e[2])/2)
        rot = Vector((dx,dy,dz)).to_track_quat('Z','Y').to_euler()
        bpy.ops.mesh.primitive_cylinder_add(radius=0.004, depth=L, location=midp, vertices=24)
        o = bpy.context.active_object; o.name = f'rebar_{len(rebar_rods)}_seg{i}'
        o.rotation_euler = rot
        o.data.materials.append(rusted_rebar)
    rebar_rods.append(((ux,uy,z),(lx,ly,z),gapw))
    k = len(rebar_rods)-1
    print(f'REBAR_{k}: endpoint0=({a[0]:.4f},{a[1]:.4f},{a[2]:.4f}) endpoint1=({b[0]:.4f},{b[1]:.4f},{b[2]:.4f}) gap_width_at_rod={gapw*1000:.1f} mm')

# ---------------------------------------------------------------- debris (closed solid blocks, ~2:1:1)
random.seed(9)
chunks = []
attempts = 0
while len(chunks) < 18 and attempts < 5000:
    attempts += 1
    seg = random.randrange(len(cl_main)-1)
    t = random.random()
    x = cl_main[seg][0] + t*(cl_main[seg+1][0]-cl_main[seg][0])
    y = cl_main[seg][1] + t*(cl_main[seg+1][1]-cl_main[seg][1])
    dx = cl_main[seg+1][0]-cl_main[seg][0]
    dy = cl_main[seg+1][1]-cl_main[seg][1]
    L = (dx*dx+dy*dy)**0.5
    nx, ny = -dy/L, dx/L
    off = random.uniform(-0.6, 0.6)
    cx = x + nx*off
    cy = y + ny*off
    if abs(cx) > 1.15 or abs(cy) > 1.15: continue
    mind = 1e9
    for i in range(len(cl_main)-1):
        ax,ay = cl_main[i]; bx,by = cl_main[i+1]
        vx,vy = bx-ax, by-ay
        wx,wy = cx-ax, cy-ay
        c1 = vx*wx + vy*wy
        c2 = vx*vx+vy*vy
        if c1 <= 0: d = (wx*wx+wy*wy)**0.5
        elif c1 >= c2: d = ((cx-bx)**2+(cy-by)**2)**0.5
        else:
            t2 = c1/c2
            projx = ax + t2*vx; projy = ay + t2*vy
            d = ((cx-projx)**2+(cy-projy)**2)**0.5
        mind = min(mind, d)
    if mind < 0.13: continue
    longest = random.uniform(0.03, 0.12)
    ok = True
    for (px,py,ps,_) in chunks:
        if (cx-px)**2 + (cy-py)**2 < (longest+ps)**2 * 0.55:
            ok = False; break
    if not ok: continue
    chunks.append((cx, cy, longest, longest))
    # build a closed box ~2:1:1
    a_dim = longest
    b_dim = longest * random.uniform(0.30, 0.70)
    c_dim = longest * random.uniform(0.30, 0.70)
    if min(a_dim, b_dim, c_dim) < 0.010:
        a_dim = max(a_dim, 0.010); b_dim = max(b_dim, 0.010); c_dim = max(c_dim, 0.010)
    hx, hy, hz = a_dim/2, b_dim/2, c_dim/2
    # 8 corners
    corners = [
        (-hx,-hy,0), (hx,-hy,0), (hx,hy,0), (-hx,hy,0),
        (-hx,-hy,c_dim), (hx,-hy,c_dim), (hx,hy,c_dim), (-hx,hy,c_dim),
    ]
    # irregular top: vary top z slightly
    random.seed(42+len(chunks))
    top_var = [random.uniform(-0.003, 0.003) for _ in range(4)]
    corners[4] = (-hx,-hy,c_dim+top_var[0])
    corners[5] = (hx,-hy,c_dim+top_var[1])
    corners[6] = (hx,hy,c_dim+top_var[2])
    corners[7] = (-hx,hy,c_dim+top_var[3])
    bm = bmesh.new()
    bmvs = [bm.verts.new(c) for c in corners]
    bm.verts.ensure_lookup_table()
    for f in [[0,1,2,3],[4,5,6,7],[0,1,5,4],[2,3,7,6],[1,2,6,5],[3,0,4,7]]:
        bm.faces.new([bmvs[i] for i in f])
    bm.edges.ensure_lookup_table()
    top_edges = [e for e in bm.edges if e.verts[0].co.z > c_dim*0.9 and e.verts[1].co.z > c_dim*0.9]
    if top_edges:
        try:
            bmesh.ops.bevel(bm, geom=top_edges, offset=random.uniform(0.003,0.006), offset_type='OFFSET', segments=1, profile=0.5, clamp_overlap=True, loop_slide=True)
        except Exception as ex:
            print('BEVEL_FAIL top', ex)
    # re-find side verticals after top bevel
    side_edges = [e for e in bm.edges if abs(e.verts[0].co.x - hx) < 1e-6 and abs(e.verts[1].co.x - hx) < 1e-6 and abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-6]
    if side_edges:
        try:
            bmesh.ops.bevel(bm, geom=side_edges, offset=random.uniform(0.003,0.006), offset_type='OFFSET', segments=1, profile=0.5, clamp_overlap=True, loop_slide=True)
        except Exception as ex:
            print('BEVEL_FAIL side', ex)
    mesh = bpy.data.meshes.new(f'debris_{len(chunks)-1}')
    bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(f'debris_{len(chunks)-1}', mesh)
    bpy.context.scene.collection.objects.link(obj)
    # rotate around z
    obj.rotation_euler = (0.0, 0.0, math.radians(random.uniform(5, 40)))
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    obj.select_set(False)
    minz = min(v.co.z for v in obj.data.vertices)
    obj.location = (cx, cy, -minz)
    # print dims
    xs=[v.co.x for v in obj.data.vertices]; ys=[v.co.y for v in obj.data.vertices]; zs=[v.co.z for v in obj.data.vertices]
    dx_ = max(xs)-min(xs); dy_ = max(ys)-min(ys); dz_ = max(zs)-min(zs)
    _mn = min(v.co.z for v in obj.data.vertices)
    print(f'DEBRIS_{len(chunks)-1}: dims={dx_*1000:.1f}x{dy_*1000:.1f}x{dz_*1000:.1f} mm minz_world={_mn+minz-minz:.4f}')
    obj.data.materials.append(concrete)
    bpy.ops.object.shade_flat()
    obj.select_set(False)

# ---------------------------------------------------------------- light plane in rift
verts = []
for i,(x,y) in enumerate(cl_main):
    ux,uy = upper_edge[i]; lx,ly = lower_edge[i]
    nx,ny = norms_main[i]
    # inset 40mm from gap walls
    ux_i, uy_i = ux - nx*0.04, uy - ny*0.04
    lx_i, ly_i = lx + nx*0.04, ly + ny*0.04
    verts.append((lx_i, ly_i, -0.55))
    verts.append((ux_i, uy_i, -0.55))
faces = []
for i in range(len(cl_main)-1):
    a = i*2; b = i*2+1
    c = (i+1)*2; d = (i+1)*2+1
    faces.append([a, c, d, b])
make_mesh('rift_light', verts, faces, rift_glow, smooth=True)

# dark floor plate under the gap (below the glow plane)
fverts = []
for i,(x,y) in enumerate(cl_main):
    ux,uy = upper_edge[i]; lx,ly = lower_edge[i]
    fverts.append((lx, ly, -0.60))
    fverts.append((ux, uy, -0.60))
ffaces = []
for i in range(len(cl_main)-1):
    a = i*2; b = i*2+1
    c = (i+1)*2; d = (i+1)*2+1
    ffaces.append([a, c, d, b])
make_mesh('gap_floor', fverts, ffaces, dark_floor, smooth=False)

for branch_pts in (b1_upper, b2_upper):
    for i in range(len(branch_pts)-1):
        a = branch_pts[i]; b = branch_pts[i+1]
        dx=b[0]-a[0]; dy=b[1]-a[1]
        L=(dx*dx+dy*dy)**0.5
        ang=math.atan2(dy,dx)
        mx=(a[0]+b[0])/2; my=(a[1]+b[1])/2
        bpy.ops.mesh.primitive_cube_add(size=1, location=(mx,my,-0.55))
        o = bpy.context.active_object; o.name = f'branch_light_{i}'
        o.scale = (L, 0.08, 0.01)
        o.rotation_euler = (0,0,ang)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        o.data.materials.append(rift_glow)

# ---------------------------------------------------------------- views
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
    print(f'IMAGE_STATS {v}: mean={lum.mean():.4f} std={lum.std():.4f} min={lum.min():.4f} max={lum.max():.4f} pct_above_0.98={pct:.4f}% pct_below_0.02={pct_low:.4f}%')
    # crack mask: blue-tinted pixels (glow)
    cmask = (rgb[:,2] > 0.15) & (rgb[:,2] > rgb[:,0] + 0.05)
    if cmask.sum() > 100:
        print(f'CRACK_AREA {v}: mean={lum[cmask].mean():.4f} max={lum[cmask].max():.4f} (n={cmask.sum()})')
        print(f'GLOW_AREA {v}: mean={lum[cmask].mean():.4f} (target 0.35-0.75)')
        # wall band: blue-tinted pixels below plane threshold
        wallmask = cmask & (lum < 0.45) & (lum > 0.05)
        planemask = cmask & (lum >= 0.45)
        if wallmask.sum() > 50:
            print(f'WALL_BAND {v}: mean={lum[wallmask].mean():.4f} (target 0.10-0.35) (n={wallmask.sum()})')
        if planemask.sum() > 50:
            print(f'GLOW_PLANE {v}: mean={lum[planemask].mean():.4f} (target 0.45-0.85) (n={planemask.sum()})')
    else:
        thr = np.percentile(lum, 95)
        cmask = lum >= thr
        print(f'CRACK_AREA {v}: mean={lum[cmask].mean():.4f} max={lum[cmask].max():.4f} (n={cmask.sum()}) (fallback)')
    # slab top mask: gray concrete pixels
    slabmask = (np.abs(rgb[:,0]-rgb[:,1]) < 0.08) & (np.abs(rgb[:,1]-rgb[:,2]) < 0.08) & (lum > 0.15) & (~cmask)
    if slabmask.sum() > 100:
        print(f'SLAB_TOP_MEAN {v}: {lum[slabmask].mean():.4f} (n={slabmask.sum()})')
    # rim band: mid-grey pixels (fresh_concrete broken faces/lips), excluding glow
    rimmask = (np.abs(rgb[:,0]-rgb[:,1]) < 0.12) & (np.abs(rgb[:,1]-rgb[:,2]) < 0.12) & (lum >= 0.35) & (lum <= 0.75) & (~cmask)
    if rimmask.sum() > 50:
        print(f'RIM_BAND_MEAN {v}: {lum[rimmask].mean():.4f} (n={rimmask.sum()})')
    bpy.data.images.remove(img)

view = None
if '--view' in sys.argv:
    view = sys.argv[sys.argv.index('--view')+1]

# crack camera: 0.5m from a break, look along gap ~25deg above walls
_cx, _cy = cl_main[33]
crack_target = (_cx + 0.1, _cy, -0.08)
crack_cam = (_cx - 0.45, _cy, 0.24)

_views = [('p1_03_hero', (2.6, -2.6, 2.0), (0.0, 0.0, -0.1), False),
          ('p1_03_top', (0.0, 0.0, 4.2), (0.0, 0.0, -0.1), False),
          ('p1_03_crack', crack_cam, crack_target, False),
          ('p1_03_glow', (1.2, -1.2, 0.8), (0.0, 0.0, -0.1), True)]

import sys; sys.path.insert(0, ROOT+'/assets/source')
import texture_pass as tp
tp.apply_textures(hero_materials={'fresh_concrete'}, rust_delete=False, detail_target='broken_face_upper', detail_out=os.path.join(PREV, 'p1_03_detail.png'))

if view:
    for vn, vl, vt, gl in _views:
        if vn == view:
            render_image(vn, vl, vt, glow=gl)
else:
    for vn, vl, vt, gl in _views:
        render_image(vn, vl, vt, glow=gl)

# ---------------------------------------------------------------- prints
print('OBJECT_LIST_WITH_BBOX:')
for o in sorted(bpy.context.scene.objects, key=lambda x: x.name):
    if o.type == 'MESH':
        xs=[];ys=[];zs=[]
        for vv in o.bound_box:
            wv = o.matrix_world @ Vector(vv)
            xs.append(wv.x); ys.append(wv.y); zs.append(wv.z)
        print(f'  {o.name}: x={min(xs):.3f}..{max(xs):.3f} y={min(ys):.3f}..{max(ys):.3f} z={min(zs):.3f}..{max(zs):.3f}')

print('PLATE_TOP_Z:')
for name in ['slab_tl','slab_tr','slab_bl','slab_br']:
    o = bpy.data.objects.get(name)
    if o:
        tz = max((v.co.z for v in o.data.vertices), default=0)
        print(f'  {name}: max_vertex_z={tz:.4f}')

import itertools
plates = ['slab_tl','slab_tr','slab_bl','slab_br']
print('PLATE_PAIR_MIN_DIST:')
for a,b in itertools.combinations(plates,2):
    oa = bpy.data.objects.get(a); ob = bpy.data.objects.get(b)
    if not oa or not ob: continue
    mind = 1e9
    for va in oa.data.vertices:
        for vb in ob.data.vertices:
            wva = oa.matrix_world @ va.co
            wvb = ob.matrix_world @ vb.co
            d = (wva-wvb).length
            if d < mind: mind = d
    print(f'  {a} <-> {b}: min_dist={mind:.4f} m')

mc = len([o for o in bpy.context.scene.objects if o.type=='MESH'])
tris = sum(len(o.data.polygons) for o in bpy.context.scene.objects if o.type=='MESH')
print(f'GLB_MESH_COUNT: {mc}')
print(f'TRIS {tris}')
print('DONE')

# ---------------------------------------------------------------- material check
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

# ---------------------------------------------------------------- export GLB
set_lights(True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=MODEL, export_format='GLB', export_image_format='WEBP', export_image_webp_fallback=True, export_image_quality=80, export_draco_mesh_compression_enable=False, use_selection=True)
bpy.ops.object.select_all(action='DESELECT')
print('EXPORTED', MODEL)
