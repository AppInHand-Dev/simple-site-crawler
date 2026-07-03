@echo off
REM run.bat - create/activate venv, install deps, run simple_site_crawler.py
REM Usage examples:
REM   run.bat https://example.com --spa --csv --json
REM   run.bat https://example.com --spa --out report_spa.html --out-dir output --timestamp --zip

cd /d "%~dp0"
setlocal

set VENV_DIR=.venv

if not exist "%VENV_DIR%" (
  python -m venv "%VENV_DIR%"
  if errorlevel 1 (
    echo Failed to create virtual environment.
    exit /b 1
  )
)

if exist "%VENV_DIR%\Scripts\activate.bat" (
  call "%VENV_DIR%\Scripts\activate.bat"
) else (
  echo Activation script not found.
  exit /b 1
)

if exist "requirements.txt" (
  "%VENV_DIR%\Scripts\python.exe" -m pip install --upgrade pip
  "%VENV_DIR%\Scripts\python.exe" -m pip install -r requirements.txt
) else (
  "%VENV_DIR%\Scripts\python.exe" -m pip install --upgrade pip
  "%VENV_DIR%\Scripts\python.exe" -m pip install requests beautifulsoup4
)

REM Build a quoted argument list to avoid parsing issues
set ARGS=
:loop_args
if "%~1"=="" goto args_done
  if defined ARGS (
    set ARGS=%ARGS% "%~1"
  ) else (
    set ARGS="%~1"
  )
  shift
  goto loop_args
:args_done

echo Running simple_site_crawler.py %ARGS%
call "%VENV_DIR%\Scripts\python.exe" simple_site_crawler.py %ARGS%

endlocal
exit /b 0