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
    # h: (H,W) float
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

def gen_textures(mat_name, size):
    name = mat_name.lower()
    # concrete
    if 'concrete' in name:
        base_color = (0.30,0.30,0.30)
        base, h = _noise_base(size, base_color, 0.10, 1)
        # pour lines
        yy = np.arange(size)[:,None]
        lines = ((yy % (size//8)) < 2).astype(np.float32)
        base -= lines[:,:,None]*0.05
        # rust stains (reddish) in patches
        r = _rng(2)
        rust = r.random((size,size)).astype(np.float32)
        rust = _smooth(rust, 4)
        rust_mask = (rust > 0.72).astype(np.float32)
        rust_color = np.array([0.16,0.06,0.03], dtype=np.float32)
        base = base*(1-rust_mask[:,:,None]) + rust_color[None,None,:]*rust_mask[:,:,None]
        h = h + rust_mask*0.08
        rough = np.clip(0.85 + (h-0.5)*0.2 + rust_mask*0.1, 0.05, 1.0).astype(np.float32)
        normal = _height_to_normal(h)
        return base, normal, rough[:,:,None] if rough.ndim==2 else rough
    # steel brushed
    if 'steel' in name:
        if 'dark' in name:
            base_color = (0.045,0.045,0.05)
            rough_val = 0.45
        elif 'painted' in name:
            base_color = (0.12,0.13,0.15)
            rough_val = 0.35
        elif 'weld' in name:
            base_color = (0.20,0.20,0.20)
            rough_val = 0.50
        else:
            base_color = (0.35,0.35,0.35)
            rough_val = 0.35
        base, h = _noise_base(size, base_color, 0.04, 3)
        # brushed streaks
        xx = np.arange(size)[None,:]
        streak = _smooth((np.sin(xx/size*np.pi*40)*0.5+0.5).astype(np.float32),1)
        base = base*(0.92 + streak[:,:,None]*0.16)
        h = h + streak*0.03
        # rust patches on steel (light)
        r = _rng(4)
        rust = _smooth(r.random((size,size)).astype(np.float32),4)
        rust_mask = (rust > 0.85).astype(np.float32)
        rust_color = np.array([0.16,0.06,0.03], dtype=np.float32)
        base = base*(1-rust_mask[:,:,None]*0.6) + rust_color[None,None,:]*rust_mask[:,:,None]*0.6
        rough = np.clip(rough_val + (h-0.5)*0.15 + rust_mask*0.2, 0.05, 1.0).astype(np.float32)
        normal = _height_to_normal(h + rust_mask*0.05)
        return base, normal, rough[:,:,None] if rough.ndim==2 else rough
    # rubber
    if 'rubber' in name:
        base, h = _noise_base(size, (0.02,0.02,0.02), 0.03, 5)
        rough = np.clip(0.9 + (h-0.5)*0.05, 0.05,1.0).astype(np.float32)
        normal = _height_to_normal(h*0.3)
        return base, normal, rough[:,:,None] if rough.ndim==2 else rough
    # glass
    if 'glass' in name:
        base = np.ones((size,size,3), dtype=np.float32)
        base[:,:,0]=0.55; base[:,:,1]=0.62; base[:,:,2]=0.58
        base += (_rng(6).random((size,size,3)).astype(np.float32)-0.5)*0.02
        base = np.clip(base,0,1)
        h = np.zeros((size,size), dtype=np.float32)
        rough = np.full((size,size), 0.15, dtype=np.float32)
        normal = _height_to_normal(h)
        return base, normal, rough[:,:,None]
    # glow / emissive
    if 'glow' in name or 'emissive' in name or 'readout' in name or 'rift' in name:
        # bright base color from material? default warm
        base = np.ones((size,size,3), dtype=np.float32)
        base[:,:,0]=0.85; base[:,:,1]=0.86; base[:,:,2]=0.80
        h = np.zeros((size,size), dtype=np.float32)
        rough = np.full((size,size), 0.30, dtype=np.float32)
        normal = _height_to_normal(h)
        return base, normal, rough[:,:,None]
    # dial paper
    if 'dial' in name or 'paper' in name:
        base, h = _noise_base(size, (0.86,0.86,0.86), 0.03, 7)
        rough = np.full((size,size), 0.8, dtype=np.float32)
        normal = _height_to_normal(h*0.2)
        return base, normal, rough[:,:,None]
    # default
    base, h = _noise_base(size, (0.5,0.5,0.5), 0.05, 9)
    rough = np.clip(0.5 + (h-0.5)*0.2, 0.05,1.0).astype(np.float32)
    normal = _height_to_normal(h)
    return base, normal, rough[:,:,None]

SKIP_MATS = {'gauge_face_mat', 'readout_118_mat', 'gauge_face', 'readout_118'}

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
    # equirectangular gradient with a few bright windows
    img = np.zeros((size, size*2, 3), dtype=np.float32)
    # sky gradient
    for y in range(size):
        t = y/size
        img[y,:,0] = 0.05 + 0.15*t
        img[y,:,1] = 0.05 + 0.15*t
        img[y,:,2] = 0.08 + 0.20*t
    # bright window bands
    img[:, size//4:size//4+40, :] = 0.6
    img[:, 3*size//4:3*size//4+40, :] = 0.6
    arr = img.reshape(-1,3)
    bpy_img = bpy.data.images.new('hdri_room', width=size*2, height=size, alpha=False)
    bpy_img.pixels[:] = np.concatenate([arr, np.ones((arr.shape[0],1),dtype=np.float32)],axis=1).flatten().tolist()
    bpy_img.filepath_raw = os.path.join(ROOT if 'ROOT' in globals() else '/workspace/chats/f810ccacde4a924bdf2ebef6', 'assets', 'textures', 'part-1', 'hdri_room.png')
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
    # Keep existing named lights (models may reference them); only add defaults if missing
    if bpy.data.objects.get('key') is None:
        bpy.ops.object.light_add(type='AREA', location=(2,2,3))
        key = bpy.context.active_object; key.name='key'
        key.data.energy = 400; key.data.size = 2.0
    if bpy.data.objects.get('fill') is None:
        bpy.ops.object.light_add(type='AREA', location=(-2,-1,2))
        fill = bpy.context.active_object; fill.name='fill'
        fill.data.energy = 150; fill.data.size = 3.0

def apply_textures(hero_materials=None, rust_delete=True, detail_target=None, detail_out=None):
    hero_materials = hero_materials or set()
    ROOT = "/workspace/chats/f810ccacde4a924bdf2ebef6"
    TEXDIR = os.path.join(ROOT, 'assets', 'textures', 'part-1')
    os.makedirs(TEXDIR, exist_ok=True)
    if rust_delete:
        _delete_rust()
    _unwrap_all()
    # process materials
    for mat in list(bpy.data.materials):
        if mat.name in SKIP_MATS:
            continue
        if not mat.use_nodes:
            continue
        bsdf = mat.node_tree.nodes.get('Principled BSDF')
        # read values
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
        # skip materials already with textures
        has_tex = any(n.type == 'TEX_IMAGE' for n in mat.node_tree.nodes)
        if has_tex:
            continue
        size = 2048 if mat.name in hero_materials else 1024
        base, normal, rough = gen_textures(mat.name, size)
        # save
        base_path = os.path.join(TEXDIR, f"{mat.name}_base.png")
        normal_path = os.path.join(TEXDIR, f"{mat.name}_normal.png")
        rough_path = os.path.join(TEXDIR, f"{mat.name}_roughness.png")
        img_base = bpy.data.images.new(f"{mat.name}_base", width=size, height=size, alpha=False)
        img_base.pixels[:] = np.concatenate([base.reshape(-1,3), np.ones((size*size,1),dtype=np.float32)],axis=1).flatten().tolist()
        img_base.filepath_raw = base_path; img_base.file_format='PNG'; img_base.save(); 
        try: img_base.pack()
        except: pass
        img_normal = bpy.data.images.new(f"{mat.name}_normal", width=size, height=size, alpha=False)
        img_normal.pixels[:] = np.concatenate([normal.reshape(-1,3), np.ones((size*size,1),dtype=np.float32)],axis=1).flatten().tolist()
        img_normal.filepath_raw = normal_path; img_normal.file_format='PNG'; img_normal.save()
        try: img_normal.pack()
        except: pass
        r_arr = rough.reshape(size,size)
        r_rgb = np.stack([r_arr,r_arr,r_arr],axis=2).astype(np.float32)
        img_rough = bpy.data.images.new(f"{mat.name}_roughness", width=size, height=size, alpha=False)
        img_rough.pixels[:] = np.concatenate([r_rgb.reshape(-1,3), np.ones((size*size,1),dtype=np.float32)],axis=1).flatten().tolist()
        img_rough.filepath_raw = rough_path; img_rough.file_format='PNG'; img_rough.save()
        try: img_rough.pack()
        except: pass
        # rebuild material
        nt = mat.node_tree
        for n in list(nt.nodes): nt.nodes.remove(n)
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        bsdf.location = (400,0)
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        out.location = (800,0)
        nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
        # base color tex
        tex_base = nt.nodes.new('ShaderNodeTexImage'); tex_base.image = img_base; tex_base.location=(0,0)
        nt.links.new(tex_base.outputs['Color'], bsdf.inputs['Base Color'])
        # roughness tex
        tex_rough = nt.nodes.new('ShaderNodeTexImage'); tex_rough.image = img_rough; tex_rough.location=(0,-200)
        nt.links.new(tex_rough.outputs['Color'], bsdf.inputs['Roughness'])
        # normal
        tex_normal = nt.nodes.new('ShaderNodeTexImage'); tex_normal.image = img_normal; tex_normal.location=(0,-400)
        tex_normal.image.colorspace_settings.name = 'Non-Color'
        nmap = nt.nodes.new('ShaderNodeNormalMap'); nmap.location=(200,-400)
        nt.links.new(tex_normal.outputs['Color'], nmap.inputs['Color'])
        nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
        # values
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
        # glass alpha blend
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
            cam_loc = center + Vector((0, -maxdim*2.5, maxdim*1.2))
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
