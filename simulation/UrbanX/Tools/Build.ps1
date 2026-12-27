[CmdletBinding()]
param([switch]$CreateMap, [switch]$Test, [switch]$Package)
$ErrorActionPreference = 'Stop'
if (-not $env:UE_ROOT) { throw 'Set UE_ROOT to the UE 5.6 installation directory.' }
$root = Split-Path -Parent $PSScriptRoot
$project = Join-Path $root 'UrbanX.uproject'
$engine = Join-Path $env:UE_ROOT 'Engine'
$version = Get-Content (Join-Path $engine 'Build/Build.version') -Raw | ConvertFrom-Json
if ($version.MajorVersion -ne 5 -or $version.MinorVersion -ne 6) { throw 'Expected UE 5.6' }
$build = Join-Path $engine 'Build/BatchFiles/Build.bat'
$editor = Join-Path $engine 'Binaries/Win64/UnrealEditor-Cmd.exe'
$map = Join-Path $root 'Content/UrbanX/Maps/Pilot.umap'
foreach ($target in 'UrbanXEditor','UrbanX') {
    & $build $target Win64 Development "-Project=$project" -WaitMutex
    if ($LASTEXITCODE) { throw "$target failed" }
}
if ($CreateMap) {
    $marker = Join-Path $root 'Saved/Pilot.ready'
    if ((Test-Path $map) -or (Test-Path $marker)) { throw 'Existing import. Use a clean checkout or omit -CreateMap.' }
    $script = Join-Path $PSScriptRoot 'import_pilot.py'
    & $editor $project "-ExecutePythonScript=$script" -unattended -nosplash -NullRHI -log
    if ($LASTEXITCODE -or !(Test-Path $map) -or !(Test-Path $marker)) { throw 'Map import failed. Inspect Saved/Logs.' }
    $expected = if ($env:URBANX_GREY -eq '1') { 123 } else { 121 }
    if ((Get-Content $marker -Raw) -ne "/Game/UrbanX/Maps/Pilot $expected") { throw 'Unexpected map receipt' }
}
if (($Test -or $Package) -and !(Test-Path $map)) { throw 'Run with -CreateMap first.' }
if ($Test) {
    $report = Join-Path $root ("Saved/Tests/" + [guid]::NewGuid())
    & $editor $project /Game/UrbanX/Maps/Pilot -game -unattended -NullRHI -nosound -log '-ExecCmds=Automation RunTests UrbanX.Pilot' '-TestExit=Automation Test Queue Empty' "-ReportExportPath=$report"
    if ($LASTEXITCODE) { throw 'Automation failed' }
    $result = Get-Content (Join-Path $report 'index.json') -Raw | ConvertFrom-Json
    if ($result.succeeded -lt 1 -or $result.failed -ne 0 -or $result.notRun -ne 0) { throw 'Incomplete or failing pilot smoke test' }
}
if ($Package) {
    $uat = Join-Path $engine 'Build/BatchFiles/RunUAT.bat'
    & $uat BuildCookRun "-project=$project" -noP4 -platform=Win64 -clientconfig=Development -build -cook -stage -pak -archive "-archivedirectory=$root/Saved/Offline"
    if ($LASTEXITCODE) { throw 'Packaging failed' }
}
