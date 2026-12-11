$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$config=Get-Content -LiteralPath '.\app_config.json' -Raw | ConvertFrom-Json
$buildLog=Join-Path $PSScriptRoot 'reports\build.log'
Start-Transcript -Path $buildLog -Force
try {
    foreach($script in @('export_robot_model.py','build_catalog.py','validate_dataset.py')) {
        & $config.python (Join-Path $PSScriptRoot "backend\$script")
        if($LASTEXITCODE -ne 0){throw "Build failed: $script"}
    }
    & $config.python -m unittest discover -s tests -v
    if($LASTEXITCODE -ne 0){throw 'Smoke validation failed'}
    Write-Output 'Build complete. Run Start_ContactStudio.bat'
} finally {Stop-Transcript}
