# EFB "like new" (the author 10-22: "iPad material can look more like its new"): pass-1 Painter export blended back toward the clean base maps -
# 20 % of the wear / dust colour, 30 % of the roughness breakup kept; metal = base; AO = the bake (unchanged).
import numpy as np, os
from PIL import Image
B = '/home/claude/do328/efb/base/'; P = '/mnt/user-data/uploads/do328jet_tex/export/_preview_efb_r1/'; O = '/home/claude/do328/efb/new_r2/'
ab = np.asarray(Image.open(B + 'EFB_base_albedo.png').convert('RGB')).astype(np.float32)
rb = np.asarray(Image.open(B + 'EFB_base_roughness.png').convert('L')).astype(np.float32)
mb = np.asarray(Image.open(B + 'EFB_base_metallic.png').convert('L')).astype(np.float32)
a1 = np.asarray(Image.open(P + 'EFB_baseColor_1001.png').convert('RGB')).astype(np.float32)
o1 = np.asarray(Image.open(P + 'EFB_occlusionRoughnessMetallic_1001.png').convert('RGB')).astype(np.float32)
a2 = ab + 0.20 * (a1 - ab); r2 = rb + 0.30 * (o1[..., 1] - rb)
orm = np.dstack([o1[..., 0], r2, mb])
Image.fromarray(a2.round().clip(0, 255).astype(np.uint8)).save(O + 'EFB_baseColor_1001.png')
Image.fromarray(orm.round().clip(0, 255).astype(np.uint8)).save(O + 'EFB_occlusionRoughnessMetallic_1001.png')
d = np.abs(a1 - ab).mean(); print('wear colour delta r1 %.2f -> r2 %.2f (8-bit mean)' % (d, np.abs(a2 - ab).mean()), 'rough mean r1 %.3f r2 %.3f base %.3f' % (o1[..., 1].mean() / 255, r2.mean() / 255, rb.mean() / 255))
