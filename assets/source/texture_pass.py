import bpy, os, math, sys
import numpy as np
from mathutils import Vector

def _smooth(a, passes=2):
    a = a.copy()
    for _ in range(passes):
        a = (a + np.roll(a,1,0)+np.roll(a,-1,0)+np.roll(a,1,1)+np.roll(a,-1,1))/5.0
    return a

def _rng(seed):
    return np.random.default_rng(seed)

def _height_to_normal(h):
    gy, gx = np.gradient(h)
    nx = -gx
    ny = -gy
    nz = np.ones_like(h)
    nrm = np.sqrt(nx*nx+ny*ny+nz*nz)
    nx/=nrm; ny/=nrm; nz/=nrm
    out = np.stack([(nx*0.5+0.5),(ny*0.5+0.5),(nz*0.5+0.5)], axis=2).astype(np.float32)
    return out

def _noise_base(size, color, variation=0.06, seed=1):
    r = _rng(seed)
    n = r.random((size,size)).astype(np.float32)
    n = _smooth(n, 3)
    n = (n - n.mean())*1.4 + 0.5
    n = np.clip(n, 0, 1)
    base = np.ones((size,size,3), dtype=np.float32)
    for c in range(3):
        base[:,:,c] = color[c] + (n-0.5)*variation*2
    return np.clip(base,0,1).astype(np.float32), n

def _circle_mask(size, cx, cy, r, soft=2.0):
    yy, xx = np.mgrid[0:size, 0:size]
    d = np.sqrt((xx-cx)**2 + (yy-cy)**2)
    return np.clip((r + soft - d) / soft, 0.0, 1.0).astype(np.float32)

