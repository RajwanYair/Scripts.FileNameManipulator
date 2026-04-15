@echo off
REM Universal Project - Windows Deployment Script
REM Automated installation and configuration for Windows systems

setlocal enabledelayedexpansion

REM Configuration
set APP_NAME=universal-project
set APP_VERSION=1.0.0
set INSTALL_DIR=C:\Program Files\Universal Project
set SERVICE_NAME=UniversalProject
set CONFIG_DIR=C:\ProgramData\Universal Project\config
set LOG_DIR=C:\ProgramData\Universal Project\logs
set DATA_DIR=C:\ProgramData\Universal Project\data

REM Colors for output (using PowerShell for colors)
set "BLUE=[94m"
set "GREEN=[92m"
set "YELLOW=[93m"
set "RED=[91m"
set "NC=[0m"

REM Check if running as administrator
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo %RED%[ERROR]%NC% This script must be run as Administrator
    echo Right-click and select "Run as administrator"
    pause
    exit /b 1
)

echo %BLUE%[INFO]%NC% Starting Universal Project installation for Windows...

REM Create directories
echo %BLUE%[INFO]%NC% Creating application directories...
if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"
if not exist "%CONFIG_DIR%" mkdir "%CONFIG_DIR%"
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"
if not exist "%DATA_DIR%" mkdir "%DATA_DIR%"
if not exist "%DATA_DIR%\reports" mkdir "%DATA_DIR%\reports"
echo %GREEN%[SUCCESS]%NC% Directories created

REM Check for Python
python --version >nul 2>&1
if %errorLevel% neq 0 (
    echo %RED%[ERROR]%NC% Python not found. Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)

echo %BLUE%[INFO]%NC% Python found, checking version...
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo %GREEN%[SUCCESS]%NC% Python version: %PYTHON_VERSION%

REM Install application
echo %BLUE%[INFO]%NC% Installing application...

REM Copy application files
xcopy /E /Y "..\src" "%INSTALL_DIR%\src\"
xcopy /E /Y "..\config" "%INSTALL_DIR%\config\"
xcopy /E /Y "..\web" "%INSTALL_DIR%\web\"
copy /Y "..\requirements.txt" "%INSTALL_DIR%\"
copy /Y "..\main_entry_point.py" "%INSTALL_DIR%\"

REM Create virtual environment
echo %BLUE%[INFO]%NC% Creating Python virtual environment...
python -m venv "%INSTALL_DIR%\venv"

REM Activate virtual environment and install dependencies
call "%INSTALL_DIR%\venv\Scripts\activate.bat"
python -m pip install --upgrade pip
pip install -r "%INSTALL_DIR%\requirements.txt"
if %errorLevel% neq 0 (
    echo %RED%[ERROR]%NC% Failed to install Python dependencies
    pause
    exit /b 1
)

echo %GREEN%[SUCCESS]%NC% Application installed

REM Create Windows service using NSSM (if available) or sc command
echo %BLUE%[INFO]%NC% Creating Windows service...

REM Create service wrapper script
echo @echo off > "%INSTALL_DIR%\run_service.bat"
echo cd /d "%INSTALL_DIR%" >> "%INSTALL_DIR%\run_service.bat"
echo call venv\Scripts\activate.bat >> "%INSTALL_DIR%\run_service.bat"
echo python -m uvicorn src.integrations.api_interface:create_api --host 0.0.0.0 --port 8000 --factory >> "%INSTALL_DIR%\run_service.bat"

REM Try to create service with sc command
sc create "%SERVICE_NAME%" binPath="\"%INSTALL_DIR%\run_service.bat\"" DisplayName="Universal Project Service" start=auto
if %errorLevel% equ 0 (
    echo %GREEN%[SUCCESS]%NC% Windows service created
    sc description "%SERVICE_NAME%" "Universal Project - Enterprise Filename Manipulator"
) else (
    echo %YELLOW%[WARNING]%NC% Failed to create Windows service automatically
    echo You can run the application manually using: %INSTALL_DIR%\run_service.bat
)

REM Create default configuration
echo %BLUE%[INFO]%NC% Creating default configuration...

(
echo application:
echo   name: "Universal Project"
echo   version: "%APP_VERSION%"
echo   environment: "production"
echo   debug: false
echo.
echo logging:
echo   level: "INFO"
echo   file: "%LOG_DIR:\=/%/app.log"
echo   max_file_size: "100MB"
echo   backup_count: 5
echo   format: "[%%(asctime^)s] [%%(levelname^)s] [%%(name^)s] %%(message^)s"
echo.
echo security:
echo   secret_key: "windows-secure-key-change-me"
echo   session_timeout: 3600
echo   max_login_attempts: 5
echo.
echo api:
echo   host: "0.0.0.0"
echo   port: 8000
echo   workers: 4
echo   max_request_size: 104857600
echo.
echo storage:
echo   data_directory: "%DATA_DIR:\=/%"
echo   reports_directory: "%DATA_DIR:\=/%/reports"
echo   temp_directory: "%TEMP:\=/%/universal-project"
echo.
echo performance:
echo   cache_enabled: true
echo   cache_size: 1000
echo   async_enabled: true
echo   max_concurrent_tasks: 10
) > "%CONFIG_DIR%\production.yaml"

echo %GREEN%[SUCCESS]%NC% Configuration created

REM Create desktop shortcut
echo %BLUE%[INFO]%NC% Creating desktop shortcuts...

