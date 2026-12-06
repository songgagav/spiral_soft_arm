$ErrorActionPreference = 'Continue'
$dir = "E:\Spiral_Robots\.worktrees\spiral-soft-arm-v27\local\spiral-soft-arm\solidworks\integrated_assembly_v27_1m_modular_m2006"
$out = @{}

# Resolve paths WITHOUT literal non-ASCII in this script
$all = Get-ChildItem -LiteralPath $dir -Filter *.step
$out['found'] = @($all | ForEach-Object { $_.FullName })
$asm = $all | Where-Object { $_.Name -like "*step" -and $_.Length -gt 10000000 } | Select-Object -First 1
$out['asm_len'] = if($asm){$asm.Length}else{0}

# copy to ascii names inside physics_review
$map = @{}
$i = 0
foreach ($f in $all) {
    $i++
    $target = Join-Path $PSScriptRoot ("ascii_{0}.step" -f $i)
    Copy-Item -LiteralPath $f.FullName -Destination $target -Force
    $map["ascii_{0}.step" -f $i] = @{ orig = $f.FullName; bytes = $f.Length }
}
$out['map'] = $map
Write-Json $out "$PSScriptRoot\sw_probe3a.json"
Write-Output "COPIED $($map.Keys -join ', ')"
