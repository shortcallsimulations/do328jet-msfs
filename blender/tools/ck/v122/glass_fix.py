"""DO328JET v1.22 - exterior glTF post-export fix: outer window glass as clear dielectric glass.

Why: the outer faces of the cabin windows and the windshield panes (MX_M_Glass_SS, MX_M_WSOut_L/R_SS) were exported as a near-black
METAL (metallic 1, base 0.018 / 0.022 / 0.026, roughness 0.06, alpha 0.12; msfs_export.py GLASS_PBR, v0.22).  A metal reflects with its
base colour as F0, so these reflect ~2 % of the sky at every angle: the windows read black from a distance, and close up the cockpit
barely shows (the author 2026-10-14 v0.84 item 9 and again 2026-10-25: 'the windows are still very dark from afar').
Fix: dielectric glass - metallic 0 (F0 0.04 with Fresnel: the sky shows at glancing angles like real windows), roughness 0.04, a light
blue-grey body (0.20 / 0.23 / 0.26) at alpha 0.20 so the interior still reads through.  ESTIMATED look values, to be tuned on the author's
screenshots.  Inner faces (MX_M_GlassIn_SS, MX_M_WSIn_*) and every extension (windshield_v3 wiper mask / rain) are untouched.
Run after EVERY exterior export (after boot_skin_fix.py and skin_bind_fix.py) until msfs_export.py GLASS_PBR carries these values:
    python glass_fix.py <in.gltf> <out.gltf>      (json only; copies nothing else)
"""
import json, sys

OUTER = ('MX_M_Glass_SS', 'MX_M_WSOut_L_SS', 'MX_M_WSOut_R_SS')
BASE, ALPHA, METAL, ROUGH = (0.20, 0.23, 0.26), 0.20, 0.0, 0.04


def fix(src, dst):
    g = json.load(open(src, encoding='utf-8'))
    done = []
    for m in g['materials']:
        if m.get('name') in OUTER:
            p = m.setdefault('pbrMetallicRoughness', {})
            p['baseColorFactor'] = [BASE[0], BASE[1], BASE[2], ALPHA]
            p['metallicFactor'] = METAL
            p['roughnessFactor'] = ROUGH
            done.append(m['name'])
    if sorted(done) != sorted(OUTER):
        raise SystemExit('outer glass materials found: %s' % done)
    json.dump(g, open(dst, 'w', encoding='utf-8'), separators=(',', ':'))
    return done


if __name__ == '__main__':
    print(fix(sys.argv[1], sys.argv[2]))
