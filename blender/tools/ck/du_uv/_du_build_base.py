# DU bezel base material maps from the Blender materials (exact UV triangles, 4x supersampled), padded 16 px into empty space.
import json, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
J = json.load(open('/mnt/user-data/uploads/do328jet/blender/tex/du/du_uv_tris.json'))
S = 2048; SS = 4; B = S * SS
MATS = ['M_DU_Face', 'M_DU_Strip', 'M_DU_Mask', 'M_DU_Cell', 'M_DU_Key', 'M_GP_Screw', 'M_DU_Logo']
lab = {m: i + 1 for i, m in enumerate(MATS)}
L = Image.new('L', (B, B), 0); d = ImageDraw.Draw(L)
for n, v in J.items():
    for t in v['tris']:
        uv = t[1:7]; d.polygon([(uv[0] * B, (1 - uv[1]) * B), (uv[2] * B, (1 - uv[3]) * B), (uv[4] * B, (1 - uv[5]) * B)], fill=lab[t[0]])
# r3: the photocell's centre disc is modelled with M_DU_Mask (black pupil) - the author wants the whole sensor 'almost opaque white':
# Mask polygons inside the Cell ring (du_sensor_centre_tris.json, from Blender by position) are painted as Cell
SC = json.load(open('/mnt/user-data/uploads/do328jet/blender/tex/du/du_sensor_centre_tris.json'))
for n, v in SC.items():
    for uv in v['tris']:
        d.polygon([(uv[0] * B, (1 - uv[1]) * B), (uv[2] * B, (1 - uv[3]) * B), (uv[4] * B, (1 - uv[5]) * B)], fill=lab['M_DU_Cell'])
a = np.asarray(L)
cov = np.zeros((len(MATS) + 1, S, S), np.float32)
for k in range(len(MATS) + 1):
    cov[k] = (a == k).reshape(S, SS, S, SS).mean(axis=(1, 3))
inside = cov[0] < 0.999
# padding: empty pixels take the coverage of the nearest island pixel (16 px)
dist, (iy, ix) = ndimage.distance_transform_edt(~inside, return_indices=True)
pad = (~inside) & (dist <= 16)
for k in range(1, len(MATS) + 1):
    c = cov[k]; c2 = c.copy(); c2[pad] = c[iy[pad], ix[pad]]; cov[k] = c2
tot = cov[1:].sum(0); w = np.where(tot > 0, cov[1:] / np.maximum(tot, 1e-6), 0)
# material table: sRGB albedo, roughness, metallic (DU-870 bezel: dark charcoal satin paint, black matte screen mask, dark grey keys;
# r2 the author: 'the light sensor should be almost opaque white' - M_DU_Cell = the photocell at the lower inboard corner of the screen)
TAB = {'M_DU_Face': ((54, 56, 60), 0.60, 0.0), 'M_DU_Strip': ((47, 48, 51), 0.62, 0.0), 'M_DU_Mask': ((15, 15, 16), 0.80, 0.0),
       'M_DU_Cell': ((232, 232, 226), 0.25, 0.0), 'M_DU_Key': ((38, 39, 41), 0.52, 0.0), 'M_GP_Screw': ((62, 62, 64), 0.40, 0.85),
       'M_DU_Logo': ((225, 225, 225), 0.50, 0.0)}
def lin(c): c = np.asarray(c) / 255.0; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def srgb(x): return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)
alb = np.zeros((S, S, 3)); rough = np.zeros((S, S)); metal = np.zeros((S, S))
for i, m in enumerate(MATS):
    c, r, mt = TAB[m]; alb += w[i][..., None] * lin(c); rough += w[i] * r; metal += w[i] * mt
empty = tot <= 0
alb[empty] = lin((54, 56, 60)); rough[empty] = 0.6
Image.fromarray((srgb(alb) * 255 + 0.5).clip(0, 255).astype(np.uint8)).save('masks/DU_base_albedo_r3.png')
Image.fromarray((rough * 255 + 0.5).astype(np.uint8)).save('masks/DU_base_roughness_r3.png')
Image.fromarray((metal * 255 + 0.5).astype(np.uint8)).save('masks/DU_base_metallic_r3.png')
for i, m in enumerate(MATS):
    Image.fromarray((w[i] * 255 + 0.5).astype(np.uint8)).save('masks/DU_mask_%s.png' % m.split('_')[-1].lower())
print({m: round(float(cov[i + 1].sum()), 0) for i, m in enumerate(MATS)}, 'empty', int(empty.sum()))
