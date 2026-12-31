# Zip the cockpit-only artist package (no cabin file, no reference photos).  usage: python _handoff_zip_cockpit.py
import zipfile, os, json, hashlib
P = r"D:\do328_work\handoff_v153\package_v2"; T = r"C:\dev\do328jet\blender\tools\ck\handoff"; Z = r"D:\do328_work\handoff_v153\DO328JET_Cockpit_Handoff_v2.zip"
F = ['DO328JET_Cockpit_Handoff.blend', 'DO328JET_InteriorRef.blend', 'DO328JET_ExteriorRef.blend', 'handoff_keep_list_cockpit.csv', 'handoff_keep_list_cockpit.json']
tmp = Z + '.part'
with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for f in F: z.write(os.path.join(P, f), 'DO328JET_Cockpit_Handoff_v2/' + f)
    z.write(os.path.join(T, 'HANDOFF_README_cockpit.txt'), 'DO328JET_Cockpit_Handoff_v2/HANDOFF_README.txt')
if os.path.exists(Z): os.remove(Z)
os.replace(tmp, Z)
with zipfile.ZipFile(Z) as z: names = [(i.filename, i.file_size, i.compress_size) for i in z.infolist()]; bad = z.testzip()
json.dump({'names': names, 'size': os.path.getsize(Z), 'testzip': bad}, open(Z + '.json', 'w'), indent=1)
