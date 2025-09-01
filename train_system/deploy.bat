@echo off
REM ITMS - Indigenous Track Monitoring System
REM Windows Deployment Script

setlocal enabledelayedexpansion

REM Configuration
set PROJECT_NAME=ITMS
set PROJECT_DIR=C:\itms
set SERVICE_NAME=itms
set PYTHON_VERSION=3.8

REM Colors for output (Windows doesn't support ANSI colors in batch)
set "INFO=[INFO]"
set "SUCCESS=[SUCCESS]"
set "WARNING=[WARNING]"
set "ERROR=[ERROR]"

echo %INFO% ITMS Windows Deployment Script
echo.

REM Check if running as administrator
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo %ERROR% This script must be run as Administrator
    pause
    exit /b 1
)

echo %INFO% Checking system requirements...

REM Check if Python is installed
python --version >nul 2>&1
if %errorLevel% neq 0 (
    echo %ERROR% Python is not installed or not in PATH
    echo %INFO% Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)

REM Check if pip is available
pip --version >nul 2>&1
if %errorLevel% neq 0 (
    echo %ERROR% pip is not available
    pause
    exit /b 1
)

echo %SUCCESS% System requirements check passed

REM Create project directory
echo %INFO% Creating project directory...
if not exist "%PROJECT_DIR%" mkdir "%PROJECT_DIR%"

REM Copy application files
echo %INFO% Copying application files...
xcopy /E /I /Y "core" "%PROJECT_DIR%\core\"
xcopy /E /I /Y "subsystems" "%PROJECT_DIR%\subsystems\"
xcopy /E /I /Y "api" "%PROJECT_DIR%\api\"
copy "main.py" "%PROJECT_DIR%\"
copy "requirements.txt" "%PROJECT_DIR%\"
copy "README.md" "%PROJECT_DIR%\"
copy "test_startup.py" "%PROJECT_DIR%\"

REM Create virtual environment
echo %INFO% Creating virtual environment...
cd /d "%PROJECT_DIR%"
python -m venv venv

REM Activate virtual environment and install dependencies
echo %INFO% Installing Python dependencies...
call venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt

REM Create environment file
echo %INFO% Creating environment configuration...
(
echo # Database Configuration
echo DATABASE_URL=postgresql://itms_user:itms_password@localhost:5432/itms_db
echo.
echo # Redis Configuration
echo REDIS_URL=redis://localhost:6379
echo.
echo # API Configuration
echo API_HOST=0.0.0.0
echo API_PORT=8000
echo.
echo # Hardware Configuration
echo LASER_SENSOR_PORT=COM1
echo ACCELEROMETER_PORT=COM2
echo ENCODER_PORT=COM3
echo CAMERA_DEVICE=0
echo.
echo # Logging Configuration
echo LOG_LEVEL=INFO
echo LOG_CONSOLE_LEVEL=INFO
echo LOG_FILE_LEVEL=DEBUG
echo.
echo # Storage Configuration
echo DATA_DIRECTORY=C:\itms\data
echo VIDEO_DIRECTORY=C:\itms\video
echo EXPORT_DIRECTORY=C:\itms\exports
echo DATA_RETENTION_DAYS=365
echo VIDEO_RETENTION_DAYS=30
echo.
echo # Compliance Configuration
echo EN_13848_COMPLIANCE=true
echo RDSO_COMPLIANCE=true
echo MMD_LIMITS={"gauge": 10.0, "alignment": 10.0, "cross_level": 15.0, "twist": 8.0}
echo SOD_LIMITS={"gauge": 5.0, "alignment": 5.0, "cross_level": 10.0, "twist": 5.0}
) > .env

REM Create directories
echo %INFO% Creating necessary directories...
mkdir data 2>nul
mkdir video 2>nul
mkdir exports 2>nul
mkdir logs 2>nul

REM Test installation
echo %INFO% Testing installation...
python test_startup.py
if %errorLevel% neq 0 (
    echo %WARNING% Application test failed - check logs for details
) else (
    echo %SUCCESS% Application test passed
)

REM Create Windows service (optional)
echo %INFO% Creating Windows service...
echo %INFO% To create a Windows service, you can use NSSM or similar tools
echo %INFO% Example: nssm install ITMS "C:\itms\venv\Scripts\python.exe" "C:\itms\main.py"

REM Create start script
echo %INFO% Creating start script...
(
echo @echo off
echo cd /d "%PROJECT_DIR%"
echo call venv\Scripts\activate.bat
echo python main.py
echo pause
) > start_itms.bat

REM Create stop script
echo %INFO% Creating stop script...
(
echo @echo off
echo echo Stopping ITMS service...
echo taskkill /f /im python.exe 2^>nul
echo echo ITMS service stopped
echo pause
) > stop_itms.bat

echo.
echo %SUCCESS% ITMS installation completed successfully!
echo.
echo System Information:
echo ===================
echo Application Directory: %PROJECT_DIR%
echo Virtual Environment: %PROJECT_DIR%\venv
echo Start Script: %PROJECT_DIR%\start_itms.bat
echo Stop Script: %PROJECT_DIR%\stop_itms.bat
echo.
echo To start the system:
echo 1. Run start_itms.bat
echo 2. Open http://localhost:8000 in your browser
echo 3. API documentation: http://localhost:8000/docs
echo.
echo Note: For production deployment, you may need to:
echo - Install PostgreSQL and Redis
echo - Configure firewall rules
echo - Set up Windows services
echo - Configure SSL certificates
echo.
pause











