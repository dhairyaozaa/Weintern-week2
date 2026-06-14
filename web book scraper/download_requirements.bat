@echo off
echo ========================================
echo   web Scraper - Setup & Run
echo ========================================
echo.

:: Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH.
    echo Please install Python from https://python.org and try again.
    pause
    exit /b 1
)
echo Python found: 
python --version
echo.

:: Install required packages
echo Installing required libraries (requests, beautifulsoup4)...
pip install requests beautifulsoup4
if errorlevel 1 (
    echo ERROR: Failed to install packages. Check your internet connection or pip setup.
    pause
    exit /b 1
)
echo.
echo Packages installed successfully!
echo.

