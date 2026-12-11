#Requires -RunAsAdministrator
# One time, on the client's PC, in an administrator PowerShell: makes the scheduled task that starts WSL at Windows
# start-up with nobody signed in (ARCHITECTURE 18.8, OPERATIONS 17 C5). It runs as the Windows account that installed
# WSL, because a WSL machine belongs to the account that made it: pass it as -Account when an administrator runs this
# (C6). That account needs a password (not only a PIN); it is typed here, hidden, and handed to Windows' own task
# store; it is never written to a file. It also turns off WSL's localhost forwarding in that account's .wslconfig (C4).
param(
    [string]$Distro = "Ubuntu",
    [string]$Account = "$env:USERDOMAIN\$env:USERNAME",
    [string]$TaskName = "PO Dashboard - keep WSL running"
)
$ErrorActionPreference = "Stop"

# The account that owns WSL can become root inside Linux (`wsl -u root`, no password), so it reaches every secret and
# all the data. It should be an account kept for the app only, not an administrator (OPERATIONS 17 C6).
function Test-IsAdministrator([string]$Sid) {
    # $true, $false, or $null when Windows cannot say (Get-LocalGroupMember fails on some Entra-joined PCs)
    try {
        $admins = Get-CimInstance -ClassName Win32_Group -Filter "SID='S-1-5-32-544'" |
            Get-CimAssociatedInstance -Association Win32_GroupUser -ResultClassName Win32_UserAccount
        return [bool]($admins | Where-Object { $_.SID -eq $Sid })
    } catch { return $null }
}
$sid = (New-Object System.Security.Principal.NTAccount($Account)).Translate([System.Security.Principal.SecurityIdentifier]).Value
$admin = Test-IsAdministrator $sid
if ($admin -eq $true) {
    Write-Warning "$Account is an administrator. C6: WSL should belong to an account kept for the app only, not an administrator."
} elseif ($null -eq $admin) {
    Write-Warning "Could not tell whether $Account is an administrator; check it by hand (C6)."
}

# Windows must not reach the app at 127.0.0.1:8000: people reach it only over Tailscale, with Microsoft's sign-in
# (OPERATIONS 17 C4). WSL forwards Linux's localhost to Windows unless the owning account's .wslconfig turns it off.
$profileDir = (Get-CimInstance Win32_UserProfile | Where-Object { $_.SID -eq $sid }).LocalPath
if (-not $profileDir) { throw "$Account has no profile yet: sign in as $Account once (and install Ubuntu there) first." }
$wslconfig = Join-Path $profileDir ".wslconfig"
$lines = @()
if (Test-Path $wslconfig) { $lines = @(Get-Content $wslconfig) }
if ($lines -match '^\s*networkingMode\s*=\s*mirrored') {
    throw "$wslconfig sets networkingMode=mirrored, which shares 127.0.0.1 with Windows. Remove that line and run this again."
}
$out = New-Object System.Collections.Generic.List[string]
$placed = $false
foreach ($line in @($lines | Where-Object { $_ -notmatch '^\s*localhostForwarding\s*=' })) {
    $out.Add($line)
    if (-not $placed -and $line -match '^\s*\[wsl2\]\s*$') { $out.Add("localhostForwarding=false"); $placed = $true }
}
if (-not $placed) { if ($out.Count -gt 0) { $out.Add("") }; $out.Add("[wsl2]"); $out.Add("localhostForwarding=false") }
Set-Content -Path $wslconfig -Value $out -Encoding ascii
Write-Host "Set localhostForwarding=false in $wslconfig (it takes effect after 'wsl --shutdown' or a restart)."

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
