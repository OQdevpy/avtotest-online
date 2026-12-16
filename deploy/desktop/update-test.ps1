# Desktop avtomatik yangilanish sinovi (Windows, GitHub Actions'da).
#
# 1) admin.prava777.uz -> 127.0.0.1 (hosts), o'z CA bilan HTTPS sertifikat,
#    nginx /media/desktop/<sub>/ da v2 fayllari (+ v1 blockmap) — serverdagidek.
# 2) v1 ni jim o'rnatib, ishga tushiradi; updater.log da "yuklandi" kutiladi.
# 3) Mode:
#    now     — dialogda "Hozir yangilash" bosiladi -> v2 o'rnatilib, ilova qayta ochiladi
#    quit    — "Keyinroq", so'ng ilova yopiladi -> yopilganda v2 o'rnatiladi
#    offline — server o'chiq: ilova yiqilmay ishlashi, log'da xato yozilishi
#    Yuklangan baytlar nginx log'idan sanaladi: qo'lda o'rnatilgan v1 dan v2 ga
#    birinchi yangilanish ham differensial (faqat o'zgargan bloklar) bo'lishi kerak.
#    now rejimida serverga v3 qo'yilib, ikkinchi yangilanish ham o'lchanadi.
# Har holatda AppData'dagi belgi-fayl yangilanishdan keyin qolishi tekshiriladi.
param(
  [Parameter(Mandatory)] [ValidateSet('frontend', 'teacher')] [string] $App,
  [Parameter(Mandatory)] [ValidateSet('now', 'quit', 'offline')] [string] $Mode,
  [Parameter(Mandatory)] [string] $Artifacts,
  [Parameter(Mandatory)] [string] $Out
)
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Force $Out | Out-Null
Add-Type -AssemblyName System.Windows.Forms, System.Drawing, UIAutomationClient, UIAutomationTypes

$Product = @{ frontend = 'Avto Quiz'; teacher = 'Avto Teacher' }[$App]
$Sub = @{ frontend = 'student'; teacher = 'teacher' }[$App]
$UserData = Join-Path $env:APPDATA $Product
$UpdLog = Join-Path $UserData 'updater.log'
$script:Failed = @()

function Say($msg) { Write-Host "[$(Get-Date -Format HH:mm:ss)] $msg" }
function Check($ok, $msg) {
  if ($ok) { Say "OK   $msg" } else { Say "XATO $msg"; $script:Failed += $msg }
}
function Shot($name) {
  try {
    $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
    $bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
    $bmp.Save((Join-Path $Out "$name.png"))
    $g.Dispose(); $bmp.Dispose()
  } catch { Say "skrinshot olinmadi: $_" }
}
function Installed() {
  Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*' -ErrorAction SilentlyContinue |
    Where-Object { $_.DisplayName -like "$Product*" } | Select-Object -First 1
}
function AppProcs() { @(Get-Process -Name $Product -ErrorAction SilentlyContinue) }
function WaitFor($what, $seconds, [scriptblock] $cond) {
  $deadline = (Get-Date).AddSeconds($seconds)
  while ((Get-Date) -lt $deadline) { if (& $cond) { Say "$what ($([int]($seconds - ($deadline - (Get-Date)).TotalSeconds)) s)"; return $true }; Start-Sleep 1 }
  Say "kutish tugadi: $what"; return $false
}
# nginx access.log'dagi .exe so'rovlari: [so'rovlar, 206 (Range) so'rovlar, yuborilgan baytlar]
function ExeTraffic($skip) {
  $lines = @(Get-Content (Join-Path $Ngx 'logs\access.log') -ErrorAction SilentlyContinue | Select-Object -Skip $skip |
    Where-Object { $_ -match '\.exe HTTP' })
  $bytes = 0; foreach ($l in $lines) { $m = [regex]::Match($l, '" \d{3} (\d+) '); if ($m.Success) { $bytes += [long]$m.Groups[1].Value } }
  @($lines.Count, @($lines | Where-Object { $_ -match '" 206 ' }).Count, $bytes)
}
function AccessLines() { @(Get-Content (Join-Path $Ngx 'logs\access.log') -ErrorAction SilentlyContinue).Count }
function MB($b) { '{0:N1} MB' -f ($b / 1MB) }
function LogText() { if (Test-Path $UpdLog) { Get-Content $UpdLog -Raw } else { '' } }
function ClickButton($name, $seconds) {
  $cond = New-Object System.Windows.Automation.PropertyCondition(
    [System.Windows.Automation.AutomationElement]::NameProperty, $name)
  $deadline = (Get-Date).AddSeconds($seconds)
  while ((Get-Date) -lt $deadline) {
    $el = [System.Windows.Automation.AutomationElement]::RootElement.FindFirst(
      [System.Windows.Automation.TreeScope]::Descendants, $cond)
    if ($el) {
      $el.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
      Say "tugma bosildi: $name"; return $true
    }
    Start-Sleep 1
  }
  return $false
}

