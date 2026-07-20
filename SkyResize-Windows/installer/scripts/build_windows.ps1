<#
.SYNOPSIS
    Script de build automatisé pour SkyResize-Windows.
    Génère SkyResize.exe (PyInstaller) puis SkyResize-Setup.exe (Inno Setup).

.DESCRIPTION
    Ce script PowerShell exécute les étapes suivantes :
    1. Vérifie les prérequis (Python, PyInstaller, Inno Setup)
    2. Nettoie les anciens builds
    3. Compile l'exécutable avec PyInstaller (--onefile --windowed)
    4. Copie les assets nécessaires
    5. Compile l'installateur avec Inno Setup (ISCC.exe)
    6. Signe les binaires (optionnel)
    7. Génère les checksums

.PARAMETER SkipSigning
    Ignore la signature des binaires (si aucun certificat disponible).

.PARAMETER SkipInno
    Ignore la compilation de l'installateur Inno Setup.

.PARAMETER Config
    Configuration de build : "Release" (défaut) ou "Debug".

.EXAMPLE
    .\build_windows.ps1                       # Build complet Release
    .\build_windows.ps1 -Config Debug         # Build Debug (console visible)
    .\build_windows.ps1 -SkipSigning          # Build sans signature

.NOTES
    Auteur   : SkyResize Project
    Version  : 2.0.0
    Requiert : PowerShell 5.1+, Python 3.10+, Inno Setup 6+
#>

[CmdletBinding()]
param(
    [ValidateSet("Release", "Debug")]
    [string]$Config = "Release",

    [switch]$SkipSigning = $false,
    [switch]$SkipInno   = $false
)

# ============================================================================
# Configuration
# ============================================================================
$SCRIPT_DIR      = Split-Path -Parent $PSScriptRoot
$PROJECT_ROOT    = Resolve-Path "$SCRIPT_DIR/../.."
$APP_NAME        = "SkyResize"
$SRC_DIR         = "$PROJECT_ROOT/src"
$ASSETS_DIR      = "$PROJECT_ROOT/assets"
$BUILD_DIR       = "$PROJECT_ROOT/build"
$DIST_DIR        = "$PROJECT_ROOT/dist"
$INSTALLER_DIR   = "$PROJECT_ROOT/installer"
$INNO_DIR        = "$INSTALLER_DIR/InnoSetup"
$INNO_SCRIPT     = "$INNO_DIR/SkyResize.iss"
$INNO_OUTPUT     = "$DIST_DIR"
$VENV_DIR        = "$PROJECT_ROOT/.venv"
$PYTHON          = if (Test-Path "$VENV_DIR/Scripts/python.exe") { "$VENV_DIR/Scripts/python.exe" } else { "python" }
$PIP             = if (Test-Path "$VENV_DIR/Scripts/pip.exe") { "$VENV_DIR/Scripts/pip.exe" } else { "pip" }

# Couleurs
$GREEN  = [System.ConsoleColor]::Green
$RED    = [System.ConsoleColor]::Red
$YELLOW = [System.ConsoleColor]::Yellow
$CYAN   = [System.ConsoleColor]::Cyan

function Write-Info {
    Write-Host "[INFO] $($args -join ' ')" -ForegroundColor $CYAN
}

function Write-Success {
    Write-Host "[OK]   $($args -join ' ')" -ForegroundColor $GREEN
}

function Write-Warning {
    Write-Host "[WARN] $($args -join ' ')" -ForegroundColor $YELLOW
}

function Write-Error {
    Write-Host "[ERREUR] $($args -join ' ')" -ForegroundColor $RED
}

# ============================================================================
# 1. Vérification des prérequis
# ============================================================================
Write-Info "=== Vérification des prérequis ==="

# Python
try {
    $pythonVersion = & $PYTHON --version 2>&1
    Write-Success "Python détecté : $pythonVersion"
} catch {
    Write-Error "Python introuvable. Installez Python 3.10+ depuis https://python.org"
    exit 1
}

