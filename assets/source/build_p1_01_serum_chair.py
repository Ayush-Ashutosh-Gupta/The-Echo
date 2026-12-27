import os
import math
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import trimesh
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


def make_color_texture(base, noise_scale, variation, seed=1, scratches=False, rust=False, grime=False):
    n = perlin_noise(TEX_SIZE, noise_scale, seed)
    n = (n - n.min()) / (n.max() - n.min() + 1e-9)
    arr = np.zeros((TEX_SIZE, TEX_SIZE, 3), dtype=np.float32)
    for i in range(3):
        arr[:, :, i] = base[i] + (n - 0.5) * variation[i]
    if scratches:
        rng = np.random.default_rng(seed + 7)
        for _ in range(260):
            x0 = rng.integers(0, TEX_SIZE)
            y0 = rng.integers(0, TEX_SIZE)
            x1 = x0 + rng.integers(-120, 120)
            y1 = y0 + rng.integers(-120, 120)
            steps = 80
            for t in range(steps):
                x = int(x0 + (x1 - x0) * t / steps)
                y = int(y0 + (y1 - y0) * t / steps)
                if 0 <= x < TEX_SIZE and 0 <= y < TEX_SIZE:
                    arr[y, x] *= 0.45
                    if y + 1 < TEX_SIZE:
                        arr[y + 1, x] *= 0.65
    if rust:
        rn = perlin_noise(TEX_SIZE, 6, seed + 13)
        rn = (rn - rn.min()) / (rn.max() - rn.min() + 1e-9)
        mask = rn > 0.72
        rust_color = np.array([0.42, 0.20, 0.08], dtype=np.float32)
        for i in range(3):
            arr[:, :, i] = np.where(mask, rust_color[i] * (0.8 + 0.2 * n), arr[:, :, i])
    if grime:
        gn = perlin_noise(TEX_SIZE, 5, seed + 21)
        gn = (gn - gn.min()) / (gn.max() - gn.min() + 1e-9)
        mask = gn > 0.68
        grime_color = np.array([0.08, 0.07, 0.06], dtype=np.float32)
        for i in range(3):
            arr[:, :, i] = np.where(mask, grime_color[i], arr[:, :, i])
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
steel_color = make_color_texture([0.17, 0.19, 0.21], 10, [0.06, 0.06, 0.07], seed=1, scratches=True, rust=True, grime=True)
steel_height = perlin_noise(TEX_SIZE, 18, seed=2) * 0.5 + perlin_noise(TEX_SIZE, 40, seed=3) * 0.2
steel_normal = height_to_normal(steel_height, strength=6.0)
save_image("steel_color.png", steel_color)
save_image("steel_normal.png", steel_normal)

leather_color = make_color_texture([0.20, 0.13, 0.08], 14, [0.05, 0.04, 0.03], seed=4, scratches=True, grime=True)
leather_height = perlin_noise(TEX_SIZE, 24, seed=5) * 0.6 + perlin_noise(TEX_SIZE, 60, seed=6) * 0.15
leather_normal = height_to_normal(leather_height, strength=8.0)
save_image("leather_color.png", leather_color)
save_image("leather_normal.png", leather_normal)

rubber_color = make_color_texture([0.05, 0.05, 0.06], 20, [0.02, 0.02, 0.02], seed=7, grime=True)
save_image("rubber_color.png", rubber_color)

glass_color = make_color_texture([0.72, 0.92, 0.88], 6, [0.03, 0.04, 0.03], seed=8)
save_image("glass_color.png", glass_color)

concrete_color = make_color_texture([0.28, 0.28, 0.26], 7, [0.08, 0.08, 0.07], seed=9, scratches=True, grime=True)
concrete_height = perlin_noise(TEX_SIZE, 9, seed=10) * 0.7 + perlin_noise(TEX_SIZE, 30, seed=11) * 0.25
concrete_normal = height_to_normal(concrete_height, strength=5.0)
save_image("concrete_color.png", concrete_color)
save_image("concrete_normal.png", concrete_normal)

# label texture with text
label_img = Image.new("RGB", (512, 256), (232, 228, 220))
draw = ImageDraw.Draw(label_img)
draw.rectangle([8, 8, 504, 248], outline=(150, 40, 40), width=4)
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
    font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
except Exception:
    font = ImageFont.load_default()
    font_small = ImageFont.load_default()
draw.text((28, 30), "SERUM", fill=(30, 30, 30), font=font)
draw.text((28, 72), "ECHO-118", fill=(30, 30, 30), font=font_small)
draw.text((28, 100), "EXPERIMENTAL", fill=(150, 40, 40), font=font_small)
draw.text((28, 130), "AGENCY LAB", fill=(30, 30, 30), font=font_small)
draw.text((28, 160), "DO NOT REMOVE", fill=(150, 40, 40), font=font_small)
label_img.save(os.path.join(TEX_DIR, "label_color.png"), optimize=True)

serum_color = np.zeros((128, 128, 3), dtype=np.uint8)
serum_color[:, :] = [0, 200, 155]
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


