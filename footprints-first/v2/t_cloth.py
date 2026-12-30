import sys, time; sys.path.insert(0, ".")
from thing import *
S = reset(); import bpy
na, nr = 120, 60; r = np.linspace(.085, 1.36, nr); a = np.linspace(0, 2*np.pi, na, endpoint=False); A, Rr = np.meshgrid(a, r); v = np.stack([Rr*np.cos(A), Rr*np.sin(A), np.full(A.shape, 1.005)-.02*Rr], -1).reshape(-1, 3); i = np.arange(na*nr).reshape(nr, na); j = np.roll(i, -1, 1); f = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4); t = mesh("sh", v, f, None); vg = t.vertex_groups.new(name="pin"); vg.add([int(k) for k in i[0]], 1., "REPLACE")
cv, cf = blob_mesh(torso_sdf, (-.42, -.22, -.25), (.42, .22, 1.08), .014, None, None); print("coll", cv.min(0), cv.max(0)); b = mesh("cb", cv, cf, None); b.modifiers.new("c", "COLLISION"); b.collision.thickness_outer = .012; b.collision.cloth_friction = 10
m = t.modifiers.new("cloth", "CLOTH"); q = m.settings; q.quality = 6; q.mass = .4; q.tension_stiffness = q.compression_stiffness = 15; q.shear_stiffness = 5; q.bending_stiffness = .5; q.vertex_group_mass = "pin"; m.collision_settings.distance_min = .006; m.point_cache.frame_end = 100; t0 = time.time()
for k in range(1, 81):
    scene().frame_set(k)
    if k % 10 == 0: e = t.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); R = np.zeros(len(v)*3, np.float32); e.vertices.foreach_get("co", R); R = R.reshape(-1, 3); print(k, round(time.time()-t0, 1), R.min(0).round(2), R.max(0).round(2), "rim z", R[-na:, 2].mean().round(2))
