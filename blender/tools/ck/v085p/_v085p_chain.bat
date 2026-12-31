@echo off
set B="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set R=C:\dev\do328jet\blender\review\v085p\DO328JET_review_v085p.blend
set T=C:\dev\do328jet\blender\tools\ck\v085p
%B% -b %R% --python %T%\_v085p_rend.py -- C:\dev\do328jet\blender\review\v085p\pre pre
%B% -b %R% --python %T%\_v085p_build.py
%B% -b %R% --python %T%\_v085p_rend.py -- C:\dev\do328jet\blender\review\v085p\post post
echo CHAIN_DONE
