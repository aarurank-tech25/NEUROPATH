param(
    [string]$ContainerName = "neuropath-postgres",
    [string]$DbName = $(if ($env:POSTGRES_DB) { $env:POSTGRES_DB } else { "neuropath" }),
    [string]$DbUser = $(if ($env:POSTGRES_USER) { $env:POSTGRES_USER } else { "neuropath" }),
    [string]$BackupDir = "backups/postgres",
    [int]$RetentionDays = 7
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $BackupDir)) {
    New-Item -ItemType Directory -Path $BackupDir -Force | Out-Null
}

$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$BackupFile = Join-Path $BackupDir "neuropath_${Timestamp}.dump"

Write-Host "[backup] Creating custom-format pg_dump backup: $BackupFile"
# Uses Docker exec into the running PostgreSQL 18 container; never prints passwords.
docker exec $ContainerName pg_dump -U $DbUser -d $DbName -Fc --no-owner --no-acl -f "/tmp/neuropath_${Timestamp}.dump"
if ($LASTEXITCODE -ne 0) {
    throw "pg_dump failed with exit code $LASTEXITCODE"
}

docker cp "${ContainerName}:/tmp/neuropath_${Timestamp}.dump" $BackupFile
if ($LASTEXITCODE -ne 0) {
    throw "docker cp failed with exit code $LASTEXITCODE"
}

Write-Host "[backup] Verifying archive with pg_restore --list..."
$Toc = docker exec $ContainerName pg_restore --list "/tmp/neuropath_${Timestamp}.dump"
if ($LASTEXITCODE -ne 0) {
    throw "pg_restore --list verification failed!"
}
$EntryCount = ($Toc | Where-Object { $_ -and -not $_.StartsWith(";") }).Count
Write-Host "[backup] Verification OK ($EntryCount archive entries)."

# Clean up temp file inside container
docker exec $ContainerName rm -f "/tmp/neuropath_${Timestamp}.dump" | Out-Null

# Apply retention policy (default 7 days)
$Cutoff = (Get-Date).AddDays(-$RetentionDays)
$Expired = Get-ChildItem -Path $BackupDir -Filter "neuropath_*.dump" | Where-Object { $_.LastWriteTime -lt $Cutoff }
foreach ($File in $Expired) {
    Remove-Item $File.FullName -Force
    Write-Host "[backup] Removed expired backup: $($File.Name)"
}

$SizeKB = [math]::Round((Get-Item $BackupFile).Length / 1KB, 1)
Write-Host "[backup] Completed: $BackupFile ($SizeKB KB, retention=${RetentionDays}d)"
