import os
import math
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import trimesh
from shapely.geometry import Point as ShapelyPoint
from trimesh.visual.material import PBRMaterial
from trimesh.visual import TextureVisuals

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MODEL_DIR = os.path.join(ROOT, "assets", "models", "part-1")
TEX_DIR = os.path.join(ROOT, "assets", "textures", "part-1")
os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(TEX_DIR, exist_ok=True)

TEX_SIZE = 1024


def save_image(name, arr):
    path = os.path.join(TEX_DIR, name)
    if arr.dtype != np.uint8:
        arr = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(arr).save(path, optimize=True)
    return path


def perlin_noise(size, scale=8, seed=1):
    rng = np.random.default_rng(seed)
    grid = rng.standard_normal((scale + 1, scale + 1))
    xs = np.linspace(0, scale, size)
    ys = np.linspace(0, scale, size)
    xi = np.floor(xs).astype(int)
    yi = np.floor(ys).astype(int)
    xf = xs - xi
    yf = ys - yi
    c00 = grid[yi[:, None], xi[None, :]]
    c10 = grid[yi[:, None], np.clip(xi + 1, 0, scale)[None, :]]
    c01 = grid[np.clip(yi + 1, 0, scale)[:, None], xi[None, :]]
    c11 = grid[np.clip(yi + 1, 0, scale)[:, None], np.clip(xi + 1, 0, scale)[None, :]]
    u = xf[None, :]
    v = yf[:, None]
    top = c00 * (1 - u) + c10 * u
    bot = c01 * (1 - u) + c11 * u
    return top * (1 - v) + bot * v


def make_color_texture(base, noise_scale, variation, seed=1, scratches=False, rust=False, grime=False, stains=False):
    n = perlin_noise(TEX_SIZE, noise_scale, seed)
    n = (n - n.min()) / (n.max() - n.min() + 1e-9)
    arr = np.zeros((TEX_SIZE, TEX_SIZE, 3), dtype=np.float32)
    for i in range(3):
        arr[:, :, i] = base[i] + (n - 0.5) * variation[i]
    if scratches:
        rng = np.random.default_rng(seed + 7)
        for _ in range(150):
            x0 = rng.integers(0, TEX_SIZE)
            y0 = rng.integers(0, TEX_SIZE)
            x1 = x0 + rng.integers(-160, 160)
            y1 = y0 + rng.integers(-160, 160)
            steps = 100
            for t in range(steps):
                x = int(x0 + (x1 - x0) * t / steps)
                y = int(y0 + (y1 - y0) * t / steps)
                if 0 <= x < TEX_SIZE and 0 <= y < TEX_SIZE:
                    arr[y, x] *= 0.42
                    if y + 1 < TEX_SIZE:
                        arr[y + 1, x] *= 0.62
    if rust:
        rn = perlin_noise(TEX_SIZE, 6, seed + 13)
        rn = (rn - rn.min()) / (rn.max() - rn.min() + 1e-9)
        mask = rn > 0.70
        rust_color = np.array([0.46, 0.22, 0.09], dtype=np.float32)
        for i in range(3):
            arr[:, :, i] = np.where(mask, rust_color[i] * (0.75 + 0.25 * n), arr[:, :, i])
    if grime:
        gn = perlin_noise(TEX_SIZE, 5, seed + 21)
        gn = (gn - gn.min()) / (gn.max() - gn.min() + 1e-9)
        mask = gn > 0.66
        grime_color = np.array([0.07, 0.06, 0.05], dtype=np.float32)
        for i in range(3):
            arr[:, :, i] = np.where(mask, grime_color[i], arr[:, :, i])
    if stains:
        sn = perlin_noise(TEX_SIZE, 4, seed + 31)
        sn = (sn - sn.min()) / (sn.max() - sn.min() + 1e-9)
        mask = sn > 0.74
        stain_color = np.array([0.16, 0.12, 0.09], dtype=np.float32)
        for i in range(3):
            arr[:, :, i] = np.where(mask, stain_color[i], arr[:, :, i])
    arr = np.clip(arr, 0, 1)
    return (arr * 255).astype(np.uint8)


