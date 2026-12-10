# Copy TwinProof's code, the dashboard and the LED program to the UNO Q and restart them (about 1 minute).
# Asks for the board password at least twice (copy, then log in + sudo); a copy that drops is retried.
# Everything goes as one compressed file, so a weak lab link has as little to carry as possible.
$root = Split-Path (Split-Path $PSScriptRoot)
$board = 'arduino@192.168.50.20'
$opts = @('-o', 'ConnectTimeout=20', '-o', 'ServerAliveInterval=5', '-o', 'ServerAliveCountMax=24')
$tmp = Join-Path $env:TEMP 'twinproof-update'
$pkg = Join-Path $env:TEMP 'twinproof-update.tgz'
if (Test-Path $tmp) { Remove-Item -Recurse -Force $tmp }
New-Item -ItemType Directory -Force $tmp | Out-Null
$files = 'backend\twinproof\lab.py', 'backend\twinproof\detection.py', 'backend\twinproof\mcu.py',
         'backend\twinproof\engine.py', 'backend\twinproof\hwcheck.py', 'backend\twinproof\capture.py',
         'backend\twinproof\verification.py', 'backend\twinproof\api.py', 'backend\twinproof\simworld.py', 'lab\profiles.yaml',
         'twinproof-main\board\alert_test\sketch\sketch.ino', 'deploy\unoq\apply-update.sh'
foreach ($f in $files) { Copy-Item (Join-Path $root $f) $tmp -Force }
$dist = Join-Path $root 'frontend\dist'
if (Test-Path (Join-Path $dist 'index.html')) {
    Copy-Item $dist (Join-Path $tmp 'dist') -Recurse -Force
    # Fonts and pictures never change and are already on the board: leave them out (the board keeps its copies).
    Get-ChildItem (Join-Path $tmp 'dist') -Recurse -Include *.woff, *.woff2, *.png, *.ico, *.svg, *.jpg | Remove-Item -Force
}
else { Write-Host 'frontend\dist is missing: the dashboard is not updated (build it with start-twinproof.bat option 3).' }
tar -czf $pkg -C $env:TEMP twinproof-update
if ($LASTEXITCODE -ne 0) { Write-Host 'Packing failed: nothing was changed on the board.'; exit 1 }
Write-Host ("Package: {0:N0} KB" -f ((Get-Item $pkg).Length / 1KB))
$ok = $false
for ($try = 1; $try -le 5 -and -not $ok; $try++) {
    Write-Host "Copying to the board (attempt $try of 5) ..."
    scp @opts $pkg "${board}:/tmp/twinproof-update.tgz"
    $ok = ($LASTEXITCODE -eq 0)
}
if (-not $ok) { Write-Host 'Copy failed 5 times: nothing was changed on the board. Check the board''s Ethernet link.'; exit 1 }
ssh -t @opts $board 'rm -rf /tmp/twinproof-update && tar -xzf /tmp/twinproof-update.tgz -C /tmp && bash /tmp/twinproof-update/apply-update.sh'
