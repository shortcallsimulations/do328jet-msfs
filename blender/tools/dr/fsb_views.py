# FSB symbol close-ups (read-only): the FA sign and two PSUs, camera on the symbol normal, up = the reading direction.
#   blender -b <blend> --python fsb_views.py -- <out_dir> <tag>
import bpy, sys, os, numpy as np
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; OUT, TAG = a[0], a[1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = False
sc.display.render_aa = '16'; sc.render.resolution_percentage = 100
for o in D.objects:
    if o.name.startswith(('COLLISION_', 'REF_', 'INT_EnvOccluder')): o.hide_render = True
cd = D.cameras.new('FV'); cam = D.objects.new('FV', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.005; cd.clip_end = 5
def sym(n, which):
    o = D.objects[n]; M = o.matrix_world; W = np.array([(M @ v.co)[:] for v in o.data.vertices])
    if which == 'FA': Q = W
    else:
        x = W[:, 1]; k = np.argsort(x); Q = W[np.abs(W[:, 1] - np.median(W[:, 1])) < 0.05] if which == 'mid' else W[W[:, 1] < x.min() + 0.05]
    c = Q.mean(0); _, _, vt = np.linalg.svd(Q - c); nrm = vt[2]
    nrm = (nrm if nrm[1] > 0 else -nrm) if n == 'CAB_FA_INFO_FSB' else (nrm if nrm[2] < 0 else -nrm)
    rt = np.array([-1.0, 0, 0]); rt -= nrm * (rt @ nrm); rt /= np.linalg.norm(rt); up = np.cross(nrm, rt)
    return c, nrm, rt, up
def shot(name, c, nrm, rt, up, dist, ortho):
    eye = c + nrm * dist; z = nrm; y = up; x = np.cross(y, z)
    cam.matrix_world = Matrix(((x[0], y[0], z[0], eye[0]), (x[1], y[1], z[1], eye[1]), (x[2], y[2], z[2], eye[2]), (0, 0, 0, 1)))
    cd.type = 'ORTHO'; cd.ortho_scale = ortho; sc.render.resolution_x, sc.render.resolution_y = 1000, 500
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, name)); bpy.ops.render.render(write_still=True)
c, n, r, u = sym('CAB_FA_INFO_FSB', 'FA'); shot('fa', c, n, r, u, 0.10, 0.075)
c, n, r, u = sym('CAB_PSU_LitFSB_L', 'first'); shot('psu', c, n, r, u, 0.10, 0.065)
# PSU unlit (lit node hidden): the grey print underneath
for nm in ('CAB_PSU_LitFSB_L', 'CAB_PSU_LitFSB_LA', 'CAB_PSU_LitFSB_LB', 'CAB_PSU_LitFSB_LC', 'CAB_PSU_LitFSB_LD', 'CAB_PSU_LitFSB_R'):
    if nm in D.objects: D.objects[nm].hide_render = True
shot('psu_unlit', c, n, r, u, 0.10, 0.065)
# wider: the PSU in context, oblique from the seat
eye = c + n * 0.55 + u * -0.25; cd.type = 'PERSP'; cd.lens = 35; cd.sensor_width = 36
for nm in ('CAB_PSU_LitFSB_L',): D.objects[nm].hide_render = False
cam.matrix_world = Matrix.Translation(Vector(eye.tolist())) @ (Vector((c - eye).tolist())).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
sc.render.resolution_x, sc.render.resolution_y = 900, 600; sc.render.filepath = os.path.join(OUT, '%s_psu_ctx.png' % TAG); bpy.ops.render.render(write_still=True)
print('FSB_VIEWS_DONE')
