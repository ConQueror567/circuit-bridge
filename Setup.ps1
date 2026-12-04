[CmdletBinding()]
param(
    [switch]$SetupMatlabToolbox
)
$ErrorActionPreference = 'Stop'
$local = Join-Path $PSScriptRoot '.local'
$runtime = Join-Path $env:LOCALAPPDATA 'CircuitBridge/runtime'
$market = Join-Path $local 'marketplace'
$package = Join-Path $market 'plugins/circuit-bridge'
$servers = [ordered]@{}
function Write-Json($Path, $Value) {
    $json = ConvertTo-Json -InputObject $Value -Depth 10
    [IO.File]::WriteAllText($Path, $json, [Text.UTF8Encoding]::new($false))
}
New-Item -ItemType Directory -Force $runtime | Out-Null
$name = 'matlab-mcp-server-windows-x64.exe'
$exe = Join-Path $runtime $name
$hash = '22c1c2bf06629dbff0f0f61c07ee95b3f9a09b622ec798dc97ad3406514b4f0a'
if (-not (Test-Path -LiteralPath $exe) -or (Get-FileHash -LiteralPath $exe).Hash -ne $hash) {
    $tmp = Join-Path $runtime ([guid]::NewGuid().ToString() + '.download')
    try {
        Invoke-WebRequest -UseBasicParsing -Uri "https://github.com/matlab/matlab-mcp-server/releases/download/v0.16.2/$name" -OutFile $tmp
        if ((Get-FileHash -LiteralPath $tmp).Hash -ne $hash) { throw 'MathWorks download checksum mismatch.' }
        Move-Item -Force -LiteralPath $tmp -Destination $exe
    } finally { if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp } }
}
if ($SetupMatlabToolbox) {
    & $exe --setup-matlab --disable-telemetry=true
    if ($LASTEXITCODE) { throw 'MathWorks toolbox setup failed.' }
}
$servers.matlab = @{command=$exe; args=@('--matlab-session-mode=existing','--disable-telemetry=true')}

# Move only a recognized generated package aside so upgrades start from the current file set.
$previous = $null
if (Test-Path -LiteralPath $package) {
    $item = Get-Item -LiteralPath $package
    $expected = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '.local/marketplace/plugins/circuit-bridge'))
    $manifest = Join-Path $package '.codex-plugin/plugin.json'
    if ($item.FullName -ne $expected -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
        -not (Test-Path -LiteralPath $manifest) -or (Get-Content -Raw -LiteralPath $manifest | ConvertFrom-Json).name -ne 'circuit-bridge') {
        throw "Unexpected package at $package"
    }
    $previous = Join-Path (Split-Path -Parent $package) ('circuit-bridge-' + [guid]::NewGuid())
    Move-Item -LiteralPath $package -Destination $previous
}
try {
    New-Item -ItemType Directory -Force $package | Out-Null
    Get-ChildItem -Force (Join-Path $PSScriptRoot 'plugin') | Copy-Item -Destination $package -Force -Recurse
    Copy-Item (Join-Path $PSScriptRoot 'Run-Project.ps1') -Destination $package
    Copy-Item (Join-Path $PSScriptRoot 'LICENSE') -Destination $package
    Copy-Item (Join-Path $PSScriptRoot 'examples') -Destination $package -Recurse
    $toolsDir = New-Item -ItemType Directory (Join-Path $package 'tools')
    foreach ($file in 'project.py','assembly.py') {
        Copy-Item (Join-Path $PSScriptRoot "tools/$file") -Destination $toolsDir.FullName
    }
    Write-Json (Join-Path $package '.mcp.json') @{mcpServers=$servers}
} catch {
    if ($previous) {
        if (Test-Path -LiteralPath $package) { Remove-Item -LiteralPath $package -Recurse -Force }
        Move-Item -LiteralPath $previous -Destination $package
    }
    throw
}
if ($previous) { Remove-Item -LiteralPath $previous -Recurse -Force }
$catalog = Join-Path $market '.agents/plugins'
New-Item -ItemType Directory -Force $catalog | Out-Null
Write-Json (Join-Path $catalog 'marketplace.json') @{
    name='circuit-bridge-local'; interface=@{displayName='Circuit Bridge Local'}
    plugins=@(@{name='circuit-bridge'; source=@{source='local';path='./plugins/circuit-bridge'}
        policy=@{installation='AVAILABLE';authentication='ON_INSTALL'}; category='Productivity'})
}
$claudeCatalog = Join-Path $market '.claude-plugin'
New-Item -ItemType Directory -Force $claudeCatalog | Out-Null
Write-Json (Join-Path $claudeCatalog 'marketplace.json') @{
    name='circuit-bridge-local'; owner=@{name='Circuit Bridge contributors'}
    plugins=@(@{name='circuit-bridge'; source='./plugins/circuit-bridge'})
}
Write-Output "Local plugin prepared at $package"
Write-Output "Codex: codex plugin marketplace add `"$market`""
Write-Output '       codex plugin add circuit-bridge@circuit-bridge-local'
Write-Output "Claude Code: claude plugin marketplace add `"$market`""
Write-Output '             claude plugin install circuit-bridge@circuit-bridge-local'