def gen_textures(mat_name, size, base_color=None):
    name = mat_name.lower()
    if 'concrete' in name:
        if 'dark' in name:
            base_color = (0.18, 0.18, 0.18)
        else:
            base_color = (0.30, 0.30, 0.30)
        base, h = _noise_base(size, base_color, 0.10, 1)
        yy = np.arange(size)[:,None]
        lines = ((yy % max(1, size//6)) < 2).astype(np.float32)
        base -= lines[:,:,None]*0.05
        h = h + lines*0.06
        xx = np.arange(size)[None,:]
        seams = ((xx % max(1, size//4)) < 1).astype(np.float32)
        base -= seams[:,:,None]*0.03
        h = h + seams*0.04
        holes = np.zeros((size,size), dtype=np.float32)
        for gy in range(size//8, size, size//8):
            for gx in range(size//8, size, size//8):
                holes = np.maximum(holes, _circle_mask(size, gx, gy, size//48, 1.5))
        base = base*(1-holes[:,:,None]*0.35) + 0.10*holes[:,:,None]
        h = h + holes*0.12
        r = _rng(2)
        damp = _smooth(r.random((size,size)).astype(np.float32), 4)
        damp_mask = (damp > 0.68).astype(np.float32)
        base = base*(1-damp_mask[:,:,None]*0.18) + 0.12*damp_mask[:,:,None]
        h = h + damp_mask*0.05
        r2 = _rng(5)
        rust = _smooth(r2.random((size,size)).astype(np.float32), 5)
        rust_mask = (rust > 0.78).astype(np.float32)
        rust_color = np.array([0.20, 0.08, 0.04], dtype=np.float32)
        base = base*(1-rust_mask[:,:,None]*0.7) + rust_color[None,None,:]*rust_mask[:,:,None]*0.7
        h = h + rust_mask*0.09
        rough = np.clip(0.82 + (h-0.5)*0.25 + rust_mask*0.12 + damp_mask*0.08, 0.05, 1.0).astype(np.float32)
        normal = _height_to_normal(h)
        return base, normal, rough[:,:,None]
    if 'steel' in name:
        if 'dark' in name:
            base_color = (0.045, 0.045, 0.05)
            rough_val = 0.45
        elif 'painted' in name:
            base_color = (0.12, 0.13, 0.15)
            rough_val = 0.35
        elif 'weld' in name:
            base_color = (0.20, 0.20, 0.20)
            rough_val = 0.50
        else:
            base_color = (0.35, 0.35, 0.35)
            rough_val = 0.35
        base, h = _noise_base(size, base_color, 0.04, 3)
        xx = np.arange(size)[None,:]
        streak = _smooth((np.sin(xx/size*np.pi* (size//16))*0.5+0.5).astype(np.float32), 1)
        base = base*(0.88 + streak[:,:,None]*0.24)
        h = h + streak*0.04
        if 'weld' in name:
            beads = ((np.arange(size)[:,None] % max(1, size//10)) < 2).astype(np.float32)
            beads = _smooth(beads, 1)
            base = base*(0.85 + beads[:,:,None]*0.25)
            h = h + beads*0.12
        rivets = np.zeros((size,size), dtype=np.float32)
        for ry in range(size//8, size, size//8):
            for rx in range(size//8, size, size//6):
                rivets = np.maximum(rivets, _circle_mask(size, rx, ry, size//64, 1.0))
        base = base*(1-rivets[:,:,None]*0.4) + 0.08*rivets[:,:,None]
        h = h + rivets*0.10
        r = _rng(4)
        rust = _smooth(r.random((size,size)).astype(np.float32), 4)
        rust_mask = (rust > 0.86).astype(np.float32)
        rust_color = np.array([0.18, 0.07, 0.03], dtype=np.float32)
        base = base*(1-rust_mask[:,:,None]*0.65) + rust_color[None,None,:]*rust_mask[:,:,None]*0.65
        h = h + rust_mask*0.06
        if 'painted' in name:
            chip = _smooth(_rng(7).random((size,size)).astype(np.float32), 2)
            chip_mask = (chip > 0.93).astype(np.float32)
            base = base*(1-chip_mask[:,:,None]*0.8) + 0.03*chip_mask[:,:,None]
            h = h + chip_mask*0.15
        rough = np.clip(rough_val + (h-0.5)*0.16 + rust_mask*0.22 + rivets*0.08, 0.05, 1.0).astype(np.float32)
        normal = _height_to_normal(h)
        return base, normal, rough[:,:,None]
    if 'rust' in name:
        base, h = _noise_base(size, (0.22, 0.10, 0.05), 0.12, 11)
        runs = _smooth(_rng(12).random((size,size)).astype(np.float32), 5)
        run_mask = (runs > 0.72).astype(np.float32)
        base = base*(1-run_mask[:,:,None]*0.3) + np.array([0.08,0.03,0.015])[None,None,:]*run_mask[:,:,None]*0.3
        h = h + run_mask*0.1
        rough = np.clip(0.92 + (h-0.5)*0.1, 0.05, 1.0).astype(np.float32)
        normal = _height_to_normal(h)
        return base, normal, rough[:,:,None]
    if 'rubber' in name:
        base, h = _noise_base(size, (0.02, 0.02, 0.02), 0.03, 5)
        grain = _smooth(_rng(8).random((size,size)).astype(np.float32), 1)
        base = base*(0.95 + grain[:,:,None]*0.10)
        rough = np.clip(0.92 + (h-0.5)*0.05, 0.05, 1.0).astype(np.float32)
        normal = _height_to_normal(h*0.25)
        return base, normal, rough[:,:,None]
    if 'glass' in name:
        base = np.ones((size,size,3), dtype=np.float32)
        base[:,:,0]=0.55; base[:,:,1]=0.62; base[:,:,2]=0.58
        base += (_rng(6).random((size,size,3)).astype(np.float32)-0.5)*0.03
        base = np.clip(base, 0, 1)
        wobble = _smooth(_rng(9).random((size,size)).astype(np.float32), 2)
        h = (wobble-0.5)*0.02
        rough = np.full((size,size), 0.12, dtype=np.float32)
        normal = _height_to_normal(h)
        return base, normal, rough[:,:,None]
    if ('glow' in name or 'emissive' in name or 'readout' in name or 'rift' in name or
        'lamp' in name or 'teal' in name or 'light' in name):
        if 'teal' in name or 'readout' in name or 'rift' in name:
            base_color = (0.02, 0.12, 0.11)
        elif 'lamp' in name or 'light' in name:
            base_color = (0.85, 0.86, 0.80)
        else:
            base_color = (0.82, 0.84, 0.78)
        base, h = _noise_base(size, base_color, 0.03, 13)
        rough = np.full((size,size), 0.30, dtype=np.float32)
        normal = _height_to_normal(np.zeros((size,size), dtype=np.float32))
        return base, normal, rough[:,:,None]
    if ('paper' in name or 'manila' in name or 'dial' in name or 'gauge' in name or 'sheet' in name):
        if 'manila' in name:
            paper_color = (0.72, 0.64, 0.40)
        else:
            paper_color = (0.86, 0.86, 0.84)
        base, h = _noise_base(size, paper_color, 0.03, 7)
        yy = np.arange(size)[:,None]
        rule = ((yy % max(1, size//16)) < 1).astype(np.float32)
        base = base*(1-rule[:,:,None]*0.18) + 0.15*rule[:,:,None]
        h = h + rule*0.02
        fiber = _smooth(_rng(14).random((size,size)).astype(np.float32), 2)
        base = base*(0.97 + fiber[:,:,None]*0.06)
        rough = np.full((size,size), 0.78, dtype=np.float32)
        normal = _height_to_normal(h*0.15)
        return base, normal, rough[:,:,None]
    if ('matte' in name or 'grey' in name or 'gray' in name or 'black' in name):
        if 'grey' in name or 'gray' in name:
            base_color = (0.22, 0.22, 0.22)
        else:
            base_color = (0.05, 0.05, 0.05)
        base, h = _noise_base(size, base_color, 0.05, 15)
        chip = _smooth(_rng(16).random((size,size)).astype(np.float32), 2)
        chip_mask = (chip > 0.94).astype(np.float32)
        base = base*(1-chip_mask[:,:,None]*0.5) + 0.02*chip_mask[:,:,None]
        h = h + chip_mask*0.12
        rough = np.clip(0.6 + (h-0.5)*0.2, 0.05, 1.0).astype(np.float32)
        normal = _height_to_normal(h*0.8)
        return base, normal, rough[:,:,None]
    lname = mat_name.lower()
    if ('fabric' in lname or 'cloth' in lname or 'coat' in lname or 'shirt' in lname or 'trouser' in lname or 'jacket' in lname or 'canvas' in lname):
        bc = base_color if base_color is not None else (0.12, 0.12, 0.14)
        base, h = _noise_base(size, bc, 0.06, 21)
        weave_h = ((np.arange(size)[:,None] % max(1, size//24)) < 1).astype(np.float32)
        weave_v = ((np.arange(size)[None,:] % max(1, size//24)) < 1).astype(np.float32)
        weave = _smooth(np.maximum(weave_h, weave_v), 1)
        base = base*(0.90 + weave[:,:,None]*0.18)
        h = h + weave*0.05
        rough = np.clip(0.78 + (h-0.5)*0.12, 0.05, 1.0).astype(np.float32)
        normal = _height_to_normal(h)
        return base, normal, rough[:,:,None]
    if ('leather' in lname or 'boot' in lname or 'belt' in lname):
        bc = base_color if base_color is not None else (0.08, 0.05, 0.04)
        base, h = _noise_base(size, bc, 0.05, 22)
        pores = _smooth(_rng(23).random((size,size)).astype(np.float32), 1)
        pore_mask = (pores > 0.82).astype(np.float32)
        base = base*(1-pore_mask[:,:,None]*0.25) + (np.array(bc)*0.6)[None,None,:]*pore_mask[:,:,None]*0.25
        h = h + pore_mask*0.06
        crease = _smooth(_rng(24).random((size,size)).astype(np.float32), 3)
        crease_mask = (crease > 0.76).astype(np.float32)
        base = base*(1-crease_mask[:,:,None]*0.18)
        h = h + crease_mask*0.10
        rough = np.clip(0.62 + (h-0.5)*0.18 + pore_mask*0.12, 0.05, 1.0).astype(np.float32)
        normal = _height_to_normal(h)
        return base, normal, rough[:,:,None]
    if ('skin' in lname or 'face' in lname or 'flesh' in lname):
        bc = base_color if base_color is not None else (0.72, 0.58, 0.48)
        base, h = _noise_base(size, bc, 0.04, 25)
        pores = _smooth(_rng(26).random((size,size)).astype(np.float32), 1)
        pore_mask = (pores > 0.88).astype(np.float32)
        base = base*(1-pore_mask[:,:,None]*0.12)
        h = h + pore_mask*0.03
        rough = np.clip(0.52 + (h-0.5)*0.10, 0.05, 1.0).astype(np.float32)
        normal = _height_to_normal(h*0.6)
        return base, normal, rough[:,:,None]
    if ('hair' in lname):
        bc = base_color if base_color is not None else (0.05, 0.04, 0.03)
        base, h = _noise_base(size, bc, 0.05, 27)
        strands = _smooth((np.sin(np.arange(size)[None,:]/size*np.pi* (size//8))*0.5+0.5).astype(np.float32), 1)
        base = base*(0.82 + strands[:,:,None]*0.28)
        h = h + strands*0.06
        rough = np.clip(0.72 + (h-0.5)*0.12, 0.05, 1.0).astype(np.float32)
        normal = _height_to_normal(h)
        return base, normal, rough[:,:,None]
    base, h = _noise_base(size, (0.5, 0.5, 0.5), 0.05, 9)
    rough = np.clip(0.5 + (h-0.5)*0.2, 0.05, 1.0).astype(np.float32)
    normal = _height_to_normal(h)
    return base, normal, rough[:,:,None]

SKIP_MATS = set()

def _delete_rust():
    for o in list(bpy.context.scene.objects):
        if o.type == 'MESH':
            nl = o.name.lower()
            if ('rust' in nl) or ('stain' in nl) or ('threshold' in nl):
                bpy.data.objects.remove(o, do_unlink=True)

def _unwrap_all():
    for o in bpy.context.scene.objects:
        if o.type != 'MESH':
            continue
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02, scale_to_bounds=True)
        bpy.ops.uv.pack_islands(margin=0.02)
        bpy.ops.object.mode_set(mode='OBJECT')
        o.select_set(False)

def _make_hdri():
    size = 512
    img = np.zeros((size, size*2, 3), dtype=np.float32)
    for y in range(size):
        t = y/size
        img[y,:,0] = 0.05 + 0.15*t
        img[y,:,1] = 0.05 + 0.15*t
        img[y,:,2] = 0.08 + 0.20*t
    img[:, size//4:size//4+40, :] = 0.6
    img[:, 3*size//4:3*size//4+40, :] = 0.6
    arr = img.reshape(-1,3)
    bpy_img = bpy.data.images.new('hdri_room', width=size*2, height=size, alpha=False)
    bpy_img.pixels[:] = np.concatenate([arr, np.ones((arr.shape[0],1),dtype=np.float32)],axis=1).flatten().tolist()
    bpy_img.filepath_raw = os.path.join('/workspace/chats/7ab27009a0dd02626c096515', 'assets', 'textures', 'part-1', 'hdri_room.png')
    os.makedirs(os.path.dirname(bpy_img.filepath_raw), exist_ok=True)
    bpy_img.file_format = 'PNG'
    bpy_img.save()
    try: bpy_img.pack()
    except: pass
    return bpy_img

def _setup_world():
    world = bpy.context.scene.world
    world.use_nodes = True
    nt = world.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    tex = nt.nodes.new('ShaderNodeTexEnvironment')
    img = _make_hdri()
    tex.image = img
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = 0.25
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(tex.outputs['Color'], bg.inputs['Color'])
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

def _setup_lights():
    if bpy.data.objects.get('key') is None:
        bpy.ops.object.light_add(type='AREA', location=(2,2,3))
        key = bpy.context.active_object; key.name='key'
    key = bpy.data.objects.get('key')
    if key is not None:
        key.data.energy = 800
        key.data.size = 2.0
    if bpy.data.objects.get('fill') is None:
        bpy.ops.object.light_add(type='AREA', location=(-2,-1,2))
        fill = bpy.context.active_object; fill.name='fill'
    fill = bpy.data.objects.get('fill')
    if fill is not None:
        fill.data.energy = 300
        fill.data.size = 3.0

def apply_textures(hero_materials=None, rust_delete=True, detail_target=None, detail_out=None):
    hero_materials = hero_materials or set()
    ROOT = "/workspace/chats/7ab27009a0dd02626c096515"
    TEXDIR = os.path.join(ROOT, 'assets', 'textures', 'part-1')
    os.makedirs(TEXDIR, exist_ok=True)
    if rust_delete:
        _delete_rust()
    _unwrap_all()
    for mat in list(bpy.data.materials):
        if mat.name in SKIP_MATS:
            continue
        if not mat.use_nodes:
            continue
        nt0 = mat.node_tree
        nodes0 = list(nt0.nodes)
        bsdf = nt0.nodes.get('Principled BSDF')
        base_color = (0.5,0.5,0.5)
        roughness = 0.5
        metallic = 0.0
        emission = None
        estrength = 0.0
        alpha = 1.0
        transmission = 0.0
        if bsdf:
            base_color = tuple(bsdf.inputs['Base Color'].default_value[:3])
            roughness = bsdf.inputs['Roughness'].default_value
            metallic = bsdf.inputs['Metallic'].default_value
            try:
                alpha = bsdf.inputs['Alpha'].default_value
                transmission = bsdf.inputs['Transmission Weight'].default_value
            except Exception:
                pass
            try:
                ec = bsdf.inputs['Emission Color'].default_value
                es = bsdf.inputs['Emission Strength'].default_value
                if es and es > 0:
                    emission = (ec[0], ec[1], ec[2])
                    estrength = es
            except Exception:
                pass
        for en in nodes0:
            if en.type == 'EMISSION':
                try:
                    ec = en.inputs['Color'].default_value
                    es = en.inputs['Strength'].default_value
                    emission = (ec[0], ec[1], ec[2])
                    estrength = es if es else estrength
                except Exception:
                    pass
        for dn in nodes0:
            if dn.type == 'BSDF_DIFFUSE':
                try:
                    roughness = dn.inputs['Roughness'].default_value
                except Exception:
                    pass
        existing_tex_nodes = [n for n in nodes0 if n.type == 'TEX_IMAGE' and getattr(n, 'image', None)]
        existing_img = existing_tex_nodes[0].image if existing_tex_nodes else None
        lname = mat.name.lower()
        if emission is None:
            if 'teal' in lname or 'readout' in lname or 'rift' in lname:
                emission = (0.2, 0.9, 0.85)
                estrength = 2.0
            elif 'lamp' in lname or 'glow' in lname or 'light' in lname:
                emission = base_color
                estrength = 2.0 if estrength == 0 else estrength
        gen_size = 2048 if mat.name in hero_materials else 1024
        if existing_img is not None:
            w, h = existing_img.size[0], existing_img.size[1]
            if 'gauge' in lname:
                _, normal, rough = gen_textures('dial_paper', max(w, h), base_color=base_color)
                if normal.shape[0] != h or normal.shape[1] != w:
                    normal = np.resize(normal, (h, w, 3)).astype(np.float32)
                if rough.shape[0] != h or rough.shape[1] != w:
                    rough = np.resize(rough, (h, w, 1)).astype(np.float32)
            elif 'readout' in lname:
                normal = np.full((h, w, 3), (0.5, 0.5, 1.0), dtype=np.float32)
                rough = np.full((h, w, 1), 0.45, dtype=np.float32)
            else:
                _, normal, rough = gen_textures(mat.name, max(w, h), base_color=base_color)
                if normal.shape[0] != h or normal.shape[1] != w:
                    normal = np.resize(normal, (h, w, 3)).astype(np.float32)
                if rough.shape[0] != h or rough.shape[1] != w:
                    rough = np.resize(rough, (h, w, 1)).astype(np.float32)
            base_img = existing_img
        else:
            base, normal, rough = gen_textures(mat.name, gen_size, base_color=base_color)
            size = gen_size
            base_path = os.path.join(TEXDIR, f"{mat.name}_base.png")
            img_base = bpy.data.images.new(f"{mat.name}_base", width=size, height=size, alpha=False)
            img_base.pixels[:] = np.concatenate([base.reshape(-1,3), np.ones((size*size,1),dtype=np.float32)],axis=1).flatten().tolist()
            img_base.filepath_raw = base_path
            img_base.file_format = 'PNG'
            img_base.save()
            try: img_base.pack()
            except: pass
            base_img = img_base
        if existing_img is not None:
            w, h = existing_img.size[0], existing_img.size[1]
            nsize_w, nsize_h = w, h
        else:
            nsize_w = nsize_h = gen_size
        normal_path = os.path.join(TEXDIR, f"{mat.name}_normal.png")
        rough_path = os.path.join(TEXDIR, f"{mat.name}_roughness.png")
        img_normal = bpy.data.images.new(f"{mat.name}_normal", width=nsize_w, height=nsize_h, alpha=False)
        img_normal.pixels[:] = np.concatenate([normal.reshape(-1,3), np.ones((nsize_w*nsize_h,1),dtype=np.float32)],axis=1).flatten().tolist()
        img_normal.filepath_raw = normal_path
        img_normal.file_format = 'PNG'
        img_normal.save()
        try: img_normal.pack()
        except: pass
        r_arr = rough.reshape(nsize_h, nsize_w)
        r_rgb = np.stack([r_arr, r_arr, r_arr], axis=2).astype(np.float32)
        img_rough = bpy.data.images.new(f"{mat.name}_roughness", width=nsize_w, height=nsize_h, alpha=False)
        img_rough.pixels[:] = np.concatenate([r_rgb.reshape(-1,3), np.ones((nsize_w*nsize_h,1),dtype=np.float32)],axis=1).flatten().tolist()
        img_rough.filepath_raw = rough_path
        img_rough.file_format = 'PNG'
        img_rough.save()
        try: img_rough.pack()
        except: pass
        nt = mat.node_tree
        for n in list(nt.nodes):
            nt.nodes.remove(n)
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        bsdf.location = (400, 0)
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        out.location = (800, 0)
        nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
        tex_base = nt.nodes.new('ShaderNodeTexImage')
        tex_base.image = base_img
        tex_base.location = (0, 0)
        nt.links.new(tex_base.outputs['Color'], bsdf.inputs['Base Color'])
        tex_rough = nt.nodes.new('ShaderNodeTexImage')
        tex_rough.image = img_rough
        tex_rough.location = (0, -200)
        tex_rough.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(tex_rough.outputs['Color'], bsdf.inputs['Roughness'])
        tex_normal = nt.nodes.new('ShaderNodeTexImage')
        tex_normal.image = img_normal
        tex_normal.location = (0, -400)
        tex_normal.image.colorspace_settings.name = 'Non-Color'
        nmap = nt.nodes.new('ShaderNodeNormalMap')
        nmap.location = (200, -400)
        nt.links.new(tex_normal.outputs['Color'], nmap.inputs['Color'])
        nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
        bsdf.inputs['Metallic'].default_value = metallic
        try:
            bsdf.inputs['Alpha'].default_value = alpha
            bsdf.inputs['Transmission Weight'].default_value = transmission
        except Exception:
            pass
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
    _setup_world()
    _setup_lights()
    if detail_target and detail_out:
        o = bpy.data.objects.get(detail_target)
        if o:
            xs=[];ys=[];zs=[]
            for v in o.bound_box:
                wv = o.matrix_world @ Vector(v)
                xs.append(wv.x); ys.append(wv.y); zs.append(wv.z)
            center = Vector(((min(xs)+max(xs))/2,(min(ys)+max(ys))/2,(min(zs)+max(zs))/2))
            maxdim = max(max(xs)-min(xs), max(ys)-min(ys), max(zs)-min(zs))
            cam_loc = center + Vector((0, -maxdim*1.2, maxdim*1.2))
            cam_data = bpy.data.cameras.new('detail_cam')
            cam_obj = bpy.data.objects.new('detail_cam', cam_data)
            bpy.context.scene.collection.objects.link(cam_obj)
            bpy.context.scene.camera = cam_obj
            cam_data.lens = 50
            cam_obj.location = cam_loc
            direction = center - cam_loc
            cam_obj.rotation_euler = direction.to_track_quat('-Z','Y').to_euler()
            bpy.context.view_layer.update()
            bpy.context.scene.render.filepath = detail_out
            bpy.ops.render.render(write_still=True)
            print('RENDERED', detail_out)
    print('TEXTURE_PASS_DONE')