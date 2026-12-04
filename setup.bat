@echo off
cd /d "%~dp0"
echo.

echo Installing ODBC Driver...

:: Check if the installer exists
if not exist "msodbcsql.msi" (
    echo ERROR: msodbcsql.msi not found in the script directory.
    pause
    exit /b
)

:: Install ODBC driver silently
msiexec /i "msodbcsql.msi" IACCEPTMSODBCSQLLICENSETERMS=YES /quiet /norestart

:: Wait a few seconds to ensure installation completes
timeout /t 3 >nul

:: OPTIONAL: Check registry if needed
:: reg query "HKLM\SOFTWARE\ODBC\ODBCINST.INI\ODBC Drivers" | findstr "ODBC Driver 17 for SQL Server" >nul
:: if errorlevel 1 (
::     echo ERROR: ODBC Driver installation failed.
::     pause
::     exit /b
:: )

echo Launching the system...

if exist "FundApp.exe" (
    start "" "FundApp.exe"
) else (
    echo ERROR: FundApp.exe not found.
    pause
)

exit /b