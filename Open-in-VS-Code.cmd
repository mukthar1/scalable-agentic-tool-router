@echo off
cd /d "%~dp0"
where code >nul 2>&1 && goto launch
if exist "%LocalAppData%\Programs\Microsoft VS Code\Code.exe" (
 start "" "%LocalAppData%\Programs\Microsoft VS Code\Code.exe" . agent.py
 exit /b
)
if exist "%ProgramFiles%\Microsoft VS Code\Code.exe" (
 start "" "%ProgramFiles%\Microsoft VS Code\Code.exe" . agent.py
 exit /b
)
echo Open this folder manually in Visual Studio Code.
pause
exit /b
:launch
call code -n . agent.py
