# DO328JET ext5 - wrapper: run the ext5 item modules (+ the texture-prep clean) in one review / apply phase.
import importlib
MODS = ['_ext5_items', '_ext5_items2']
def _m(n):
    m = importlib.import_module(n); importlib.reload(m); return m
def check(args=None):
    c = {n: _m(n).check(args) for n in (args or {}).get('mods', MODS)}
    c['_ext5_topo'] = _m('_ext5_topo').check(args)          # winding / duplicate / inside-out flags left on the exterior
    return c
def run_and_check(args=None):
    args = args or {}; out = {}
    for n in args.get('mods', MODS):
        out[n] = _m(n).run(args.get(n, {}))
    out['check'] = check(args)
    return out
def run_all(args=None):
    """items batch 1 + 2, then the texture-prep freeze / clean over every visible exterior mesh (incl. the new parts), the topology
    pass (normals that bake correctly), then checks"""
    args = args or {}; out = {}
    for n in args.get('mods', MODS):
        out[n] = _m(n).run(args.get(n, {}))
    out['clean'] = _m('_ext5_clean').run(args.get('_ext5_clean', {}))
    out['topo'] = _m('_ext5_topo').run(args.get('_ext5_topo', {}))      # after the freeze: sheets, winding, inside-out parts
    out['check'] = check(args)
    return out
