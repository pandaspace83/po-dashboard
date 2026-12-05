# Keeps the pilot's WSL machine running from Windows start-up, whether or not anyone is signed in (ARCHITECTURE 18.8,
# OPERATIONS 17 C5). Started by the scheduled task that register-keep-wsl-task.ps1 makes. WSL stops a distro when nothing
# is using it, and Docker and Tailscale live inside it, so this holds one quiet process open and starts it again if it ends.
param(
    [string]$Distro = "Ubuntu",
    [string]$Log = (Join-Path $env:ProgramData "po-dashboard\keep-wsl.log")
)
$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force (Split-Path $Log) | Out-Null

function Write-Log([string]$Message) {
    if ((Test-Path $Log) -and ((Get-Item $Log).Length -gt 1MB)) { Move-Item -Force $Log "$Log.old" }
    "$(Get-Date -Format s) $Message" | Add-Content -Path $Log
}

Write-Log "started for $Distro"
while ($true) {
    Write-Log "starting $Distro; systemd then starts Docker and Tailscale inside it"
    # --exec runs sleep directly, with no shell; it never returns while WSL is up
    & wsl.exe -d $Distro --exec /bin/sleep infinity
    Write-Log "wsl.exe ended with code $LASTEXITCODE; trying again in 30 seconds"
    Start-Sleep -Seconds 30
}
