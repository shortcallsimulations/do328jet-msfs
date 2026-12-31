# MSFS textures from Painter's glTF export: <SET>_baseColor_1001.png, <SET>_occlusionRoughnessMetallic_1001.png -> DO328_<SET>_ALBD.PNG /
# DO328_<SET>_COMP.PNG (Asobo MTL_BITMAP_METAL_ROUGH_AO: R AO, G roughness, B metallic).  AO softened 0.5 + 0.5 AO (the sim adds its own
# screen-space AO; Painter's self-occlusion bake runs dark in slots), knobs / buttons / card / flag AO >= 0.85 (as DU keys / knob).
# usage: python3 make_final.py SET SRCDIR DUMP OUTDIR [SIZE]   (SET = AVX | STBY | PED | EFB; SIZE default 2048)
import sys, os, json, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
SET, SRC, DUMP, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True)
BRIGHT = {'AVX': {'M_FGP_Btn', 'M_OH_Knob', 'M_OH_KnobLine', 'M_FGP_Arrow', 'M_LC60_Btn', 'M_CDH_Btn'},
          'STBY': {'M_STBY_Knob', 'M_OH_KnobLine', 'M_STBY_Flag', 'M_STBY_Plane', 'M_STBY_PlaneK', 'M_CMP_CardBlk'},
          'PED': {'M_PedKey', 'M_PedKnob', 'M_PedKnobLine', 'M_PedKeyBar'},
          'EFB': set()}[SET]
S = int(sys.argv[5]) if len(sys.argv) > 5 else 2048
alb = Image.open(os.path.join(SRC, '%s_baseColor_1001.png' % SET)).convert('RGB')
orm = np.asarray(Image.open(os.path.join(SRC, '%s_occlusionRoughnessMetallic_1001.png' % SET)).convert('RGB')).astype(np.float32) / 255
assert alb.size == (S, S) and orm.shape[:2] == (S, S)
M = Image.new('L', (S, S), 0); d = ImageDraw.Draw(M)
for n, faces in json.load(open(DUMP)).items():
    for f in faces:
        if f[-1] in BRIGHT and len(f) - 2 >= 3: d.polygon([(u * S, (1 - v) * S) for u, v in f[:-2]], fill=255)
m = ndimage.binary_dilation(np.asarray(M) > 0, iterations=4).astype(np.float32)
ao = 0.5 + 0.5 * orm[..., 0]
ao = np.maximum(ao, 0.85 * m)
out = np.stack([ao, orm[..., 1], orm[..., 2]], -1)
Image.fromarray((out * 255 + 0.5).clip(0, 255).astype(np.uint8)).save(os.path.join(OUT, 'DO328_%s_COMP.PNG' % SET))
alb.save(os.path.join(OUT, 'DO328_%s_ALBD.PNG' % SET))
open(os.path.join(OUT, 'DO328_%s_ALBD.PNG.xml' % SET), 'w', newline='\n').write('<BitmapConfiguration>\n\t<BitmapSlot>MTL_BITMAP_DECAL0</BitmapSlot>\n\t<ForceNoAlpha>true</ForceNoAlpha>\n</BitmapConfiguration>\n')
open(os.path.join(OUT, 'DO328_%s_COMP.PNG.xml' % SET), 'w', newline='\n').write('<BitmapConfiguration>\n\t<BitmapSlot>MTL_BITMAP_METAL_ROUGH_AO</BitmapSlot>\n\t<ForceNoAlpha>true</ForceNoAlpha>\n</BitmapConfiguration>\n')
a = np.asarray(alb).astype(np.float64)
print(SET, 'AO mean', round(float(ao.mean()), 3), 'rough mean', round(float(orm[..., 1].mean()), 3), 'metal max', round(float(orm[..., 2].max()), 3),
      'bright px %', round(float(m.mean() * 100), 2), 'albedo mean', a.reshape(-1, 3).mean(0).round(1).tolist(), 'sum', int(a.sum()))
