# Installs the freshly built app and checks it the way a person would use it.
$ErrorActionPreference = 'Stop'
$shots = "$PWD\shots"; New-Item -ItemType Directory -Force $shots | Out-Null
$setup = (Get-ChildItem target\release\bundle\nsis\*-setup.exe)[0].FullName
Start-Process $setup '/S' -Wait
$exe = "$env:LOCALAPPDATA\LiftPlan\LiftPlan.exe"
if (!(Test-Path $exe)) { throw "Not installed at $exe" }
# On this machine only: lets the test look inside the window. The app itself never opens this port.
$key = 'HKLM:\SOFTWARE\Policies\Microsoft\Edge\WebView2\AdditionalBrowserArguments'
New-Item $key -Force | Out-Null; New-ItemProperty $key -Name 'LiftPlan.exe' -Value '--remote-debugging-port=9222' -Force | Out-Null
function Shot($name) {
  Add-Type -AssemblyName System.Windows.Forms, System.Drawing
  $r = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $bmp = New-Object System.Drawing.Bitmap $r.Width, $r.Height
  [System.Drawing.Graphics]::FromImage($bmp).CopyFromScreen(0, 0, 0, 0, $bmp.Size); $bmp.Save("$shots\$name.png")
}
function Stop-App { Get-Process LiftPlan -ErrorAction SilentlyContinue | ForEach-Object { $_.CloseMainWindow() | Out-Null }; Start-Sleep 5
  if (Get-Process LiftPlan -ErrorAction SilentlyContinue) { throw 'The window did not close' } }

Start-Process $exe; Start-Sleep 15; Shot 'launch'
Get-NetTCPConnection -LocalPort 9222 -ErrorAction SilentlyContinue | Format-Table | Out-String
node test\drive.mjs first $shots; if ($LASTEXITCODE) { Shot 'failed'; throw 'First run failed' }
Shot 'desktop'
Start-Process $exe; Start-Sleep 4
$n = @(Get-Process LiftPlan).Count; if ($n -ne 1) { throw "Opening twice left $n copies running" }
'ok   opening twice keeps one window'
Stop-App

Get-ChildItem "${env:ProgramFiles(x86)}\Microsoft\EdgeWebView\Application" -Recurse -Filter msedgewebview2.exe | ForEach-Object {
  New-NetFirewallRule -DisplayName "block $($_.FullName)" -Direction Outbound -Action Block -Program $_.FullName | Out-Null }
Start-Process $exe
node test\drive.mjs offline $shots; if ($LASTEXITCODE) { Shot 'failed'; throw 'Offline run failed' }
Stop-App
