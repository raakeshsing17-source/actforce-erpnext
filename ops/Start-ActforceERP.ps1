param([switch]$NoBrowser)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$logPath = Join-Path $PSScriptRoot 'actforce-launcher.log'
$url = 'http://127.0.0.1:8000/desk'

function Write-LauncherLog([string]$message) {
    Add-Content -LiteralPath $logPath -Value ('{0} {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $message)
}

function Test-DockerEngine([string]$dockerPath) {
    $priorPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        & $dockerPath version --format '{{.Server.Version}}' *> $null
        return ($LASTEXITCODE -eq 0)
    } catch {
        return $false
    } finally {
        $ErrorActionPreference = $priorPreference
    }
}

try {
    Write-LauncherLog 'Starting Actforce ERP launcher.'
    $docker = (Get-Command docker.exe -ErrorAction Stop).Source
    if (-not (Test-DockerEngine $docker)) {
        Write-LauncherLog 'Starting Docker Desktop.'
        Start-Process -FilePath $docker -ArgumentList @('desktop', 'start') -WindowStyle Hidden
        $deadline = (Get-Date).AddMinutes(3)
        do {
            Start-Sleep -Seconds 3
            if (Test-DockerEngine $docker) { break }
        } while ((Get-Date) -lt $deadline)
        if (-not (Test-DockerEngine $docker)) {
            throw 'Docker Desktop did not become ready within three minutes.'
        }
    }

    $composeArgs = @(
        'compose',
        '--env-file', (Join-Path $projectRoot 'frappe_docker\.devcontainer\.env'),
        '-f', (Join-Path $projectRoot 'compose.local.yml'),
        '-f', (Join-Path $projectRoot 'compose.fast.yml'),
        'up', '-d'
    )
    Push-Location -LiteralPath $projectRoot
    try {
        $priorPreference = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        try { & $docker @composeArgs *> $null }
        finally { $ErrorActionPreference = $priorPreference }
        if ($LASTEXITCODE -ne 0) { throw 'The ERP containers could not be started.' }
    } finally {
        Pop-Location
    }

    $deadline = (Get-Date).AddMinutes(2)
    $ready = $false
    do {
        try {
            $response = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/login' -UseBasicParsing -TimeoutSec 5
            if ($response.StatusCode -eq 200) { $ready = $true; break }
        } catch {
            Start-Sleep -Seconds 2
        }
    } while ((Get-Date) -lt $deadline)
    if (-not $ready) { throw 'The ERP web page did not become ready within two minutes.' }

    Write-LauncherLog 'ERP is ready.'
    if (-not $NoBrowser) { Start-Process $url }
} catch {
    Write-LauncherLog ('ERROR: {0}' -f $_.Exception.Message)
    Add-Type -AssemblyName System.Windows.Forms
    [System.Windows.Forms.MessageBox]::Show(
        ("Actforce ERP could not open. {0}`n`nDetails: {1}" -f $_.Exception.Message, $logPath),
        'Actforce ERP', 'OK', 'Error'
    ) | Out-Null
    exit 1
}
