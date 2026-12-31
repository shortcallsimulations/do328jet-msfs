@echo off
set B="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set R=C:\dev\do328jet\blender\review\v084m\DO328JET_review_v084m.blend
set T=C:\dev\do328jet\blender\tools\ck\v084m
%B% -b %R% --python %T%\_v084m_rend.py -- C:\dev\do328jet\blender\review\v084m\pre pre
%B% -b %R% --python %T%\_v084m_build.py
%B% -b %R% --python %T%\_v084m_rend.py -- C:\dev\do328jet\blender\review\v084m\post post
echo CHAIN_DONE
