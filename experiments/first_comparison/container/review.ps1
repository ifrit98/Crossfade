$ErrorActionPreference = "Stop"
$scriptPath = Join-Path $PSScriptRoot "host.py"
if (Get-Command py -CommandType Application -ErrorAction SilentlyContinue) {
    & py -3 -I $scriptPath @args
} elseif (Get-Command python3 -CommandType Application -ErrorAction SilentlyContinue) {
    & python3 -I $scriptPath @args
} else {
    & python -I $scriptPath @args
}
exit $LASTEXITCODE
