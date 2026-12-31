#!/bin/bash
# v1.14 interior LODs (cabin fix batch cpm2: seats v3, PSU v3, window bezels v2, cabin colours): new interior export + exterior occluder
# now POSED BY ITS SKINS (dump_scene v1.14: the flaps / ground spoilers no longer sit inside the cabin), textures tex113 (unchanged),
# lit-state node list xml_vis_emis.json (v1.13 XML unchanged)
cd /home/claude/do328/msfs/lod
L=/tmp/claude-0/lod
python3 dump_scene.py $L/exp114 $L/scene114 /mnt/user-data/uploads/do328jet/blender/tools/ck/lod/xml_vis_emis.json > $L/dump114.log 2>&1 && \
python3 vis_pass.py $L/scene114 > $L/vis114.log 2>&1 && \
python3 make_lods.py $L/exp114 $L/scene114 $L/out114 $L/tex113 > $L/make_lods114.log 2>&1 && \
python3 lod_preview.py $L/scene114 $L/out114 $L/prev114 > $L/prev114.log 2>&1
echo LOD_DONE $? >> $L/make_lods114.log
