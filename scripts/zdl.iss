; ZDL Windows kurulum programı (Inno Setup 6).
; Derleme: önce pypy3 scripts/build_fast.py, sonra: iscc /DVersion=X.Y.Z scripts\zdl.iss

[Setup]
AppId={{7C0F5B0E-3C1D-4E0B-9B57-2D4C6A1E8F30}
AppName=ZDL
AppVersion={#Version}
AppPublisher=ZeroDay Club
AppPublisherURL=https://github.com/DerdliAsiq/zdl-lang
; Yönetici izni istemez; yalnızca geçerli kullanıcıya kurar
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\zdl
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ChangesEnvironment=yes
UninstallDisplayIcon={app}\zdl.exe
OutputDir=..\dist
OutputBaseFilename=zdl-setup

[Languages]
Name: "tr"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[InstallDelete]
; Eski sürümün dosyaları yenisine karışmasın
Type: filesandordirs; Name: "{app}\runtime"
Type: filesandordirs; Name: "{app}\app"

[Files]
Source: "..\dist\fast\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\ZDL"; Filename: "{app}\zdl.exe"

[Code]
function ReadUserPath(var Path: String): Boolean;
begin
  Path := '';
  // Değer var ama okunamıyorsa üzerine yazmak kullanıcının PATH'ini silerdi
  Result := RegQueryStringValue(HKCU, 'Environment', 'Path', Path)
    or not RegValueExists(HKCU, 'Environment', 'Path');
end;

function AppPosition(const Path: String): Integer;
begin
  Result := Pos(';' + Lowercase(ExpandConstant('{app}')) + ';', ';' + Lowercase(Path) + ';');
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Path: String;
  Ok: Boolean;
begin
  if CurStep <> ssPostInstall then exit;
  Ok := ReadUserPath(Path);
  if Ok and (AppPosition(Path) = 0) then
  begin
    if (Path <> '') and (Path[Length(Path)] <> ';') then Path := Path + ';';
    Ok := RegWriteExpandStringValue(HKCU, 'Environment', 'Path', Path + ExpandConstant('{app}'));
  end;
  if not Ok then
    SuppressibleMsgBox('PATH güncellenemedi. Bu klasörü elle ekleyin: ' + ExpandConstant('{app}'),
      mbError, MB_OK, IDOK);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Path: String;
  Position: Integer;
begin
  if (CurUninstallStep <> usPostUninstall) or not ReadUserPath(Path) then exit;
  Position := AppPosition(Path);
  if Position = 0 then exit;
  Path := ';' + Path + ';';
  Delete(Path, Position, Length(ExpandConstant('{app}')) + 1);
  RegWriteExpandStringValue(HKCU, 'Environment', 'Path', Copy(Path, 2, Length(Path) - 2));
end;
