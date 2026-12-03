# Builds FRONTENED/dist with your deployed backend URL baked in for Netlify Drag-and-Drop (Netlify Drop)
param(
    [Parameter(Mandatory = $true)]
    [string]$BackendUrl
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$CleanUrl = $BackendUrl.Trim().TrimEnd("/")
$env:VITE_API_BASE_URL = $CleanUrl

Write-Host "Building FRONTENED/dist for Netlify Drop with VITE_API_BASE_URL=$CleanUrl ..."
npm run build

if (-not (Test-Path "dist/_redirects")) {
    throw "Expected dist/_redirects was not generated."
}

Write-Host ""
Write-Host "Ready for Netlify Drop!"
Write-Host "Drag and drop ONLY this folder onto https://app.netlify.com/drop :"
Write-Host "  $((Resolve-Path 'dist').Path)"

