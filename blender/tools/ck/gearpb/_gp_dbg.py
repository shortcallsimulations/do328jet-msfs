# debug: faces of the gp patch body outside the plate outline (|x| > 29.75 mm) -> material, centroid, normal.  Never saves.
import bpy, sys, json
A = json.loads(open(sys.argv[sys.argv.index('--')+1], encoding='utf-8').read())
g = {'__name__': '__gpdbg__', 'ARGS': {}}; exec(compile(open(A['patch'], encoding='utf-8').read(), A['patch'], 'exec'), g)
me = bpy.data.objects['CKPT_GearPanel'].data; out = []
for p in me.polygons:
    c = p.center*1000
    vs = [me.vertices[i].co*1000 for i in p.vertices]
    if min(v.x for v in vs) < -29.75:
        out.append([me.materials[p.material_index].name, [round(c.x, 2), round(c.y, 2), round(c.z, 2)], [round(x, 2) for x in p.normal], len(p.vertices),
                    round(min(v.x for v in vs), 2)])
json.dump({'n': len(out), 'faces': out[:60]}, open(A['out'], 'w'), indent=0)
