<#
.SYNOPSIS
Records one numbered take of a Judge-C video scene from the laptop webcam and mic.

.DESCRIPTION
Joseph runs this script by hand. It does these steps in order:
  1. It starts the Ghost Machine prompter at the matching scene. The prompter folder comes from
     -GhostMachineDir, then GHOST_MACHINE_DIR, then ..\..\ghost-machine beside this repo. The script
     checks that the folder's branch is prompter-mode and that apps\personal\dist\prompter-main.js
     exists. It then runs the launch command that branch documents, hidden, in apps\personal:
       GHOST_PROMPTER_SCRIPT_DIR=<repo>\video\script GHOST_PROMPTER_SCENE=NN npx electron dist/prompter-main.js
     When either check fails, it warns and opens video/teleprompter/index.html at the scene anchor.
  2. It counts down 3 seconds.
  3. It records dshow video at 1280x720 and 30 fps plus 48 kHz audio into
     video/takes/scene-NN-take-N.mkv, and it picks the next free take number itself.
  4. Joseph presses q in this window, and ffmpeg finishes the file and exits cleanly.
The script finds ffmpeg through FFMPEG_DIR when it's set, otherwise through PATH. Finding ffmpeg
only resolves its path and never runs it.
The camera and mic names are only defaults. Run with -ListDevices to print the names ffmpeg sees.
-DryRun prints the prompter and ffmpeg command lines and exits 0. It starts no prompter, runs no
ffmpeg, opens neither the webcam nor the mic, and creates no takes folder.

.EXAMPLE
powershell -ExecutionPolicy Bypass -File video/record-scene.ps1 -Scene 03

.EXAMPLE
powershell -ExecutionPolicy Bypass -File video/record-scene.ps1 -Scene 03 -DryRun
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^\d{2}$')]
    [string]$Scene,
    [string]$Camera = 'HP TrueVision HD Camera',
    [string]$Mic = 'Microphone Array (Intel Smart Sound Technology for Digital Microphones)',
    [switch]$ListDevices,
    [switch]$DryRun,
    [string]$GhostMachineDir
)

$ErrorActionPreference = 'Stop'

function Find-Ffmpeg {
    if ($env:FFMPEG_DIR) {
        foreach ($name in 'ffmpeg.exe', 'ffmpeg') {
            $candidate = Join-Path $env:FFMPEG_DIR $name
            if (Test-Path $candidate) { return $candidate }
        }
        throw "FFMPEG_DIR is set to '$env:FFMPEG_DIR', but it holds no ffmpeg."
    }
    $cmd = Get-Command ffmpeg -ErrorAction SilentlyContinue
    if (-not $cmd) { throw 'ffmpeg not found. Set FFMPEG_DIR or add ffmpeg to PATH.' }
    return $cmd.Source
}

# Quote one argument for display when it holds a space.
function Format-Arg([string]$a) {
    if ($a -match '\s') { return '"' + $a + '"' }
    return $a
}

function Get-Branch([string]$dir) {
    $old = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $branch = & git -C $dir branch --show-current 2>$null
        if ($LASTEXITCODE -ne 0) { return $null }
        return ([string]$branch).Trim()
    } catch {
        return $null
    } finally {
        $ErrorActionPreference = $old
    }
}

$videoDir = $PSScriptRoot
$repoDir = Split-Path $videoDir -Parent
$ffmpeg = Find-Ffmpeg

if ($ListDevices) {
    $listArgs = @('-hide_banner', '-list_devices', 'true', '-f', 'dshow', '-i', 'dummy')
    if ($DryRun) {
        Write-Host ("ffmpeg: " + (Format-Arg $ffmpeg) + ' ' + ($listArgs -join ' '))
        exit 0
    }
    & $ffmpeg @listArgs
    exit 0
}

