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

$boot = (Get-CimInstance Win32_OperatingSystem).LastBootUpTime
Write-Host "Windows started at $boot ($([int]((Get-Date) - $boot).TotalMinutes) minutes ago)"

$task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
Check "the scheduled task exists" ($null -ne $task)
if ($task) {
    $info = Get-ScheduledTaskInfo -TaskName $TaskName
    Check "the task ran after the last start-up" ($info.LastRunTime -gt $boot) "last run $($info.LastRunTime)"
}
$running = (& wsl.exe -l --running 2>&1 | Out-String) -replace "`0", ""
Check "WSL '$Distro' is running" ($running -match [regex]::Escape($Distro))
Check "Linux cannot see the C: drive" ((InWsl "ls -A /mnt/c 2>/dev/null | wc -l") -eq "0")
Check "Windows programs cannot be started from Linux" ((InWsl "command -v cmd.exe || echo none") -eq "none")

$ps = InWsl "cd /opt/po-dashboard && docker compose ps --format '{{.Service}} {{.State}} {{.Health}}'"
Check "the app container is running and healthy" ($ps -match "app running healthy") $ps
Check "the reader container is running and healthy" ($ps -match "reader running healthy") $ps
Check "the app answers on this machine only" ((InWsl "curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8000/health") -eq "200")
Check "Tailscale is connected" ((InWsl "tailscale status --json | python3 -c 'import json,sys; print(json.load(sys.stdin)[\"BackendState\"])'") -eq "Running")
$funnel = InWsl "tailscale funnel status 2>&1"
Check "Funnel is off (nothing is open to the internet)" ($funnel -notmatch "Funnel on" -and $funnel -notmatch "https://.*\(Funnel") $funnel
$mounts = InWsl "ls -ld /mnt/backup && ls /mnt/backup | head -1"
Check "the backup folder is mounted" ($mounts -match "mnt/backup") $mounts

if ($failed -eq 0) { Write-Host "`nAll passed." } else { Write-Host "`n$failed line(s) failed."; }
exit $failed
