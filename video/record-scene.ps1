<#
.SYNOPSIS
Records one numbered take of a Judge-C video scene from the laptop webcam and mic.

.DESCRIPTION
Joseph runs this script by hand. It does these steps in order:
  1. It sweeps old <temp>\judge-c-prompter-* folders left by a crash, a closed window or a power
     loss. It stops any process whose command line names one, then deletes the folder.
  2. It starts the strip prompter at the matching scene. The strip is the default:
       a. It makes a fresh folder <temp>\judge-c-prompter-<random> and runs
          video/teleprompter/build.mjs --out-dir on it, so the page with the script text never
          lands in the repo.
       b. It opens that page at #scene-NN in Chrome or Edge app mode (JUDGE_C_PROMPTER_BROWSER
          overrides the pick) as a compact app-mode strip (keeps a title bar), -PrompterWidth by
          -PrompterHeight (900x220), top-center under the webcam. The browser gets its own --user-data-dir inside the folder.
          A browser window can't stay always on top, so keep other windows off that strip.
     With -UseGhostMachine it starts the Ghost Machine Electron prompter instead. Nobody has
     verified that path for no-transcript cleanup: it reads video/script directly, and this script
     doesn't clean up after it. The prompter folder comes from -GhostMachineDir, then
     GHOST_MACHINE_DIR, then ..\..\ghost-machine beside this repo. The script checks that the
     folder's branch is prompter-mode and that apps\personal\dist\prompter-main.js exists. It then
     runs the launch command that branch documents, hidden, in apps\personal:
       GHOST_PROMPTER_SCRIPT_DIR=<repo>\video\script GHOST_PROMPTER_SCENE=NN npx electron dist/prompter-main.js
     When either check fails, it warns and starts the strip instead.
  3. It counts down 3 seconds.
  4. It records dshow video at 1280x720 and 30 fps plus 48 kHz audio into
     video/takes/scene-NN-take-N.mkv, and it picks the next free take number itself. The take
     holds the webcam and mic only. Nothing captures the screen, so the prompter never shows up.
  5. Joseph presses q in this window, and ffmpeg finishes the file and exits cleanly.
  6. A finally block stops the strip's browser and deletes the temp folder, profile included, on q,
     Ctrl+C or any error, retrying for about 5 seconds while handles close. Nothing logs the
     script text. The sweep in step 1 catches anything a hard stop leaves behind.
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
    [string]$Camera = 'HP True Vision HD Camera',
    [string]$Mic = '@device_cm_{33D9A762-90C8-11D0-BD43-00A0C911CE86}\wave_{C2A8C7B0-424A-4838-B794-40833A964E71}',
    [switch]$ListDevices,
    [switch]$DryRun,
    [switch]$UseGhostMachine,
    [string]$GhostMachineDir,
    [ValidateRange(200, 4000)]
    [int]$PrompterWidth = 900,
    [ValidateRange(100, 2000)]
    [int]$PrompterHeight = 220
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

# The browser for the strip prompter: JUDGE_C_PROMPTER_BROWSER, then Chrome, then Edge.
function Find-PrompterBrowser {
    if ($env:JUDGE_C_PROMPTER_BROWSER) { return $env:JUDGE_C_PROMPTER_BROWSER }
    $candidates = @(
        (Join-Path $env:ProgramFiles 'Google\Chrome\Application\chrome.exe'),
        (Join-Path ${env:ProgramFiles(x86)} 'Google\Chrome\Application\chrome.exe'),
        (Join-Path $env:LOCALAPPDATA 'Google\Chrome\Application\chrome.exe'),
        (Join-Path ${env:ProgramFiles(x86)} 'Microsoft\Edge\Application\msedge.exe'),
        (Join-Path $env:ProgramFiles 'Microsoft\Edge\Application\msedge.exe')
    )
    foreach ($c in $candidates) { if (Test-Path $c) { return $c } }
    return $null
}

# Left edge that centers the strip on the primary screen, so it sits right under the webcam.
function Get-StripLeft([int]$width) {
    try {
        Add-Type -AssemblyName System.Windows.Forms
        $screen = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds.Width
        return [Math]::Max(0, [int](($screen - $width) / 2))
    } catch {
        return 0
    }
}

function Get-StripArgs([string]$page, [string]$tempDir, [int]$left) {
    return @(
        "--app=$page",
        "--window-size=$PrompterWidth,$PrompterHeight",
        "--window-position=$left,0",
        ('--user-data-dir=' + (Join-Path $tempDir 'profile')),
        '--no-first-run',
        '--no-default-browser-check',
        '--disable-sync'
    )
}

