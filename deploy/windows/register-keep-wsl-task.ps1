#Requires -RunAsAdministrator
# One time, on the client's PC, in an administrator PowerShell: makes the scheduled task that starts WSL at Windows
# start-up with nobody signed in (ARCHITECTURE 18.8, OPERATIONS 17 C5). It runs as the Windows account that installed
# WSL, because a WSL machine belongs to the account that made it. That account needs a password (not only a PIN);
# it is typed here, hidden, and handed to Windows' own task store; it is never written to a file.
param(
    [string]$Distro = "Ubuntu",
    [string]$Account = "$env:USERDOMAIN\$env:USERNAME",
    [string]$TaskName = "PO Dashboard - keep WSL running"
)
$ErrorActionPreference = "Stop"

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$folder = Join-Path $env:ProgramData "po-dashboard"
New-Item -ItemType Directory -Force $folder | Out-Null
Copy-Item -Force (Join-Path $here "keep-wsl-running.ps1") $folder
# only administrators and the system may change what the task runs
& icacls.exe $folder /inheritance:r /grant:r "Administrators:(OI)(CI)F" "SYSTEM:(OI)(CI)F" "${Account}:(OI)(CI)RX" | Out-Null

$secure = Read-Host "Windows password of $Account (typing is hidden)" -AsSecureString
$bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
try {
    $plain = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
    $script = Join-Path $folder "keep-wsl-running.ps1"
    $action = New-ScheduledTaskAction -Execute "powershell.exe" `
        -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$script`" -Distro `"$Distro`""
    $trigger = New-ScheduledTaskTrigger -AtStartup
    $trigger.Delay = "PT30S"
    $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable `
        -RestartCount 5 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew
    Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings `
        -User $Account -Password $plain -RunLevel Limited -Force | Out-Null
} finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    Remove-Variable plain, secure -ErrorAction SilentlyContinue
}
Write-Host "Task '$TaskName' is set up: it starts $Distro $($trigger.Delay -replace 'PT','') after Windows starts, signed in or not."
Write-Host "Start it now with:  Start-ScheduledTask -TaskName '$TaskName'     Log: $folder\keep-wsl.log"
Write-Host "Then restart Windows and run check-after-restart.ps1 (OPERATIONS 17 C5)."
