# Called by the executor on the guest. Return only verified process metadata.
function Get-OwnedAcodeProof {
    param([datetime]$Since = [datetime]::MinValue, [hashtable]$Stats = @{})
    $app = Join-Path $env:LOCALAPPDATA 'Programs\AStudio\AStudio.exe'
    $bin = Join-Path $env:LOCALAPPDATA 'Programs\AStudio\resources\bin\acode-windows-x64.exe'
    $properties = @('ProcessId','ParentProcessId','CreationDate','ExecutablePath','CommandLine')
    # Enumerating Win32_Process by Name walks the WMI process table. Most
    # samples are empty; reserve keyed CIM reads for actual candidate PIDs.
    $candidates = [Diagnostics.Process]::GetProcessesByName('acode-windows-x64')
    $candidateIds = @(foreach ($process in $candidates) {
        try { $process.Id } finally { $process.Dispose() }
    })
    $Stats.candidates=$candidateIds.Count
    $Stats.app_servers=0
    $Stats.owned=0
    $owned = @(foreach ($candidateId in $candidateIds) {
        $candidate = Get-CimInstance Win32_Process -Filter "ProcessId=$candidateId" -Property $properties
        if (!$candidate -or $candidate.ExecutablePath -ine $bin -or $candidate.CommandLine -notmatch '\bapp-server\b' -or
            !$candidate.CreationDate -or $candidate.CreationDate.ToUniversalTime() -lt $Since) { continue }
        $Stats.app_servers++
        $child = $candidate
        for ($depth = 0; $depth -lt 8; $depth++) {
            $parent = Get-CimInstance Win32_Process -Filter "ProcessId=$([int]$child.ParentProcessId)" -Property $properties
            if (!$parent -or !$parent.CreationDate -or $parent.CreationDate -gt $child.CreationDate) { break }
            if ($parent.ExecutablePath -ieq $app) { $candidate; break }
            $child = $parent
        }
    })
    $Stats.owned=$owned.Count
    if ($owned.Count -ne 1) { return }
    return @{pid=[int]$owned[0].ProcessId;sha256=(Get-FileHash -LiteralPath $bin -Algorithm SHA256).Hash.ToLower()}
}

function Watch-OwnedAcode {
    $key=[Convert]::FromBase64String($env:WCB_WATCH_KEY)
    Remove-Item Env:\WCB_WATCH_KEY
    $since=[datetime]::new([long]$env:WCB_WATCH_TICKS,[DateTimeKind]::Utc)
    $end=$since.AddSeconds([int]$env:WCB_WATCH_SECONDS)
    $claim=$env:WCB_WATCH_CLAIM
    $stats=@{samples=0;probe_errors=0;max_owned=0;state="searching"}
    $status=Join-Path $env:WCB_WATCH_DIR ("observer-"+$claim+".json")
    $file=Join-Path $env:WCB_WATCH_DIR ("witness-"+$claim+".json")
    while ([datetime]::UtcNow -lt $end) {
        try {
            $stats.samples++
            $stats.state="searching"
            $p=Get-OwnedAcodeProof $since $stats
            $stats.max_owned=[Math]::Max([int]$stats.max_owned,[int]$stats.owned)
            if ($p) {
                $at=[datetime]::UtcNow.ToString('o')
                $text="$claim|$($p.pid)|$($p.sha256)|$at"
                $mac=[Security.Cryptography.HMACSHA256]::new($key)
                $sig=[Convert]::ToBase64String($mac.ComputeHash([Text.Encoding]::UTF8.GetBytes($text)))
                $mac.Dispose()
                $p.claim=$claim; $p.at=$at; $p.signature=$sig
                [IO.File]::WriteAllText("$file.tmp",($p | ConvertTo-Json -Compress))
                [IO.File]::Move("$file.tmp",$file)
                $stats.state="receipt_written"
                break
            }
        } catch {
            $stats.probe_errors++
            $stats.state="probe_error"
        } finally {
            # Advisory counts only. Signed proof is published separately.
            $stats.observed_at=[datetime]::UtcNow.ToString('o')
            try { [IO.File]::WriteAllText($status,($stats | ConvertTo-Json -Compress)) } catch { }
        }
        Start-Sleep -Milliseconds 500
    }
}