def make_material(color_tex, normal_tex=None, metallic=0.9, roughness=0.35, alpha=1.0, emissive=None):
    img = Image.open(color_tex)
    nrm = Image.open(normal_tex) if normal_tex else None
    mat = PBRMaterial(
        baseColorTexture=img,
        normalTexture=nrm,
        metallicFactor=metallic,
        roughnessFactor=roughness,
        alphaMode="BLEND" if alpha < 1.0 else "OPAQUE",
    )
    if emissive is not None:
        mat.emissiveFactor = emissive
    return mat


def apply_visual(mesh, mat, uv):
    mesh.visual = TextureVisuals(uv=uv, material=mat)
    return mesh


def box(size, center, material, uv_mode="box"):
    m = trimesh.creation.box(extents=size)
    m.apply_translation(center)
    return apply_visual(m, material, uv_box(m))


def cylinder(radius, height, center, material, axis="y"):
    m = trimesh.creation.cylinder(radius=radius, height=height, sections=48)
    if axis == "y":
        rot = trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0])
        m.apply_transform(rot)
    m.apply_translation(center)
    return apply_visual(m, material, uv_cylinder(m))


def sphere(radius, center, material):
    m = trimesh.creation.icosphere(radius=radius, subdivisions=4)
    m.apply_translation(center)
    return apply_visual(m, material, uv_sphere(m))


def curved_tube(points, radius, material):
    # points: list of 3D points
    pts = [np.array(p, dtype=float) for p in points]
    meshes = []
    for a, b in zip(pts, pts[1:]):
        vec = b - a
        length = np.linalg.norm(vec)
        if length < 1e-6:
            continue
        tube = trimesh.creation.cylinder(radius=radius, height=length, sections=12)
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


# materials
steel_mat = make_material(os.path.join(TEX_DIR, "steel_color.png"),
                          os.path.join(TEX_DIR, "steel_normal.png"),
                          metallic=0.92, roughness=0.34)
leather_mat = make_material(os.path.join(TEX_DIR, "leather_color.png"),
                            os.path.join(TEX_DIR, "leather_normal.png"),
                            metallic=0.02, roughness=0.70)
rubber_mat = make_material(os.path.join(TEX_DIR, "rubber_color.png"),
                          metallic=0.02, roughness=0.88)
glass_mat = make_material(os.path.join(TEX_DIR, "glass_color.png"),
                         metallic=0.0, roughness=0.05, alpha=0.32)
concrete_mat = make_material(os.path.join(TEX_DIR, "concrete_color.png"),
                            os.path.join(TEX_DIR, "concrete_normal.png"),
                            metallic=0.0, roughness=0.86)
label_mat = make_material(os.path.join(TEX_DIR, "label_color.png"),
                         metallic=0.0, roughness=0.55)
serum_mat = make_material(os.path.join(TEX_DIR, "serum_color.png"),
                          metallic=0.0, roughness=0.2, emissive=[0.0, 0.55, 0.42])

scene = trimesh.Scene()

# Floor plate
scene.add_geometry(box([0.72, 0.025, 0.72], [0, 0.0125, 0], concrete_mat), node_name="floor_plate")

# Chair legs
for x in (-0.18, 0.18):
    for z in (-0.18, 0.18):
        scene.add_geometry(cylinder(0.014, 0.44, [x, 0.22, z], steel_mat), node_name=f"leg_{x}_{z}")
        # bolts at top
        scene.add_geometry(sphere(0.006, [x, 0.44, z], steel_mat), node_name=f"bolt_{x}_{z}")

# Seat frame
scene.add_geometry(box([0.44, 0.03, 0.44], [0, 0.45, 0], steel_mat), node_name="seat_frame")
# Leather seat
scene.add_geometry(box([0.38, 0.035, 0.38], [0, 0.485, 0], leather_mat), node_name="seat_pad")

# Back posts
for x in (-0.16, 0.16):
    scene.add_geometry(cylinder(0.012, 0.78, [x, 0.83, -0.18], steel_mat), node_name=f"back_post_{x}")
# Back frame top
scene.add_geometry(box([0.36, 0.025, 0.03], [0, 1.20, -0.18], steel_mat), node_name="back_top")
# Leather back
scene.add_geometry(box([0.34, 0.64, 0.04], [0, 0.88, -0.16], leather_mat), node_name="back_pad")
# stitching lines (thin boxes)
for yy in (0.62, 0.72, 0.82, 0.92, 1.02, 1.12):
    scene.add_geometry(box([0.30, 0.003, 0.002], [0, yy, -0.138], leather_mat), node_name=f"stitch_{yy}")

# Armrests
for x in (-0.24, 0.24):
    scene.add_geometry(box([0.04, 0.03, 0.36], [x, 0.72, 0.02], steel_mat), node_name=f"armrest_{x}")
    scene.add_geometry(cylinder(0.01, 0.26, [x, 0.58, -0.12], steel_mat), node_name=f"arm_support_{x}")
    # clamps
    scene.add_geometry(box([0.05, 0.02, 0.06], [x, 0.70, 0.16], steel_mat), node_name=f"clamp_{x}")

