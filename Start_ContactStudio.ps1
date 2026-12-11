param([switch]$NoBrowser)
$ErrorActionPreference='Stop'
$studioRoot=$PSScriptRoot
$config=Get-Content -LiteralPath (Join-Path $studioRoot 'app_config.json') -Raw | ConvertFrom-Json
foreach($required in @('datasets\catalog.json','models\robot_manifest.json','frontend\index.html')) { if(-not(Test-Path -LiteralPath (Join-Path $studioRoot $required))) { throw "Missing $required. Run Build_ContactStudio.ps1 first." } }
if(-not(Test-Path -LiteralPath $config.python)){throw "Python unavailable: $($config.python)"}
$servicePort=[int]$config.port
while($servicePort -le 7899){
    $listener=Get-NetTCPConnection -LocalPort $servicePort -State Listen -ErrorAction SilentlyContinue
    if(-not $listener){break}
    try { $health=Invoke-RestMethod -Uri "http://127.0.0.1:$servicePort/health" -TimeoutSec 2; if($health.app -eq $config.name){if(-not $NoBrowser){Start-Process "http://127.0.0.1:$servicePort"};Write-Output "Already running: http://127.0.0.1:$servicePort";exit 0} } catch {}
    $servicePort++
}
if($servicePort -gt 7899){throw 'No available loopback service port'}
$logRoot=Join-Path $studioRoot 'reports'
$serverPath=Join-Path $studioRoot 'backend\server.py'
$launchArgs=@('"'+$serverPath+'"','--port',"$servicePort")
$serviceProcess=Start-Process -FilePath $config.python -ArgumentList $launchArgs -WorkingDirectory $studioRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $logRoot 'server.log') -RedirectStandardError (Join-Path $logRoot 'server_error.log') -PassThru
$url="http://127.0.0.1:$servicePort"
$healthy=$false
for($attempt=0;$attempt -lt 30;$attempt++) {try {$health=Invoke-RestMethod -Uri "$url/health" -TimeoutSec 2;if($health.app -eq $config.name){$healthy=$true;break}}catch{};Start-Sleep -Milliseconds 300}
if(-not $healthy){throw "Service health check failed; see $logRoot\server_error.log"}
$record=@{app=$config.name;launcher_pid=$serviceProcess.Id;server_pid=$health.pid;port=$servicePort;url=$url;server_path=$serverPath;started=(Get-Date).ToString('o')}
$record | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $logRoot 'service_instance.json') -Encoding utf8
if(-not $NoBrowser){Start-Process $url}
Write-Output "Ready: $url (PID $($health.pid))"
