$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
python -m PyInstaller --noconfirm --clean --onedir --name NetLayerLab --collect-all customtkinter --collect-all scapy --collect-all pyftpdlib --collect-all paramiko --add-data 'www;www' --add-data 'ftproot;ftproot' netlayer_gui.py
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
Write-Host 'Launch dist\NetLayerLab\NetLayerLab.exe'
