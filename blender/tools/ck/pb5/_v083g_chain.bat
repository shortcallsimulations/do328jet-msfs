@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\pbq\DO328JET_review_v083g.blend" --python "C:\dev\do328jet\blender\tools\ck\pb5\_v083g_build.py"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\pbq\DO328JET_review_v083g.blend" --python "C:\dev\do328jet\blender\tools\ck\pb5\_probe_gust3.py" -- "C:\dev\do328jet\blender\review\pbq\v083g"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\pbq\DO328JET_review_v083g.blend" --python "C:\dev\do328jet\blender\tools\ck\pb5\_v083g_rend.py" -- "C:\dev\do328jet\blender\review\pbq\v083g" v083g
echo CHAIN_DONE
