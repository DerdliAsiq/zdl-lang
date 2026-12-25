# dist\zdl-setup.exe dosyasını gerçekten kurar, dener ve kaldırır (yalnızca CI için).
$ErrorActionPreference = "Stop"
if (-not $env:CI) { throw "Bu betik kullanıcı PATH'ini değiştirir; yalnızca CI'da çalışır." }
[Console]::OutputEncoding = [Text.Encoding]::UTF8  # ZDL yönlendirilmiş çıktıyı UTF-8 yazar
$app = "$env:LOCALAPPDATA\Programs\zdl"
$python = (Get-Command python).Source  # aşağıda PATH kısaltılıyor
$quiet = "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"

# Genişletilmemiş ham değer: %USERPROFILE% gibi girdiler bozulmamalı
function UserPath { (Get-Item HKCU:\Environment).GetValue("Path", "", "DoNotExpandEnvironmentNames") }
function Check($ok, $message) { if (-not $ok) { throw $message } else { "ok   $message" } }
# Hata, GitHub'da çalışma sayfasında açıkça görünsün
trap { "::error::$($_ -replace "`r?`n", ' ') (satır $($_.InvocationInfo.ScriptLineNumber))"; exit 1 }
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

$argument = cmd /c "zdl run scripts\argumanlar.zd ""a b"" ş "
Check ($argument -eq "['a b', 'ş']") "başlatıcı argümanları olduğu gibi iletir: $argument"
cmd /c "zdl run yok.zd 2>nul"
Check ($LASTEXITCODE -eq 1) "başlatıcı çıkış kodunu iletir"

# Asıl iddia: kurulan ZDL, Python'dan hızlı
$speed = & $python benchmarks\run.py --zdl "$app\zdl.exe" --min 1.0 2>&1 | Out-String
$speed
Check ($LASTEXITCODE -eq 0) "bütün hız testlerinde Python'dan hızlı: $speed"

Run "$app\unins000.exe"
Check ((UserPath) -eq $before) "kaldırma PATH'i eski haline getirir"
Check (-not (Test-Path "$app\zdl.exe")) "kaldırma zdl.exe'yi siler"
Check (-not (Test-Path "$app\runtime")) "kaldırma PyPy'yi siler"
