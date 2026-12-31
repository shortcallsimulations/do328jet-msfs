#!/bin/bash
# v1.23 interior LODs: new interior export (lit-layer offsets, pedestal hump trim, gust T-bar / stby flag clips) + exterior occluder =
# the deployed v1.22 exterior (0031f3a4 / 77072319; the v1.23 export post-fixed reproduces it - only the node order differs).
# Textures tex113, skip list xml_vis_emis_v117.json (Interior XML unchanged).
cd /home/claude/do328/msfs/lod
L=/tmp/claude-0/lod
python3 dump_scene.py $L/exp123 $L/scene123 /home/claude/do328/seatcfg/lod/xml_vis_emis_v117.json > $L/dump123.log 2>&1 && \
python3 vis_pass.py $L/scene123 > $L/vis123.log 2>&1 && \
python3 make_lods.py $L/exp123 $L/scene123 $L/out123 $L/tex113 > $L/make_lods123.log 2>&1 && \
python3 lod_preview.py $L/scene123 $L/out123 $L/prev123 > $L/prev123.log 2>&1
echo LOD_DONE $? >> $L/make_lods123.log
