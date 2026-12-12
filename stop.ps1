# ClaimDesk stop script: kills whatever is listening on 8000 / 3000 / 3001.

foreach ($port in 8000, 3000, 3001) {
    $conns = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if ($conns) {
        $conns | Select-Object -ExpandProperty OwningProcess -Unique | ForEach-Object {
            try {
                $proc = Get-Process -Id $_ -ErrorAction Stop
                Stop-Process -Id $_ -Force
                Write-Host "stopped :$port ($($proc.ProcessName))" -ForegroundColor Yellow
            } catch { }
        }
    } else {
        Write-Host ":$port was not running" -ForegroundColor DarkGray
    }
}
