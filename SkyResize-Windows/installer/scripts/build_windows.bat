@echo off
REM ============================================================================
REM build_windows.bat — Script de build SkyResize-Windows
REM ============================================================================
REM Usage :
REM   build_windows.bat              -> Build Release
REM   build_windows.bat Debug        -> Build Debug (console visible)
REM   build_windows.bat Release      -> Build Release explicite
REM
REM Prérequis :
REM   - Python 3.10+ installé et dans le PATH
REM   - PyInstaller installé (pip install pyinstaller)
REM   - Inno Setup 6+ installé (https://jrsoftware.org/isdl.php)
REM ============================================================================
setlocal enabledelayedexpansion

:: Couleurs (Windows 10+)
set "COLOR_INFO=[96m"
set "COLOR_OK=[92m"
set "COLOR_WARN=[93m"
set "COLOR_ERR=[91m"
set "COLOR_RESET=[0m"

:: Configuration
set "CONFIG=%1"
if "%CONFIG%"=="" set "CONFIG=Release"

set "SCRIPT_DIR=%~dp0"
set "PROJECT_ROOT=%SCRIPT_DIR%..\..\"
set "APP_NAME=SkyResize"
set "SRC_DIR=%PROJECT_ROOT%src"
set "ASSETS_DIR=%PROJECT_ROOT%assets"
set "BUILD_DIR=%PROJECT_ROOT%build"
set "DIST_DIR=%PROJECT_ROOT%dist"
set "INNO_SCRIPT=%PROJECT_ROOT%installer\InnoSetup\SkyResize.iss"
set "VENV_DIR=%PROJECT_ROOT%.venv"

:: Détection Python
set "PYTHON=python"
if exist "%VENV_DIR%\Scripts\python.exe" set "PYTHON=%VENV_DIR%\Scripts\python.exe"

:: ============================================================================
:: 1. Vérification des prérequis
:: ============================================================================
echo %COLOR_INFO%[INFO] Vérification des prérequis...%COLOR_RESET%

%PYTHON% --version >nul 2>&1
if errorlevel 1 (
    echo %COLOR_ERR%[ERREUR] Python est introuvable. Installez Python 3.10+ depuis https://python.org%COLOR_RESET%
    pause
    exit /b 1
) else (
    for /f "delims=" %%v in ('%PYTHON% --version 2^>^&1') do echo %COLOR_OK%[OK] %%v%COLOR_RESET%
)

%PYTHON% -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo %COLOR_WARN%[WARN] PyInstaller manquant. Installation...%COLOR_RESET%
    %PYTHON% -m pip install pyinstaller
)

:: Détection Inno Setup
set "INNO_COMPILER="
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" set "INNO_COMPILER=C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if exist "C:\Program Files\Inno Setup 6\ISCC.exe" set "INNO_COMPILER=C:\Program Files\Inno Setup 6\ISCC.exe"
if exist "C:\Program Files (x86)\Inno Setup 5\ISCC.exe" set "INNO_COMPILER=C:\Program Files (x86)\Inno Setup 5\ISCC.exe"

if defined INNO_COMPILER (
    echo %COLOR_OK%[OK] Inno Setup détecté : %INNO_COMPILER%%COLOR_RESET%
) else (
    echo %COLOR_WARN%[WARN] Inno Setup non détecté.%COLOR_RESET%
    echo %COLOR_WARN%[WARN] Téléchargez-le depuis : https://jrsoftware.org/isdl.php%COLOR_RESET%
    echo %COLOR_WARN%[WARN] L'installateur ne sera pas généré.%COLOR_RESET%
)

:: ============================================================================
:: 2. Nettoyage
:: ============================================================================
echo %COLOR_INFO%[INFO] Nettoyage des anciens builds...%COLOR_RESET%
if exist "%BUILD_DIR%" rmdir /s /q "%BUILD_DIR%" >nul 2>&1
if exist "%DIST_DIR%\*.exe" del /q "%DIST_DIR%\*.exe" >nul 2>&1
echo %COLOR_OK%[OK] Nettoyage terminé%COLOR_RESET%

:: ============================================================================
:: 3. Build PyInstaller
:: ============================================================================
echo %COLOR_INFO%[INFO] Compilation de %APP_NAME%.exe (PyInstaller)...%COLOR_RESET%

set "PYI_ARGS=--name %APP_NAME% --onefile --noconfirm --distpath %DIST_DIR% --workpath %BUILD_DIR%\PyInstaller --specpath %BUILD_DIR%\PyInstaller --icon %ASSETS_DIR%\logo.ico --add-data %ASSETS_DIR%;assets"

if /I "%CONFIG%"=="Release" (
    set "PYI_ARGS=%PYI_ARGS% --windowed --clean"
) else (
    echo %COLOR_WARN%[WARN] Build Debug : la console sera visible%COLOR_RESET%
)

set "PYI_ARGS=%PYI_ARGS% %SRC_DIR%\main.py"

echo %COLOR_INFO%[INFO] pyinstaller %PYI_ARGS%%COLOR_RESET%
%PYTHON% -m PyInstaller %PYI_ARGS%

