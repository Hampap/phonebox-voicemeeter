@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto python
py -3 "%~dp0bridge.py" %*
goto end
:python
where python >nul 2>nul
if errorlevel 1 goto missing
python "%~dp0bridge.py" %*
goto end
:missing
echo Nainstalujte Python 3 z https://www.python.org/downloads/windows/
:end
pause
