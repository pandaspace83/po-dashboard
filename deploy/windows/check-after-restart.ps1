# Run after a Windows restart, with nobody signed in first if you can (log in only after waiting 10 minutes), to see
# whether everything came back by itself (OPERATIONS 17 C5). Read-only: it changes nothing. Prints PASS or FAIL per line
# and ends with exit code 0 only if every line passed.
param(
    [string]$Distro = "Ubuntu",
    [string]$TaskName = "PO Dashboard - keep WSL running"
)
$failed = 0
function Check([string]$Name, [bool]$Ok, [string]$Detail = "") {
    if ($Ok) { Write-Host "PASS  $Name" } else { Write-Host "FAIL  $Name  $Detail"; $script:failed++ }
}
function InWsl([string]$Command) { (& wsl.exe -d $Distro -u root --exec /bin/sh -c $Command 2>&1) -join "`n" }
function Test-IsAdministrator([string]$Sid) {
    # $true, $false, or $null when Windows cannot say (Get-LocalGroupMember fails on some Entra-joined PCs)
    try {
        $admins = Get-CimInstance -ClassName Win32_Group -Filter "SID='S-1-5-32-544'" |
            Get-CimAssociatedInstance -Association Win32_GroupUser -ResultClassName Win32_UserAccount
        return [bool]($admins | Where-Object { $_.SID -eq $Sid })
    } catch { return $null }
}
function PortOpen([int]$Port) {
    $client = New-Object Net.Sockets.TcpClient
    try { return $client.ConnectAsync("127.0.0.1", $Port).Wait(2000) } catch { return $false } finally { $client.Dispose() }
}

$boot = (Get-CimInstance Win32_OperatingSystem).LastBootUpTime
Write-Host "Windows started at $boot ($([int]((Get-Date) - $boot).TotalMinutes) minutes ago)"

$task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
Check "the scheduled task exists" ($null -ne $task)
if ($task) {
    $info = Get-ScheduledTaskInfo -TaskName $TaskName
    Check "the task ran after the last start-up" ($info.LastRunTime -gt $boot) "last run $($info.LastRunTime)"
    $owner = $task.Principal.UserId
    $ownerSid = ""
    try { $ownerSid = (New-Object System.Security.Principal.NTAccount($owner)).Translate([System.Security.Principal.SecurityIdentifier]).Value } catch { }
    $isAdmin = if ($ownerSid) { Test-IsAdministrator $ownerSid } else { $null }
    Check "WSL's account ($owner) is not an administrator (C6)" ($isAdmin -eq $false) $(if ($null -eq $isAdmin) { "(could not tell; check by hand)" } else { "" })
}
$running = (& wsl.exe -l --running 2>&1 | Out-String) -replace "`0", ""
Check "WSL '$Distro' is running" ($running -match [regex]::Escape($Distro))
Check "Linux cannot see the C: drive" ((InWsl "ls -A /mnt/c 2>/dev/null | wc -l") -eq "0")
# with interop off, WSL registers no handler for Windows programs (a PATH without them proves nothing)
Check "Windows programs cannot be started from Linux" ((InWsl "ls /proc/sys/fs/binfmt_misc 2>/dev/null | grep -ci wslinterop") -eq "0")

$ps = InWsl "cd /opt/po-dashboard && docker compose ps --format '{{.Service}} {{.State}} {{.Health}}'"
Check "the app container is running and healthy" ($ps -match "app running healthy") $ps
Check "the reader container is running and healthy" ($ps -match "reader running healthy") $ps
Check "the app answers inside WSL" ((InWsl "curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8000/health") -eq "200")
Check "Windows itself cannot open the app: localhost forwarding is off (C4)" (-not (PortOpen 8000))
Check "Tailscale is connected" ((InWsl "tailscale status --json | python3 -c 'import json,sys; print(json.load(sys.stdin)[\"BackendState\"])'") -eq "Running")
$funnel = InWsl "tailscale funnel status 2>&1"
Check "Funnel is off (nothing is open to the internet)" ($funnel -notmatch "Funnel on" -and $funnel -notmatch "https://.*\(Funnel") $funnel
$mounts = InWsl "ls -ld /mnt/backup && ls /mnt/backup | head -1"
Check "the backup folder is mounted" ($mounts -match "mnt/backup") $mounts

if ($failed -eq 0) { Write-Host "`nAll passed." } else { Write-Host "`n$failed line(s) failed."; }
exit $failed