# Restraint straps
for x in (-0.24, 0.24):
    scene.add_geometry(box([0.12, 0.015, 0.02], [x, 0.70, 0.16], leather_mat), node_name=f"wrist_strap_{x}")
    # buckle
    scene.add_geometry(box([0.02, 0.018, 0.025], [x + 0.05, 0.70, 0.16], steel_mat), node_name=f"wrist_buckle_{x}")
scene.add_geometry(box([0.30, 0.02, 0.02], [0, 0.62, 0.18], leather_mat), node_name="chest_strap")
scene.add_geometry(box([0.02, 0.022, 0.025], [0.13, 0.62, 0.18], steel_mat), node_name="chest_buckle")
for x in (-0.12, 0.12):
    scene.add_geometry(box([0.08, 0.015, 0.02], [x, 0.06, 0.16], leather_mat), node_name=f"ankle_strap_{x}")
    scene.add_geometry(box([0.018, 0.018, 0.025], [x + 0.03, 0.06, 0.16], steel_mat), node_name=f"ankle_buckle_{x}")

# IV stand
stand_x = 0.46
scene.add_geometry(cylinder(0.012, 1.55, [stand_x, 0.775, 0], steel_mat), node_name="iv_pole")
scene.add_geometry(box([0.36, 0.02, 0.36], [stand_x, 0.01, 0], steel_mat), node_name="iv_base")
scene.add_geometry(box([0.26, 0.015, 0.015], [stand_x, 1.50, 0], steel_mat), node_name="iv_crossbar")
for z in (-0.10, 0.0, 0.10):
    scene.add_geometry(cylinder(0.004, 0.05, [stand_x - 0.10, 1.47, z], steel_mat), node_name=f"hook_{z}")

# Vials
vial_positions = [(stand_x - 0.10, 1.30, -0.10), (stand_x, 1.28, 0.0), (stand_x + 0.10, 1.32, 0.10)]
for i, (x, y, z) in enumerate(vial_positions):
    scene.add_geometry(cylinder(0.018, 0.12, [x, y, z], glass_mat), node_name=f"vial_glass_{i}")
    scene.add_geometry(cylinder(0.015, 0.09, [x, y - 0.012, z], serum_mat), node_name=f"vial_liquid_{i}")
    scene.add_geometry(sphere(0.019, [x, y + 0.072, z], rubber_mat), node_name=f"vial_stopper_{i}")
    # label curved-ish (small box)
    scene.add_geometry(box([0.03, 0.04, 0.001], [x + 0.019, y, z], label_mat), node_name=f"vial_label_{i}")

# Injector manifold
man_x = 0.30
scene.add_geometry(box([0.10, 0.08, 0.06], [man_x, 0.55, 0.18], steel_mat), node_name="injector_block")
for z in (-0.02, 0.02):
    scene.add_geometry(cylinder(0.003, 0.06, [man_x, 0.50, 0.22 + z], steel_mat), node_name=f"needle_{z}")
# curved tubes
for (x, y, z) in vial_positions:
    start = [x, y - 0.06, z]
    mid1 = [ (x + man_x)/2, y - 0.02, (z + 0.18)/2 ]
    end = [man_x, 0.58, 0.18]
    # sag
    mid1[1] -= 0.08
    tube_mesh = curved_tube([start, mid1, end], 0.0035, rubber_mat)
    if tube_mesh is not None:
        scene.add_geometry(tube_mesh, node_name=f"tube_{x}_{z}")

# Control panel
scene.add_geometry(box([0.16, 0.12, 0.04], [-0.32, 0.62, 0.18], steel_mat), node_name="control_panel")
for z in (-0.04, 0.0, 0.04):
    scene.add_geometry(cylinder(0.012, 0.02, [-0.32, 0.66, 0.20 + z], rubber_mat), node_name=f"knob_{z}")
scene.add_geometry(cylinder(0.025, 0.01, [-0.32, 0.60, 0.20], glass_mat), node_name="gauge")

# Agency stamp on back pad (small flat box)
scene.add_geometry(box([0.12, 0.001, 0.06], [0, 1.05, -0.138], label_mat), node_name="agency_stamp")

out_path = os.path.join(MODEL_DIR, "p1-01-serum-chair.glb")
scene.export(out_path)
print("Exported", out_path, os.path.getsize(out_path))

meta = {
    "id": "P1-01",
    "name": "Agency serum injection chair and restraint rig",
    "part": "Part I",
    "priority": "Hero",
    "units": "meters",
    "origin": "center bottom (floor)",
    "up_axis": "Y",
    "textures": sorted(os.listdir(TEX_DIR)),
    "file": "assets/models/part-1/p1-01-serum-chair.glb",
    "version": "v2 enhanced",
}
with open(os.path.join(MODEL_DIR, "p1-01-serum-chair.json"), "w") as f:
    json.dump(meta, f, indent=2)
print("Metadata written")