REM PowerShell script to create shortcuts
powershell -Command "& {$WshShell = New-Object -comObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut('%USERPROFILE%\Desktop\Universal Project.lnk'); $Shortcut.TargetPath = '%INSTALL_DIR%\run_service.bat'; $Shortcut.WorkingDirectory = '%INSTALL_DIR%'; $Shortcut.Description = 'Universal Project Application'; $Shortcut.Save()}"

REM Create start menu shortcut
if not exist "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Universal Project" mkdir "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Universal Project"
powershell -Command "& {$WshShell = New-Object -comObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut('%APPDATA%\Microsoft\Windows\Start Menu\Programs\Universal Project\Universal Project.lnk'); $Shortcut.TargetPath = '%INSTALL_DIR%\run_service.bat'; $Shortcut.WorkingDirectory = '%INSTALL_DIR%'; $Shortcut.Description = 'Universal Project Application'; $Shortcut.Save()}"

echo %GREEN%[SUCCESS]%NC% Shortcuts created

REM Configure Windows Firewall
echo %BLUE%[INFO]%NC% Configuring Windows Firewall...
netsh advfirewall firewall add rule name="Universal Project HTTP" dir=in action=allow protocol=TCP localport=80 >nul 2>&1
netsh advfirewall firewall add rule name="Universal Project API" dir=in action=allow protocol=TCP localport=8000 >nul 2>&1
echo %GREEN%[SUCCESS]%NC% Firewall configured

REM Create uninstall script
echo %BLUE%[INFO]%NC% Creating uninstall script...

(
echo @echo off
echo echo Uninstalling Universal Project...
echo.
echo REM Stop and remove service
echo net stop "%SERVICE_NAME%" ^>nul 2^>^&1
echo sc delete "%SERVICE_NAME%" ^>nul 2^>^&1
echo.
echo REM Remove firewall rules
echo netsh advfirewall firewall delete rule name="Universal Project HTTP" ^>nul 2^>^&1
echo netsh advfirewall firewall delete rule name="Universal Project API" ^>nul 2^>^&1
echo.
echo REM Remove directories
echo rmdir /s /q "%INSTALL_DIR%" ^>nul 2^>^&1
echo rmdir /s /q "C:\ProgramData\Universal Project" ^>nul 2^>^&1
echo.
echo REM Remove shortcuts
echo del "%USERPROFILE%\Desktop\Universal Project.lnk" ^>nul 2^>^&1
echo rmdir /s /q "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Universal Project" ^>nul 2^>^&1
echo.
echo echo Universal Project uninstalled successfully
echo pause
) > "%INSTALL_DIR%\uninstall.bat"

echo %GREEN%[SUCCESS]%NC% Uninstall script created

REM Create backup script
echo %BLUE%[INFO]%NC% Creating backup script...

(
echo @echo off
echo setlocal enabledelayedexpansion
echo.
echo set BACKUP_DIR=C:\Backups\Universal Project
echo set TIMESTAMP=%%date:~-4,4%%%%date:~-10,2%%%%date:~-7,2%%_%%time:~0,2%%%%time:~3,2%%%%time:~6,2%%
echo set TIMESTAMP=!TIMESTAMP: =0!
echo set BACKUP_FILE=%%BACKUP_DIR%%\backup_!TIMESTAMP!.zip
echo.
echo if not exist "%%BACKUP_DIR%%" mkdir "%%BACKUP_DIR%%"
echo.
echo echo Creating backup...
echo powershell -Command "Compress-Archive -Path '%CONFIG_DIR%','%DATA_DIR%' -DestinationPath '%%BACKUP_FILE%%'"
echo.
echo echo Backup created: %%BACKUP_FILE%%
echo.
echo REM Clean old backups (keep last 30)
echo forfiles /p "%%BACKUP_DIR%%" /s /m backup_*.zip /d -30 /c "cmd /c del @path" ^>nul 2^>^&1
echo.
echo pause
) > "%INSTALL_DIR%\backup.bat"

echo %GREEN%[SUCCESS]%NC% Backup script created

REM Try to start the service
echo %BLUE%[INFO]%NC% Starting Universal Project service...
sc start "%SERVICE_NAME%" >nul 2>&1
if %errorLevel% equ 0 (
    echo %GREEN%[SUCCESS]%NC% Service started successfully
) else (
    echo %YELLOW%[WARNING]%NC% Service not started automatically. You can start it manually.
)

REM Installation summary
echo.
echo ==========================================
echo   Universal Project Installation Complete
echo ==========================================
echo.
echo Installation directory: %INSTALL_DIR%
echo Configuration directory: %CONFIG_DIR%
echo Log directory: %LOG_DIR%
echo Data directory: %DATA_DIR%
echo Service name: %SERVICE_NAME%
echo.
echo Web interface: http://localhost
echo API endpoint: http://localhost:8000
echo Health check: http://localhost:8000/health
echo.
echo Useful files:
echo   Start application: %INSTALL_DIR%\run_service.bat
echo   Configuration: %CONFIG_DIR%\production.yaml
echo   Create backup: %INSTALL_DIR%\backup.bat
echo   Uninstall: %INSTALL_DIR%\uninstall.bat
echo.
echo Service commands:
echo   Start service:   net start "%SERVICE_NAME%"
echo   Stop service:    net stop "%SERVICE_NAME%"
echo   Service status:  sc query "%SERVICE_NAME%"
echo.

REM Open web browser to the application
echo %BLUE%[INFO]%NC% Opening web interface...
timeout /t 3 /nobreak >nul
start http://localhost:8000

echo %GREEN%[SUCCESS]%NC% Installation completed successfully!
echo.
pause

endlocal