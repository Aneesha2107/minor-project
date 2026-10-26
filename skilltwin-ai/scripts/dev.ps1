<#
.SYNOPSIS
    Run the SkillTwin AI stack locally: FastAPI backend + Next.js frontend.

.DESCRIPTION
    Starts the backend (uvicorn --reload) and the frontend (next dev) together,
    waits until both are reachable, then streams their logs to this console with
    [BE] / [FE] prefixes. Both services are shut down when you press Ctrl+C, or
    when either process exits.

    Requires the backend virtualenv and the frontend node_modules to exist
    (see the "Quick start" section of the repository README).

.PARAMETER BackendPort
    Port for the FastAPI backend. Default 8000.

.PARAMETER FrontendPort
    Port for the Next.js frontend. Default 3000.

.PARAMETER StartupTimeoutSeconds
    How long to wait for both services to become ready before giving up. Default 120.

.EXAMPLE
    .\scripts\dev.ps1

.EXAMPLE
    .\scripts\dev.ps1 -BackendPort 8100 -FrontendPort 3100

.NOTES
    If PowerShell blocks the script, run:
        powershell -ExecutionPolicy Bypass -File .\scripts\dev.ps1
#>
[CmdletBinding()]
param(
    [int]$BackendPort = 8000,
    [int]$FrontendPort = 3000,
    [int]$StartupTimeoutSeconds = 120
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$Root        = Split-Path -Parent $PSScriptRoot
$BackendDir  = Join-Path $Root 'backend'
$FrontendDir = Join-Path $Root 'frontend'
$VenvPython  = Join-Path $BackendDir '.venv\Scripts\python.exe'
$LogDir      = Join-Path $Root '.dev-logs'

function Write-Info { param([string]$Message) Write-Host "[dev] $Message" -ForegroundColor Cyan }
function Write-Ok   { param([string]$Message) Write-Host "[dev] $Message" -ForegroundColor Green }
function Write-Note { param([string]$Message) Write-Host "[dev] $Message" -ForegroundColor Yellow }
function Write-Fail { param([string]$Message) Write-Host "[dev] $Message" -ForegroundColor Red }

function Get-PortOwner {
    param([int]$Port)
    $conn = Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $conn) { return $null }
    $proc = Get-Process -Id $conn.OwningProcess -ErrorAction SilentlyContinue
    if ($proc) { return ('{0} (PID {1})' -f $proc.ProcessName, $conn.OwningProcess) }
    return ('PID {0}' -f $conn.OwningProcess)
}

function Test-TcpPort {
    param([string]$Target, [int]$Port, [int]$TimeoutMs = 500)
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $async = $client.BeginConnect($Target, $Port, $null, $null)
        if (-not $async.AsyncWaitHandle.WaitOne($TimeoutMs)) { return $false }
        $client.EndConnect($async)
        return $true
    } catch {
        return $false
    } finally {
        $client.Close()
    }
}

function Test-HttpOk {
    param([string]$Url)
    try {
        $response = Invoke-WebRequest -Uri $Url -TimeoutSec 3 -UseBasicParsing
        return ($response.StatusCode -ge 200 -and $response.StatusCode -lt 400)
    } catch {
        return $false
    }
}

function Pump-Log {
    param($Entry)
    if (-not (Test-Path -LiteralPath $Entry.Path)) { return }
    $stream = $null
    try {
        $stream = [System.IO.File]::Open(
            $Entry.Path,
            [System.IO.FileMode]::Open,
            [System.IO.FileAccess]::Read,
            [System.IO.FileShare]::ReadWrite)
        if ($stream.Length -le $Entry.Offset) { return }
        $stream.Position = $Entry.Offset
        $reader = New-Object System.IO.StreamReader($stream)
        $text = $reader.ReadToEnd()
        $Entry.Offset = $stream.Position
        foreach ($line in ($text -split "`r?`n")) {
            if ($line.Length -gt 0) {
                Write-Host ('[{0}] {1}' -f $Entry.Label, $line) -ForegroundColor $Entry.Color
            }
        }
    } catch {
        # The log file may be mid-write; it will be picked up on the next tick.
    } finally {
        if ($stream) { $stream.Dispose() }
    }
}

function Pump-AllLogs {
    foreach ($entry in $script:Logs) { Pump-Log $entry }
}

function Stop-ProcessTree {
    param($Proc)
    if ($null -eq $Proc) { return }
    try {
        if (-not $Proc.HasExited) {
            & taskkill.exe /PID $Proc.Id /T /F 2>&1 | Out-Null
        }
    } catch {
        # Already gone.
    }
}

function Format-ExitCode {
    param($Proc)
    try {
        $code = $Proc.ExitCode
        if ($null -ne $code -and "$code" -ne '') { return "exit code $code" }
    } catch {
        # Fall through.
    }
    return 'exit code unknown'
}

Write-Info 'SkillTwin AI dev launcher'

if (-not (Test-Path -LiteralPath (Join-Path $BackendDir 'app\main.py'))) {
    Write-Fail "Cannot find the backend at $BackendDir. Run this script from the repository."
    exit 1
}
if (-not (Test-Path -LiteralPath $VenvPython)) {
    Write-Fail "Backend virtualenv not found: $VenvPython"
    Write-Fail 'Create it first:  cd backend; python -m venv .venv; .venv\Scripts\pip install -r requirements.txt'
    exit 1
}
if (-not (Test-Path -LiteralPath (Join-Path $FrontendDir 'node_modules'))) {
    Write-Fail "Frontend dependencies are not installed (missing node_modules in $FrontendDir)."
    Write-Fail 'Run:  cd frontend; npm install'
    exit 1
}
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    Write-Fail 'npm was not found on PATH.'
    exit 1
}
if ($BackendPort -eq $FrontendPort) {
    Write-Fail 'Backend and frontend cannot share the same port.'
    exit 1
}

