@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\pbq\DO328JET_review_v083h.blend" --python "C:\dev\do328jet\blender\tools\ck\pb5\_v083h_build.py"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\pbq\DO328JET_review_v083h.blend" --python "C:\dev\do328jet\blender\tools\ck\pb5\_probe_gust3.py" -- "C:\dev\do328jet\blender\review\pbq\v083h"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\pbq\DO328JET_review_v083h.blend" --python "C:\dev\do328jet\blender\tools\ck\pb5\_v083h_rend.py" -- "C:\dev\do328jet\blender\review\pbq\v083h" v083h
echo CHAIN_DONE
