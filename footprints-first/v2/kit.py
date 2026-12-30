"""Blender(Cycles) 공용 도구: 씬, 메시, 재질, 조명, 카메라, 렌더."""
import bpy, math, os, sys, numpy as np
from mathutils import Vector, Matrix
SP = os.environ.get("SP", "/tmp/claude-0/s/714883498024/scratchpad"); AR = 804/1920
def V(*a): return np.array(a if len(a) > 1 else a[0], float)
def lerp(a, b, t): return a+(b-a)*t
def sm(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = "CYCLES"; C = S.cycles; C.device = "CPU"
    C.use_adaptive_sampling = True; C.adaptive_threshold = .02; C.max_bounces = 5; C.diffuse_bounces = 3; C.glossy_bounces = 3; C.transmission_bounces = 4; C.transparent_max_bounces = 16; C.volume_bounces = 0
    C.use_denoising = True; C.denoiser = "OPENIMAGEDENOISE"; C.denoising_prefilter = "ACCURATE"; C.denoising_quality = "HIGH"; C.caustics_reflective = False; C.caustics_refractive = False; C.sample_clamp_indirect = 4.; C.blur_glossy = .5; C.use_light_tree = True
    S.render.use_persistent_data = True; S.view_settings.view_transform = "Raw"; S.render.image_settings.media_type = "IMAGE" if hasattr(S.render.image_settings, "media_type") else None; S.render.threads_mode = "FIXED"; S.render.threads = int(os.environ.get("NT", "4"))
    return S
def scene(): return bpy.context.scene
def link(o, col=None): (col or scene().collection).objects.link(o); return o
def obj(name, data, loc=(0, 0, 0), rot=None, scale=None, parent=None):
    o = bpy.data.objects.new(name, data); o.location = loc
    if rot is not None:
        if hasattr(rot, "shape") and np.shape(rot) == (3, 3): o.rotation_euler = Matrix(rot.tolist()).to_euler()
        else: o.rotation_euler = rot
    if scale is not None: o.scale = (scale,)*3 if np.isscalar(scale) else scale
    if parent: o.parent = parent
    return link(o)
def mesh_data(name, v, f, mat=None, smooth=True, uv=None, fuv=None, midx=None, attrs=None):
    v = np.asarray(v, np.float32); m = bpy.data.meshes.new(name); m.vertices.add(len(v)); m.vertices.foreach_set("co", v.ravel())
    if isinstance(f, np.ndarray) and f.ndim == 2:
        n = f.shape[1]; L = f.astype(np.int32).ravel(); st = np.arange(0, len(L), n, dtype=np.int32)
        if n == 4:                                                   # 삼각형이 섞인 사각형(마지막 두 점이 같음) 처리
            tri = f[:, 2] == f[:, 3]
            if tri.any(): keep = np.ones(f.shape, bool); keep[tri, 3] = False; cnt = keep.sum(1); L = f.astype(np.int32)[keep]; st = np.concatenate([[0], np.cumsum(cnt)[:-1]]).astype(np.int32); fuv = fuv[keep] if fuv is not None else None
    else: cnt = np.array([len(a) for a in f]); L = np.concatenate(f).astype(np.int32); st = np.concatenate([[0], np.cumsum(cnt)[:-1]]).astype(np.int32)
    m.loops.add(len(L)); m.loops.foreach_set("vertex_index", L); m.polygons.add(len(st)); m.polygons.foreach_set("loop_start", st)
    if smooth: m.polygons.foreach_set("use_smooth", np.ones(len(st), bool))
    if midx is not None: m.polygons.foreach_set("material_index", np.asarray(midx, np.int32))
    m.update(calc_edges=True)
    if uv is not None: l = m.uv_layers.new(name="uv"); q = (np.asarray(uv)[np.asarray(fuv).ravel()] if fuv is not None else np.asarray(uv)[L]); l.data.foreach_set("uv", q.astype(np.float32).ravel())
    for k, a in (attrs or {}).items(): at = m.attributes.new(k, "FLOAT", "POINT"); at.data.foreach_set("value", np.asarray(a, np.float32))
    for x in (mat if isinstance(mat, (list, tuple)) else [mat]):
        if x: m.materials.append(x)
    return m
def mesh(name, v, f, mat=None, loc=(0, 0, 0), rot=None, scale=None, parent=None, sub=0, **k):
    o = obj(name, mesh_data(name, v, f, mat, **k), loc, rot, scale, parent)
    if sub: a = o.modifiers.new("s", "SUBSURF"); a.levels = a.render_levels = sub
    return o
# ------------------------------------------------------------ 재질
class N:
    """노드 짧게 쓰기"""
    def __init__(s, mat): s.t = mat.node_tree; s.n = s.t.nodes; s.l = s.t.links
    def __call__(s, typ, _in=None, **k):
        n = s.n.new(typ)
        for a, x in k.items(): setattr(n, a, x)
        for a, x in (_in or {}).items(): s.set(n, a, x)
        return n
    def set(s, n, a, x):
        i = n.inputs[a]
        if hasattr(x, "is_output") or isinstance(x, bpy.types.NodeSocket): s.l.new(x, i)
        elif isinstance(x, bpy.types.Node): s.l.new(x.outputs[0], i)
        else:
            if hasattr(i.default_value, "__len__") and not np.isscalar(x) and len(x) == 3 and len(i.default_value) == 4: x = (*x, 1)
            i.default_value = x
    def noise(s, scale, detail=4, rough=.5, dist=0, co=None, dim="3D"): return s("ShaderNodeTexNoise", {"Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": dist, **({"Vector": co} if co else {})}, noise_dimensions=dim).outputs[0]
    def ramp(s, f, pts, interp="LINEAR"):
        r = s("ShaderNodeValToRGB", {"Fac": f}); e = r.color_ramp; e.interpolation = interp
        while len(e.elements) < len(pts): e.elements.new(.5)
        for q, (p, c) in zip(e.elements, pts): q.position = p; q.color = (*c, 1) if not np.isscalar(c) else (c, c, c, 1)
        return r.outputs[0]
    def math(s, op, a, b=None, c=None, clamp=False):
        n = s("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, x in enumerate((a, b, c)):
            if x is not None: s.set(n, i, x)
        return n.outputs[0]
    def mix(s, f, a, b, mode="MIX"):
        n = s("ShaderNodeMix", data_type="RGBA", blend_type=mode); s.set(n, 0, f); s.set(n, 6, a); s.set(n, 7, b); return n.outputs[2]
    def bump(s, h, st=.3, dist=.01, normal=None): return s("ShaderNodeBump", {"Height": h, "Strength": st, "Distance": dist, **({"Normal": normal} if normal else {})}).outputs[0]
    def obj(s): return s("ShaderNodeTexCoord").outputs["Object"]
    def pos(s): return s("ShaderNodeNewGeometry").outputs["Position"]
    def uv(s): return s("ShaderNodeTexCoord").outputs["UV"]
    def map(s, co, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0)): return s("ShaderNodeMapping", {"Vector": co, "Scale": scale, "Location": loc, "Rotation": rot}).outputs[0]
    def img(s, path, co=None, ext="EXTEND", raw=False):
        n = s("ShaderNodeTexImage"); n.image = bpy.data.images.load(path, check_existing=True); n.extension = ext
        if raw: n.image.colorspace_settings.name = "Non-Color"
        if co: s.set(n, "Vector", co)
        return n
def mat(name, col=(.5, .5, .5), rough=.6, metal=0., spec=.5, emit=None, sss=0, sssr=(1, .3, .15), ssss=.01, build=None, coat=0, alpha=None, sheen=0, trans=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = N(m); b = n.n.get("Principled BSDF"); s = n.set
    s(b, "Base Color", col); s(b, "Roughness", rough); s(b, "Metallic", metal); s(b, "Specular IOR Level", spec)
    if emit: s(b, "Emission Color", emit[:3]); s(b, "Emission Strength", emit[3] if len(emit) > 3 else 1.)
    if sss: s(b, "Subsurface Weight", sss); s(b, "Subsurface Radius", sssr); s(b, "Subsurface Scale", ssss)
    if coat: s(b, "Coat Weight", coat); s(b, "Coat Roughness", .08)
    if sheen: s(b, "Sheen Weight", sheen); s(b, "Sheen Roughness", .4)
    if trans: s(b, "Transmission Weight", trans)
    if build: build(n, b)
    return m
def emat(name, col, st=1.):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = N(m); n.n.clear(); e = n("ShaderNodeEmission", {"Color": col, "Strength": st}); o = n("ShaderNodeOutputMaterial"); n.l.new(e.outputs[0], o.inputs[0]); return m
# ------------------------------------------------------------ 기본 형태
def box(name, c, h, mat, rot=None, bevel=.004, parent=None, seg=2):
    x, y, z = h; v = np.array([(a, b, d) for a in (-x, x) for b in (-y, y) for d in (-z, z)]); f = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    ax = int(np.argmax(h)); q = v[f]; P = np.array([(1, 2), (1, 2), (0, 2), (0, 2), (0, 1), (0, 1)]); uv = np.zeros((6, 4, 2)); o_ = np.dot(np.asarray(c, float), [3.17, 5.71, 7.39])      # 가장 긴 쪽이 나뭇결 방향 (미터 단위)
    for k, (a, b) in enumerate(P):
        if ax in (a, b): w_ = b if a == ax else a; uv[k] = np.stack([q[k][:, ax]+o_ % 7, q[k][:, w_]+k*.31+o_*1.7 % 1], 1)
        else: uv[k] = np.stack([q[k][:, a]*.12+o_ % 7, q[k][:, b]+.9+o_*1.7 % 1], 1)
    o = mesh(name, v, f, mat, c, rot, parent=parent, smooth=False, uv=uv.reshape(-1, 2), fuv=np.arange(24).reshape(6, 4))
    if bevel: b = o.modifiers.new("b", "BEVEL"); b.width = min(bevel, min(h)*.9); b.segments = seg; b.limit_method = "NONE"; o.data.polygons.foreach_set("use_smooth", np.ones(6, bool)); w = o.modifiers.new("w", "WEIGHTED_NORMAL")
    return o
def tube(pts, r, n=12, cap=True, closed=False):
    """점들을 따라가는 관 (정점, 면)"""
    P = np.asarray(pts, float); m = len(P); R = np.broadcast_to(np.asarray(r, float), (m,)) if np.ndim(r) < 2 else r; T = np.gradient(P, axis=0) if not closed else np.roll(P, -1, 0)-np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True)+1e-12
    u = np.cross(T[0], [0, 0, 1] if abs(T[0, 2]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); U = [u]
    for i in range(1, m): u = U[-1]-T[i]*(U[-1]@T[i]); U.append(u/(np.linalg.norm(u)+1e-12))
    U = np.array(U); W = np.cross(T, U); a = np.linspace(0, 2*np.pi, n, endpoint=False); v = (P[:, None]+R[:, None, None]*(np.cos(a)[None, :, None]*U[:, None]+np.sin(a)[None, :, None]*W[:, None])).reshape(-1, 3)
    i = np.arange(m*n).reshape(m, n); j = np.roll(i, -1, 1); k = m if closed else m-1; nx = np.roll(i, -1, 0); nj = np.roll(j, -1, 0); f = np.stack([i[:k], j[:k], nj[:k], nx[:k]], -1).reshape(-1, 4).tolist()
    if cap and not closed: f += [i[0][::-1].tolist(), i[-1].tolist()]
    return v, f
def tubes(name, items, mat, n=12, **k):
    """여러 관을 한 메시로: items = [(점들, 반지름), ...]"""
    Vv, Ff, o = [], [], 0
    for it in items: v, f = tube(it[0], it[1], n, *it[2:]); Vv.append(v); Ff += [[a+o for a in q] for q in f]; o += len(v)
    return mesh(name, np.concatenate(Vv), Ff, mat, **k)
def cyl(name, a, b, r, mat, n=24, r2=None, **k): return tubes(name, [(np.array([a, b], float), np.array([r, r if r2 is None else r2], float))], mat, n, smooth=k.pop("smooth", False), **k)
def lathe(name, prof, mat, loc=(0, 0, 0), n=48, **k):
    """(r, z) 윤곽을 Z축으로 회전"""
    p = np.asarray(prof, float); a = np.linspace(0, 2*np.pi, n, endpoint=False); v = np.stack([p[:, 0:1]*np.cos(a), p[:, 0:1]*np.sin(a), np.broadcast_to(p[:, 1:2], (len(p), n))], -1).reshape(-1, 3); i = np.arange(len(p)*n).reshape(len(p), n); j = np.roll(i, -1, 1)
    return mesh(name, v, np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4), mat, loc, **k)
def sphere(name, c, r, mat, n=32, scale=None, **k): t = np.linspace(0, np.pi, n//2+1); return lathe(name, np.stack([np.maximum(np.sin(t)*r, 1e-5), -np.cos(t)*r], 1), mat, c, n, scale=scale, **k)
def plane(name, c, hx, hy, mat, rot=None, uv=True, **k): return mesh(name, [(-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0)], np.array([[0, 1, 2, 3]]), mat, c, rot, uv=[(0, 0), (1, 0), (1, 1), (0, 1)], **k)
def grid(xs, ys, z): X, Y = np.meshgrid(xs, ys); n, m = X.shape; i = np.arange(n*m).reshape(n, m); return np.stack([X, Y, z], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
# ------------------------------------------------------------ 빛, 카메라
def light(kind, loc, e, col=(1, 1, 1), size=.1, to=None, **k):
    l = bpy.data.lights.new("l", kind); l.energy = e; l.color = col
    if kind == "SUN": l.angle = size
    elif kind == "AREA":
        if np.isscalar(size): l.size = size
        else: l.shape = "RECTANGLE"; l.size, l.size_y = size
    else: l.shadow_soft_size = size
    for a, x in k.items():
        if a not in ("vis",): setattr(l, a, x)
    o = obj("light", l, loc)
    if to is not None: o.rotation_euler = (Vector(to)-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = bool(k.get("vis", 0)); return o
def camera(loc, to, fov=None, lens=None, roll=0, dof=None, fstop=2.8, shift=(0, 0)):
    S = scene(); o = S.camera
    if not o: o = obj("cam", bpy.data.cameras.new("cam")); S.camera = o
    c = o.data; c.sensor_width = 36; c.lens = lens if lens else 18/math.tan(math.radians(fov)/2); c.clip_start = .01; c.clip_end = 2000; o.location = loc; d = Vector(to)-Vector(loc); q = d.to_track_quat("-Z", "Y")
    if roll: q = q@Matrix.Rotation(math.radians(roll), 4, "Z").to_quaternion()
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = q; c.shift_x, c.shift_y = shift
    c.dof.use_dof = dof is not None
    if dof is not None: c.dof.focus_distance = dof if np.isscalar(dof) else (Vector(dof)-Vector(loc)).dot(q@Vector((0, 0, -1))); c.dof.aperture_fstop = fstop
    return o
def world(col=(.01, .015, .03), st=1., build=None):
    w = bpy.data.worlds.new("w"); scene().world = w; w.use_nodes = True; n = N(w); b = n.n.get("Background") or n("ShaderNodeBackground"); n.set(b, 0, col); n.set(b, 1, st)
    if build: build(n, b)
    return w
def render(path, w=960, spp=32, exr=False, passes=(), crop=None, h=None, seed=0, full=False):
    S = scene(); r = S.render; r.resolution_x = w; r.resolution_y = h or int(round(w*AR/2)*2); S.cycles.samples = spp; S.cycles.seed = seed; r.use_border = crop is not None; r.use_crop_to_border = crop is not None and not full      # full: 구역 밖은 비운 전체 크기로
    if crop: r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = crop
    f = r.image_settings; z = "z" in passes; f.media_type = "MULTI_LAYER_IMAGE" if z else "IMAGE"; f.file_format = "OPEN_EXR_MULTILAYER" if z else "OPEN_EXR"; f.color_depth = "16"; f.exr_codec = "ZIP" if z else "DWAA"; S.view_layers[0].use_pass_z = z; r.filepath = path; bpy.ops.render.render(write_still=True)
