[CmdletBinding()]
param([switch]$CreateMap,[switch]$Package,[switch]$Walkers)
$ErrorActionPreference = 'Stop'
$repo = Resolve-Path "$PSScriptRoot/../../.."
$previous = $env:URBANX_GREY
Push-Location $repo
try {
    $env:URBANX_GREY = '1'
    python -m simulation.preflight --create
    if ($LASTEXITCODE) { throw 'Runtime data verification failed' }
    if (-not $CreateMap) {
        $marker = Join-Path $repo 'simulation/UrbanX/Saved/Pilot.ready'
        if (!(Test-Path $marker) -or (Get-Content $marker -Raw) -ne '/Game/UrbanX/Maps/Pilot 123') {
            throw 'Missing or outdated map. Create the grey pilot in a fresh worktree with -CreateMap.'
        }
    }
    & "$PSScriptRoot/Build.ps1" -CreateMap:$CreateMap -Walkers:$Walkers -Test -Package:$Package
    if ($Package) {
        $folder = Join-Path $repo 'simulation/UrbanX/Saved/Offline'
        $exe = @(Get-ChildItem $folder -Filter UrbanX.exe -File -Recurse)
        if (!$exe.Count) { throw 'No archived launcher found' }
        $unexpected = @(Get-ChildItem $folder -Recurse -File -Include '*.osm','*.laz','*.npz','*.gpkg','.env','*.pem','*.key','*.blend')
        if ($unexpected.Count) { throw 'Unexpected source or private file in archive' }
        $build = git rev-parse HEAD
        if ($LASTEXITCODE) { throw 'Cannot establish source revision' }
        $build | Set-Content (Join-Path $folder 'SOURCE_REVISION.txt') -Encoding ascii
        Copy-Item 'simulation/UrbanX/Content/UrbanXData/NOTICE.txt' $folder
        Get-ChildItem $folder -Recurse -File | Sort-Object FullName | ForEach-Object {
            [pscustomobject]@{ File=$_.FullName.Substring($folder.Length+1); SHA256=(Get-FileHash $_.FullName -Algorithm SHA256).Hash }
        } | Export-Csv "$folder.sha256.csv" -NoTypeInformation
    }
}
finally {
    Pop-Location
    $env:URBANX_GREY = $previous
}
