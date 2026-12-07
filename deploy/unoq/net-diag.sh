#!/bin/bash
# Read-only network diagnosis for the UNO Q's lab Ethernet. Changes nothing.
#   ssh -t arduino@192.168.50.20 "bash -s" < deploy/unoq/net-diag.sh
E=$(ip -o link | awk -F': ' '/enx/ {print $2; exit}')
echo "=== interface: $E"; uptime
echo "=== addresses (any other interface on 192.168.50.x?)"; ip -4 -o addr | awk '{print $2, $4}'
echo "=== routes"; ip route
echo "=== link counters (look at errors / dropped / overrun)"; ip -s -s link show "$E"
echo "=== neighbours (laptop .5 and the Pis)"; ip neigh show | grep 192.168.50
echo "=== USB tree (speed per device)"; lsusb -t
echo "=== kernel messages about USB / Ethernet (last 40)"
sudo dmesg -T | grep -iE "cdc_ether|cdc_ncm|r8152|ax88|enx|usb 1-1|reset|disconnect|over-current|xhci" | tail -40
echo "=== NetworkManager events (last 25)"
sudo journalctl -u NetworkManager --no-pager -n 400 | grep -iE "enx|state change|carrier|dhcp|ethernet" | tail -25
echo "=== other things on the lab subnet answering for .20?"
sudo timeout 6 arping -c 3 -I "$E" 192.168.50.20 2>&1 | tail -4 || echo "(arping not installed)"
echo "=== offloads"; (ethtool -k "$E" 2>/dev/null | grep -E "^(tcp-segmentation|generic-segmentation|generic-receive|scatter)") || echo "(ethtool not installed)"
echo "=== CPU top 5"; ps -eo pcpu,pmem,comm --sort=-pcpu | head -6
echo NET-DIAG-DONE
