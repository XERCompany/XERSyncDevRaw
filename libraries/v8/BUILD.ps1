# v8 build driver (Windows) — GN/depot_tools flow.
# Usage: BUILD.ps1 <workdir>
param([Parameter(Mandatory=$true)][string]$Work)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

New-Item -ItemType Directory -Force $Work | Out-Null
Push-Location $Work

if (-not (Test-Path depot_tools)) {
    Write-Host "v8: cloning depot_tools"
    git clone --depth 1 https://chromium.googlesource.com/chromium/tools/depot_tools.git
}
$env:PATH = "$Work\depot_tools;$env:PATH"

if (-not (Test-Path v8)) {
    Write-Host "v8: gclient fetch (multi-GB, long)"
    fetch v8
}

$out = "v8\out\xer-release"
New-Item -ItemType Directory -Force $out | Out-Null

# args.gn from XERRaw defines
$xerraw = Join-Path $PSScriptRoot "XERRaw.txt"
if (Test-Path $xerraw) {
    $text = Get-Content $xerraw -Raw
    if ($text -match '"defines"\s*->\s*\{([^}]*)\}') {
        $args = [regex]::Matches($Matches[1], '"([^"]+)"') | ForEach-Object { $_.Groups[1].Value }
        ($args -join "`n") | Out-File -Encoding ascii (Join-Path $out "args.gn")
        Write-Host "args.gn: $($args.Count) entries"
    }
}

Write-Host "v8: gn gen"
Push-Location v8
gn gen out/xer-release
Pop-Location

Write-Host "v8: ninja v8_monolith (very long)"
ninja -C $out v8_monolith

Write-Host "v8: built $out"
Pop-Location
