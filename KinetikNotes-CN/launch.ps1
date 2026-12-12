# Launch the Chinese build and immediately open the notes library.
# Kinetik Notes 3.x starts in the tray by design; the official way to open the
# library from another process is the "KinetikNotes.v3.Wake" named event.

$exe = Join-Path $PSScriptRoot 'KinetikNotes.zh-CN.exe'
if (-not (Test-Path $exe)) { exit 1 }

$matching = @(Get-Process -Name 'KinetikNotes.zh-CN' -ErrorAction SilentlyContinue)
if ($matching.Count -eq 0) { Start-Process -FilePath $exe }

# The event is created shortly after startup, so poll for it.
for ($i = 0; $i -lt 24; $i++) {
    try {
        $w = [System.Threading.EventWaitHandle]::OpenExisting('KinetikNotes.v3.Wake')
        [void]$w.Set()
        $w.Dispose()
        break
    } catch {
        Start-Sleep -Milliseconds 300
    }
}
