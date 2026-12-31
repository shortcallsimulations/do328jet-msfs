@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\v085s\DO328JET_review_v085s_r2.blend" --python "C:\dev\do328jet\blender\tools\ck\v085s\_v085s_build.py"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\v085s\DO328JET_review_v085s_r2.blend" --python "C:\dev\do328jet\blender\tools\ck\v085s\_v085s_rend.py" -- "C:\dev\do328jet\blender\review\v085s\post_r2" post 0.466
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\v085s\DO328JET_review_v085s_r2.blend" --python "C:\dev\do328jet\blender\tools\ck\v085s\_v085s_rend.py" -- "C:\dev\do328jet\blender\review\v085s\post_r2" post 0.466 1.1
echo R2_CHAIN_DONE
