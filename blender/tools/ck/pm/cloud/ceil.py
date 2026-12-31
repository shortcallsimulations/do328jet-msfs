import sys; sys.path.insert(0, '.')
from sh import *
from PIL import Image
R = '/tmp/claude-0/pm/'
P = Image.open(R + 'hqif_left.jpg').convert('RGB'); M = Image.open('/mnt/user-data/uploads/do328jet/blender/review/pm/b5/ceilL2_full_ev.png').convert('RGB')
P, sp = fit(P); M, sm = fit(M)
cp = {1: (420, 318), 2: (430, 372), 3: (245, 250), 4: (70, 520), 5: (300, 130), 6: (655, 470)}
cm = {1: (750, 500), 2: (520, 470), 3: (650, 75), 4: (230, 600), 5: (300, 330), 6: (720, 640)}
for n, xy in cp.items(): callout(P, n, (xy[0] * sp, xy[1] * sp))
for n, xy in cm.items(): callout(M, n, (xy[0] * sm, xy[1] * sm))
tag(P, 'PHOTO (in flight, behind the captain)'); tag(M, 'MODEL, similar viewpoint', pos='bl')
V = Image.open(R + 'hq_visor.jpg').convert('RGB'); V, sv = fit(V); tag(V, 'PHOTO, another aircraft: stowed visor'); callout(V, 4, (380 * sv, 440 * sv))
L = [(1, 'Visor rail: real rail is one straight run at constant height above the window heads, from the side window to the side of the overhead console. Model rail drops onto the windshield head (about 1 cm low outboard, 4 cm low inboard) and runs down to the console\'s bottom corner.', RED),
     (2, 'Header strip: a light-grey band under the rail that the A-post lining blends into. The model has no band; the rail sits on the frames.', RED),
     (3, 'Reading light: real one is a black ribbed swivel spot under a soft bulge near the outboard ceiling edge, just aft of the A-post top. Model has a small white puck in the middle of the ceiling panel.', RED),
     (4, 'Sun visors: none in the model. The photos show two styles: a blue tinted see-through visor on a round pivot knob, and an opaque grey visor stowed against the ceiling.', RED),
     (5, 'Ceiling panel: model outlines a large triangular pad with a black seam; the real ceiling reads as one smooth panel with no dark seam.', RED),
     (6, 'A-post: two compass-correction cards and a small round button near the top (also on the window-frame sheet).', RED),
     (None, 'This model view is a look-alike, not a solved camera, so judge shapes and placement, not exact pixels. The rail height is measured on the solved camera (window-frame sheet).', YEL)]
out = stack([header('Cockpit ceiling', 'In-flight photo vs the model from a similar spot, plus a second aircraft for the stowed visor.'), P, M, V, textblock(L, title='What differs')])
out.save('/mnt/user-data/outputs/pm_audit/3_ceiling.jpg', quality=86); print(out.size)