# PyInstaller
try {
    & $PYTHON -c "import PyInstaller" 2>$null
    Write-Success "PyInstaller installé"
} catch {
    Write-Warning "PyInstaller manquant. Installation en cours..."
    & $PIP install pyinstaller
}

# Inno Setup
$INNO_COMPILER = Get-ItemProperty -Path "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*", "HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*" -ErrorAction SilentlyContinue |
    Where-Object { $_.DisplayName -like "*Inno Setup*" } |
    Select-Object -ExpandProperty InstallLocation -First 1

if (-not $INNO_COMPILER) {
    # Fallback : chemins courants
    $INNO_COMPILER = "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
    if (-not (Test-Path $INNO_COMPILER)) {
        $INNO_COMPILER = "C:\Program Files\Inno Setup 6\ISCC.exe"
    }
}

if (Test-Path $INNO_COMPILER) {
    Write-Success "Inno Setup détecté : $INNO_COMPILER"
} else {
    Write-Warning "Inno Setup non détecté."
    Write-Warning "Téléchargez-le depuis : https://jrsoftware.org/isdl.php"
    if (-not $SkipInno) {
        Write-Warning "L'installateur ne sera pas généré. Utilisez -SkipInno pour ignorer."
        exit 1
    }
}

# ============================================================================
# 2. Nettoyage
# ============================================================================
Write-Info "=== Nettoyage des anciens builds ==="

$cleanPaths = @(
    "$BUILD_DIR/*",
    "$DIST_DIR/*.exe",
    "$DIST_DIR/*.exe.sig"
)

foreach ($path in $cleanPaths) {
    if (Test-Path $path) {
        Remove-Item -Path $path -Recurse -Force -ErrorAction SilentlyContinue
    }
}
Write-Success "Nettoyage terminé"

# ============================================================================
# 3. Build PyInstaller
# ============================================================================
Write-Info "=== Compilation de $APP_NAME.exe (PyInstaller) ==="

$pyiArgs = @(
    "--name", $APP_NAME,
    "--onefile",
    "--noconfirm",
    "--distpath", "$DIST_DIR",
    "--workpath", "$BUILD_DIR/PyInstaller",
    "--specpath", "$BUILD_DIR/PyInstaller",
    "--icon", "$ASSETS_DIR/logo.ico",
    "--add-data", "$ASSETS_DIR;assets"
)

if ($Config -eq "Release") {
    $pyiArgs += "--windowed"
    $pyiArgs += "--clean"
} else {
    Write-Warning "Build Debug : la console Windows sera visible"
}

$pyiArgs += "$SRC_DIR/main.py"

Write-Info "Exécution : pyinstaller $($pyiArgs -join ' ')"
& $PYTHON -m PyInstaller $pyiArgs 2>&1 | ForEach-Object { Write-Host "  $_" }

$EXE_PATH = "$DIST_DIR/$APP_NAME.exe"
if (-not (Test-Path $EXE_PATH)) {
    Write-Error "Échec de la compilation : $EXE_PATH introuvable"
    exit 1
}

$exeSize = (Get-Item $EXE_PATH).Length / 1MB
Write-Success "$APP_NAME.exe généré ($([math]::Round($exeSize, 2)) Mo)"

# ============================================================================
# 4. Copie des fichiers supplémentaires pour l'installateur
# ============================================================================
Write-Info "=== Préparation des fichiers pour l'installateur ==="

$INSTALLER_FILES_DIR = "$BUILD_DIR/InstallerFiles"
if (Test-Path $INSTALLER_FILES_DIR) {
    Remove-Item -Path $INSTALLER_FILES_DIR -Recurse -Force
}
New-Item -Path $INSTALLER_FILES_DIR -ItemType Directory -Force | Out-Null

Copy-Item -Path $EXE_PATH -Destination "$INSTALLER_FILES_DIR/$APP_NAME.exe" -Force
Copy-Item -Path "$ASSETS_DIR/logo.ico" -Destination "$INSTALLER_FILES_DIR/logo.ico" -Force
Copy-Item -Path "$INNO_DIR/license.txt" -Destination "$INSTALLER_FILES_DIR/license.txt" -Force
Copy-Item -Path "$PROJECT_ROOT/README.md" -Destination "$INSTALLER_FILES_DIR/README.md" -Force

