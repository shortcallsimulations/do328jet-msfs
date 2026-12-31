exec(open(r"C:\dev\do328jet\blender\tools\ck\pm\_rc_lib.py").read())
import json
res=[]
for y in range(300,3801,150):
    for x in range(200,5700,150):
        nm,l=first(x,y,skip_glass=True)
        if nm and not nm.startswith('EXT') and l is not None and (l-C).length<3.0:
            res.append([x,y,nm,[round(c,5) for c in l]])
with open(r"C:\dev\do328jet\blender\tools\ck\pm\_rc_grid_out.json",'w',newline='') as f: json.dump(res,f)
result={'n':len(res)}
