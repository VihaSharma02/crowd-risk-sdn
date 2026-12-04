#!/usr/bin/env python3
r"""
topology.py
--------------------------------------------------------------------
5-Switch SDN Topology for the Decentralized Edge-IoT Crowd Risk
Network project. Three independent physical paths exist between s1
(camera edge) and s4 (server edge) - one per risk tier.

        cam1 --\
        cam2 ----[ s1 ]----[ s2 ]----[ s4 ]---- server
        cam3 --/      \              /
                        \--[ s5 ]---/
                         \--[ s3 ]-/

  s1 = edge switch (connects the 3 camera nodes)
  s2 = FAST path core switch     -> bw=100mbit, delay=1ms   (HIGH)
  s5 = BALANCED path core switch -> bw=50mbit,  delay=8ms   (MEDIUM)
  s3 = GREEN path core switch    -> bw=10mbit,  delay=20ms  (LOW)
  s4 = edge switch (connects to the server / dashboard)
--------------------------------------------------------------------
Run with:
    sudo python3 topology.py
--------------------------------------------------------------------
"""

from mininet.net import Mininet
from mininet.node import RemoteController, OVSKernelSwitch
from mininet.cli import CLI
from mininet.link import TCLink
from mininet.log import setLogLevel, info


def build_topology():
    net = Mininet(
        controller=RemoteController,
        link=TCLink,
        switch=OVSKernelSwitch,
        autoSetMacs=True,
    )

    info("*** Adding remote controller (Ryu, must already be running)\n")
    c0 = net.addController(
        "c0", controller=RemoteController, ip="127.0.0.1", port=6633
    )

    info("*** Adding 5 switches (OpenFlow 1.3)\n")
    s1 = net.addSwitch("s1", protocols="OpenFlow13")
    s2 = net.addSwitch("s2", protocols="OpenFlow13")
    s3 = net.addSwitch("s3", protocols="OpenFlow13")
    s4 = net.addSwitch("s4", protocols="OpenFlow13")
    s5 = net.addSwitch("s5", protocols="OpenFlow13")

    info("*** Adding hosts: 3 camera nodes + 1 server\n")
    cam1 = net.addHost("cam1", ip="10.0.0.1/24")
    cam2 = net.addHost("cam2", ip="10.0.0.2/24")
    cam3 = net.addHost("cam3", ip="10.0.0.3/24")
    server = net.addHost("server", ip="10.0.0.4/24")

    info("*** Linking cameras to edge switch s1 (ports 1,2,3)\n")
    net.addLink(cam1, s1)
    net.addLink(cam2, s1)
    net.addLink(cam3, s1)

    info("*** Linking FAST path (HIGH risk): s1-s2-s4\n")
    net.addLink(s1, s2, bw=100, delay="1ms")
    net.addLink(s2, s4, bw=100, delay="1ms")

    info("*** Linking BALANCED path (MEDIUM risk): s1-s5-s4\n")
    net.addLink(s1, s5, bw=50, delay="8ms")
    net.addLink(s5, s4, bw=50, delay="8ms")

    info("*** Linking GREEN path (LOW risk): s1-s3-s4\n")
    net.addLink(s1, s3, bw=10, delay="20ms")
    net.addLink(s3, s4, bw=10, delay="20ms")

    info("*** Linking server to edge switch s4\n")
    net.addLink(s4, server)

    info("*** Building and starting network\n")
    net.build()
    c0.start()
    for sw in (s1, s2, s3, s4, s5):
        sw.start([c0])

    info("\n*** Network is up. Useful checks inside the CLI:\n")
    info("    pingall\n")
    info("    sh ovs-ofctl -O OpenFlow13 show s1\n")
    info("    sh ovs-ofctl -O OpenFlow13 dump-flows s1\n\n")

    CLI(net)

    info("*** Stopping network\n")
    net.stop()


if __name__ == "__main__":
    setLogLevel("info")
    build_topology()