Write-Success "Fichiers préparés dans $INSTALLER_FILES_DIR"

# ============================================================================
# 5. Compilation Inno Setup
# ============================================================================
if (-not $SkipInno -and (Test-Path $INNO_COMPILER)) {
    Write-Info "=== Génération de $APP_NAME-Setup.exe (Inno Setup) ==="

    $issArgs = @(
        "/Q",
        "/O$DIST_DIR",
        "/F$APP_NAME-Setup",
        "$INNO_SCRIPT"
    )

    Write-Info "Exécution : $INNO_COMPILER $($issArgs -join ' ')"
    & $INNO_COMPILER $issArgs 2>&1 | ForEach-Object { Write-Host "  $_" }

    $SETUP_PATH = "$DIST_DIR/$APP_NAME-Setup.exe"
    if (Test-Path $SETUP_PATH) {
        $setupSize = (Get-Item $SETUP_PATH).Length / 1MB
        Write-Success "$APP_NAME-Setup.exe généré ($([math]::Round($setupSize, 2)) Mo)"
    } else {
        Write-Error "Échec de la génération de l'installateur"
        exit 1
    }
} else {
    Write-Warning "Génération de l'installateur ignorée"
}

# ============================================================================
# 6. Signature (optionnelle)
# ============================================================================
if (-not $SkipSigning) {
    $CERT_PATH = "$PROJECT_ROOT/certs/authenticode.pfx"
    if (Test-Path $CERT_PATH) {
        Write-Info "=== Signature des binaires ==="
        $timestamp_server = "http://timestamp.digicert.com"

        foreach ($bin in @($EXE_PATH, "$DIST_DIR/$APP_NAME-Setup.exe")) {
            if (Test-Path $bin) {
                & "signtool" sign /fd SHA256 /f $CERT_PATH /tr $timestamp_server /td SHA256 $bin 2>&1
                Write-Success "Signé : $(Split-Path $bin -Leaf)"
            }
        }
    } else {
        Write-Warning "Signature ignorée : certificat introuvable ($CERT_PATH)"
        Write-Warning "Placez votre certificat Authenticode dans 'certs/authenticode.pfx'"
    }
} else {
    Write-Info "Signature ignorée (option -SkipSigning)"
}

# ============================================================================
# 7. Checksums
# ============================================================================
Write-Info "=== Génération des checksums ==="

$CHECKSUM_FILE = "$DIST_DIR/checksums.txt"
"# $APP_NAME $Config - $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" | Out-File -FilePath $CHECKSUM_FILE -Encoding utf8
"" | Out-File -FilePath $CHECKSUM_FILE -Encoding utf8 -Append

foreach ($bin in @($EXE_PATH, "$DIST_DIR/$APP_NAME-Setup.exe")) {
    if (Test-Path $bin) {
        $hash = Get-FileHash -Path $bin -Algorithm SHA256
        "$($hash.Hash)  $(Split-Path $bin -Leaf)" | Out-File -FilePath $CHECKSUM_FILE -Encoding utf8 -Append
    }
}
Write-Success "Checksums générés : $CHECKSUM_FILE"

# ============================================================================
# 8. Résumé
# ============================================================================
Write-Info "========================================"
Write-Info "  BUILD TERMINÉ AVEC SUCCÈS"
Write-Info "========================================"
Write-Info ""
Write-Info "  Configuration : $Config"
Write-Info "  Exécutable    : $EXE_PATH"
if (Test-Path "$DIST_DIR/$APP_NAME-Setup.exe") {
    Write-Info "  Installateur  : $DIST_DIR/$APP_NAME-Setup.exe"
}
Write-Info "  Checksums     : $CHECKSUM_FILE"
Write-Info ""
Write-Info "  Pour installer : exécutez $APP_NAME-Setup.exe"

