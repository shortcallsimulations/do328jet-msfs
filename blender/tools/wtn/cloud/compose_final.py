# Final MSFS maps for WINGS / TAIL / NACELLES (4K):
#   ALBD (sRGB, 8-bit) = sRGB( lin(base_srgb) x lin(grime_mult_srgb) ) - what the Painter layer stack computes (the 12.2 projects are OCIO
#        colour managed and export BaseColor as LINEAR 8-bit, which MSFS would show too dark; composing here keeps full precision)
#   COMP (data) = the Painter 'Unreal Engine (Packed)' OcclusionRoughnessMetallic export (R baked AO with occluders, G roughness, B metal)
#   cross-check: the Painter linear BaseColor export vs lin(ALBD) on covered texels.
#   usage: python3 compose_final.py <SET> <painter_basecolor_linear.png> <painter_orm.png> <base_dir> <cov.npy> <out_dir> <PFX>
import sys, json, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
S, PBC, PORM, BD, COVF, OUTD, PFX = sys.argv[1:8]
def s2l(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def l2s(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
b0 = np.array(Image.open('%s/%s_base_color_srgb.png' % (BD, S))).astype(np.float64) / 255
gm = np.array(Image.open('%s/%s_grime_mult_srgb.png' % (BD, S))).astype(np.float64) / 255
lin = s2l(b0) * s2l(gm); albd = np.round(l2s(lin) * 255).astype(np.uint8)
Image.fromarray(albd, 'RGB').save('%s/DO328_%s_ALBD.PNG' % (OUTD, PFX))
orm = np.array(Image.open(PORM).convert('RGB')); Image.fromarray(orm, 'RGB').save('%s/DO328_%s_COMP.PNG' % (OUTD, PFX))
cov = np.load(COVF); pbc = np.array(Image.open(PBC).convert('RGB')).astype(np.float64) / 255
d = np.abs(pbc[cov] - s2l(albd[cov] / 255.0))
r0 = np.array(Image.open('%s/%s_base_roughness.png' % (BD, S))).astype(np.float64) / 255; ra = np.array(Image.open('%s/%s_grime_rough_add.png' % (BD, S))).astype(np.float64) / 255
m0 = np.array(Image.open('%s/%s_base_metallic.png' % (BD, S))).astype(np.float64) / 255
R = {'set': S, 'painter_linear_vs_albd': {'mean': float(d.mean()), 'p99': float(np.percentile(d, 99)), 'max': float(d.max())},
     'rough_vs_inputs_max': float(np.abs(orm[cov, 1] / 255 - np.clip(r0[cov] + ra[cov], 0, 1)).max()), 'metal_vs_inputs_max': float(np.abs(orm[cov, 2] / 255 - m0[cov]).max()),
     'ao_mean_cov': float(orm[cov, 0].mean() / 255), 'albd_mean_cov': [float(x) for x in albd[cov].mean(0) / 255]}
json.dump(R, open('%s/DO328_%s_final.json' % (OUTD, PFX), 'w'), indent=1); print(json.dumps(R))
