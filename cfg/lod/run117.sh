#!/bin/bash
# v1.17 interior LODs (seat-layout switch 30 / 31 / 32): new interior export + exterior occluder posed by its skins (dump_scene v1.14),
# textures tex113 (unchanged).  Skip list tools/ck/lod/xml_vis_emis.json regenerated from the v1.17 Interior XML by xml_vis_emis.py, with
# 'lod_skip' = the groups hidden in the default 31-seat layout (CAB_LayB, CAB_LayD, CAB_RowPlac_L30, CAB_RowPlac_L32) - dump_scene v1.17
# leaves them out with the lit-state nodes, so the LODs show the default layout.
cd /home/claude/do328/msfs/lod
L=/tmp/claude-0/lod
python3 dump_scene.py $L/exp117 $L/scene117 /home/claude/do328/seatcfg/lod/xml_vis_emis_v117.json > $L/dump117.log 2>&1 && \
python3 vis_pass.py $L/scene117 > $L/vis117.log 2>&1 && \
python3 make_lods.py $L/exp117 $L/scene117 $L/out117 $L/tex113 > $L/make_lods117.log 2>&1 && \
python3 lod_preview.py $L/scene117 $L/out117 $L/prev117 > $L/prev117.log 2>&1
echo LOD_DONE $? >> $L/make_lods117.log