# Stop the strip browser and every process started against the temp folder, then delete it.
# Each step sits in its own try/catch, so a pipeline stop or a failed process query can't end the
# cleanup before the folder is gone. The delete retries for about 5 seconds while handles close.
function Remove-PrompterTemp([string]$dir, $proc) {
    try {
        if ($proc -and -not $proc.HasExited) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue }
    } catch { }
    try {
        Get-CimInstance Win32_Process -ErrorAction Stop |
            Where-Object { $_.CommandLine -and $_.CommandLine.Contains($dir) } |
            ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    } catch { }
    $attempt = 0
    while ($attempt -lt 20 -and (Test-Path -LiteralPath $dir)) {
        $attempt++
        Remove-Item -LiteralPath $dir -Recurse -Force -ErrorAction SilentlyContinue
        if (Test-Path -LiteralPath $dir) {
            try { Start-Sleep -Milliseconds 250 } catch { }
        }
    }
    if (Test-Path -LiteralPath $dir) {
        Write-Warning "Could not remove the prompter temp folder $dir. Delete it by hand."
    } else {
        Write-Host "Prompter temp folder removed (attempt $attempt)."
    }
}

# Folders left by a crash, a closed window or a power loss: stop what references them, delete them.
function Clear-StalePrompterTemps {
    $root = [System.IO.Path]::GetTempPath()
    foreach ($d in @(Get-ChildItem -LiteralPath $root -Directory -Filter 'judge-c-prompter-*' -ErrorAction SilentlyContinue)) {
        Write-Host "Old prompter temp folder found: $($d.Name)"
        Remove-PrompterTemp $d.FullName $null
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
    $dryTemp = Join-Path ([System.IO.Path]::GetTempPath()) 'judge-c-prompter-RANDOM'
    $dryPage = 'file:///' + ((Join-Path $dryTemp 'index.html') -replace '\\', '/') + "#scene-$Scene"
    $dryBrowser = Find-PrompterBrowser
    if (-not $dryBrowser) { $dryBrowser = 'no Chrome or Edge found' }
    $stripLine = ((@($dryBrowser) + (Get-StripArgs $dryPage $dryTemp (Get-StripLeft $PrompterWidth))) | ForEach-Object { Format-Arg $_ }) -join ' '
    Write-Host "Dry run: scene $Scene, take $next -> $out"
    if ($UseGhostMachine) {
        Write-Host "Prompter: Ghost Machine, strip if it can't start"
        Write-Host "Ghost Machine prompter: $prompterLine"
    } else {
        Write-Host 'Prompter: strip'
    }
    Write-Host "Strip prompter: $stripLine"
    Write-Host "ffmpeg: $ffLine"
    Write-Host 'Dry run: no prompter, no ffmpeg, no webcam and no mic started.'
    exit 0
}

New-Item -ItemType Directory -Force -Path $takesDir | Out-Null
Clear-StalePrompterTemps

$prompterTemp = $null
$browserProc = $null
try {
    $useStrip = $true
    if ($UseGhostMachine) {
        $branch = Get-Branch $GhostMachineDir
        $entry = Join-Path $prompterDir 'dist\prompter-main.js'
        if ($branch -eq 'prompter-mode' -and (Test-Path $entry)) {
            $env:GHOST_PROMPTER_SCRIPT_DIR = $scriptDir
            $env:GHOST_PROMPTER_SCENE = $Scene
            Start-Process -FilePath 'npx' -ArgumentList 'electron', 'dist/prompter-main.js' -WorkingDirectory $prompterDir -WindowStyle Hidden
            Write-Host "Ghost Machine prompter started at scene $Scene from $prompterDir. Its no-transcript cleanup is unverified."
            $useStrip = $false
        } elseif ($branch -ne 'prompter-mode') {
            Write-Warning "Ghost Machine at $GhostMachineDir is on branch '$branch', not prompter-mode. Using the strip."
        } else {
            Write-Warning "No prompter build at $entry. Run the Ghost Machine build first. Using the strip."
        }
    }
    if ($useStrip) {
        $node = Get-Command node -ErrorAction SilentlyContinue
        $browser = Find-PrompterBrowser
        if (-not $node -or -not $browser) {
            Write-Warning 'The strip prompter needs node and Chrome or Edge. Recording goes ahead without it.'
        } else {
            $prompterTemp = Join-Path ([System.IO.Path]::GetTempPath()) ('judge-c-prompter-' + [guid]::NewGuid().ToString('N').Substring(0, 12))
            New-Item -ItemType Directory -Path $prompterTemp | Out-Null
            & $node.Source (Join-Path $videoDir 'teleprompter\build.mjs') --out-dir $prompterTemp | Out-Null
            $page = Join-Path $prompterTemp 'index.html'
            if ($LASTEXITCODE -ne 0 -or -not (Test-Path $page)) {
                Write-Warning 'The strip prompter build failed. Recording goes ahead without it.'
            } else {
                $uri = ([System.Uri]$page).AbsoluteUri + "#scene-$Scene"
                $stripArgs = Get-StripArgs $uri $prompterTemp (Get-StripLeft $PrompterWidth)
                $browserProc = Start-Process -FilePath $browser -ArgumentList $stripArgs -PassThru
                Write-Host "Strip prompter opened at scene $Scene. A browser can't stay on top, so keep it uncovered."
            }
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
} finally {
    if ($prompterTemp) { Remove-PrompterTemp $prompterTemp $browserProc }
}