def height_to_normal(height, strength=4.0):
    h = height.astype(np.float32)
    dx = np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)
    dy = np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)
    nz = np.ones_like(h) / strength
    n = np.stack([-dx, -dy, nz], axis=-1)
    norm = np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
    n = n / norm
    n = (n * 0.5 + 0.5)
    return (n * 255).astype(np.uint8)


# --- Textures ---
steel_color = make_color_texture([0.18, 0.20, 0.22], 10, [0.06, 0.06, 0.07], seed=1, scratches=True, rust=True, grime=True, stains=True)
steel_height = perlin_noise(TEX_SIZE, 18, seed=2) * 0.5 + perlin_noise(TEX_SIZE, 40, seed=3) * 0.2
steel_normal = height_to_normal(steel_height, strength=6.0)
save_image("steel_color.png", steel_color)
save_image("steel_normal.png", steel_normal)

leather_color = make_color_texture([0.20, 0.12, 0.075], 40, [0.012, 0.010, 0.008], seed=4, scratches=True, grime=True, stains=True)
leather_height = perlin_noise(TEX_SIZE, 48, seed=5) * 0.4 + perlin_noise(TEX_SIZE, 90, seed=6) * 0.1
leather_normal = height_to_normal(leather_height, strength=3.0)
leather_rough = np.clip(0.62 + (leather_height.astype(np.float32) - 0.5) * 0.18, 0.35, 0.85)
mr = np.zeros((TEX_SIZE, TEX_SIZE, 3), dtype=np.uint8)
mr[:, :, 1] = (leather_rough * 255).astype(np.uint8)
mr[:, :, 2] = 0
Image.fromarray(mr).save(os.path.join(TEX_DIR, "leather_mr.png"), optimize=True)
save_image("leather_color.png", leather_color)
save_image("leather_normal.png", leather_normal)

rubber_color = make_color_texture([0.06, 0.06, 0.07], 20, [0.02, 0.02, 0.02], seed=7, grime=True)
save_image("rubber_color.png", rubber_color)

glass_color = make_color_texture([0.74, 0.93, 0.90], 6, [0.03, 0.04, 0.03], seed=8)
save_image("glass_color.png", glass_color)

concrete_color = make_color_texture([0.30, 0.30, 0.28], 7, [0.08, 0.08, 0.07], seed=9, scratches=True, grime=True, stains=True)
concrete_height = perlin_noise(TEX_SIZE, 9, seed=10) * 0.7 + perlin_noise(TEX_SIZE, 30, seed=11) * 0.25
concrete_normal = height_to_normal(concrete_height, strength=5.0)
save_image("concrete_color.png", concrete_color)
save_image("concrete_normal.png", concrete_normal)

label_img = Image.new("RGB", (512, 256), (228, 224, 216))
draw = ImageDraw.Draw(label_img)
draw.rectangle([8, 8, 504, 248], outline=(140, 35, 35), width=4)
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
    font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
except Exception:
    font = ImageFont.load_default()
    font_small = ImageFont.load_default()
draw.text((24, 26), "SERUM", fill=(30, 30, 30), font=font)
draw.text((24, 66), "ECHO-118", fill=(30, 30, 30), font=font_small)
draw.text((24, 92), "EXPERIMENTAL", fill=(140, 35, 35), font=font_small)
draw.text((24, 120), "AGENCY LAB", fill=(30, 30, 30), font=font_small)
draw.text((24, 148), "DO NOT REMOVE", fill=(140, 35, 35), font=font_small)
draw.text((24, 176), "LOT 118-A", fill=(30, 30, 30), font=font_small)
label_img.save(os.path.join(TEX_DIR, "label_color.png"), optimize=True)

stencil_img = Image.new("RGB", (256, 128), (200, 196, 188))
draw = ImageDraw.Draw(stencil_img)
draw.rectangle([6, 6, 250, 122], outline=(80, 80, 80), width=3)
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 64)
except Exception:
    font = ImageFont.load_default()
draw.text((38, 22), "118", fill=(40, 40, 40), font=font)
stencil_img.save(os.path.join(TEX_DIR, "stencil_color.png"), optimize=True)

stamp_img = Image.new("RGB", (256, 128), (225, 220, 212))
draw = ImageDraw.Draw(stamp_img)
draw.rectangle([8, 8, 248, 120], outline=(150, 35, 35), width=4)
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
    font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
