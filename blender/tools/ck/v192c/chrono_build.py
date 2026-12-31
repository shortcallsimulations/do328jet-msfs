# DO328JET glareshield chronometers (GS_Chrono_L / _R) - F/O clock flickers seen from the captain's seat (the author 2026-11-17 night).
# The LCD display (GS_Chrono_<s>_LCD, gauge screen $CHRONO_<s>) stands only 0.2 mm in front of the face plate behind it (M_AVX_TX ngon at
# -0.2 mm), and the lit legends (M_LTX_CHRONO, alpha BLEND) 0.5 mm: coplanar enough to depth-fight, worst at an oblique view (the RH
# clock from the LH seat).  r1: the LCD block moved 0.8 mm and the three legend quads 0.5 mm out along the face normal -> both 1.0 mm in
# front of the plate.  r2: + the cover glass face (M_CkGlass, invisible in the sim) 0.85 mm out, so it stays in front of the LCD (+1.0 mm).
# Both sides (same geometry).  The main is never saved; review copy + report.
#   blender -b <main> --python chrono_build.py -- <out.blend> <report.json>
import bpy, sys, os, json, hashlib, numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = a[0], a[1]
R = {'main': bpy.data.filepath, 'main_md5': hashlib.md5(open(bpy.data.filepath, 'rb').read()).hexdigest()}
def fp(ob):
    if ob.type != 'MESH': return None
    m = ob.data; c = np.zeros(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', c)
    return hashlib.md5(c.tobytes() + np.array(ob.matrix_world, np.float32).tobytes()).hexdigest()[:12]
before = {ob.name: fp(ob) for ob in bpy.data.objects}
LCD_MM, LTX_MM, GLS_MM = 0.8, 0.5, 0.85
for s in ('L', 'R'):
    body = bpy.data.objects['GS_Chrono_' + s]; lcd = bpy.data.objects['GS_Chrono_%s_LCD' % s]
    big = max(lcd.data.polygons, key=lambda p: p.area)
    n = (lcd.matrix_world.to_3x3() @ big.normal).normalized()              # the display's outward normal (world)
    c0 = lcd.matrix_world @ big.center
    # LCD: every vertex by LCD_MM along n (world delta -> local)
    dl = lcd.matrix_world.to_3x3().inverted() @ (n * LCD_MM / 1000)
    for v in lcd.data.vertices: v.co += dl
    # legends: the M_LTX_CHRONO faces' own vertices (not shared with any other face)
    me = body.data; mi = [i for i, m in enumerate(me.materials) if m and m.name == 'M_LTX_CHRONO'][0]
    lv = set(); ov = set()
    for p in me.polygons: (lv if p.material_index == mi else ov).update(p.vertices)
    assert not (lv & ov), 'legend vertices shared'
    db = body.matrix_world.to_3x3().inverted() @ (n * LTX_MM / 1000)
    for i in lv: me.vertices[i].co += db
    gi = [i for i, m in enumerate(me.materials) if m and m.name == 'M_CkGlass'][0]
    gv = set(); ov2 = set()
    for p in me.polygons: (gv if p.material_index == gi else ov2).update(p.vertices)
    assert not (gv & ov2), 'glass vertices shared'
    dg = body.matrix_world.to_3x3().inverted() @ (n * GLS_MM / 1000)
    for i in gv: me.vertices[i].co += dg
    lcd.data.update(); me.update()
    # report: planes along n near the LCD after the move
    big2 = max(lcd.data.polygons, key=lambda p: p.area); c1 = lcd.matrix_world @ big2.center
    planes = {}
    for p in me.polygons:
        pc = body.matrix_world @ p.center; pn = (body.matrix_world.to_3x3() @ p.normal).normalized()
        d = pc - c0
        if (d - n * d.dot(n)).length < 0.03 and abs(pn.dot(n)) > 0.9:
            planes.setdefault(me.materials[p.material_index].name, set()).add(round(d.dot(n) * 1000, 2))
    R[s] = {'normal': [round(x, 3) for x in n], 'lcd_front_mm': round((c1 - c0).dot(n) * 1000, 3), 'legend_verts': len(lv),
            'planes_mm_vs_old_lcd_front': {k: sorted(v) for k, v in planes.items()}}
    body['chrono_r2'] = 'v1.92 2026-11-18: LCD +0.8 mm, legends +0.5 mm, glass +0.85 mm along the face normal (1.0 mm off the face plate; F/O clock flicker)'
after = {ob.name: fp(ob) for ob in bpy.data.objects}
R['objects_changed'] = sorted(k for k in before if before[k] != after[k])
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True)
R['out'] = OUT; R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print('CHRONO_BUILD_DONE', json.dumps(R))
