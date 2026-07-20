;==============================================================================
; SkyResize.iss — Script Inno Setup pour SkyResize-Windows
;
; Génère : SkyResize-Setup.exe
; Prérequis : Inno Setup 6+ (https://jrsoftware.org/isdl.php)
;
; Usage via build_windows.ps1 (recommandé) :
;   .\build_windows.ps1
;
; Usage manuel :
;   ISCC.exe SkyResize.iss
;==============================================================================

#define MyAppName        "SkyResize"
#define MyAppVersion     "2.0.0"
#define MyAppPublisher   "SkyResize Project"
#define MyAppURL         "https://github.com/skyblue-corporation/SkyResize"
#define MyAppExeName     "SkyResize.exe"
#define MyAppAssocName   "SkyResize Image/PDF"
#define MyAppAssocExt    ".png"
#define MyAppAssocKey    MyAppName + MyAppAssocExt

; Répertoires (relatifs à l'emplacement du .iss)
#define BuildDir         "..\..\build\InstallerFiles"
#define DistDir          "..\..\dist"
#define AssetsDir        "..\..\assets"

[Setup]
; Identifiant unique de l'application
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}/releases

; Répertoire d'installation par défaut
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}

; Compression
Compression=lzma2/max
SolidCompression=yes
LZMAUseSeparateProcess=yes

; Options de sortie
OutputDir={#DistDir}
OutputBaseFilename={#MyAppName}-Setup
SetupIconFile={#AssetsDir}\logo.ico
UninstallDisplayIcon={app}\{#MyAppExeName}

; Options d'installation
AllowNoIcons=yes
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=commandline
UsePreviousAppDir=yes
UsePreviousGroup=yes
DisableProgramGroupPage=yes
CloseApplications=yes
RestartApplications=no

; Version et langue
ShowLanguageDialog=no
LanguageDetectionMethod=uilanguage
WizardStyle=modern
VersionInfoVersion={#MyAppVersion}
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription={#MyAppName} - Redimensionnement d'images et PDF

; Signature (optionnel - décommenter si vous avez un certificat)
; SignTool=signtool

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Cr&éer un raccourci sur le bureau"; GroupDescription: "Icônes supplémentaires:"
Name: "quicklaunchicon"; Description: "Créer un raccourci dans la &barre de lancement rapide"; GroupDescription: "Icônes supplémentaires:"; Flags: unchecked

[Files]
; Exécutable principal
Source: "{#BuildDir}\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion

; Ressources
Source: "{#BuildDir}\logo.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#BuildDir}\license.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#BuildDir}\README.md"; DestDir: "{app}"; Flags: ignoreversion

; Assets (icônes, images, etc.)
Source: "{#AssetsDir}\icons\*"; DestDir: "{app}\assets\icons"; Flags: ignoreversion createallsubdirs recursesubdirs
Source: "{#AssetsDir}\images\*"; DestDir: "{app}\assets\images"; Flags: ignoreversion createallsubdirs recursesubdirs

; Dossier de mise à jour
Source: "..\..\update\version.json"; DestDir: "{app}\update"; Flags: ignoreversion

[Icons]
; Menu Démarrer
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\logo.ico"
Name: "{group}\Désinstaller {#MyAppName}"; Filename: "{uninstallexe}"; IconFilename: "{app}\logo.ico"

; Bureau
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\logo.ico"; Tasks: desktopicon

; Lancement rapide
Name: "{userappdata}\Microsoft\Internet Explorer\Quick Launch\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: quicklaunchicon

[Run]
; Lancer l'application après installation (optionnel)
Filename: "{app}\{#MyAppExeName}"; Description: "Lancer {#MyAppName}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
; Nettoyage des fichiers de logs
Filename: "{cmd}"; Parameters: "/c rmdir /s /q ""{app}\logs"" 2>nul"; Flags: runhidden

[Registry]
; Association de fichiers (optionnel)
Root: HKA; Subkey: "Software\Classes\{#MyAppAssocExt}\OpenWithProgids"; ValueType: string; ValueName: "{#MyAppAssocKey}"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\{#MyAppAssocKey}"; ValueType: string; ValueName: ""; ValueData: "{#MyAppAssocName}"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\{#MyAppAssocKey}\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\{#MyAppExeName},0"
Root: HKA; Subkey: "Software\Classes\{#MyAppAssocKey}\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#MyAppExeName}"" ""%1"""
Root: HKA; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".png"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".jpg"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".jpeg"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".pdf"; ValueData: ""

[Code]
{ Gestion de la détection d'ImageMagick au démarrage }
function IsImageMagickInstalled: Boolean;
begin
  Result := False;
  if FileExists(ExpandConstant('{pf64}\ImageMagick\magick.exe')) then
    Result := True
  else if FileExists(ExpandConstant('{pf32}\ImageMagick\magick.exe')) then
    Result := True
  else if FileExists(ExpandConstant('{pf}\ImageMagick\magick.exe')) then
    Result := True
  else
    Result := False;
end;

function InitializeSetup: Boolean;
begin
  Result := True;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    if not IsImageMagickInstalled then
    begin
      MsgBox(
        'Attention : ImageMagick n''est pas détecté sur ce système.' + #13#10 +
        #13#10 +
        'SkyResize nécessite ImageMagick pour fonctionner.' + #13#10 +
        #13#10 +
        'Vous pouvez le télécharger depuis :' + #13#10 +
        'https://imagemagick.org/script/download.php#windows' + #13#10 +
        #13#10 +
        'L''application va maintenant se lancer, mais certaines' + #13#10 +
        'fonctionnalités seront désactivées jusqu''à l''installation d''ImageMagick.',
        mbInformation,
        MB_OK
      );
    end;
  end;
end;

[CustomMessages]
french.SkyResizeRunning = SkyResize est en cours d'exécution. Veuillez le fermer avant de continuer.
english.SkyResizeRunning = SkyResize is currently running. Please close it before proceeding.