except Exception:
    font = ImageFont.load_default()
    font_small = ImageFont.load_default()
draw.text((22, 24), "AGENCY", fill=(150, 35, 35), font=font)
draw.text((22, 52), "SITE-00", fill=(150, 35, 35), font=font_small)
draw.text((22, 76), "CLASSIFIED", fill=(150, 35, 35), font=font_small)
stamp_img.save(os.path.join(TEX_DIR, "stamp_color.png"), optimize=True)

serum_color = np.zeros((128, 128, 3), dtype=np.uint8)
serum_color[:, :] = [0, 195, 150]
Image.fromarray(serum_color).save(os.path.join(TEX_DIR, "serum_color.png"), optimize=True)

# --- UV helpers ---
def uv_box(mesh):
    v = mesh.vertices
    n = mesh.vertex_normals
    dom = np.argmax(np.abs(n), axis=1)
    uv = np.zeros((len(v), 2), dtype=np.float64)
    for i in range(len(v)):
        if dom[i] == 0:
            uv[i] = [(v[i, 1] + 1) * 0.5, (v[i, 2] + 1) * 0.5]
        elif dom[i] == 1:
            uv[i] = [(v[i, 0] + 1) * 0.5, (v[i, 2] + 1) * 0.5]
        else:
            uv[i] = [(v[i, 0] + 1) * 0.5, (v[i, 1] + 1) * 0.5]
    for j in range(2):
        mn, mx = uv[:, j].min(), uv[:, j].max()
        if mx - mn > 1e-9:
            uv[:, j] = (uv[:, j] - mn) / (mx - mn)
    return uv


def uv_cylinder(mesh, axis=1):
    v = mesh.vertices
    ang = np.arctan2(v[:, 2] - v[:, 2].mean(), v[:, 0] - v[:, 0].mean())
    u = (ang / (2 * math.pi) + 0.5)
    ymin, ymax = v[:, axis].min(), v[:, axis].max()
    vv = (v[:, axis] - ymin) / max(ymax - ymin, 1e-9)
    return np.column_stack([u, vv])


def uv_sphere(mesh):
    v = mesh.vertices
    center = v.mean(axis=0)
    rel = v - center
    r = np.linalg.norm(rel, axis=1) + 1e-9
    u = np.arctan2(rel[:, 2], rel[:, 0]) / (2 * math.pi) + 0.5
    vv = np.arccos(np.clip(rel[:, 1] / r, -1, 1)) / math.pi
    return np.column_stack([u, vv])


def make_material(color_tex, normal_tex=None, metallic=0.9, roughness=0.35, alpha=1.0, emissive=None, mr_tex=None):
    img = Image.open(color_tex)
    nrm = Image.open(normal_tex) if normal_tex else None
    mr_img = Image.open(mr_tex) if mr_tex else None
    mat = PBRMaterial(
        baseColorTexture=img,
        normalTexture=nrm,
        metallicRoughnessTexture=mr_img,
        metallicFactor=metallic,
        roughnessFactor=roughness,
        alphaMode="BLEND" if alpha < 1.0 else "OPAQUE",
    )
    if emissive is not None:
        mat.emissiveFactor = emissive
    return mat


def unique_material(base, name, roughness=None):
    m = PBRMaterial()
    m._data = dict(base._data)
    m.name = name
    if roughness is not None:
        m.roughnessFactor = roughness
    return m


def apply_visual(mesh, mat, uv):
    mesh.visual = TextureVisuals(uv=uv, material=mat)
    return mesh


def box(size, center, material):
    m = trimesh.creation.box(extents=size)
    m.apply_translation(center)
    return apply_visual(m, material, uv_box(m))


def rounded_box(size, center, material, subdivisions=3, power=8.0):
    m = trimesh.creation.icosphere(radius=1.0, subdivisions=subdivisions)
    verts = m.vertices.copy()
    expo = 2.0 / power
    for i in range(3):
        verts[:, i] = np.sign(verts[:, i]) * (np.abs(verts[:, i]) ** expo)
    m.vertices = verts * (np.array(size) / 2.0)
    m.apply_translation(center)
    return apply_visual(m, material, uv_box(m))


