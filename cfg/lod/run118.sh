#!/bin/bash
# v1.18 interior LODs (cabin fix batch cpm5: partition + door area): new interior export + exterior occluder posed by its skins (dump_scene v1.14),
# textures tex113 (unchanged).  Skip list tools/ck/lod/xml_vis_emis.json as v1.17 (the Interior XML is unchanged in v1.18), with
# 'lod_skip' = the groups hidden in the default 31-seat layout (CAB_LayB, CAB_LayD, CAB_RowPlac_L30, CAB_RowPlac_L32) - dump_scene v1.17
# leaves them out with the lit-state nodes, so the LODs show the default layout.
cd /home/claude/do328/msfs/lod
L=/tmp/claude-0/lod
python3 dump_scene.py $L/exp118 $L/scene118 /home/claude/do328/seatcfg/lod/xml_vis_emis_v117.json > $L/dump118.log 2>&1 && \
python3 vis_pass.py $L/scene118 > $L/vis118.log 2>&1 && \
python3 make_lods.py $L/exp118 $L/scene118 $L/out118 $L/tex113 > $L/make_lods118.log 2>&1 && \
python3 lod_preview.py $L/scene118 $L/out118 $L/prev118 > $L/prev118.log 2>&1
echo LOD_DONE $? >> $L/make_lods118.log
