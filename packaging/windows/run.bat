@echo off
rem Esterian Conquest 1 (EC1 v2.3) - public domain (Unlicense).
rem   run.bat                 play the game in games\default (made on first run)
rem   run.bat ARGS...         same as "python -m estcon ARGS..."
setlocal
cd /d "%~dp0"
if not exist "estcon\__init__.py" if exist "..\..\estcon\__init__.py" cd /d "%~dp0..\.."
set PY=
where py >nul 2>nul && set PY=py -3
if not defined PY where python >nul 2>nul && set PY=python
if not defined PY (
  echo Python 3.11 or newer is needed. Get it from https://www.python.org/downloads/windows/
  echo and tick "Add python.exe to PATH" in the installer.
  pause
  exit /b 1
)
%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"
if errorlevel 1 (
  echo Python 3.11 or newer is needed. Get it from https://www.python.org/downloads/windows/
  pause
  exit /b 1
)
if "%~1"=="" (
  if not exist "games\default\PLANETS.DAT" %PY% -m estcon new games\default --players 4
  %PY% -m estcon play games\default
  pause
  exit /b
)
%PY% -m estcon %*
