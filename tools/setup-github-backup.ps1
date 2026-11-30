# One-time setup for the Rob Run GitHub backup. Safe to run again.
# Run in PowerShell:
#   powershell -ExecutionPolicy Bypass -File "C:\Claude\Rob Run\tools\setup-github-backup.ps1"
$ErrorActionPreference = "Stop"
$root = "C:\Claude\Rob Run"
Set-Location $root

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
  Write-Host "Git isn't installed yet. Install it from https://git-scm.com/download/win, then run this again." -ForegroundColor Red
  exit 1
}

$user = Read-Host "Your GitHub username"
$repo = Read-Host "Repo name (press Enter for rob-run)"
if (-not $repo) { $repo = "rob-run" }

# Ignore list (old .zip exports, backup folders, junk)
Copy-Item "$root\tools\gitignore.txt" "$root\.gitignore" -Force

if (-not (Test-Path "$root\.git")) { git init -q -b main }
git config user.name $user
git config user.email "$user@users.noreply.github.com"
git config credential.helper manager

$url = "https://github.com/$user/$repo.git"
$ErrorActionPreference = "Continue"
git remote remove origin 2>$null
$ErrorActionPreference = "Stop"
git remote add origin $url

git add -A
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { git commit -q -m "First backup of Rob Run" }

Write-Host "Pushing to $url (a browser window may ask you to sign in to GitHub)..."
git push -u origin main
if ($LASTEXITCODE -ne 0) {
  Write-Host "Push failed. Check the repo exists at $url and is EMPTY (no README), then run this again." -ForegroundColor Red
  exit 1
}

# Hourly backup task, runs as you, only while you're logged in
$action  = New-ScheduledTaskAction -Execute "powershell.exe" `
  -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$root\tools\auto-backup.ps1`""
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(5) -RepetitionInterval (New-TimeSpan -Hours 1)
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopIfGoingOnBatteries -AllowStartIfOnBatteries
Register-ScheduledTask -TaskName "Rob Run GitHub backup" -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null

Write-Host ""
Write-Host "Done. Backed up to https://github.com/$user/$repo and set to push every hour." -ForegroundColor Green