trap {
  Say "TO'XTADI: $_ ($($_.InvocationInfo.ScriptLineNumber)-qator)"
  Shot 'xato'
  if (Test-Path $UpdLog) { Copy-Item $UpdLog (Join-Path $Out 'updater.log'); Get-Content $UpdLog | Write-Host }
  exit 1
}

$v1 = Get-ChildItem (Join-Path $Artifacts 'v1') -Filter '*.exe' | Select-Object -First 1
$v1Ver = [regex]::Match($v1.Name, '(\d+\.\d+\.\d+)\.exe$').Groups[1].Value
$v2Ver = [regex]::Match((Get-Content (Join-Path $Artifacts 'v2/latest.yml') -Raw), 'version:\s*(\S+)').Groups[1].Value
$v3Dir = Join-Path $Artifacts 'v3'
$v3Ver = if (Test-Path "$v3Dir/latest.yml") { [regex]::Match((Get-Content "$v3Dir/latest.yml" -Raw), 'version:\s*(\S+)').Groups[1].Value } else { '' }
Say "$Product : v1=$v1Ver -> v2=$v2Ver -> v3=$v3Ver, mode=$Mode"

# --- server: hosts + sertifikat + nginx ------------------------------------
$Srv = 'C:\updsrv'
$Media = Join-Path $Srv "media\desktop\$Sub"
New-Item -ItemType Directory -Force $Media | Out-Null
Copy-Item (Join-Path $Artifacts 'v2\*') $Media
Copy-Item "$($v1.FullName).blockmap" $Media   # differensial yuklash eski blockmap'ni ham so'raydi
Copy-Item $v1.FullName $Media                 # serverda eski exe ham turadi (odatdagidek)
Get-ChildItem $Media | ForEach-Object { Say "server: $($_.Name) ($($_.Length))" }

$openssl = 'C:\Program Files\Git\usr\bin\openssl.exe'
Push-Location $Srv
& $openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj '/CN=Prava777 Test CA' -keyout ca.key -out ca.crt `
  -addext 'basicConstraints=critical,CA:TRUE' -addext 'keyUsage=critical,keyCertSign,cRLSign' 2>$null
& $openssl req -newkey rsa:2048 -nodes -subj '/CN=admin.prava777.uz' -keyout key.pem -out leaf.csr 2>$null
Set-Content -Encoding ascii ext.cnf "subjectAltName=DNS:admin.prava777.uz`nbasicConstraints=CA:FALSE`nextendedKeyUsage=serverAuth"
& $openssl x509 -req -in leaf.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 2 -extfile ext.cnf -out cert.pem 2>$null
Pop-Location
Import-Certificate -FilePath "$Srv\ca.crt" -CertStoreLocation Cert:\LocalMachine\Root | Out-Null
Add-Content -Path "$env:windir\System32\drivers\etc\hosts" -Value "`n127.0.0.1 admin.prava777.uz"