def cylinder(radius, height, center, material, axis="y", sections=48):
    m = trimesh.creation.cylinder(radius=radius, height=height, sections=sections)
    if axis == "y":
        rot = trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0])
        m.apply_transform(rot)
    m.apply_translation(center)
    return apply_visual(m, material, uv_cylinder(m))


def sphere(radius, center, material, subdivisions=3):
    m = trimesh.creation.icosphere(radius=radius, subdivisions=subdivisions)
    m.apply_translation(center)
    return apply_visual(m, material, uv_sphere(m))


def curved_tube(points, radius, material, sections=16):
    pts = np.array(points, dtype=float)
    try:
        from trimesh.path.simplify import resample_spline
        path = resample_spline(pts, smooth=0.2, count=80)
    except Exception:
        path = pts
    circle = ShapelyPoint(0, 0).buffer(radius, resolution=sections)
    try:
        mesh = trimesh.creation.sweep_polygon(circle, path, cap=False)
    except Exception:
        # fallback to segmented cylinders
        meshes = []
        for a, b in zip(pts, pts[1:]):
            vec = b - a
            length = np.linalg.norm(vec)
            if length < 1e-6:
                continue
            tube = trimesh.creation.cylinder(radius=radius, height=length, sections=sections)
            zaxis = np.array([0, 0, 1])
            axis = vec / length
            rot_axis = np.cross(zaxis, axis)
            if np.linalg.norm(rot_axis) < 1e-9:
                rot_axis = np.array([1, 0, 0])
            angle = math.acos(np.clip(np.dot(zaxis, axis), -1, 1))
            T = trimesh.transformations.rotation_matrix(angle, rot_axis)
            tube.apply_transform(T)
            tube.apply_translation((a + b) / 2)
            meshes.append(apply_visual(tube, material, uv_cylinder(tube)))
        if not meshes:
            return None
        return trimesh.util.concatenate(meshes)
    mesh.apply_translation(np.array([0, 0, 0]))
    return apply_visual(mesh, material, uv_box(mesh))


# materials
steel_mat = make_material(os.path.join(TEX_DIR, "steel_color.png"),
                          os.path.join(TEX_DIR, "steel_normal.png"),
                          metallic=0.93, roughness=0.34)
leather_mat = make_material(os.path.join(TEX_DIR, "leather_color.png"),
                            os.path.join(TEX_DIR, "leather_normal.png"),
                            metallic=0.03, roughness=0.68,
                            mr_tex=os.path.join(TEX_DIR, "leather_mr.png"))
rubber_mat = make_material(os.path.join(TEX_DIR, "rubber_color.png"),
                          metallic=0.02, roughness=0.86)
glass_mat = make_material(os.path.join(TEX_DIR, "glass_color.png"),
                         metallic=0.0, roughness=0.05, alpha=0.30)
concrete_mat = make_material(os.path.join(TEX_DIR, "concrete_color.png"),
                            os.path.join(TEX_DIR, "concrete_normal.png"),
                            metallic=0.0, roughness=0.86)
label_mat = make_material(os.path.join(TEX_DIR, "label_color.png"),
                         metallic=0.0, roughness=0.55)
stencil_mat = make_material(os.path.join(TEX_DIR, "stencil_color.png"),
                           metallic=0.0, roughness=0.6)
stamp_mat = make_material(os.path.join(TEX_DIR, "stamp_color.png"),
                          metallic=0.0, roughness=0.6)
serum_mat = make_material(os.path.join(TEX_DIR, "serum_color.png"),
                          metallic=0.0, roughness=0.2, emissive=[0.0, 0.50, 0.38])

scene = trimesh.Scene()

# ---------- Floor base and castors ----------
base_w, base_h, base_d = 0.66, 0.055, 0.66
scene.add_geometry(rounded_box([base_w, base_h, base_d], [0, base_h / 2, 0], unique_material(steel_mat, "base_plate", roughness=0.35), subdivisions=2), node_name="base_plate")
scene.add_geometry(box([0.16, 0.001, 0.08], [0.18, base_h + 0.001, 0.20], stencil_mat), node_name="base_stencil")

