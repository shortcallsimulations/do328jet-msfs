# seatcfg: render one seat layout - hides the other layouts' group subtrees (CAB_LayA-D + children) and LH placard variants, and every
# PSU lit twin, then runs the standard cabin review renderer.  Tag = L31 | L30 | L32 | before (unchanged file).
#   blender -b <file> --factory-startup --python _seatcfg_rend.py -- <args.json> <out_dir> <tag>
import bpy, sys
_a = sys.argv[sys.argv.index('--') + 1:]; _tag = _a[2]
_HIDE = {'L31': ('CAB_LayB', 'CAB_LayD', 'CAB_RowPlac_L30', 'CAB_RowPlac_L32'),
         'L30': ('CAB_LayA', 'CAB_LayD', 'CAB_RowPlac_L31', 'CAB_RowPlac_L32'),
         'L32': ('CAB_LayB', 'CAB_LayC', 'CAB_RowPlac_L31', 'CAB_RowPlac_L30')}.get(_tag, ())
_n = 0
def _hide_tree(o):
    global _n
    o.hide_render = True; _n += 1
    for c in o.children: _hide_tree(c)
for _nm in _HIDE:
    _o = bpy.data.objects.get(_nm)
    if _o is not None: _hide_tree(_o)
for _o in bpy.data.objects:
    if _o.name.startswith('CAB_PSU_') and any(k in _o.name for k in ('RdgLit', 'CallLit', 'LitNS', 'LitFSB')): _o.hide_render = True
print('SEATCFG_LAYOUT', _tag, 'hidden', _n)
exec(open(r"C:\dev\do328jet\blender\tools\ck\cab\_cab_rend_bg.py", encoding='utf-8').read())
