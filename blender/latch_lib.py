# DO328JET - flush push-button latch ("Kartek"-style, the author 2026-10-05: round button with 2 dimples in a bezel).
# Self-contained (math + mathutils only) so both MB implementations (eng_lib.MB and build_nose.MB) can use it:
#   for V, F, role in pushbutton_parts(P, N, xdir): mb.add(V, F, MATS[role])      role: 'bezel' | 'button' | 'dimple'
# P = point on the outer surface, N = outward unit normal, xdir = in-plane direction of the dimple pair (fore-aft).
# Exterior: bezel ring flush with the skin (top +top_h), button face recessed `recess` below the bezel top, two shallow
# conical dimples on the button face.  The parts reach `depth` below the surface so they close cleanly into the panel.
import math
from mathutils import Vector

def _frame(N, xdir):
    z = Vector(N).normalized(); x = Vector(xdir)-Vector(xdir).dot(z)*z
    if x.length < 1e-6: x = Vector((1, 0, 0))-Vector((1, 0, 0)).dot(z)*z
    x.normalize(); y = z.cross(x); return x, y, z
def _ring(c, x, y, r, n):
    return [c+r*(math.cos(2*math.pi*k/n)*x+math.sin(2*math.pi*k/n)*y) for k in range(n)]
def _annulus_solid(c, x, y, z, r_out, r_in, h_top, h_bot, n):
    """closed annular ring between heights h_bot..h_top along z"""
    rings = [_ring(c+z*h_top, x, y, r_out, n), _ring(c+z*h_top, x, y, r_in, n),
             _ring(c+z*h_bot, x, y, r_in, n), _ring(c+z*h_bot, x, y, r_out, n)]
    V = [tuple(p) for r in rings for p in r]; F = []
    for a in range(4):
        b = (a+1) % 4
        F += [(a*n+k, a*n+(k+1) % n, b*n+(k+1) % n, b*n+k) for k in range(n)]
    return V, F
def _disc_solid(c, x, y, z, r, h_top, h_bot, n):
    top = _ring(c+z*h_top, x, y, r, n); bot = _ring(c+z*h_bot, x, y, r, n)
    V = [tuple(p) for p in top+bot]
    F = [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)]
    F.append(tuple(range(n))); F.append(tuple(reversed(range(n, 2*n))))
    return V, F
def pushbutton_parts(P, N, xdir, od=0.026, bd=0.018, recess=0.0007, top_h=0.0003, depth=0.004, dimple_d=0.0034,
                     dimple_sep=0.0085, dimple_h=0.0006, n=28):
    """Returns [(V, F, role), ...] for one push-button latch head."""
    P = Vector(P); x, y, z = _frame(N, xdir); out = []
    # bezel ring (outer lip slightly chamfered: outer radius at the top a little smaller)
    V, F = _annulus_solid(P, x, y, z, od/2, bd/2+0.0004, top_h, -depth, n)
    for i in range(n): V[i] = tuple(P+z*top_h+(Vector(V[i])-(P+z*top_h))*((od/2-0.0006)/(od/2)))
    out.append((V, F, 'bezel'))
    # button: face recessed below the bezel top
    out.append((*_disc_solid(P, x, y, z, bd/2, top_h-recess, -depth+0.0005, n), 'button'))
    # two dimples: thin dark discs on the button face (the depression itself goes in the normal map)
    for s in (-1, 1):
        c = P+x*(s*dimple_sep/2)
        out.append((*_disc_solid(c, x, y, z, dimple_d/2, top_h-recess+0.0001, top_h-recess-0.0002, 12), 'dimple'))
    return out
