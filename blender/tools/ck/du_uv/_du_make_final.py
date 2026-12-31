# DU bezel textures for MSFS: Painter glTF export (baseColor, occlusionRoughnessMetallic) -> DO328_DU_BEZEL_ALBD.PNG / _COMP.PNG
# COMP = Asobo MTL_BITMAP_METAL_ROUGH_AO: R ambient occlusion, G roughness, B metallic.  AO softened (0.5 + 0.5 AO: the sim adds its own
# screen-space AO; Painter's self-occlusion bake runs dark in the key slots / knob), photocell AO 1 (the author: 'almost opaque white'),
# keys / knob AO >= 0.85.
import numpy as np
from PIL import Image
SRC = '/mnt/user-data/uploads/do328jet_tex/export/du_v1/'
alb = Image.open(SRC + 'DU_baseColor.png').convert('RGB')
orm = np.asarray(Image.open(SRC + 'DU_occlusionRoughnessMetallic.png').convert('RGB')).astype(np.float32) / 255
cell = np.asarray(Image.open('masks/DU_mask_cell.png')).astype(np.float32) / 255
key = np.asarray(Image.open('masks/DU_mask_key.png')).astype(np.float32) / 255
ao = 0.5 + 0.5 * orm[..., 0]
ao = np.maximum(ao, 0.85 * key + 0 * (1 - key))
ao = ao * (1 - cell) + 1.0 * cell
out = np.stack([ao, orm[..., 1], orm[..., 2]], -1)
Image.fromarray((out * 255 + 0.5).clip(0, 255).astype(np.uint8)).save('final/DO328_DU_BEZEL_COMP.PNG')
alb.save('final/DO328_DU_BEZEL_ALBD.PNG')
open('final/DO328_DU_BEZEL_ALBD.PNG.xml', 'w', newline='\n').write('<BitmapConfiguration>\n\t<BitmapSlot>MTL_BITMAP_DECAL0</BitmapSlot>\n\t<ForceNoAlpha>true</ForceNoAlpha>\n</BitmapConfiguration>\n')
open('final/DO328_DU_BEZEL_COMP.PNG.xml', 'w', newline='\n').write('<BitmapConfiguration>\n\t<BitmapSlot>MTL_BITMAP_METAL_ROUGH_AO</BitmapSlot>\n\t<ForceNoAlpha>true</ForceNoAlpha>\n</BitmapConfiguration>\n')
print('AO mean', round(float(ao.mean()), 3), 'cell AO', round(float(ao[cell > 0.9].mean()), 3))
