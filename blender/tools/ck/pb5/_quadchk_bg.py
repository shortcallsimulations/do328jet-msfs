# DO328JET v0.83: run _quadchk.py on the saved main file in background Blender (read only, nothing saved)
import bpy, json
g = {'__name__': '__main__'}
exec(open(r"C:\dev\do328jet\blender\_quadchk.py", encoding='utf-8').read(), g)
json.dump(g['result'], open(r"C:\dev\do328jet\blender\tools\ck\pb5\_quadchk_v083.json", 'w'), indent=1, default=str)
print('QUADCHK_DONE')
