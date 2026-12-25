# dist\zdl-setup.exe dosyasını gerçekten kurar, dener ve kaldırır (yalnızca CI için).
$ErrorActionPreference = "Stop"
if (-not $env:CI) { throw "Bu betik kullanıcı PATH'ini değiştirir; yalnızca CI'da çalışır." }
$app = "$env:LOCALAPPDATA\Programs\zdl"
$quiet = "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"

# Genişletilmemiş ham değer: %USERPROFILE% gibi girdiler bozulmamalı
function UserPath { (Get-Item HKCU:\Environment).GetValue("Path", "", "DoNotExpandEnvironmentNames") }
function Check($ok, $message) { if (-not $ok) { throw $message } else { "ok   $message" } }
function Run($exe) {
    $p = Start-Process $exe $quiet -Wait -PassThru
    Check ($p.ExitCode -eq 0) "$(Split-Path $exe -Leaf) çıkış kodu 0"
}

Set-ItemProperty HKCU:\Environment Path "%USERPROFILE%\bin;C:\Araçlar" -Type ExpandString
$before = UserPath

Run "dist\zdl-setup.exe"
Check ((UserPath) -eq "$before;$app") "PATH'e eklendi, eski girdiler duruyor"
Run "dist\zdl-setup.exe"
Check ((UserPath) -eq "$before;$app") "yeniden kurulum PATH'i çoğaltmaz"

# Yeni açılan bir CMD'nin göreceği PATH
$env:Path = "$env:SystemRoot\System32;" + [Environment]::ExpandEnvironmentVariables((UserPath))
$version = cmd /c "zdl --version"
Check ($version -eq "ZDL $args") "CMD'de zdl --version: $version"
$out = cmd /c "zdl run examples\phase21.zd"
Check ($LASTEXITCODE -eq 0 -and $out[-1] -eq "done") "CMD'de zdl run"

Run "$app\unins000.exe"
Check ((UserPath) -eq $before) "kaldırma PATH'i eski haline getirir"
Check (-not (Test-Path "$app\zdl.exe")) "kaldırma zdl.exe'yi siler"
