# Asks for the HikerAPI key and saves it in .env. The key is hidden as you paste it.
$file = Join-Path (Split-Path $PSScriptRoot) '.env'
$secure = Read-Host 'Paste your HikerAPI key, then press Enter' -AsSecureString
$key = ([System.Net.NetworkCredential]::new('', $secure).Password).Trim()
if (-not $key) { Write-Host 'Nothing was pasted. Run this again.'; exit 1 }

$lines = @(Get-Content $file -ErrorAction SilentlyContinue | Where-Object { $_ -notmatch '^HIKERAPI_KEY=' })
Set-Content $file ($lines + "HIKERAPI_KEY=$key")
Write-Host "Saved a key of $($key.Length) characters."
