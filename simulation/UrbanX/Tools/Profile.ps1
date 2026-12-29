param(
    [Parameter(Mandatory)][string]$Executable,
    [Parameter(Mandatory)][string]$Folder,
    [Parameter(Mandatory)][ValidateRange(0,4)][int]$Preset,
    [Parameter(Mandatory)][ValidateSet('walk1','walk2','walk3','wet','traversal')][string]$Scene
)
$ErrorActionPreference = 'Stop'
$exe = (Resolve-Path -LiteralPath $Executable).Path
$root = (Resolve-Path -LiteralPath $Folder).Path
$manifest = Get-Content -LiteralPath (Join-Path $root 'manifest.json') -Raw | ConvertFrom-Json
foreach ($value in $manifest.hardware.PSObject.Properties) {
    if ([string]::IsNullOrWhiteSpace($value.Value)) { throw "Name the hardware and driver before testing." }
}
$key = "q$Preset-$Scene"
$trace = Join-Path $root "$key.utrace"
if (Test-Path -LiteralPath $trace) { throw "Trace already exists at $trace" }
$x,$y = $manifest.resolution
if ("$x,$y" -notin @('1920,1080','2560,1440','3840,2160')) { throw 'Unsupported resolution' }
$options = @("-ResX=$x","-ResY=$y",'-fullscreen','-trace=cpu,gpu,frame,bookmark,file,loadtime,log',
             "-tracefile=`"$trace`"")
if ($Scene -eq 'wet') { $options += '-UrbanWetNight' }
if ($Scene -eq 'traversal') { $options += '-UrbanTraversal' }
Write-Host "Use G to select quality $Preset. Warm up at least 30 seconds. Press L and walk the matching route."
Write-Host "After the HUD returns, exit normally and copy the completed CSV to $root\\$key.csv"
Start-Process -FilePath $exe -ArgumentList $options -Wait
if (!(Test-Path -LiteralPath $trace)) { throw 'Expected trace file missing' }
