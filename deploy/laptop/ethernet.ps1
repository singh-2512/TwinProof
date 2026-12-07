# Switch the laptop's wired Ethernet between normal internet and the TwinProof lab switch.
#   ethernet.ps1 -Mode internet   automatic address (DHCP) and automatic DNS, as Windows ships it
#   ethernet.ps1 -Mode lab        fixed 192.168.50.5/24, no gateway, no DNS (the lab has no router)
#   add -DryRun to print what would change without changing anything (no admin needed)
# Wi-Fi is never touched. Called by fix-internet.bat and start-demo.bat (they ask Windows for admin).
param(
    [Parameter(Mandatory = $true)][ValidateSet('internet', 'lab')][string]$Mode,
    [string]$LabIp = '192.168.50.5',
    [switch]$DryRun
)

function Invoke-Step([string]$What, [string[]]$NetshArgs) {
    Write-Host "  $What"
    if ($DryRun) { Write-Host "    (dry run) netsh $($NetshArgs -join ' ')"; return }
    $out = & netsh @NetshArgs 2>&1
    if ($LASTEXITCODE -ne 0 -and "$out".Trim()) { Write-Host "    netsh: $("$out".Trim())" }
}

$wired = @(Get-NetAdapter -Physical | Where-Object { $_.MediaType -eq '802.3' } | Sort-Object { $_.Status -ne 'Up' }, Name)
if ($wired.Count -eq 0) {
    Write-Host 'This laptop has no wired Ethernet adapter. Nothing to do.'
    exit 1
}

if ($Mode -eq 'internet') {
    foreach ($a in $wired) {
        Write-Host "$($a.Name) ($($a.InterfaceDescription)): back to automatic settings"
        Invoke-Step 'automatic IP address (DHCP)' @('interface', 'ipv4', 'set', 'address', "name=$($a.Name)", 'source=dhcp')
        Invoke-Step 'automatic DNS' @('interface', 'ipv4', 'set', 'dnsservers', "name=$($a.Name)", 'source=dhcp')
    }
    if ($DryRun) { exit 0 }
    $up = @($wired | Where-Object { $_.Status -eq 'Up' })
    if ($up.Count -eq 0) {
        Write-Host ''
        Write-Host 'Done. No Ethernet cable is plugged in right now; the next cable you plug in gets internet settings automatically.'
        exit 0
    }
    Write-Host ''
    Write-Host 'Waiting for the network to give this laptop an address (up to 20 s) ...'
    for ($i = 0; $i -lt 20; $i++) {
        $ip = Get-NetIPAddress -AddressFamily IPv4 -InterfaceIndex $up[0].ifIndex -ErrorAction SilentlyContinue |
              Where-Object { $_.IPAddress -notlike '169.254.*' -and $_.PrefixOrigin -eq 'Dhcp' }
        if ($ip) { break }
        Start-Sleep -Seconds 1
    }
    if ($ip) {
        Write-Host "Ethernet address: $($ip.IPAddress -join ', ')"
        $ok = Test-Connection -ComputerName 1.1.1.1 -Count 1 -Quiet -ErrorAction SilentlyContinue
        if ($ok) { Write-Host 'INTERNET OK' } else { Write-Host 'Got an address, but the internet did not answer yet. Give it a few seconds, or check the cable.' }
    } else {
        Write-Host 'No address yet. Is the cable in a socket or router that gives internet (not the lab switch)?'
        Write-Host 'Windows keeps trying by itself; you do not need to run this again.'
    }
    exit 0
}

# lab mode: one adapter, the first one that has a cable in
$a = $wired[0]
if ($a.Status -ne 'Up') {
    Write-Host "No Ethernet cable is plugged in. Plug the laptop into the lab switch first; setting $LabIp on $($a.Name) anyway."
}
$have = Get-NetIPAddress -AddressFamily IPv4 -InterfaceIndex $a.ifIndex -ErrorAction SilentlyContinue |
        Where-Object { $_.IPAddress -eq $LabIp -and $_.PrefixOrigin -eq 'Manual' }
$dhcp = (Get-NetIPInterface -AddressFamily IPv4 -InterfaceIndex $a.ifIndex).Dhcp
if ($have -and $dhcp -eq 'Disabled') {
    Write-Host "$($a.Name) is already on the lab network as $LabIp."
    exit 0
}
Write-Host "$($a.Name) ($($a.InterfaceDescription)): lab network"
Invoke-Step "fixed address $LabIp/24, no gateway" @('interface', 'ipv4', 'set', 'address', "name=$($a.Name)", 'source=static', "address=$LabIp", 'mask=255.255.255.0')
Invoke-Step 'no DNS (the lab has no internet; Wi-Fi keeps yours)' @('interface', 'ipv4', 'set', 'dnsservers', "name=$($a.Name)", 'source=static', 'address=none', 'register=none')
if (-not $DryRun) { Start-Sleep -Seconds 2; Write-Host 'LAB NETWORK SET' }
exit 0