if (-not $GhostMachineDir) {
    $GhostMachineDir = if ($env:GHOST_MACHINE_DIR) { $env:GHOST_MACHINE_DIR } else { Join-Path $PSScriptRoot '..\..\ghost-machine' }
}
$GhostMachineDir = [System.IO.Path]::GetFullPath($GhostMachineDir)
$prompterDir = Join-Path $GhostMachineDir 'apps\personal'
$scriptDir = Join-Path $videoDir 'script'
$prompterLine = "cd " + (Format-Arg $prompterDir) + "; GHOST_PROMPTER_SCRIPT_DIR=$scriptDir GHOST_PROMPTER_SCENE=$Scene npx electron dist/prompter-main.js"

$takesDir = Join-Path $videoDir 'takes'
$taken = @()
if (Test-Path $takesDir) {
    $taken = @(Get-ChildItem -Path $takesDir -Filter "scene-$Scene-take-*.mkv" -ErrorAction SilentlyContinue |
        ForEach-Object { if ($_.BaseName -match '-take-(\d+)$') { [int]$Matches[1] } })
}
$next = if ($taken.Count -gt 0) { ($taken | Measure-Object -Maximum).Maximum + 1 } else { 1 }
$out = Join-Path $takesDir ("scene-{0}-take-{1}.mkv" -f $Scene, $next)

$ffArgs = @(
    '-hide_banner',
    '-f', 'dshow',
    '-video_size', '1280x720',
    '-framerate', '30',
    '-sample_rate', '48000',
    '-audio_buffer_size', '50',
    '-i', "video=${Camera}:audio=${Mic}",
    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
    '-c:a', 'pcm_s16le', '-ar', '48000',
    $out
)
$ffLine = (Format-Arg $ffmpeg) + ' ' + (($ffArgs | ForEach-Object { Format-Arg $_ }) -join ' ')

if ($DryRun) {
    Write-Host "Dry run: scene $Scene, take $next -> $out"
    Write-Host "Prompter: $prompterLine"
    Write-Host "ffmpeg: $ffLine"
    Write-Host 'Dry run: no prompter, no ffmpeg, no webcam and no mic started.'
    exit 0
}

New-Item -ItemType Directory -Force -Path $takesDir | Out-Null

$branch = Get-Branch $GhostMachineDir
$entry = Join-Path $prompterDir 'dist\prompter-main.js'
if ($branch -eq 'prompter-mode' -and (Test-Path $entry)) {
    $env:GHOST_PROMPTER_SCRIPT_DIR = $scriptDir
    $env:GHOST_PROMPTER_SCENE = $Scene
    Start-Process -FilePath 'npx' -ArgumentList 'electron', 'dist/prompter-main.js' -WorkingDirectory $prompterDir -WindowStyle Hidden
    Write-Host "Prompter started at scene $Scene from $prompterDir."
} else {
    if ($branch -ne 'prompter-mode') {
        Write-Warning "Ghost Machine at $GhostMachineDir is on branch '$branch', not prompter-mode."
    } else {
        Write-Warning "No prompter build at $entry. Run the Ghost Machine build first."
    }
    $page = Join-Path $videoDir 'teleprompter\index.html'
    if (Test-Path $page) {
        $uri = ([System.Uri](Resolve-Path $page).Path).AbsoluteUri + "#scene-$Scene"
        Start-Process $uri
        Write-Host "Fallback prompter page opened at scene $Scene."
    } else {
        Write-Warning "No prompter page at $page. Recording goes ahead without it."
    }
}

Write-Host "Scene $Scene, take $next -> $out"
foreach ($n in 3, 2, 1) {
    Write-Host "$n..."
    Start-Sleep -Seconds 1
}
Write-Host 'Recording. Press q in this window to stop.'

& $ffmpeg @ffArgs
$code = $LASTEXITCODE

if ($code -eq 0 -and (Test-Path $out)) {
    Write-Host "Saved $out"
} else {
    Write-Warning "ffmpeg exited with code $code. Check the camera and mic names with -ListDevices."
    exit $code
}
