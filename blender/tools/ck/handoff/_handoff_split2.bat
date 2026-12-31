@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b D:\do328_work\handoff_v153\DO328JET_Interior_Handoff.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\handoff\_handoff_split2.py -- ref D:\do328_work\handoff_v153 C:\dev\do328jet\_stage\handoff_render\count_main.json D:\do328_work\handoff_v153\handoff_keep_list_v2.json > D:\do328_work\handoff_v153\log_split2_ref.txt 2>&1
echo ref >> D:\do328_work\handoff_v153\split2_chain.log
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b D:\do328_work\handoff_v153\DO328JET_Interior_Handoff.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\handoff\_handoff_split2.py -- cockpit D:\do328_work\handoff_v153 C:\dev\do328jet\_stage\handoff_render\count_main.json D:\do328_work\handoff_v153\handoff_keep_list_v2.json > D:\do328_work\handoff_v153\log_split2_cockpit.txt 2>&1
echo cockpit >> D:\do328_work\handoff_v153\split2_chain.log
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b D:\do328_work\handoff_v153\DO328JET_Interior_Handoff.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\handoff\_handoff_split2.py -- cabin D:\do328_work\handoff_v153 C:\dev\do328jet\_stage\handoff_render\count_main.json D:\do328_work\handoff_v153\handoff_keep_list_v2.json > D:\do328_work\handoff_v153\log_split2_cabin.txt 2>&1
echo cabin >> D:\do328_work\handoff_v153\split2_chain.log
echo DONE > D:\do328_work\handoff_v153\split2.done