if not exist "%DIST_DIR%\%APP_NAME%.exe" (
    echo %COLOR_ERR%[ERREUR] Échec de la compilation de %APP_NAME%.exe%COLOR_RESET%
    pause
    exit /b 1
)

for %%f in ("%DIST_DIR%\%APP_NAME%.exe") do set "EXE_SIZE=%%~zf"
set /a EXE_SIZE_MB=EXE_SIZE / 1048576
echo %COLOR_OK%[OK] %APP_NAME%.exe généré (!EXE_SIZE_MB! Mo)%COLOR_RESET%

:: ============================================================================
:: 4. Préparation des fichiers pour l'installateur
:: ============================================================================
echo %COLOR_INFO%[INFO] Préparation des fichiers...%COLOR_RESET%

set "INSTALLER_FILES_DIR=%BUILD_DIR%\InstallerFiles"
if exist "%INSTALLER_FILES_DIR%" rmdir /s /q "%INSTALLER_FILES_DIR%"
mkdir "%INSTALLER_FILES_DIR%" >nul 2>&1

copy /Y "%DIST_DIR%\%APP_NAME%.exe" "%INSTALLER_FILES_DIR%\" >nul
copy /Y "%ASSETS_DIR%\logo.ico" "%INSTALLER_FILES_DIR%\" >nul
copy /Y "%PROJECT_ROOT%installer\InnoSetup\license.txt" "%INSTALLER_FILES_DIR%\" >nul
copy /Y "%PROJECT_ROOT%README.md" "%INSTALLER_FILES_DIR%\" >nul

echo %COLOR_OK%[OK] Fichiers préparés%COLOR_RESET%

:: ============================================================================
:: 5. Compilation Inno Setup
:: ============================================================================
if defined INNO_COMPILER (
    echo %COLOR_INFO%[INFO] Génération de %APP_NAME%-Setup.exe (Inno Setup)...%COLOR_RESET%
    "%INNO_COMPILER%" /Q /O"%DIST_DIR%" /F"%APP_NAME%-Setup" "%INNO_SCRIPT%"

    if exist "%DIST_DIR%\%APP_NAME%-Setup.exe" (
        for %%f in ("%DIST_DIR%\%APP_NAME%-Setup.exe") do set "SETUP_SIZE=%%~zf"
        set /a SETUP_SIZE_MB=SETUP_SIZE / 1048576
        echo %COLOR_OK%[OK] %APP_NAME%-Setup.exe généré (!SETUP_SIZE_MB! Mo)%COLOR_RESET%
    ) else (
        echo %COLOR_ERR%[ERREUR] Échec de la génération de l'installateur%COLOR_RESET%
        pause
        exit /b 1
    )
) else (
    echo %COLOR_WARN%[WARN] Génération de l'installateur ignorée (Inno Setup non trouvé)%COLOR_RESET%
)

:: ============================================================================
:: 6. Checksums
:: ============================================================================
echo %COLOR_INFO%[INFO] Génération des checksums...%COLOR_RESET%
set "CHECKSUM_FILE=%DIST_DIR%\checksums.txt"
echo # SkyResize-Windows %CONFIG% - %DATE% %TIME% > "%CHECKSUM_FILE%"
echo. >> "%CHECKSUM_FILE%"

if exist "%DIST_DIR%\%APP_NAME%.exe" (
    certutil -hashfile "%DIST_DIR%\%APP_NAME%.exe" SHA256 | findstr /v "SHA256" | findstr /v "CertUtil" > "%TEMP%\hash.tmp"
    set /p HASH=<"%TEMP%\hash.tmp"
    echo !HASH!  %APP_NAME%.exe >> "%CHECKSUM_FILE%"
)
if exist "%DIST_DIR%\%APP_NAME%-Setup.exe" (
    certutil -hashfile "%DIST_DIR%\%APP_NAME%-Setup.exe" SHA256 | findstr /v "SHA256" | findstr /v "CertUtil" > "%TEMP%\hash.tmp"
    set /p HASH=<"%TEMP%\hash.tmp"
    echo !HASH!  %APP_NAME%-Setup.exe >> "%CHECKSUM_FILE%"
)

echo %COLOR_OK%[OK] Checksums : %CHECKSUM_FILE%%COLOR_RESET%

:: ============================================================================
:: 7. Résumé
:: ============================================================================
echo %COLOR_INFO%========================================%COLOR_RESET%
echo %COLOR_OK%  BUILD TERMINÉ AVEC SUCCÈS%COLOR_RESET%
echo %COLOR_INFO%========================================%COLOR_RESET%
echo.
echo   Configuration : %CONFIG%
echo   Exécutable    : %DIST_DIR%\%APP_NAME%.exe
if exist "%DIST_DIR%\%APP_NAME%-Setup.exe" (
    echo   Installateur  : %DIST_DIR%\%APP_NAME%-Setup.exe
)
echo   Checksums     : %CHECKSUM_FILE%
echo.
echo %COLOR_INFO%Pour installer : exécutez %APP_NAME%-Setup.exe%COLOR_RESET%

pause
exit /b 0

