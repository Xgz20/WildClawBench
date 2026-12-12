# Called by the executor on the guest. Return only verified process metadata.
function Get-OwnedAcodeProof {
    param([datetime]$Since = [datetime]::MinValue)
    $app = Join-Path $env:LOCALAPPDATA 'Programs\AStudio\AStudio.exe'
    $bin = Join-Path $env:LOCALAPPDATA 'Programs\AStudio\resources\bin\acode-windows-x64.exe'
    $properties = @('ProcessId','ParentProcessId','CreationDate','ExecutablePath','CommandLine')
    $candidates = Get-CimInstance Win32_Process -Filter "Name='acode-windows-x64.exe'" -Property $properties
    $owned = @(foreach ($candidate in $candidates) {
        if ($candidate.ExecutablePath -ine $bin -or $candidate.CommandLine -notmatch '\bapp-server\b' -or
            !$candidate.CreationDate -or $candidate.CreationDate.ToUniversalTime() -lt $Since) { continue }
        $child = $candidate
        for ($depth = 0; $depth -lt 8; $depth++) {
            $parent = Get-CimInstance Win32_Process -Filter "ProcessId=$([int]$child.ParentProcessId)" -Property $properties
            if (!$parent -or !$parent.CreationDate -or $parent.CreationDate -gt $child.CreationDate) { break }
            if ($parent.ExecutablePath -ieq $app) { $candidate; break }
            $child = $parent
        }
    })
    if ($owned.Count -ne 1) { return }
    return @{pid=[int]$owned[0].ProcessId;sha256=(Get-FileHash -LiteralPath $bin -Algorithm SHA256).Hash.ToLower()}
}
