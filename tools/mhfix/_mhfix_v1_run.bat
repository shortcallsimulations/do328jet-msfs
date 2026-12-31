@echo off
rem P1 evidence renders: before (main) then after (mh_p1.blend), then the P3/P4 survey on the main
call C:\dev\do328jet\tools\mhfix\_mhfix_views.bat C:\dev\do328jet_model\DO328JET_Exterior.blend C:\dev\do328jet\tools\mhfix\views_p1.json C:\dev\do328jet\_stage\mhfix\v1_before before
call C:\dev\do328jet\tools\mhfix\_mhfix_views.bat D:\do328_work\mhfix\mh_p1.blend C:\dev\do328jet\tools\mhfix\views_p1.json C:\dev\do328jet\_stage\mhfix\v1_after after
call C:\dev\do328jet\tools\mhfix\_p34_survey.bat
