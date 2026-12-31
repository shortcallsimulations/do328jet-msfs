#!/bin/bash
# interior LODs v2: closed-door pass + open-door pass (pose_dump.py / vis_doors.py); deployed interior 3b1b5338 + deployed v1.64 exterior
cd /home/claude/do328/lodi
SRC=/mnt/user-data/uploads/do328jet/_stage/lodx/src
L=/home/claude/do328/lodwork
python3 dump_scene.py $SRC $L/scene_v2 $L/xml_vis_emis.json > $L/dump_v2.log 2>&1 && \
python3 vis_pass.py $L/scene_v2 > $L/vis_v2.log 2>&1 && \
python3 pose_dump.py $SRC $L/scene_v2 > $L/pose_v2.log 2>&1 && \
python3 vis_doors.py $L/scene_v2 > $L/visdoors_v2.log 2>&1 && \
python3 make_lods.py $SRC $L/scene_v2 $L/out_v2 $L/tex152 > $L/make_lods_v2.log 2>&1
echo LOD_DONE $? >> $L/make_lods_v2.log
