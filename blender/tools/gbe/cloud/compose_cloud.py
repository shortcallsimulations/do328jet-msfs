# Final MSFS maps for a gbe set straight from the paint bitmaps (no Painter export round trip - the device upload is slow):
#   ALBD = sRGB( lin(base) x lin(grime_mult) )  (= what the Painter stack computes; checked on GEAR_BAYS: mean 0.0018 vs the export)
#   COMP = (AO from the Painter occluder bake, clip(roughness + grime add), metallic)
#   python3 compose_cloud.py <SET> <paint_dir> <ao.png> <out_dir> <PFX>
import sys, json, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
S, PD, AOP, OUTD, PFX = sys.argv[1:6]
def s2l(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def l2s(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
ld = lambda f: np.array(Image.open('%s/%s_%s.png' % (PD, S, f))).astype(np.float64) / 255
albd = np.round(l2s(s2l(ld('base_color_srgb')) * s2l(ld('grime_mult_srgb'))) * 255).astype(np.uint8)
ao = np.array(Image.open(AOP).convert('L')).astype(np.uint8)
ro = np.round(np.clip(ld('base_roughness') + ld('grime_rough_add'), 0, 1) * 255).astype(np.uint8); me = np.round(ld('base_metallic') * 255).astype(np.uint8)
# r2: infinite padding (every texel outside the UV coverage = its nearest covered texel; Painter's export does the same) - keeps the
# mip levels free of dark background bleeding into the islands at distance
from scipy import ndimage
cov = np.load('%s/%s_cov.npy' % (PD, S)); _, (iy, ix) = ndimage.distance_transform_edt(~cov, return_indices=True)
albd = albd[iy, ix]; ao = ao[iy, ix]; ro = ro[iy, ix]; me = me[iy, ix]
Image.fromarray(albd, 'RGB').save('%s/DO328_%s_ALBD.PNG' % (OUTD, PFX)); Image.fromarray(np.stack([ao, ro, me], -1), 'RGB').save('%s/DO328_%s_COMP.PNG' % (OUTD, PFX))
json.dump({'set': S, 'albd_mean_cov': [float(x) for x in albd[cov].mean(0) / 255], 'ao_mean_cov': float(ao[cov].mean() / 255),
           'rough_mean_cov': float(ro[cov].mean() / 255), 'metal_mean_cov': float(me[cov].mean() / 255)}, open('%s/DO328_%s_final.json' % (OUTD, PFX), 'w'), indent=1)
print('ok')
