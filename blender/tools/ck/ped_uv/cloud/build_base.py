# base material maps for a texture set from its Blender UV dump (polygons on UV_TEX, 4x supersampled), padded 16 px into empty space.
# usage: python3 build_base.py SET DUMP OUTDIR [SIZE]   (SET = AVX | STBY | PED | EFB; SIZE default 2048)
import json, sys, os, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
SET, DUMP, OUT = sys.argv[1], sys.argv[2], sys.argv[3]; os.makedirs(OUT, exist_ok=True)
# sRGB albedo (= the current Blender material colours), roughness, metallic
TABS = {
 'AVX': {'M_FGP_Body': ((89, 89, 93), 0.58, 0.0), 'M_FGP_Bezel': ((63, 63, 66), 0.60, 0.0), 'M_OH_Back': ((39, 39, 44), 0.70, 0.0),
         'M_FGP_Btn': ((53, 53, 56), 0.50, 0.0), 'M_OH_Knob': ((69, 69, 72), 0.50, 0.0), 'M_OH_KnobLine': ((246, 246, 243), 0.50, 0.0),
         'M_FGP_Arrow': ((173, 173, 173), 0.50, 0.0), 'M_LC60_Body': ((63, 63, 66), 0.60, 0.0), 'M_LC60_Face': ((85, 85, 89), 0.55, 0.0),
         'M_LC60_Btn': ((101, 101, 105), 0.50, 0.0), 'M_CDH_Body': ((124, 129, 129), 0.60, 0.0), 'M_CDH_Frame': ((170, 173, 173), 0.55, 0.0),
         'M_CDH_Btn': ((97, 101, 101), 0.50, 0.0)},
 'PED': {'M_PedUnit': ((85, 85, 89), 0.60, 0.0), 'M_PedUnitFace': ((101, 103, 106), 0.58, 0.0), 'M_PedSlot': ((25, 25, 29), 0.85, 0.0),
         'M_PedKey': ((69, 69, 72), 0.50, 0.0), 'M_PedKnob': ((69, 69, 72), 0.50, 0.0), 'M_PedKnobLine': ((246, 246, 243), 0.50, 0.0),
         'M_PedDzus': ((60, 60, 63), 0.45, 0.0), 'M_PedGrey': ((173, 177, 182), 0.55, 0.0), 'M_PedKeyBar': ((188, 189, 188), 0.50, 0.0),
         'M_PedRecess': ((33, 33, 36), 0.85, 0.0)},
 'EFB': {'M_EFB_Case': ((60, 60, 63), 0.55, 0.0), 'M_EFB_CaseDark': ((39, 39, 41), 0.60, 0.0), 'M_EFB_Plate': ((173, 175, 179), 0.45, 0.0),
         'M_EFB_Mount': ((75, 75, 77), 0.55, 0.0), 'M_EFB_Cup': ((89, 89, 93), 0.45, 0.0), 'M_EFB_Ball': ((48, 48, 53), 0.70, 0.0),
         'M_EFB_Metal': ((196, 197, 200), 0.35, 0.9)},
 'STBY': {'M_IN_Case': ((80, 80, 82), 0.65, 0.0), 'M_STBY_BezelA': ((63, 63, 66), 0.58, 0.0), 'M_STBY_BezelB': ((41, 41, 43), 0.58, 0.0),
          'M_STBY_Ring': ((25, 25, 27), 0.55, 0.0), 'M_STBY_Mask': ((31, 31, 34), 0.80, 0.0), 'M_GP_Screw': ((160, 162, 166), 0.40, 0.85),
          'M_STBY_Plane': ((249, 206, 69), 0.45, 0.0), 'M_STBY_PlaneK': ((29, 29, 29), 0.60, 0.0), 'M_STBY_Flag': ((231, 89, 80), 0.55, 0.0),
          'M_STBY_Knob': ((44, 44, 47), 0.50, 0.0), 'M_OH_KnobLine': ((246, 246, 243), 0.50, 0.0), 'M_CMP_Body': ((48, 48, 53), 0.45, 0.0),
          'M_CMP_Interior': ((22, 22, 24), 0.90, 0.0), 'M_OH_Back': ((39, 39, 44), 0.70, 0.0), 'M_OH_Chrome': ((234, 235, 237), 0.15, 1.0),
          'M_CMP_Plate': ((203, 208, 212), 0.55, 0.0), 'M_CMP_Bayonet': ((111, 111, 115), 0.35, 0.9), 'M_CMP_CardBlk': ((36, 36, 39), 0.70, 0.0)}}
TAB = TABS[SET]; MATS = list(TAB); lab = {m: i + 1 for i, m in enumerate(MATS)}
S = int(sys.argv[4]) if len(sys.argv) > 4 else 2048; SS = 4 if S <= 2048 else 2; B = S * SS
J = json.load(open(DUMP))
L = Image.new('L', (B, B), 0); d = ImageDraw.Draw(L); miss = {}
for n, faces in J.items():
    for f in faces:
        uv, mat = f[:-2], f[-1]
        if mat not in lab: miss[mat] = miss.get(mat, 0) + 1; continue
        if len(uv) >= 3: d.polygon([(u * B, (1 - v) * B) for u, v in uv], fill=lab[mat])
a = np.asarray(L)
cov = np.zeros((len(MATS) + 1, S, S), np.float32)
for k in range(len(MATS) + 1): cov[k] = (a == k).reshape(S, SS, S, SS).mean(axis=(1, 3))
inside = cov[0] < 0.999
dist, (iy, ix) = ndimage.distance_transform_edt(~inside, return_indices=True)
pad = (~inside) & (dist <= 16)
for k in range(1, len(MATS) + 1):
    c = cov[k]; c2 = c.copy(); c2[pad] = c[iy[pad], ix[pad]]; cov[k] = c2
tot = cov[1:].sum(0); w = np.where(tot > 0, cov[1:] / np.maximum(tot, 1e-6), 0)
def lin(c): c = np.asarray(c) / 255.0; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def srgb(x): return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 0), 1 / 2.4) - 0.055)
alb = np.zeros((S, S, 3)); rough = np.zeros((S, S)); metal = np.zeros((S, S))
for i, m in enumerate(MATS):
    c, r, mt = TAB[m]; alb += w[i][..., None] * lin(c); rough += w[i] * r; metal += w[i] * mt
empty = tot <= 0
c0, r0, m0 = TAB[MATS[0]]; alb[empty] = lin(c0); rough[empty] = r0
Image.fromarray((srgb(alb) * 255 + 0.5).clip(0, 255).astype(np.uint8)).save(os.path.join(OUT, '%s_base_albedo.png' % SET))
Image.fromarray((rough * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, '%s_base_roughness.png' % SET))
Image.fromarray((metal * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, '%s_base_metallic.png' % SET))
print(SET, {m: round(float(cov[i + 1].sum() / S / S * 100), 2) for i, m in enumerate(MATS)}, 'empty %', round(float(empty.mean() * 100), 1), 'missing', miss)