castor_positions = [(-0.25, -0.25), (0.25, -0.25), (-0.25, 0.25), (0.25, 0.25), (0.0, 0.0)]
for i, (x, z) in enumerate(castor_positions):
    scene.add_geometry(box([0.06, 0.04, 0.07], [x, 0.02, z], steel_mat), node_name=f"castor_bracket_{i}")
    scene.add_geometry(cylinder(0.012, 0.05, [x, -0.005, z], steel_mat), node_name=f"castor_stem_{i}")
    w = trimesh.creation.cylinder(radius=0.028, height=0.022, sections=32)
    rot = trimesh.transformations.rotation_matrix(math.pi / 2, [0, 0, 1])
    w.apply_transform(rot)
    w.apply_translation([x, -0.045, z])
    w.visual = TextureVisuals(uv=uv_cylinder(w), material=rubber_mat)
    scene.add_geometry(w, node_name=f"castor_wheel_{i}")
    scene.add_geometry(sphere(0.006, [x, -0.045, z + 0.025], steel_mat), node_name=f"axle_cap_{i}")

# ---------- Hydraulic lift column ----------
col_r = 0.055
col_h = 0.24
scene.add_geometry(cylinder(col_r, col_h, [0, base_h + col_h / 2, 0], steel_mat), node_name="lift_column")
scene.add_geometry(cylinder(0.018, 0.12, [0, base_h + col_h + 0.06, 0], steel_mat), node_name="lift_rod")
for i in range(6):
    scene.add_geometry(cylinder(col_r + 0.008, 0.012, [0, base_h + 0.04 + i * 0.055, 0], rubber_mat), node_name=f"bellows_{i}")

# ---------- Seat cradle and frame ----------
cradle_y = base_h + col_h + 0.12
scene.add_geometry(rounded_box([0.48, 0.025, 0.48], [0, cradle_y, 0], steel_mat, subdivisions=2), node_name="seat_cradle")
for x in (-0.22, 0.22):
    scene.add_geometry(cylinder(0.016, 0.42, [x, cradle_y + 0.21, -0.05], steel_mat), node_name=f"side_rail_{x}")
    scene.add_geometry(box([0.05, 0.04, 0.04], [x, cradle_y + 0.08, -0.05], steel_mat), node_name=f"gusset_{x}")

# ---------- Padded seat ----------
seat_y = cradle_y + 0.10
scene.add_geometry(rounded_box([0.46, 0.11, 0.46], [0, seat_y, 0], unique_material(leather_mat, "seat_pad"), subdivisions=3), node_name="seat_pad")
for x in (-0.20, 0.20):
    scene.add_geometry(rounded_box([0.06, 0.09, 0.40], [x, seat_y + 0.01, 0], leather_mat, subdivisions=3), node_name=f"seat_bolster_{x}")
for yy in (seat_y - 0.03, seat_y - 0.01, seat_y + 0.01, seat_y + 0.03):
    scene.add_geometry(box([0.34, 0.002, 0.002], [0, yy, 0.20], leather_mat), node_name=f"seat_stitch_{yy}")

# ---------- Padded back ----------
back_y = seat_y + 0.42
scene.add_geometry(rounded_box([0.44, 0.72, 0.09], [0, back_y, -0.20], leather_mat, subdivisions=3), node_name="back_pad")
scene.add_geometry(rounded_box([0.28, 0.12, 0.08], [0, back_y + 0.34, -0.18], unique_material(leather_mat, "headrest", roughness=0.69), subdivisions=3), node_name="headrest")
# head clamp
for x in (-0.13, 0.13):
    scene.add_geometry(rounded_box([0.04, 0.10, 0.06], [x, back_y + 0.34, -0.14], leather_mat, subdivisions=3), node_name=f"head_clamp_pad_{x}")
    scene.add_geometry(box([0.015, 0.10, 0.02], [x, back_y + 0.34, -0.11], steel_mat), node_name=f"head_clamp_arm_{x}")
    scene.add_geometry(sphere(0.005, [x, back_y + 0.38, -0.14], steel_mat), node_name=f"head_clamp_bolt_{x}")
