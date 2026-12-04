# Late-binding helpers for SolidWorks COM (type library is broken -> use InvokeMember)
# Dot-source this file:  . "$PSScriptRoot\swlate.ps1"

function New-SW {
    $sw = New-Object -ComObject SldWorks.Application
    [System.__ComObject].InvokeMember('Visible','SetProperty',$null,$sw,@($true)) | Out-Null
    return $sw
}

function Get-SWProp($obj, [string]$name) {
    return [System.__ComObject].InvokeMember($name,'GetProperty',$null,$obj,$null)
}

function Set-SWProp($obj, [string]$name, $value) {
    [System.__ComObject].InvokeMember($name,'SetProperty',$null,$obj,@($value)) | Out-Null
}

function Invoke-SW($obj, [string]$name, [object[]]$args) {
    if ($null -eq $args) { $args = @() }
    return [System.__ComObject].InvokeMember($name,'InvokeMethod',$null,$obj,$args)
}

# Invoke a method, swallowing errors and returning a marker object
function Try-SW($obj, [string]$name, [object[]]$args, [string]$label) {
    try {
        $r = Invoke-SW $obj $name $args
        return @{ ok = $true; label = $label; value = $r }
    } catch {
        return @{ ok = $false; label = $label; error = $_.Exception.Message; hresult = ('0x{0:X8}' -f ($_.Exception.HResult)) }
    }
}

function Get-SWBBox($body) {
    # returns @{xmin;xmax;ymin;ymax;zmin;zmax} or $null
    try {
        $bb = Invoke-SW $body 'GetBodyBox' @()
        if ($null -eq $bb) { return $null }
        # double[6]: xmin,ymin,zmin,xmax,ymax,zmax
        return @{ xmin=[double]$bb[0]; ymin=[double]$bb[1]; zmin=[double]$bb[2];
                 xmax=[double]$bb[3]; ymax=[double]$bb[4]; zmax=[double]$bb[5] }
    } catch { return $null }
}

function Get-SWBodies($model) {
    $bodies = @()
    try {
        $b = Invoke-SW $model 'GetBodies2' @($true, 0)
        if ($null -ne $b) { $bodies = @($b) }
    } catch { }
    return $bodies
}

function Get-SWComponents($model) {
    $comps = @()
    try {
        $a = Invoke-SW $model 'GetComponents' @($true)
        if ($null -ne $a) {
            foreach ($c in $a) {
                if ($null -ne $c) { $comps += $c }
            }
        }
    } catch { }
    return $comps
}

function Write-Json($obj, [string]$path) {
    $json = $obj | ConvertTo-Json -Depth 12
    [System.IO.File]::WriteAllText($path, $json, (New-Object System.Text.UTF8Encoding($false)))
}
