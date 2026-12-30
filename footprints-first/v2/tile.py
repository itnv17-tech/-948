"""나뭇결 무늬를 한 장으로 굽기: 셰이더가 매번 노이즈를 59번 계산하던 것을 그림 조회 몇 번으로 바꿈. 결과 $SP/tex/wood.exr (R=g, G=v)"""
from kit import *; import cv2; os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
LU, LV, NU, NV, MU, MV = 8., 2., 2048, 4096, 128, 96
if __name__ == "__main__":
    import look; reset(); S = scene(); du = LU*MU/NU; dv = LV*MV/NV; W_, H_ = LU+du, LV+dv
    m = bpy.data.materials.new("bake"); m.use_nodes = True; n = N(m); n.n.clear(); co = n.pos()
    g = n.noise(1., 6, .62, 1.2, co=n.map(co, (2.2, 46, 1))); f = n.noise(1., 4, .7, co=n.map(co, (14, 260, 1))); kn = n.noise(1., 2, .5, co=n.map(co, (1.1, 9, 1))); v = n.math("ADD", n.math("MULTIPLY", g, .62), n.math("ADD", n.math("MULTIPLY", f, .22), n.math("MULTIPLY", kn, .26)))
    c = n("ShaderNodeCombineColor", {0: g, 1: v, 2: f}); e = n("ShaderNodeEmission", {"Color": c.outputs[0]}); o = n("ShaderNodeOutputMaterial"); n.l.new(e.outputs[0], o.inputs[0])
    plane("p", ((LU-du)/2, (LV-dv)/2, 0), W_/2+.1, H_/2+.1, m); cd = bpy.data.cameras.new("c"); cam = obj("c", cd, ((LU-du)/2, (LV-dv)/2, 1)); S.camera = cam; cd.type = "ORTHO"; cd.ortho_scale = W_ if W_ > H_ else H_
    r = S.render; w, h = NU+MU, NV+MV; r.resolution_x = w; r.resolution_y = h; r.pixel_aspect_x = 1.; px, py = W_/w, H_/h; r.pixel_aspect_x, r.pixel_aspect_y = (px/py, 1.) if px >= py else (1., py/px); cd.sensor_fit = "HORIZONTAL"; cd.ortho_scale = W_
    C = S.cycles; C.samples = 1; C.use_adaptive_sampling = False; C.use_denoising = False; C.pixel_filter_type = "BOX"; C.filter_width = .01; f_ = r.image_settings; f_.file_format = "OPEN_EXR"; f_.color_depth = "32"; f_.exr_codec = "ZIP"; r.filepath = f"{SP}/tex/wood_raw"; os.makedirs(f"{SP}/tex", exist_ok=True); bpy.ops.render.render(write_still=True)
    a = look.read(f"{SP}/tex/wood_raw.exr")[..., :3]; a = a[::-1]; print(a.shape, a.mean((0, 1)), a.std((0, 1)))            # a[j, i]: 아래에서 위로
    t = a[MV:, MU:].copy(); x = np.linspace(0, 1, MU)[None, :, None]; t[:, -MU:] = t[:, -MU:]*(1-x)+a[MV:, :MU]*x; b = a[:MV, MU:].copy(); b[:, -MU:] = b[:, -MU:]*(1-x)+a[:MV, :MU]*x; y = np.linspace(0, 1, MV)[:, None, None]; t[-MV:] = t[-MV:]*(1-y)+b*y
    import OpenEXR; h_ = {"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage}
    with OpenEXR.File(h_, {"RGB": np.ascontiguousarray(t[::-1]).astype(np.float16)}) as q: q.write(f"{SP}/tex/wood.exr")
    cv2.imwrite(f"{SP}/rt/wood.png", np.clip((t[::-1][:1024, :, 1]-.3)/.5*255, 0, 255))