# top strap
scene.add_geometry(box([0.24, 0.025, 0.02], [0, back_y + 0.40, -0.16], leather_mat), node_name="head_strap")
scene.add_geometry(box([0.03, 0.02, 0.025], [0.10, back_y + 0.40, -0.16], steel_mat), node_name="head_strap_buckle")
for yy in (back_y - 0.30, back_y - 0.20, back_y - 0.10, back_y, back_y + 0.10, back_y + 0.20):
    scene.add_geometry(box([0.30, 0.002, 0.002], [0, yy, -0.155], leather_mat), node_name=f"back_stitch_{yy}")

# ---------- Armrests ----------
for x in (-0.25, 0.25):
    scene.add_geometry(rounded_box([0.07, 0.055, 0.34], [x, seat_y + 0.18, 0.05], leather_mat, subdivisions=3), node_name=f"arm_pad_{x}")
    scene.add_geometry(cylinder(0.014, 0.16, [x, seat_y + 0.08, 0.05], steel_mat), node_name=f"arm_support_{x}")
    cuff = trimesh.creation.cylinder(radius=0.045, height=0.08, sections=32)
    rot = trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0])
    cuff.apply_transform(rot)
    cuff.apply_translation([x, seat_y + 0.20, 0.24])
    cuff.visual = TextureVisuals(uv=uv_cylinder(cuff), material=leather_mat)
    scene.add_geometry(cuff, node_name=f"wrist_cuff_{x}")
    scene.add_geometry(box([0.09, 0.03, 0.03], [x, seat_y + 0.20, 0.24], steel_mat), node_name=f"wrist_clamp_{x}")
    scene.add_geometry(box([0.025, 0.022, 0.028], [x + 0.035, seat_y + 0.20, 0.24], steel_mat), node_name=f"wrist_buckle_{x}")
    for z in (0.22, 0.26):
        scene.add_geometry(sphere(0.004, [x + 0.04, seat_y + 0.20, z], steel_mat), node_name=f"wrist_rivet_{x}_{z}")

# ---------- Leg rests ----------
for x in (-0.12, 0.12):
    scene.add_geometry(cylinder(0.012, 0.30, [x, seat_y - 0.05, 0.28], steel_mat), node_name=f"legrest_tube_{x}")
    scene.add_geometry(sphere(0.014, [x, seat_y + 0.10, 0.28], steel_mat), node_name=f"legrest_hinge_{x}")
    scene.add_geometry(rounded_box([0.10, 0.04, 0.22], [x, seat_y - 0.12, 0.34], leather_mat, subdivisions=3), node_name=f"legrest_pad_{x}")
    acuff = trimesh.creation.cylinder(radius=0.04, height=0.07, sections=32)
    rot = trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0])
    acuff.apply_transform(rot)
    acuff.apply_translation([x, seat_y - 0.12, 0.38])
    acuff.visual = TextureVisuals(uv=uv_cylinder(acuff), material=leather_mat)
    scene.add_geometry(acuff, node_name=f"ankle_cuff_{x}")
    scene.add_geometry(box([0.08, 0.025, 0.025], [x, seat_y - 0.12, 0.38], steel_mat), node_name=f"ankle_clamp_{x}")
    scene.add_geometry(box([0.022, 0.020, 0.026], [x + 0.03, seat_y - 0.12, 0.38], steel_mat), node_name=f"ankle_buckle_{x}")

# ---------- Serum rig ----------
mount_y = back_y + 0.12
scene.add_geometry(box([0.12, 0.06, 0.06], [0, mount_y, -0.24], steel_mat), node_name="rig_mount")
post_h = 0.45
scene.add_geometry(cylinder(0.018, post_h, [0, mount_y + post_h / 2, -0.24], steel_mat), node_name="rig_post")
scene.add_geometry(sphere(0.026, [0, mount_y + post_h, -0.24], steel_mat), node_name="rig_joint_1")
arm_len = 0.42
arm = trimesh.creation.cylinder(radius=0.014, height=arm_len, sections=32)
rot = trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0])
arm.apply_transform(rot)
arm.apply_translation([arm_len / 2, mount_y + post_h, -0.24 + 0.05])
arm.visual = TextureVisuals(uv=uv_cylinder(arm), material=steel_mat)
scene.add_geometry(arm, node_name="rig_arm")
scene.add_geometry(sphere(0.022, [arm_len, mount_y + post_h, -0.19], steel_mat), node_name="rig_joint_2")
man_x = arm_len
man_y = mount_y + post_h - 0.02
man_z = -0.19
scene.add_geometry(rounded_box([0.16, 0.07, 0.08], [man_x, man_y, man_z], steel_mat, subdivisions=2), node_name="manifold")
for i in range(4):
    z = man_z - 0.03 + i * 0.02
    scene.add_geometry(box([0.03, 0.02, 0.018], [man_x + 0.06, man_y - 0.04, z], steel_mat), node_name=f"vial_clamp_{i}")

