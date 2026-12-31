@echo off
set GIT_TERMINAL_PROMPT=0
set GCM_INTERACTIVE=never
"%USERPROFILE%\AppData\Local\GitHubDesktop\app-3.6.7\resources\app\git\cmd\git.exe" -C "C:\dev\do328jet" push origin f75a39e:refs/heads/traffic-weather
echo STEP_DONE f75a39e %ERRORLEVEL%
"%USERPROFILE%\AppData\Local\GitHubDesktop\app-3.6.7\resources\app\git\cmd\git.exe" -C "C:\dev\do328jet" push origin b157650:refs/heads/traffic-weather
echo STEP_DONE b157650 %ERRORLEVEL%
"%USERPROFILE%\AppData\Local\GitHubDesktop\app-3.6.7\resources\app\git\cmd\git.exe" -C "C:\dev\do328jet" push origin 28bf22b:refs/heads/traffic-weather
echo STEP_DONE 28bf22b %ERRORLEVEL%
"%USERPROFILE%\AppData\Local\GitHubDesktop\app-3.6.7\resources\app\git\cmd\git.exe" -C "C:\dev\do328jet" push origin e364cec:refs/heads/traffic-weather
echo STEP_DONE e364cec %ERRORLEVEL%
echo PUSH_STEPS_DONE
