import json, sys, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, 'jn'); import sec as SC
SC.S = json.load(open(sys.argv[3] if len(sys.argv) > 3 else '/mnt/user-data/uploads/do328jet/blender/tools/ck/cr/_cr_surveyGS.json'))
SC.MC.update({'M_GS_Under': '#3050a0', 'M_CkGlare': '#2040ff'})
xs = [float(v) for v in sys.argv[1].split(',')]
n = len(xs); cols = 2; rows = (n+1)//2
fig, axs = plt.subplots(rows, cols, figsize=(14, 3.6*rows), dpi=100)
for ax, x0 in zip(axs.ravel(), xs):
    # window follows the windshield bottom: sta of glass bottom at this BL
    ys = 2.770+0.86926*(max(x0, 0.06)-0.06)
    SC.plot(ax, x0, xl=(ys-0.25, ys+0.35), yl=(2.70, 3.00))
for ax in axs.ravel()[n:]: ax.axis('off')
fig.tight_layout(); fig.savefig(sys.argv[2])
