# THE **SOLIDWORKS **MOTION **SIMULATION's **DRIVER** *** *** *** *** ***.
#
# *** AND (2026-12-18) *** **THIS **IS **THE **SW **HALF **OF **THE
# *** **MOTION **SIMULATION**, *** **AND **IT **RUNS **SW's **OWN
# *** **INTERFERENCE **ENGINE** *** *** *** *** ***.
#
# *** AND *** **THE **ROUTE **IS **THE **INTEROP **COCLASS** (*** `new
# *** **SldWorksClass()` ***) **COMPILED **IN **C#** *** **BY
# *** **`Add-Type -ReferencedAssemblies`**, *** **BECAUSE **THE **64-BIT
# *** **TYPELIB **ON **THIS **MACHINE **IS **REGISTERED **AS **WIN32**
# *** **AND **THE **POWERSHELL **CASTS **THREW** *** *** *** *** ***.
#
# *** AND *** **AND **`OpenDoc6` **FAILS **WITH **2097152 **FOR **EVERY
# *** **NON-NATIVE **FORMAT**, *** **SO **`LoadFile4` **IS **THE **ROUTE**
# *** *** *** *** ***.
#
# Run:  powershell -NoProfile -ExecutionPolicy Bypass -File sw_motion.ps1
$ErrorActionPreference = 'Continue'

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$RD = 'D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS'
$poses = Join-Path $here "motion_poses\the_motion_poses.json"

if (-not (Test-Path $poses)) {
    Write-Host "FAILED -- $poses does not exist; run v30_motion_poses.py first"
    exit 1
}

