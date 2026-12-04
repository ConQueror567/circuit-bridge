[CmdletBinding()]
param(
    [Parameter(Mandatory=$true, Position=0)][string]$Project,
    [string]$OutputDirectory = (Join-Path (Get-Location).Path 'runs'),
    [string]$Baseline,
    [int]$TimeoutSeconds = 600
)
$ErrorActionPreference = 'Stop'
$runner = Join-Path $PSScriptRoot 'tools/project.py'
$arguments = @($runner, $Project, '--output', $OutputDirectory, '--timeout', $TimeoutSeconds)
if ($Baseline) { $arguments += @('--baseline', $Baseline) }
if (Get-Command uv -ErrorAction SilentlyContinue) {
    $python = & uv python find --system '>=3.10'
    if ($LASTEXITCODE) { throw 'Python 3.10+ was not found. Install it with uv python install 3.13.' }
    & $python @arguments
} else { & python @arguments }
exit $LASTEXITCODE
