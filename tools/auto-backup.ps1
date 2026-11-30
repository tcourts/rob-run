# Rob Run auto-backup: commits and pushes C:\Claude\Rob Run when anything changed.
# Task Scheduler runs this every hour. Log: %LOCALAPPDATA%\rob-run-backup.log
$log = Join-Path $env:LOCALAPPDATA "rob-run-backup.log"
Set-Location "C:\Claude\Rob Run"
"--- $(Get-Date -Format 'yyyy-MM-dd HH:mm')" | Out-File -Append $log
git add -A 2>&1 | Out-File -Append $log
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) {
  git commit -q -m ("Auto backup " + (Get-Date -Format "yyyy-MM-dd HH:mm")) 2>&1 | Out-File -Append $log
}
git push -q origin main 2>&1 | Out-File -Append $log