try {
    [void][System.Reflection.Assembly]::LoadFrom("$RD\api\redist\SolidWorks.Interop.sldworks.dll")
    [void][System.Reflection.Assembly]::LoadFrom("$RD\api\redist\SolidWorks.Interop.swconst.dll")
    Add-Type -Path (Join-Path $here 'SwMotion.cs') `
             -ReferencedAssemblies 'System.Core.dll','System.dll',
                                 "$RD\api\redist\SolidWorks.Interop.sldworks.dll",
                                 "$RD\api\redist\SolidWorks.Interop.swconst.dll"
    Write-Host "the interop coclass compile: OK"
} catch {
    Write-Host "the interop coclass compile: FAILED: $($_.Exception.Message)"
    exit 1
}

$data = Get-Content -Raw -Encoding UTF8 $poses | ConvertFrom-Json

$cases = @()
foreach ($row in $data.the_rows) {
    $cases += ,@{ name = [string]$row.the_step; kind = "pose"
                  occ = [int]$row.the_interference_pairs }
}
# *** AND (2026-12-18) *** **THE **CONTROL **IS **THE **REPOSITORY's **OWN
# *** **DISCRIMINATING **PAIR** (*** THE **SAME **TWO **SOLIDS, **OVERLAPPING
# *** **AND **SEPARATED ***), *** **NOT **JUST **SOMETHING **THAT **FIRES**
# *** *** *** *** ***.
$cases += ,@{ name = [string]$data.the_control.the_step; kind = "control"
              occ = [int]$data.the_control.the_interference_pairs }
$cases += ,@{ name = [string]$data.the_control.the_clear_step; kind = "control_clear"
              occ = [int]$data.the_control.the_clear_pairs }

$results = @()
foreach ($case in $cases) {
    $path = Join-Path (Join-Path $here "motion_poses") $case.name
    Write-Host "=== $($case.name) ($($case.kind))"
    if (-not (Test-Path $path)) {
        Write-Host "   the file does not exist"
        $results += ,@{ the_name = $case.name; the_kind = $case.kind
                        the_error = "the file does not exist"
                        the_interference_count = -1
                        the_interference_mm3 = -1.0
                        the_bodies = -1
                        the_occ_interference_pairs = $case.occ
                        the_agrees = $false }
        continue
    }
    $json = [SwMotion]::Run($path, $case.name)
    Write-Host "   $json"
    $r = $json | ConvertFrom-Json
    $results += ,@{ the_name = $case.name
                    the_kind = $case.kind
                    the_bodies = $r.the_bodies
                    the_mass_kg = $r.the_mass_kg
                    the_interference_count = $r.the_interference_count
                    the_interference_mm3 = $r.the_interference_mm3
                    the_note = $r.the_note
                    the_pairs = $r.the_pairs
                    the_occ_interference_pairs = $case.occ
                    the_agrees = ([int]$r.the_interference_count -eq [int]$case.occ) }
}

$out = Join-Path (Join-Path $here "motion_poses") "the_sw_interference.json"
# *** AND (2026-12-18) *** **AND **`Set-Content -Encoding UTF8` **ON
# *** **WINDOWS **POWERSHELL **WRITES **A **BOM**, *** **AND **THE
# *** **PYTHON **READER **HAD **TO **BE **TAUGHT **TO **TOLERATE **IT**
# *** **-- **SO **THE **FILE **IS **WRITTEN **WITHOUT **ONE** *** *** *** *** ***.
[System.IO.File]::WriteAllText($out, ($results | ConvertTo-Json -Depth 5),
                              (New-Object System.Text.UTF8Encoding $false))
Write-Host ""
Write-Host "wrote $out"

# *** AND *** **THE **VERDICT**: *** **SW **AND **OCC **MUST **AGREE**,
# *** **THE **POSES **MUST **BE **CLEAN **IN **SW**, *** **AND **THE
# *** **CONTROL **MUST **DISCRIMINATE** (*** MORE **FOR **THE **OVERLAP
# *** **THAN **FOR **THE **SEPARATION ***), *** **NOT **MERELY **FIRE**
# *** *** *** *** ***.
$agree = @($results | Where-Object { -not $_.the_agrees }).Count -eq 0
# *** AND (2026-12-18) *** **THE **`@()` **IS **NOT **OPTIONAL**: *** **A
# *** **`Where-Object` **THAT **MATCHES **ONE **ELEMENT **RETURNS **THE
# *** **ELEMENT **ITSELF**, *** **NOT **AN **ARRAY** *** **-- **AND **SO
# *** **`.Count` **ON **IT **IS **THE **ELEMENT's **OWN **COUNT
# *** **PROPERTY** (*** **NULL ***), *** **NOT **THE **NUMBER **OF
# *** **MATCHES** *** *** *** *** ***.
# *** AND *** **AND **THAT **IS **HOW **THE **VERDICT **SAID **"0 > 0"**
# *** **WHILE **THE **DATA **SAID **1 **AND **0** *** *** *** *** ***.
$over = @($results | Where-Object { $_.the_kind -eq "control" })
$clear = @($results | Where-Object { $_.the_kind -eq "control_clear" })
$overCount = 0
$clearCount = 0
if ($over.Count -eq 1) { $overCount = [int]$over[0].the_interference_count }
if ($clear.Count -eq 1) { $clearCount = [int]$clear[0].the_interference_count }
$controlDiscriminates = ($overCount -gt $clearCount)
$poseClean = @($results | Where-Object {
    $_.the_kind -eq "pose" -and [int]$_.the_interference_count -ne 0 }).Count -eq 0

Write-Host ""
Write-Host "=== THE VERDICT"
Write-Host "  SW and OCC agree on every case:   $agree"
Write-Host "  the poses are clean in SW:         $poseClean"
Write-Host "  the overlapping control count:     $overCount"
Write-Host "  the separated control count:       $clearCount"
Write-Host "  the control discriminates:         $controlDiscriminates"
if ($agree -and $poseClean -and $controlDiscriminates) {
    Write-Host "  PASSES -- SolidWorks's own engine confirms the poses and discriminates on the control"
    exit 0
}
Write-Host "  FAILS"
exit 1
