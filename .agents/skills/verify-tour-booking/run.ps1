$ErrorActionPreference = 'Stop'
$godot = if ($env:GODOT) { $env:GODOT } else { 'Godot_v4.8-stable_win64_console.exe' }
$core = Resolve-Path "$PSScriptRoot/../../../scripts/core"
$tempRoot = [IO.Path]::GetTempPath()
$project = Join-Path $tempRoot ("ringcycle-booking-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $project | Out-Null
try {
    Set-Content "$project/project.godot" 'config_version=5' -Encoding Ascii
    Copy-Item "$core/Scheduler.gd","$core/ScheduledEntry.gd","$PSScriptRoot/check.gd" $project
    function Invoke-BookingGodot {
        $ErrorActionPreference = "Continue"
        $output = & $godot --headless --path $project --quit-after 60 @args 2>&1
        $ErrorActionPreference = "Stop"
        if ($LASTEXITCODE -ne 0 -or $output -match 'ERROR:') { throw ($output -join [Environment]::NewLine) }
        $output
    }
    Invoke-BookingGodot --import | Out-Null
    $result = Invoke-BookingGodot --script res://check.gd
    $result
    if ($result -notcontains 'PASS 47880 booking cases') { throw 'Incomplete enumeration' }
} finally {
    $resolved = (Resolve-Path -LiteralPath $project).Path
    if ((Split-Path $resolved) -eq (Resolve-Path $tempRoot).Path.TrimEnd('\','/') -and
        (Split-Path $resolved -Leaf) -match '^ringcycle-booking-[0-9a-f-]{36}$') {
        Remove-Item -LiteralPath $resolved -Recurse -Force
    }
}
