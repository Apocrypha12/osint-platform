# Optional: X works without this, through FxTwitter. With a token the app uses X's own paid API instead.
# Asks for the X API bearer token and saves it in .env. The token is hidden as you paste it.
$file = Join-Path (Split-Path $PSScriptRoot) '.env'
$secure = Read-Host 'Paste your X bearer token, then press Enter' -AsSecureString
$key = ([System.Net.NetworkCredential]::new('', $secure).Password).Trim()
if (-not $key) { Write-Host 'Nothing was pasted. Run this again.'; exit 1 }

$lines = @(Get-Content $file -ErrorAction SilentlyContinue | Where-Object { $_ -notmatch '^X_BEARER_TOKEN=' })
Set-Content $file ($lines + "X_BEARER_TOKEN=$key")
Write-Host "Saved a token of $($key.Length) characters. Restart the app to use it."