vial_positions = [
    (man_x + 0.02, man_y - 0.11, man_z - 0.03),
    (man_x + 0.02, man_y - 0.11, man_z - 0.01),
    (man_x + 0.02, man_y - 0.11, man_z + 0.01),
    (man_x + 0.02, man_y - 0.11, man_z + 0.03),
]
for i, (x, y, z) in enumerate(vial_positions):
    vial_mat = unique_material(glass_mat, f"vial_glass_{i}") if i == 0 else glass_mat
    scene.add_geometry(cylinder(0.016, 0.11, [x, y, z], vial_mat, sections=40), node_name=f"vial_glass_{i}")
    scene.add_geometry(cylinder(0.013, 0.08, [x, y - 0.01, z], serum_mat, sections=40), node_name=f"vial_liquid_{i}")
    scene.add_geometry(sphere(0.017, [x, y + 0.06, z], rubber_mat, subdivisions=3), node_name=f"vial_stopper_{i}")
    scene.add_geometry(box([0.028, 0.036, 0.001], [x + 0.017, y, z], label_mat), node_name=f"vial_label_{i}")
    drip = trimesh.creation.cylinder(radius=0.002, height=0.03, sections=12)
    drip.apply_translation([x, y - 0.07, z])
    drip.visual = TextureVisuals(uv=uv_cylinder(drip), material=serum_mat)
    scene.add_geometry(drip, node_name=f"drip_{i}")

for i, (x, y, z) in enumerate(vial_positions):
    target_x = 0.25 if i % 2 == 0 else -0.25
    start = [x, y - 0.05, z]
    mid1 = [(x + target_x) / 2, y - 0.12, (z + 0.24) / 2]
    mid2 = [target_x, seat_y + 0.24, 0.24]
    mid1[1] -= 0.10
    tube_mesh = curved_tube([start, mid1, mid2], 0.003, rubber_mat, sections=16)
    if tube_mesh is not None:
        scene.add_geometry(tube_mesh, node_name=f"serum_tube_{i}")

# ---------- Control panel ----------
panel_x = -0.30
panel_y = seat_y + 0.20
panel_z = 0.18
scene.add_geometry(rounded_box([0.18, 0.14, 0.05], [panel_x, panel_y, panel_z], unique_material(steel_mat, "control_panel", roughness=0.33), subdivisions=2), node_name="control_panel")
scene.add_geometry(box([0.10, 0.04, 0.002], [panel_x, panel_y + 0.02, panel_z + 0.026], rubber_mat), node_name="readout")
readout_glow = box([0.09, 0.03, 0.001], [panel_x, panel_y + 0.02, panel_z + 0.027], serum_mat)
scene.add_geometry(readout_glow, node_name="readout_glow")
for i in range(4):
    scene.add_geometry(cylinder(0.008, 0.012, [panel_x - 0.05 + i * 0.035, panel_y - 0.04, panel_z + 0.026], rubber_mat, sections=24), node_name=f"button_{i}")
for i in range(2):
    scene.add_geometry(box([0.012, 0.025, 0.012], [panel_x - 0.04 + i * 0.08, panel_y - 0.04, panel_z + 0.030], steel_mat), node_name=f"switch_{i}")