foreach ($target in @(
        [pscustomobject]@{ Name = 'backend';  Port = $BackendPort },
        [pscustomobject]@{ Name = 'frontend'; Port = $FrontendPort })) {
    $owner = Get-PortOwner -Port $target.Port
    if ($owner) {
        Write-Fail ('Port {0} ({1}) is already in use by {2}.' -f $target.Port, $target.Name, $owner)
        Write-Fail 'Stop that process, or choose another port with -BackendPort / -FrontendPort.'
        exit 1
    }
}

if ($BackendPort -ne 8000) {
    $env:BACKEND_URL = "http://localhost:$BackendPort"
    $env:NEXT_PUBLIC_API_BASE_URL = "http://localhost:$BackendPort"
}
if ($FrontendPort -ne 3000) {
    $env:FRONTEND_URL = "http://localhost:$FrontendPort"
    $env:CORS_ORIGINS = "http://localhost:$FrontendPort"
}

$beOut = Join-Path $LogDir 'backend.out.log'
$beErr = Join-Path $LogDir 'backend.err.log'
$feOut = Join-Path $LogDir 'frontend.out.log'
$feErr = Join-Path $LogDir 'frontend.err.log'

New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
Remove-Item -LiteralPath $beOut, $beErr, $feOut, $feErr -ErrorAction SilentlyContinue

$script:Logs = @(
    @{ Label = 'BE';  Path = $beOut; Offset = 0L; Color = 'Cyan' },
    @{ Label = 'BE!'; Path = $beErr; Offset = 0L; Color = 'DarkYellow' },
    @{ Label = 'FE';  Path = $feOut; Offset = 0L; Color = 'Green' },
    @{ Label = 'FE!'; Path = $feErr; Offset = 0L; Color = 'DarkYellow' }
)

Write-Info ("Starting backend  on http://localhost:{0}" -f $BackendPort)
$backendArgs = @('-m', 'uvicorn', 'app.main:app', '--reload', '--port', "$BackendPort")

Write-Info ("Starting frontend on http://localhost:{0}" -f $FrontendPort)
if ($FrontendPort -eq 3000) {
    $frontendArgs = @('/c', 'npm', 'run', 'dev')
} else {
    $frontendArgs = @('/c', 'npm', 'run', 'dev', '--', '-p', "$FrontendPort")
}

$procBE = $null
$procFE = $null
$exitCode = 0

try {
    $procBE = Start-Process -FilePath $VenvPython -ArgumentList $backendArgs `
        -WorkingDirectory $BackendDir -NoNewWindow `
        -RedirectStandardOutput $beOut -RedirectStandardError $beErr -PassThru

    $procFE = Start-Process -FilePath $env:ComSpec -ArgumentList $frontendArgs `
        -WorkingDirectory $FrontendDir -NoNewWindow `
        -RedirectStandardOutput $feOut -RedirectStandardError $feErr -PassThru

    $deadline = (Get-Date).AddSeconds($StartupTimeoutSeconds)
    $beReady = $false
    $feReady = $false

    while ((Get-Date) -lt $deadline) {
        Pump-AllLogs
        if (-not $beReady) { $beReady = Test-HttpOk ("http://127.0.0.1:{0}/healthz" -f $BackendPort) }
        if (-not $feReady) { $feReady = Test-TcpPort -Target '127.0.0.1' -Port $FrontendPort }
        if ($beReady -and $feReady) { break }
        if ($procBE.HasExited) { throw ("Backend exited during startup ({0}). See {1}" -f (Format-ExitCode $procBE), $beErr) }
        if ($procFE.HasExited) { throw ("Frontend exited during startup ({0}). See {1}" -f (Format-ExitCode $procFE), $feErr) }
        Start-Sleep -Milliseconds 400
    }

    Pump-AllLogs
    if (-not $beReady) { throw ("Backend was not healthy within {0}s. See {1}" -f $StartupTimeoutSeconds, $beErr) }
    if (-not $feReady) { throw ("Frontend was not listening within {0}s. See {1}" -f $StartupTimeoutSeconds, $feErr) }

    Write-Ok ("Ready: backend  http://localhost:{0}/   (docs: /docs, health: /healthz)" -f $BackendPort)
    Write-Ok ("Ready: frontend http://localhost:{0}/" -f $FrontendPort)
    Write-Info 'Press Ctrl+C to stop both services.'

    while ($true) {
        Pump-AllLogs
        if ($procBE.HasExited) {
            Write-Note ("Backend stopped ({0}); shutting everything down." -f (Format-ExitCode $procBE))
            $exitCode = 1
            break
        }
        if ($procFE.HasExited) {
            Write-Note ("Frontend stopped ({0}); shutting everything down." -f (Format-ExitCode $procFE))
            $exitCode = 1
            break
        }
        Start-Sleep -Milliseconds 300
    }
} catch {
    Write-Fail $_.Exception.Message
    $exitCode = 1
} finally {
    Write-Info 'Stopping services...'
    Stop-ProcessTree $procFE
    Stop-ProcessTree $procBE
    Start-Sleep -Milliseconds 300
    Pump-AllLogs
    Write-Info 'Stopped.'
}

exit $exitCode
