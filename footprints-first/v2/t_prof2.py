"""셰이더 비용 분석: 노이즈 단계 수, 범프, 헤어"""
import sys, time; from shots import *
n, t = sys.argv[1], float(sys.argv[2]); reset(); q = ALL[n](); (q.get("upd") or (lambda t: 0))(t); setcam(q["cam"](t)); C = scene().cycles; C.adaptive_min_samples = 8; C.denoising_prefilter = "FAST"; C.denoising_quality = "BALANCED"
import collections; c = collections.Counter(); D = collections.Counter()
for m in bpy.data.materials:
    if m.node_tree:
        for x in m.node_tree.nodes: c[x.bl_idname] += 1; x.bl_idname == "ShaderNodeTexNoise" and D.update([round(x.inputs["Detail"].default_value, 1)])
print(n, dict(c.most_common(14)), "detail", dict(D), "tris", sum(len(o.data.polygons) for o in scene().objects if o.type == "MESH"), "obj", len(scene().objects), "lights", sum(o.type == "LIGHT" for o in scene().objects))
def go(tag): t0 = time.time(); render(f"{SP}/rt/pp_{n}", 640, 8, passes=("z",)); print(n, tag, round(time.time()-t0, 1), flush=True)
go("base"); go("again")
for m in bpy.data.materials:
    if m.node_tree:
        for x in m.node_tree.nodes:
            if x.bl_idname == "ShaderNodeTexNoise": x.inputs["Detail"].default_value = min(2., x.inputs["Detail"].default_value)
go("detail2")
for m in bpy.data.materials:
    if m.node_tree:
        for x in m.node_tree.nodes:
            if x.bl_idname == "ShaderNodeBump": [m.node_tree.links.remove(l) for l in list(x.outputs[0].links)]
go("nobump")
m0 = bpy.data.materials.new("flat"); scene().view_layers[0].material_override = m0; go("flat")
