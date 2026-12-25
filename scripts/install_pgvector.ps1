<#
Builds pgvector from source, installs it into PostgreSQL and enables it in this
project's database. Run once, in PowerShell opened with "Run as administrator":

    powershell -ExecutionPolicy Bypass -File C:\project\scripts\install_pgvector.ps1

Needs Git and the Visual Studio C++ build tools. At the end it asks for the
password of PostgreSQL's "postgres" superuser (psql asks; it isn't stored).
#>
param(
    [string]$PgRoot = "C:\Program Files\PostgreSQL\19",
    [string]$Database = "ai_research_assistant",
    [string]$Version = "v1.0.0"
)
$ErrorActionPreference = "Stop"

function Stop-WithMessage([string]$Message) { Write-Host $Message -ForegroundColor Red; exit 1 }

$identity = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $identity.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Stop-WithMessage 'Please run this in PowerShell opened with "Run as administrator".'
}
if (-not (Test-Path "$PgRoot\include\server\postgres.h")) { Stop-WithMessage "PostgreSQL wasn't found in $PgRoot. Pass -PgRoot." }
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Stop-WithMessage "Git is required." }

$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$vs = if (Test-Path $vswhere) {
    & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
}
if (-not $vs) { Stop-WithMessage 'Install "Visual Studio Build Tools" with "Desktop development with C++" first.' }

$work = Join-Path $env:TEMP ("pgvector-" + [guid]::NewGuid())
New-Item -ItemType Directory $work | Out-Null
try {
    Write-Host "Downloading pgvector $Version..."
    git -c advice.detachedHead=false clone --quiet --depth 1 --branch $Version https://github.com/pgvector/pgvector.git "$work\src"
    if ($LASTEXITCODE -ne 0) { Stop-WithMessage "The download failed." }

    Write-Host "Building and installing (about a minute)..."
    @"
@echo off
call "$vs\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 1
set "PGROOT=$PgRoot"
cd /d "$work\src" || exit /b 1
nmake /NOLOGO /F Makefile.win || exit /b 1
nmake /NOLOGO /F Makefile.win install || exit /b 1
"@ | Set-Content -Encoding ascii "$work\build.bat"
    cmd /c "`"$work\build.bat`"" > "$work\build.log"
    if ($LASTEXITCODE -ne 0) {
        Get-Content "$work\build.log" -Tail 20
        Stop-WithMessage "The build failed."
    }
}
finally { Remove-Item -Recurse -Force $work -ErrorAction SilentlyContinue }

Write-Host "Enabling it in '$Database'. Enter the password of the 'postgres' superuser:"
& "$PgRoot\bin\psql.exe" -h localhost -U postgres -d $Database -v ON_ERROR_STOP=1 -c "CREATE EXTENSION IF NOT EXISTS vector"
if ($LASTEXITCODE -ne 0) {
    Stop-WithMessage "pgvector is installed, but enabling it failed. Run 'CREATE EXTENSION vector;' in '$Database' as a superuser (for example in pgAdmin)."
}
Write-Host "Done. Next, from the project folder: .\.venv\Scripts\python.exe -m alembic upgrade head" -ForegroundColor Green