$ngxZip = Join-Path $env:TEMP 'nginx.zip'
Invoke-WebRequest 'https://nginx.org/download/nginx-1.26.2.zip' -OutFile $ngxZip
Expand-Archive $ngxZip -DestinationPath $Srv -Force
$Ngx = Join-Path $Srv 'nginx-1.26.2'
$srvFwd = $Srv.Replace('\', '/')
@"
worker_processes 1;
events { worker_connections 64; }
http {
  include mime.types;
  default_type application/octet-stream;
  log_format upd '`$time_local "`$request" `$status `$body_bytes_sent range="`$http_range" ua="`$http_user_agent"';
  access_log logs/access.log upd;
  server {
    listen 443 ssl;
    server_name admin.prava777.uz;
    ssl_certificate $srvFwd/cert.pem;
    ssl_certificate_key $srvFwd/key.pem;
    location /media/ { alias $srvFwd/media/; }
  }
}
"@ | Set-Content -Encoding ascii (Join-Path $Ngx 'conf\nginx.conf')
if ($Mode -ne 'offline') {
  Start-Process -FilePath (Join-Path $Ngx 'nginx.exe') -WorkingDirectory $Ngx -WindowStyle Hidden
  Start-Sleep 2
  $probe = Invoke-WebRequest "https://admin.prava777.uz/media/desktop/$Sub/latest.yml" -UseBasicParsing
  $body = if ($probe.Content -is [byte[]]) { [Text.Encoding]::UTF8.GetString($probe.Content) } else { [string]$probe.Content }
  Check ($body -match "version: $v2Ver") "server HTTPS orqali latest.yml beradi (sertifikat ishonchli)"
}

# --- v1 o'rnatish ---------------------------------------------------------
Start-Process -FilePath $v1.FullName -ArgumentList '/S' -Wait
$inst = Installed
# Registrda InstallLocation yo'q — papka uninstaller yo'lidan olinadi
$InstDir = if ($inst.InstallLocation) { $inst.InstallLocation } else {
  Split-Path ([regex]::Match([string]$inst.UninstallString, '"([^"]+)"').Groups[1].Value) }
if (-not $InstDir -or -not (Test-Path $InstDir)) {
  $InstDir = (Get-ChildItem "$env:LOCALAPPDATA\Programs" -Recurse -Filter "$Product.exe" | Select-Object -First 1).DirectoryName }
Check ($inst -and $inst.DisplayVersion -eq $v1Ver) "v1 o'rnatildi ($($inst.DisplayVersion)) -> $InstDir"
$Exe = Join-Path $InstDir "$Product.exe"
Check (Test-Path $Exe) "dastur fayli bor: $Exe"
Check (Test-Path (Join-Path $InstDir 'resources\app-update.yml')) "app-update.yml bor"

Start-Process -FilePath $Exe
Check (WaitFor 'ilova ishga tushdi' 30 { (AppProcs).Count -gt 0 }) "v1 ishga tushdi"
# Electron userData papkasini taxmin qilmaymiz: ilova yozgan app-version.txt dan topamiz
$script:found = $null
[void](WaitFor 'userData topildi' 30 {
  $script:found = Get-ChildItem $env:APPDATA -Directory | ForEach-Object { Join-Path $_.FullName 'app-version.txt' } |
    Where-Object { (Test-Path $_) -and ((Get-Content $_ -Raw).Trim() -eq $v1Ver) } | Select-Object -First 1
  [bool]$script:found })
if ($script:found) { $UserData = Split-Path $script:found; $UpdLog = Join-Path $UserData 'updater.log' }
Check ([bool]$script:found) "ilova ma'lumotlari papkasi: $UserData"
Set-Content (Join-Path $UserData 'test-marker.txt') 'qolishi kerak'
Start-Sleep 5
Shot '1-v1-ochildi'

if ($Mode -eq 'offline') {
  Check (WaitFor 'log: tekshiruv xatosi' 90 { (LogText) -match 'xato' }) "internetsiz: xato log'ga yozildi"
  Start-Sleep 5
  Check ((AppProcs).Count -gt 0) "internetsiz: ilova yiqilmadi, ishlayapti"
  Check ((Installed).DisplayVersion -eq $v1Ver) "internetsiz: versiya o'zgarmadi"
  Shot '2-offline'
} else {
  Check (WaitFor 'log: yuklandi' 240 { (LogText) -match 'yuklandi' }) "v2 fonda yuklandi"
  Start-Sleep 3
  Shot '2-dialog'
  if ($Mode -eq 'now') {
    Check (ClickButton 'Hozir yangilash' 30) "dialog chiqdi va 'Hozir yangilash' bosildi"
  } else {
    Check (ClickButton 'Keyinroq' 30) "dialog chiqdi va 'Keyinroq' bosildi"
    Start-Sleep 5
    Check ((Installed).DisplayVersion -eq $v1Ver) "'Keyinroq'dan keyin ilova ishlayveradi, hali o'rnatilmagan"
    Shot '3-keyinroq'
    foreach ($p in AppProcs) { if ($p.MainWindowHandle -ne 0) { [void]$p.CloseMainWindow() } }
    Check (WaitFor 'ilova yopildi' 30 { (AppProcs).Count -eq 0 }) "ilova yopildi"
  }
  Check (WaitFor 'v2 o''rnatildi' 240 { (Installed).DisplayVersion -eq $v2Ver }) "yangilanish o'rnatildi: $v2Ver"
  $fv = (Get-Item $Exe -ErrorAction SilentlyContinue).VersionInfo.ProductVersion
  Check ($fv -like "$v2Ver*") "exe fayl versiyasi: $fv"
  if ($Mode -eq 'now') {
    Check (WaitFor 'ilova qayta ochildi' 60 { (AppProcs).Count -gt 0 }) "yangilangandan keyin ilova o'zi qayta ochildi"
    Start-Sleep 8
    Check (WaitFor 'app-version.txt = v2' 30 { ((Get-Content (Join-Path $UserData 'app-version.txt') -ErrorAction SilentlyContinue) -join '').Trim() -eq $v2Ver }) "ilova yangi versiyada ishlayapti (app-version.txt)"
  }
  Shot '4-yangilangan'
  Check (Test-Path (Join-Path $UserData 'test-marker.txt')) "AppData yangilanishda o'chirilmadi"
  $v2Size = (Get-Item (Get-ChildItem (Join-Path $Artifacts 'v2') -Filter '*.exe' | Select-Object -First 1).FullName).Length
  $t1 = ExeTraffic 0
  Say "1-yangilanish (v1 -> v2): $($t1[0]) so'rov, $($t1[1]) ta Range, yuklandi $(MB $t1[2]) / to'liq fayl $(MB $v2Size)"
  Check ($t1[1] -gt 0 -and $t1[2] -lt $v2Size / 2) "1-yangilanish differensial (to'liq faylning yarmidan kam yuklandi)"

  if ($Mode -eq 'now' -and $v3Ver) {
    # --- ikkinchi yangilanish: serverga v3 qo'yiladi, ilova qayta ochiladi ---
    foreach ($p in AppProcs) { if ($p.MainWindowHandle -ne 0) { [void]$p.CloseMainWindow() } }
    [void](WaitFor 'ilova yopildi' 30 { (AppProcs).Count -eq 0 })
    foreach ($p in AppProcs) { try { $p.Kill() } catch {} }
    Copy-Item (Join-Path $v3Dir '*') $Media -Force
    Get-ChildItem $Media | ForEach-Object { Say "server: $($_.Name) ($($_.Length))" }
    $skip = AccessLines
    Start-Process -FilePath $Exe
    Check (WaitFor 'log: v3 yuklandi' 240 { (LogText) -match "yuklandi: $([regex]::Escape($v3Ver))" }) "v3 fonda yuklandi"
    Start-Sleep 3
    Shot '5-v3-dialog'
    Check (ClickButton 'Hozir yangilash' 30) "v3: 'Hozir yangilash' bosildi"
    Check (WaitFor 'v3 o''rnatildi' 240 { (Installed).DisplayVersion -eq $v3Ver }) "ikkinchi yangilanish o'rnatildi: $v3Ver"
    Check (WaitFor 'app-version.txt = v3' 90 { ((Get-Content (Join-Path $UserData 'app-version.txt') -ErrorAction SilentlyContinue) -join '').Trim() -eq $v3Ver }) "ilova v3 da ishlayapti"
    Shot '6-v3'
    $v3Size = (Get-Item (Get-ChildItem $v3Dir -Filter '*.exe' | Select-Object -First 1).FullName).Length
    $t2 = ExeTraffic $skip
    Say "2-yangilanish (v2 -> v3): $($t2[0]) so'rov, $($t2[1]) ta Range, yuklandi $(MB $t2[2]) / to'liq fayl $(MB $v3Size)"
    Check ($t2[1] -gt 0 -and $t2[2] -lt $v3Size / 2) "2-yangilanish differensial (to'liq faylning yarmidan kam yuklandi)"
    Check (Test-Path (Join-Path $UserData 'test-marker.txt')) "AppData ikkinchi yangilanishda ham qoldi"
  }
  Get-Content (Join-Path $Ngx 'logs\access.log') -ErrorAction SilentlyContinue | Set-Content (Join-Path $Out 'nginx-access.log')
}

if (Test-Path $UpdLog) { Copy-Item $UpdLog (Join-Path $Out 'updater.log'); Say "--- updater.log ---"; Get-Content $UpdLog | Write-Host }
foreach ($p in AppProcs) { try { $p.Kill() } catch {} }
Get-Process nginx -ErrorAction SilentlyContinue | Stop-Process -Force

if ($script:Failed.Count) { Say "MUVAFFAQIYATSIZ: $($script:Failed -join '; ')"; exit 1 }
Say "HAMMASI O'TDI"
