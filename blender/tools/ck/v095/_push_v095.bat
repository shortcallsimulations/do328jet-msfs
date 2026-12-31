@echo off
"%USERPROFILE%\AppData\Local\GitHubDesktop\app-3.6.7\resources\app\git\cmd\git.exe" -C "C:\dev\do328jet" -c http.postBuffer=524288000 push origin traffic-weather > "C:\dev\do328jet\blender\tools\ck\v095\_push_v095.log" 2>&1
echo exit %ERRORLEVEL% >> "C:\dev\do328jet\blender\tools\ck\v095\_push_v095.log"
