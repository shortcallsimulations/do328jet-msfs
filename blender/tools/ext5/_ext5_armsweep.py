# cargo-door arm: try several inboard shifts; per shift: parts outside the skin at frame 0 + arm overlaps through the swing (BACKGROUND, read-only)
#   blender -b <main.blend> --python _ext5_armsweep.py -- <out.json>
import bpy, sys, json
OUT = sys.argv[sys.argv.index('--')+1]
sys.path.insert(0, r"C:\dev\do328jet\blender\tools\ext5")
import _ext5_items as I
from mathutils.bvhtree import BVHTree
sc = bpy.context.scene
ENV = ['FUS_Fuselage', 'DOOR_Baggage_L', 'DOOR_BaggageLiner_L', 'BAG_Jamb', 'BAG_Walls', 'BAG_Lining']
PARTS = ['DOOR_BaggageArm_L', 'DOOR_BaggageArmFitting_L', 'DOOR_BaggageArmBracket_L']
rep = {}
for dx in (-0.012, -0.016, -0.019, -0.022, -0.026, -0.030):
    r = {}; I.tuck_arms(r, dx_bag=dx, dx_svc=0.0)
    sc.frame_set(0)
    out = I._outside_count(PARTS, ['FUS_Fuselage', 'DOOR_Baggage_L'], 1)
    ov = {}
    for f in (0, 60, 70, 75, 80, 85, 90, 95, 100):
        sc.frame_set(f); ta = I.bvh(['DOOR_BaggageArm_L']); row = {}
        for n in ENV:
            k = len(ta.overlap(I.bvh([n])))
            if k: row[n] = k
        ov[f] = row
    rep['%.3f' % dx] = {'outside': out, 'arm_overlaps': ov}
    I.tuck_arms({}, dx_bag=-dx, dx_svc=0.0); sc.frame_set(0)
json.dump(rep, open(OUT, 'w'), indent=1)
