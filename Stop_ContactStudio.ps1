$ErrorActionPreference='Stop'
$recordPath=Join-Path $PSScriptRoot 'reports\service_instance.json'
if(-not(Test-Path -LiteralPath $recordPath)){Write-Output 'No owned service record';exit 0}
$record=Get-Content -LiteralPath $recordPath -Raw | ConvertFrom-Json
$process=Get-CimInstance Win32_Process -Filter "ProcessId=$($record.server_pid)" -ErrorAction SilentlyContinue
if(-not $process){Write-Output 'Service already stopped';exit 0}
if(-not $process.CommandLine.Contains($record.server_path) -or -not $process.CommandLine.Contains('--port')){throw 'PID identity changed; refusing to stop unrelated process'}
$health=Invoke-RestMethod -Uri "$($record.url)/health" -TimeoutSec 2
if($health.app -ne 'DexManip Contact Dynamics Studio' -or $health.pid -ne $record.server_pid){throw 'Health identity mismatch'}
Stop-Process -Id $record.server_pid
Write-Output 'Contact Studio service stopped'