scene.add_geometry(cylinder(0.030, 0.012, [panel_x, panel_y + 0.04, panel_z + 0.026], glass_mat, sections=40), node_name="gauge_face")
needle = trimesh.creation.box(extents=[0.026, 0.002, 0.002])
needle.apply_translation([panel_x + 0.008, panel_y + 0.04, panel_z + 0.033])
needle.visual = TextureVisuals(uv=uv_box(needle), material=rubber_mat)
scene.add_geometry(needle, node_name="gauge_needle")
scene.add_geometry(cylinder(0.032, 0.004, [panel_x, panel_y + 0.04, panel_z + 0.024], steel_mat, sections=40), node_name="gauge_ring")
scene.add_geometry(box([0.12, 0.025, 0.001], [panel_x, panel_y - 0.06, panel_z + 0.026], label_mat), node_name="panel_label")
scene.add_geometry(box([0.08, 0.025, 0.001], [panel_x, panel_y + 0.055, panel_z + 0.026], stamp_mat), node_name="agency_stamp")

for x in (-0.16, 0.16):
    for yy in (seat_y + 0.10, seat_y + 0.30, seat_y + 0.50):
        scene.add_geometry(sphere(0.005, [x, yy, -0.20], steel_mat), node_name=f"back_bolt_{x}_{yy}")

floor_drip = trimesh.creation.cylinder(radius=0.004, height=0.002, sections=16)
floor_drip.apply_translation([0.18, 0.001, 0.12])
floor_drip.visual = TextureVisuals(uv=uv_cylinder(floor_drip), material=serum_mat)
scene.add_geometry(floor_drip, node_name="floor_drip")

def add_glass_transmission(glb_path):
    import struct, json
    data = open(glb_path, "rb").read()
    magic, version, length = struct.unpack("<III", data[:12])
    offset = 12
    c0len, c0type = struct.unpack("<II", data[offset:offset + 8]); offset += 8
    json_bytes = data[offset:offset + c0len]; offset += c0len
    c1len, c1type = struct.unpack("<II", data[offset:offset + 8]); offset += 8
    bin_bytes = data[offset:offset + c1len]
    jd = json.loads(json_bytes)
    mats = jd.get("materials", [])
    changed = False
    for m in mats:
        name = (m.get("name") or "").lower()
        if "glass" in name or m.get("alphaMode") == "BLEND":
            m.setdefault("extensions", {})
            m["extensions"]["KHR_materials_transmission"] = {"transmissionFactor": 0.92}
            m["extensions"]["KHR_materials_ior"] = {"ior": 1.5}
            m["extensions"]["KHR_materials_volume"] = {
                "thicknessFactor": 0.02,
                "attenuationColor": [0.9, 1.0, 0.95],
                "attenuationDistance": 0.5,
            }
            changed = True
    if changed:
        exts = set(jd.get("extensionsUsed", []))
        exts.update(["KHR_materials_transmission", "KHR_materials_ior", "KHR_materials_volume"])
        jd["extensionsUsed"] = sorted(exts)
        new_json = json.dumps(jd, separators=(",", ":")).encode("utf-8")
        pad = (4 - (len(new_json) % 4)) % 4
        new_json += b" " * pad
        with open(glb_path, "wb") as f:
            f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(new_json) + 8 + len(bin_bytes)))
            f.write(struct.pack("<II", len(new_json), 0x4E4F534A))
            f.write(new_json)
            f.write(struct.pack("<II", len(bin_bytes), 0x004E4942))
            f.write(bin_bytes)


out_path = os.path.join(MODEL_DIR, "p1-01-serum-chair.glb")
scene.export(out_path)
add_glass_transmission(out_path)
print("Exported", out_path, os.path.getsize(out_path))

tri_count = sum(len(g.faces) for g in scene.geometry.values())
print("Triangles:", tri_count)
print("Meshes:", len(scene.geometry))

meta = {
    "id": "P1-01",
    "name": "Agency serum injection chair and restraint rig",
    "part": "Part I",
    "priority": "Hero",
    "units": "meters",
    "origin": "center bottom (floor)",
    "up_axis": "Y",
    "size_m": [1.0, 1.5, 0.7],
    "triangles": int(tri_count),
    "textures": sorted(os.listdir(TEX_DIR)),
    "file": "assets/models/part-1/p1-01-serum-chair.glb",
    "version": "v3 detailed",
}
with open(os.path.join(MODEL_DIR, "p1-01-serum-chair.json"), "w") as f:
    json.dump(meta, f, indent=2)
print("Metadata written")
