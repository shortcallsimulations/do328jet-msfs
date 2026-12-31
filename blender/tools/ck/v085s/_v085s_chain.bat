@echo off
set B="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set R=C:\dev\do328jet\blender\review\v085s\DO328JET_review_v085s.blend
set T=C:\dev\do328jet\blender\tools\ck\v085s
%B% -b %R% --python %T%\_v085s_rend.py -- C:\dev\do328jet\blender\review\v085s\pre pre 0.436
%B% -b %R% --python %T%\_v085s_rend.py -- C:\dev\do328jet\blender\review\v085s\pre pre 0.436 1.1
%B% -b %R% --python %T%\_v085s_build.py
%B% -b %R% --python %T%\_v085s_rend.py -- C:\dev\do328jet\blender\review\v085s\post post 0.466
%B% -b %R% --python %T%\_v085s_rend.py -- C:\dev\do328jet\blender\review\v085s\post post 0.466 1.1
echo CHAIN_DONE
