@echo off
REM ======================================
REM   FundApp Build Script (Enhanced v2)
REM ======================================

REM ====== User Input ======
set /p VERSION=Enter version number (e.g., 1.0.9):

REM ====== Set Paths ======
set ICON=FMS.ico
set EXE_NAME=FundApp
set ENTRY_SCRIPT=AppLauncher.py
set DIST_DIR=dist
set BUILD_DIR=build
set SPEC_FILE=FundApp.spec

REM ====== Clean old build files ======
echo Cleaning previous builds...
if exist "%DIST_DIR%" rmdir /s /q "%DIST_DIR%"
if exist "%BUILD_DIR%" rmdir /s /q "%BUILD_DIR%"
if exist "%SPEC_FILE%" del "%SPEC_FILE%"

REM ====== Write version files ======
echo APP_VERSION = "%VERSION%" > version_info.py
echo %VERSION% > version.txt

REM ====== Ensure required folders exist ======
if not exist "local_videos" mkdir local_videos

REM ====== Build with PyInstaller ======
echo Building application with PyInstaller...

pyinstaller "%ENTRY_SCRIPT%" ^
  --name "%EXE_NAME%" ^
  --noconsole ^
  --onefile ^
  --icon="%ICON%" ^
  --add-data "FMS.png;." ^
  --add-data "NMP Logo.png;." ^
  --add-data "announcer.png;." ^
  --add-data "config.ini;." ^
  --add-data "version_info.py;." ^
  --add-data "local_videos;local_videos" ^
  --hidden-import cv2 ^
  --hidden-import PIL.ImageTk ^
  --clean

REM ====== Verify build ======
if exist "%DIST_DIR%\%EXE_NAME%.exe" (
  echo ✅ Build successful! Found executable: "%DIST_DIR%\%EXE_NAME%.exe"
) else (
  echo ❌ ERROR: %EXE_NAME%.exe not found in %DIST_DIR%!
  pause
  exit /b 1
)

REM ====== Copy version.txt ======
copy /Y "version.txt" "%DIST_DIR%\"

REM ====== Upload to GitHub ======
echo Uploading to GitHub...
py upload_to_github.py %VERSION%
if errorlevel 1 (
  echo ❌ Upload to GitHub failed.
  pause
  exit /b 1
)

echo 🎉 Build and upload completed successfully!
pause
