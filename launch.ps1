$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
python netlayer_gui.py
if ($LASTEXITCODE -ne 0) { throw 'NetLayer exited with an error' }
