# Push this repository to GitHub, creating it first if needed.
#
# Usage:
#   .\scripts\push-to-github.ps1 -Token ghp_xxxxxxxx
#   .\scripts\push-to-github.ps1 -Token ghp_xxxxxxxx -Private
#
# The token needs the "repo" scope (classic) or Contents + Administration
# (write) for fine-grained. It is used only for the push itself and is never
# written into .git/config.

param(
    [Parameter(Mandatory = $true)][string]$Token,
    [string]$Owner = "Aurora2331",
    [string]$Repo = "workbuddy2api-codex-bridge",
    [switch]$Private
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
Write-Host "repo root: $root"

# 1. Create the repository when it does not exist yet.
$headers = @{
    Authorization           = "token " + $Token
    Accept                  = "application/vnd.github+json"
    "X-GitHub-Api-Version"  = "2022-11-28"
}
$payload = @{
    name        = $Repo
    private     = [bool]$Private
    description = "Self-hosted WorkBuddy2API gateway on Windows + Codex integration with unified model naming"
} | ConvertTo-Json

$created = $false
try {
    Invoke-RestMethod -Uri "https://api.github.com/user/repos" -Method Post -Headers $headers -Body $payload | Out-Null
    Write-Host "created repository $Owner/$Repo"
    $created = $true
} catch {
    Write-Host "create skipped (may already exist): $($_.Exception.Message)"
}

# 2. Push using an inline remote so the token never lands on disk.
git branch -M main
$remoteUrl = "https://" + $Owner + ":" + $Token + "@github.com/" + $Owner + "/" + $Repo + ".git"
git -c http.proxy= -c https.proxy= push $remoteUrl "HEAD:refs/heads/main"

# 3. Leave a clean remote behind.
git remote remove origin 2>$null
git remote add origin ("https://github.com/" + $Owner + "/" + $Repo + ".git")
git fetch origin 2>$null
git branch --set-upstream-to=origin/main main 2>$null

$visibility = "public"
if ($Private) { $visibility = "private" }
Write-Host ""
Write-Host "done. $visibility repo at https://github.com/$Owner/$Repo"
