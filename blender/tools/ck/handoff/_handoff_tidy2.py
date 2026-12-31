# Hand-off v2 split files: drop packed images no object uses any more (left over from the other half), report the README; save.
# usage: blender -b <split file> --factory-startup --python _handoff_tidy2.py -- <out.json>
import bpy, json, sys
D = bpy.data; R = {'removed': []}
for im in list(D.images):
    if im.library is None and im.users == 0 and im.name not in ('Render Result', 'Viewer Node'):
        R['removed'].append(im.name); D.images.remove(im)
t = D.texts.get('HANDOFF_README'); R['readme_tail'] = t.as_string()[-900:] if t else None; R['texts'] = [x.name for x in D.texts]
bpy.ops.wm.save_mainfile(); R['saved'] = D.filepath
json.dump(R, open(sys.argv[-1], 'w'), indent=0)
