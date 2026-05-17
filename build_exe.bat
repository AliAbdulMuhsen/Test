@echo off
cd /d "%~dp0"

echo Installing build tools...
.\.venv\Scripts\pip install pyinstaller -q

echo.
echo Building Alimator.exe (this may take several minutes)...
.\.venv\Scripts\pyinstaller alimator.spec --noconfirm --clean

if errorlevel 1 (
    echo.
    echo Build FAILED.
    pause
    exit /b 1
)

echo.
echo ========================================
echo  Build complete!
echo  Run: dist\Alimator\Alimator.exe
echo  Share the whole folder: dist\Alimator\
echo ========================================
pause
