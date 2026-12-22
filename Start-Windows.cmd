@echo off
setlocal
cd /d "%~dp0"
set "PATH=%LocalAppData%\Programs\Python\Python312;%LocalAppData%\Microsoft\WinGet\Links;%PATH%"
py -3 -c "import sys;assert sys.version_info>=(3,9)" 2>nul && goto pyok
python -c "import sys;assert sys.version_info>=(3,9)" 2>nul && goto pythonok
winget install --id Python.Python.3.12 -e --source winget --scope user --silent || goto fail
:pythonok
if exist "%~1\." if not "%~1"=="" goto folderpython
python -X utf8 setup_local.py %*
goto end
:folderpython
python -X utf8 setup_local.py --project "%~1"
goto end
:pyok
if exist "%~1\." if not "%~1"=="" goto folderpy
py -3 -X utf8 setup_local.py %*
goto end
:folderpy
py -3 -X utf8 setup_local.py --project "%~1"
goto end
:fail
echo Please install Python 3.12 from python.org or enable Windows App Installer.
:end
pause
