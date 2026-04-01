@echo off
echo ============================================
echo   VoiceType Installer
echo ============================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found. Install Python 3.10+ from python.org
    pause
    exit /b 1
)

echo Installing dependencies...
pip install -r requirements.txt

if errorlevel 1 (
    echo.
    echo NOTE: If PyAudio fails, install it manually:
    echo   pip install pipwin
    echo   pipwin install pyaudio
    echo.
    pause
    exit /b 1
)

echo.
echo ============================================
echo   Installation complete!
echo   Run:  python voicetype.py
echo ============================================
pause
