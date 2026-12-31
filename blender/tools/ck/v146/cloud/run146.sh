#!/bin/bash
# v1.46 interior LODs (cockpit lining rebuild) - input = sanitized v1.46 Interior export + v1.45 exterior occluder
cd /home/claude/do328/msfs/lod
L=/tmp/claude-0/lod
python3 dump_scene.py $L/exp146 $L/scene146 /home/claude/do328/seatcfg/lod/xml_vis_emis_v117.json > $L/dump146.log 2>&1 && \
python3 vis_pass.py $L/scene146 > $L/vis146.log 2>&1 && \
python3 make_lods.py $L/exp146 $L/scene146 $L/out146 $L/tex113 > $L/make_lods146.log 2>&1 && \
python3 lod_preview.py $L/scene146 $L/out146 $L/prev146 > $L/prev146.log 2>&1
echo LOD_DONE $? >> $L/make_lods146.log
