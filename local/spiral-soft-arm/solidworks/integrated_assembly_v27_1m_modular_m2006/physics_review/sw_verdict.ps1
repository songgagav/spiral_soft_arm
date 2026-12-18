# THE **VERDICT **FOR **THE **SOLIDWORKS **MOTION **SIMULATION** *** *** *** *** ***.
#
# *** AND (2026-12-18) *** **THIS **IS **SEPARATED **OUT **OF
# *** **`sw_motion.ps1`** **SO **THE **VERDICT **CAN **BE **RE-COMPUTED
# *** **FROM **THE **SAVED **JSON** *** **WITHOUT **RE-IMPORTING **HALF
# *** **A **GIGABYTE **OF **STEP** *** *** *** *** ***.
#
# *** AND *** **AND **THE **MEASUREMENT **IS **NOT **RE-DERIVED **HERE**:
# *** **THE **COUNTS **COME **FROM **THE **JSON**, *** **AND **THE
# *** **CROSS-CHECK **AGAINST **OCC **IS **CARRIED **IN **EACH **ROW** ***
# *** *** *** *** ***.
#
# Run:  powershell -NoProfile -ExecutionPolicy Bypass -File sw_verdict.ps1
$ErrorActionPreference = 'Continue'

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$out = Join-Path (Join-Path $here "motion_poses") "the_sw_interference.json"

if (-not (Test-Path $out)) {
    Write-Host "FAILED -- $out does not exist; run sw_motion.ps1 first"
    exit 1
}

# *** AND (2026-12-18) *** **AND **A **TOP-LEVEL **JSON **ARRAY **IS
# *** **HANDED **BACK **BY **`ConvertFrom-Json` **AS **ONE **OBJECT**,
# *** **NOT **AS **ITS **ELEMENTS** *** **-- **SO **IT **MUST **BE
# *** **UNROLLED **WITH **A **`foreach`**, *** **NOT **WITH **`@()`**
# *** *** *** *** ***.
$raw = Get-Content -Raw -Encoding UTF8 $out | ConvertFrom-Json
$results = @()
foreach ($item in $raw) { $results += $item }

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

$agree = @($results | Where-Object { -not $_.the_agrees }).Count -eq 0
$poseClean = @($results | Where-Object {
    $_.the_kind -eq "pose" -and [int]$_.the_interference_count -ne 0 }).Count -eq 0
# *** AND *** **THE **CONTROL **MUST **DISCRIMINATE** (*** MORE **FOR **THE
# *** **OVERLAP **THAN **FOR **THE **SEPARATION ***), *** **NOT **MERELY
# *** **FIRE** *** *** *** *** ***.
$controlDiscriminates = ($overCount -gt $clearCount)

Write-Host "=== THE CASES"
foreach ($r in $results) {
    Write-Host ("  {0,-22} {1,-14} the count {2,3}  the OCC pairs {3,3}  agrees {4}" -f
        $r.the_name, $r.the_kind, $r.the_interference_count,
        $r.the_occ_interference_pairs, $r.the_agrees)
}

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
