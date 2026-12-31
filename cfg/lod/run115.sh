#!/bin/bash
# v1.15 interior LODs (cabin fix batch cpm3: galley v2, anti-slip plate, bin placards): new interior export + exterior occluder
# now POSED BY ITS SKINS (dump_scene v1.14: the flaps / ground spoilers no longer sit inside the cabin), textures tex113 (unchanged),
# lit-state node list xml_vis_emis.json (v1.13 XML unchanged)
cd /home/claude/do328/msfs/lod
L=/tmp/claude-0/lod
python3 dump_scene.py $L/exp115 $L/scene115 /mnt/user-data/uploads/do328jet/blender/tools/ck/lod/xml_vis_emis.json > $L/dump115.log 2>&1 && \
python3 vis_pass.py $L/scene115 > $L/vis115.log 2>&1 && \
python3 make_lods.py $L/exp115 $L/scene115 $L/out115 $L/tex113 > $L/make_lods115.log 2>&1 && \
python3 lod_preview.py $L/scene115 $L/out115 $L/prev115 > $L/prev115.log 2>&1
echo LOD_DONE $? >> $L/make_lods115.log
