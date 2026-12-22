# Sample captures

The beacon captures used to build and test the parser were recorded on campus. They contain
other people's networks and devices, so they are not published. Record your own lab captures with:

    sudo timeout 60 tcpdump -i <monitor-interface> -w beacons_chN.pcap 'type mgt subtype beacon'

and read one with `python capture/capture_beacons.py --read beacons_ch6.pcap`.
